using System.Windows;
using System.Windows.Interop;
using System.Windows.Threading;
using PoE2VietHoa.Config;
using PoE2VietHoa.Services;

namespace PoE2VietHoa.UI;

public partial class AutoFlaskPanelWindow : Window
{
    private const int PanelHotkeyId = 0x2E01;

    private readonly AutoFlaskService _autoFlask;
    private readonly string _packageDir;
    private readonly DispatcherTimer _refresh;
    private readonly DispatcherTimer _saveStatusClear;
    private GlobalHotkey? _panelHotkey;
    private bool _syncingToggle;

    public bool UserDismissedPanel { get; private set; }

    public event Action<bool>? PanelVisibilityChanged;

    public AutoFlaskPanelWindow(AppConfig config, AutoFlaskService autoFlask, string packageDir)
    {
        InitializeComponent();
        _autoFlask = autoFlask;
        _packageDir = packageDir;

        BindFieldsFromService(config.AutoFlaskPanelHotkey);

        _syncingToggle = true;
        EnableToggle.IsChecked = autoFlask.IsEnabled;
        _syncingToggle = false;

        _autoFlask.EnabledChanged += OnEnabledChanged;
        _autoFlask.RulesChanged += OnRulesChanged;

        Loaded += (_, _) => PlaceTopRight();
        SourceInitialized += (_, _) => RegisterInitialHotkey();

        _refresh = new DispatcherTimer { Interval = TimeSpan.FromMilliseconds(500) };
        _refresh.Tick += (_, _) => RefreshHud();
        _refresh.Start();
        RefreshHud();

        _saveStatusClear = new DispatcherTimer { Interval = TimeSpan.FromSeconds(2.5) };
        _saveStatusClear.Tick += (_, _) =>
        {
            SaveStatusText.Text = "";
            _saveStatusClear.Stop();
        };

        UpdateHotkeyHint();
    }

    public void RequestShow()
    {
        if (!UserDismissedPanel)
            Show();
    }

    public void ToggleUserVisibility()
    {
        if (IsVisible)
        {
            UserDismissedPanel = true;
            Hide();
        }
        else
        {
            UserDismissedPanel = false;
            Show();
            PlaceTopRight();
        }

        PanelVisibilityChanged?.Invoke(!UserDismissedPanel);
    }

    private void BindFieldsFromService(string panelHotkey)
    {
        LifeThresholdBox.Text = _autoFlask.LifeThreshold.ToString();
        ManaThresholdBox.Text = _autoFlask.ManaThreshold.ToString();
        LifeKeyBox.Text = _autoFlask.LifeKey.ToString();
        ManaKeyBox.Text = _autoFlask.ManaKey.ToString();
        PanelHotkeyBox.Text = panelHotkey;
    }

    private void PlaceTopRight()
    {
        var area = SystemParameters.WorkArea;
        Left = area.Right - Width - 12;
        Top = area.Top + 12;
    }

    private void OnToggleChanged(object sender, RoutedEventArgs e)
    {
        if (_syncingToggle)
            return;

        _autoFlask.SetEnabled(EnableToggle.IsChecked == true, _packageDir);
    }

    private void OnEnabledChanged(bool enabled)
    {
        Dispatcher.Invoke(() =>
        {
            _syncingToggle = true;
            EnableToggle.IsChecked = enabled;
            _syncingToggle = false;
        });
    }

    private void OnRulesChanged() =>
        Dispatcher.Invoke(() => BindFieldsFromService(PanelHotkeyBox.Text));

