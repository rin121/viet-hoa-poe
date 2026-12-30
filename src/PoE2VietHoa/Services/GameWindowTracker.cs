using System.Diagnostics;
namespace PoE2VietHoa.Services;

public sealed class GameWindowTracker(FileLogger log)
{
    private IntPtr _hwnd = IntPtr.Zero;
    private uint _pid;

    public IntPtr GameHwnd => _hwnd;
    public uint GamePid => _pid;
    public bool HasTarget => _hwnd != IntPtr.Zero;

    public bool IsGameForeground() =>
        _hwnd != IntPtr.Zero && NativeMethods.GetForegroundWindow() == _hwnd;

    public bool IsGameProcessForeground() =>
        _pid != 0 && NativeMethods.IsForegroundProcess(_pid);

    public bool TryUpdateTarget()
    {
        var proc = FindGameProcess();
        if (proc == null)
        {
            _hwnd = IntPtr.Zero;
            return false;
        }

        proc.Refresh();
        var hwnd = proc.MainWindowHandle;
        if (hwnd == IntPtr.Zero)
            return false;

        NativeMethods.GetWindowThreadProcessId(hwnd, out var pid);
        if (hwnd != _hwnd || pid != _pid)
        {
            _hwnd = hwnd;
            _pid = pid;
            log.Info($"Đã gắn cửa sổ game (pid {_pid}).");
        }

        return true;
    }

    internal NativeMethods.Rect? GetGameRect()
    {
        if (_hwnd == IntPtr.Zero)
            return null;
        return NativeMethods.GetWindowRect(_hwnd, out var rect) ? rect : null;
    }

    /// <summary>Vùng render client (không tính viền/title) — HUD PoE nằm ở đây.</summary>
    internal NativeMethods.Rect? GetClientScreenRect()
    {
        if (_hwnd == IntPtr.Zero)
            return null;

        if (!NativeMethods.GetClientRect(_hwnd, out var client))
            return null;

        var origin = new NativeMethods.Point { X = 0, Y = 0 };
        if (!NativeMethods.ClientToScreen(_hwnd, ref origin))
            return null;

        return new NativeMethods.Rect
        {
            Left = origin.X,
            Top = origin.Y,
            Right = origin.X + client.Width,
            Bottom = origin.Y + client.Height
        };
    }

    private static Process? FindGameProcess()
    {
        foreach (var name in new[] { "PathOfExile", "PathOfExile_x64" })
        {
            var list = Process.GetProcessesByName(name);
            foreach (var p in list)
            {
                try
                {
                    if (p.MainWindowHandle != IntPtr.Zero)
                        return p;
                }
                catch
                {
                    // ignore exited
                }
            }
        }

        return null;
    }
}