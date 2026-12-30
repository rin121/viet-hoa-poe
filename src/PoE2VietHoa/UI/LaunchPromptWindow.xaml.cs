using System.Windows;
using PoE2VietHoa.Config;

namespace PoE2VietHoa.UI;

public enum LaunchChoice
{
    Cancel,
    VietnameseOverlay,
    EnglishOnly
}

public partial class LaunchPromptWindow : Window
{
    public LaunchChoice Choice { get; private set; } = LaunchChoice.Cancel;
    public bool Remember { get; private set; }

    private LaunchPromptWindow()
    {
        InitializeComponent();
    }

    public static LaunchChoice? Resolve(string packageDir, AppConfig config, bool forcePrompt)
    {
        if (!forcePrompt && !config.LaunchPrompt)
        {
            return config.RememberedLaunch == "english"
                ? LaunchChoice.EnglishOnly
                : LaunchChoice.VietnameseOverlay;
        }

        var w = new LaunchPromptWindow();
        if (Application.Current != null)
            Application.Current.MainWindow = w;
        w.Loaded += (_, _) =>
        {
            w.Activate();
            w.Focus();
        };
        if (w.ShowDialog() != true)
            return null;

        if (w.Remember)
            ConfigWriter.ApplyLaunchRemember(packageDir, w.Choice);

        return w.Choice;
    }

    private void OnVietnameseClick(object sender, RoutedEventArgs e)
    {
        Choice = LaunchChoice.VietnameseOverlay;
        Remember = RememberCheck.IsChecked == true;
        DialogResult = true;
        Close();
    }

    private void OnEnglishClick(object sender, RoutedEventArgs e)
    {
        Choice = LaunchChoice.EnglishOnly;
        Remember = RememberCheck.IsChecked == true;
        DialogResult = true;
        Close();
    }
}