    private void OnSaveClick(object sender, RoutedEventArgs e)
    {
        SaveStatusText.Foreground = new System.Windows.Media.SolidColorBrush(System.Windows.Media.Color.FromRgb(0x8B, 0xC9, 0x8B));

        if (!int.TryParse(LifeThresholdBox.Text.Trim(), out var lifeThreshold)
            || !int.TryParse(ManaThresholdBox.Text.Trim(), out var manaThreshold)
            || !int.TryParse(LifeKeyBox.Text.Trim(), out var lifeKey)
            || !int.TryParse(ManaKeyBox.Text.Trim(), out var manaKey))
        {
            SaveStatusText.Foreground = new System.Windows.Media.SolidColorBrush(System.Windows.Media.Color.FromRgb(0xE8, 0xA0, 0xA0));
            SaveStatusText.Text = "Số không hợp lệ.";
            _saveStatusClear.Stop();
            _saveStatusClear.Start();
            return;
        }

        if (!_autoFlask.TryApplyRules(lifeThreshold, manaThreshold, lifeKey, manaKey, _packageDir))
        {
            SaveStatusText.Foreground = new System.Windows.Media.SolidColorBrush(System.Windows.Media.Color.FromRgb(0xE8, 0xA0, 0xA0));
            SaveStatusText.Text = "Phím bình: 1–5.";
            _saveStatusClear.Stop();
            _saveStatusClear.Start();
            return;
        }

        var hotkeyText = PanelHotkeyBox.Text.Trim().ToLowerInvariant();
        if (!HotkeyParser.TryParse(hotkeyText, out var mod, out var vk))
        {
            SaveStatusText.Foreground = new System.Windows.Media.SolidColorBrush(System.Windows.Media.Color.FromRgb(0xE8, 0xA0, 0xA0));
            SaveStatusText.Text = "Hotkey sai (vd. f9).";
            _saveStatusClear.Stop();
            _saveStatusClear.Start();
            return;
        }

        ConfigWriter.SetAutoFlaskPanelHotkey(_packageDir, hotkeyText);
        if (!RegisterPanelHotkey(mod, vk))
        {
            SaveStatusText.Foreground = new System.Windows.Media.SolidColorBrush(System.Windows.Media.Color.FromRgb(0xE8, 0xA0, 0xA0));
            SaveStatusText.Text = "Hotkey bị trùng.";
            _saveStatusClear.Stop();
            _saveStatusClear.Start();
            return;
        }

        PanelHotkeyBox.Text = hotkeyText;
        UpdateHotkeyHint();
        SaveStatusText.Text = "Đã lưu.";
        _saveStatusClear.Stop();
        _saveStatusClear.Start();
    }

    private void EnsureHotkeyHost()
    {
        _panelHotkey ??= new GlobalHotkey(new WindowInteropHelper(this), PanelHotkeyId);
        _panelHotkey.HotkeyPressed -= OnPanelHotkey;
        _panelHotkey.HotkeyPressed += OnPanelHotkey;
    }

    private void RegisterInitialHotkey()
    {
        EnsureHotkeyHost();
        var text = string.IsNullOrWhiteSpace(PanelHotkeyBox.Text) ? "f9" : PanelHotkeyBox.Text;
        if (HotkeyParser.TryParse(text, out var mod, out var vk))
            _panelHotkey!.TryRegister(mod, vk);
        UpdateHotkeyHint();
    }

    private bool RegisterPanelHotkey(uint modifiers, uint virtualKey)
    {
        EnsureHotkeyHost();
        return _panelHotkey!.TryRegister(modifiers, virtualKey);
    }

    private void OnPanelHotkey() =>
        Dispatcher.Invoke(ToggleUserVisibility);

    private void UpdateHotkeyHint()
    {
        var hk = PanelHotkeyBox.Text.Trim();
        if (string.IsNullOrEmpty(hk))
            hk = "f9";
        HotkeyHintText.Text = $"Bấm {hk} để ẩn / hiện bảng này (kể cả khi đang chơi).";
    }

    private void RefreshHud()
    {
        LifeStatusText.Text = $"Máu: {_autoFlask.HudLifeText}";
        ManaStatusText.Text = $"Mana: {_autoFlask.HudManaText}";
    }

    protected override void OnClosed(EventArgs e)
    {
        _autoFlask.EnabledChanged -= OnEnabledChanged;
        _autoFlask.RulesChanged -= OnRulesChanged;
        _panelHotkey?.Dispose();
        _refresh.Stop();
        _saveStatusClear.Stop();
        base.OnClosed(e);
    }
}