using System.IO;
using System.Windows;
using PoE2VietHoa.Config;
using PoE2VietHoa.Services;
using PoE2VietHoa.UI;

namespace PoE2VietHoa;

public partial class App : Application
{
    protected override void OnStartup(StartupEventArgs e)
    {
        base.OnStartup(e);

        if (SingleInstance.BlockIfAnotherRunning())
        {
            Shutdown();
            return;
        }

        var packageDir = AppPaths.PackageDirectory;
        Directory.CreateDirectory(Path.Combine(packageDir, "logs"));

        var log = new FileLogger(Path.Combine(packageDir, "logs", "poe2viethoa.log"));
        log.Info("PoE2VietHoa.exe bắt đầu (đang giải nén single-file nếu lần đầu — có thể chờ 10–20 giây).");

        var config = AppConfig.Load(packageDir);

        var forcePrompt = e.Args.Contains("--prompt");
        var skipPrompt = e.Args.Contains("--no-prompt") || e.Args.Contains("--no-launch-game");
        if (!skipPrompt)
        {
            var choice = LaunchPromptWindow.Resolve(packageDir, config, forcePrompt);
            if (choice is null)
            {
                Shutdown();
                return;
            }

            if (choice == LaunchChoice.EnglishOnly)
            {
                GameLauncher.StartMainClientOnly(packageDir, log);
                Shutdown();
                return;
            }
        }

        var configAfter = AppConfig.Load(packageDir);
        var store = TranslationStore.Load(packageDir, configAfter, log);

        bool launchGame = !e.Args.Contains("--no-launch-game");
        log.Info($"Khởi động PoE2VietHoa (launch_game={launchGame}, mode={configAfter.UseLauncher switch { true => "launcher", false => "client" }})");

        GameLauncher.WarnIfGameHashMismatch(packageDir, configAfter, log);

        if (launchGame)
            GameLauncher.StartGameIfNeeded(packageDir, configAfter, log);

        var tracker = new GameWindowTracker(log);
        var ocr = new WindowsOcrService(log);
        var autoFlask = new AutoFlaskService(configAfter, tracker, ocr, log);
        if (configAfter.AutoFlaskOn)
            log.Info("Auto flask: bật, đọc số máu/mana trên HUD.");

        var overlay = new OverlayWindow(configAfter, store, tracker, ocr, autoFlask, log);
        var wait = new WaitStatusWindow(!launchGame, autoFlask, configAfter, packageDir);
        var autoPanel = new AutoFlaskPanelWindow(configAfter, autoFlask, packageDir);

        MainWindow = wait;
        wait.Show();
        autoPanel.Hide();
        overlay.Show();

        var hadGameSession = false;
        var timer = new System.Windows.Threading.DispatcherTimer
        {
            Interval = TimeSpan.FromMilliseconds(500)
        };
        timer.Tick += (_, _) =>
        {
            var hadTarget = tracker.HasTarget;
            if (tracker.TryUpdateTarget() || GameLauncher.IsGameRunning())
                hadGameSession = true;

            if (!tracker.HasTarget)
            {
                if (configAfter.ExitWithGame && hadGameSession
                    && !GameLauncher.IsGameRunning()
                    && !File.Exists(GameLauncher.MainClientTempPath(packageDir)))
                {
                    log.Info("Game đã tắt — thoát PoE2VietHoa.");
                    timer.Stop();
                    Shutdown();
                    return;
                }

                if (launchGame && !hadGameSession)
                    GameLauncher.StartGameIfNeeded(packageDir, configAfter, log);
            }

            if (tracker.HasTarget)
            {
                if (!hadTarget)
                {
                    log.Info("Overlay: đã gắn game.");
                    wait.SetAttached();
                }

                wait.Hide();
                autoPanel.RequestShow();
            }
            else
            {
                if (autoPanel.IsVisible)
                    autoPanel.Hide();

                if (!wait.IsVisible)
                    wait.Show();
            }

            overlay.SyncToGame();
        };
        timer.Start();
    }
}