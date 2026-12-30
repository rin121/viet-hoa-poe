using System.Windows;
using PoE2VietHoa.Config;
using PoE2VietHoa.Services;

namespace PoE2VietHoa.UI;

public partial class WaitStatusWindow : Window
{
    private readonly AutoFlaskService _autoFlask;
    private readonly string _packageDir;
    private readonly AppConfig _config;
    private bool _syncingToggle;

    public WaitStatusWindow(bool attachOnly, AutoFlaskService autoFlask, AppConfig config, string packageDir)
    {
        InitializeComponent();
        _autoFlask = autoFlask;
        _config = config;
        _packageDir = packageDir;

        BodyText.Text = attachOnly
            ? "Chế độ chỉ overlay:\n1) Mở game trước.\n2) Khi vào cửa sổ game, overlay tự gắn (cửa sổ này sẽ ẩn).\n\nNếu game đã mở mà vẫn đứng đây: alt-tab vào game một lần."
            : "Đang chờ cửa sổ Path of Exile…\nGame sẽ được mở tự động (launch_mode=client).\n\nNếu lâu quá: mở PathOfExile_x64 thủ công rồi đợi vài giây.";

        RefreshAutoHint();

        _syncingToggle = true;
        AutoFlaskToggle.IsChecked = autoFlask.IsEnabled;
        _syncingToggle = false;

        _autoFlask.EnabledChanged += OnAutoFlaskEnabledChanged;
        _autoFlask.RulesChanged += OnAutoRulesChanged;
        Closed += (_, _) =>
        {
            _autoFlask.EnabledChanged -= OnAutoFlaskEnabledChanged;
            _autoFlask.RulesChanged -= OnAutoRulesChanged;
        };
    }

    public void SetAttached()
    {
        BodyText.Text = "Đã gắn game. Overlay hoạt động.\nBảng auto ở góc trên phải màn hình (có thể bật/tắt).";
    }

    private void OnAutoFlaskToggle(object sender, RoutedEventArgs e)
    {
        if (_syncingToggle)
            return;

        _autoFlask.SetEnabled(AutoFlaskToggle.IsChecked == true, _packageDir);
    }

    private void OnAutoRulesChanged() => Dispatcher.Invoke(RefreshAutoHint);

    private void RefreshAutoHint()
    {
        AutoFlaskHint.Text =
            $"Máu < {_autoFlask.LifeThreshold}% → phím {_autoFlask.LifeKey}; " +
            $"Mana < {_autoFlask.ManaThreshold}% → phím {_autoFlask.ManaKey}. " +
            $"Ẩn/hiện bảng: phím trong ô «Phím ẩn bảng» (mặc định f9). Cần bật hiển thị số máu/mana trong game.";
    }

    private void OnAutoFlaskEnabledChanged(bool enabled)
    {
        Dispatcher.Invoke(() =>
        {
            _syncingToggle = true;
            AutoFlaskToggle.IsChecked = enabled;
            _syncingToggle = false;
        });
    }
}