using System.Diagnostics;
using System.Security.Cryptography;
using PoE2VietHoa.Config;

namespace PoE2VietHoa.Services;

public static class GameLauncher
{
    private static bool _launcherStartIssued;

    public static string GameDirectory(string packageDir) =>
        Path.GetFullPath(Path.Combine(packageDir, ".."));

    public static string LauncherExePath(string packageDir) =>
        Path.Combine(GameDirectory(packageDir), "PathOfExile_x64.exe");

    public static string MainClientExePath(string packageDir) =>
        Path.Combine(GameDirectory(packageDir), "PathOfExile.exe");

    public static string MainClientTempPath(string packageDir) =>
        Path.Combine(GameDirectory(packageDir), "PathOfExile.tmp");

    public static int CountProcesses(string name)
    {
        try
        {
            return Process.GetProcessesByName(name).Length;
        }
        catch
        {
            return 0;
        }
    }

    public static bool IsMainClientRunning() => CountProcesses("PathOfExile") > 0;

    public static bool IsLauncherRunning() => CountProcesses("PathOfExile_x64") > 0;

    public static bool IsGameRunning() => IsMainClientRunning() || IsLauncherRunning();

    /// <summary>
    /// GGG stub cần ghi đè PathOfExile.exe — không được mở x64 khi client/tmp còn hoặc đã mở x64 rồi.
    /// </summary>
    public static LaunchPlan GetLaunchPlan(string packageDir, AppConfig config)
    {
        var gameDir = GameDirectory(packageDir);
        var tmp = MainClientTempPath(packageDir);

        if (IsMainClientRunning())
            return LaunchPlan.AttachOnly("PathOfExile.exe đang chạy — chỉ gắn overlay, không mở launcher patch.");

        if (IsLauncherRunning())
            return LaunchPlan.Wait("PathOfExile_x64.exe đang chạy (patch/kết nối) — chờ xong.");

        if (File.Exists(tmp))
            return LaunchPlan.Wait("PathOfExile.tmp tồn tại — launcher đang patch, chờ.");

        if (!config.UseLauncher && File.Exists(MainClientExePath(packageDir)))
            return LaunchPlan.StartMainClient("launch_mode=client — mở PathOfExile.exe trực tiếp.");

        if (!File.Exists(LauncherExePath(packageDir)))
            return LaunchPlan.None("Không thấy PathOfExile_x64.exe");

        if (_launcherStartIssued)
            return LaunchPlan.None("Đã gửi lệnh mở launcher trong phiên này.");

        return LaunchPlan.StartLauncher("Mở PathOfExile_x64.exe để patch (nếu cần) và chạy game.");
    }

    public static void StartMainClientOnly(string packageDir, FileLogger log)
    {
        var main = MainClientExePath(packageDir);
        if (!File.Exists(main))
        {
            log.Warn($"Không thấy {main}");
            return;
        }

        log.Info("English gốc: mở PathOfExile.exe, không overlay.");
        Process.Start(new ProcessStartInfo(main)
        {
            WorkingDirectory = GameDirectory(packageDir),
            UseShellExecute = true
        });
    }

    public static void StartGameIfNeeded(string packageDir, AppConfig config, FileLogger log)
    {
        var plan = GetLaunchPlan(packageDir, config);
        switch (plan.Action)
        {
            case LaunchAction.AttachOnly:
            case LaunchAction.Wait:
            case LaunchAction.None:
                if (plan.Action == LaunchAction.Wait)
                    log.Info(plan.Reason);
                return;
            case LaunchAction.StartLauncher:
                _launcherStartIssued = true;
                log.Info(plan.Reason);
                Process.Start(new ProcessStartInfo(LauncherExePath(packageDir))
                {
                    WorkingDirectory = GameDirectory(packageDir),
                    UseShellExecute = true
                });
                return;
            case LaunchAction.StartMainClient:
                _launcherStartIssued = true;
                log.Info(plan.Reason);
                Process.Start(new ProcessStartInfo(MainClientExePath(packageDir))
                {
                    WorkingDirectory = GameDirectory(packageDir),
                    UseShellExecute = true
                });
                return;
        }
    }

    public static void WarnIfGameHashMismatch(string packageDir, AppConfig config, FileLogger log)
    {
        if (string.IsNullOrEmpty(config.TestedGameExeSha256))
            return;

        var main = MainClientExePath(packageDir);
        if (!File.Exists(main))
            return;

        try
        {
            using var sha = SHA256.Create();
            using var stream = File.OpenRead(main);
            var hash = Convert.ToHexString(sha.ComputeHash(stream)).ToLowerInvariant();
            if (hash != config.TestedGameExeSha256)
                log.Warn($"PathOfExile.exe SHA256 lệch bản đã test (hiện tại {hash}).");
        }
        catch (Exception ex)
        {
            log.Warn($"Không đọc được hash client: {ex.Message}");
        }
    }
}

public enum LaunchAction
{
    None,
    Wait,
    AttachOnly,
    StartLauncher,
    StartMainClient
}

public readonly record struct LaunchPlan(LaunchAction Action, string Reason)
{
    public static LaunchPlan None(string reason) => new(LaunchAction.None, reason);
    public static LaunchPlan Wait(string reason) => new(LaunchAction.Wait, reason);
    public static LaunchPlan AttachOnly(string reason) => new(LaunchAction.AttachOnly, reason);
    public static LaunchPlan StartLauncher(string reason) => new(LaunchAction.StartLauncher, reason);
    public static LaunchPlan StartMainClient(string reason) => new(LaunchAction.StartMainClient, reason);
}