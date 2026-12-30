using System.Drawing;
using System.Windows;
using System.Windows.Interop;
using System.Windows.Media;
using System.Windows.Threading;
using PoE2VietHoa.Config;
using PoE2VietHoa.Services;

namespace PoE2VietHoa.UI;

public partial class OverlayWindow : Window
{
    private readonly AppConfig _config;
    private readonly TranslationStore _store;
    private readonly GameWindowTracker _tracker;
    private readonly WindowsOcrService _ocr;
    private readonly AutoFlaskService _autoFlask;
    private readonly FileLogger _log;

    private readonly DispatcherTimer _tick;
    private string? _lastSubtitleKey;
    private string? _lastTooltipKey;
    private DateTime _lastTooltipOcr = DateTime.MinValue;
    private DateTime _lastSubtitleOcr = DateTime.MinValue;
    private int _lastCursorX = int.MinValue;
    private int _lastCursorY = int.MinValue;
    private string? _cachedTooltipEnglish;
    private DateTime _cachedTooltipAt = DateTime.MinValue;
    private Rectangle? _cachedTooltipBounds;
    private bool _tooltipScanBusy;

    public OverlayWindow(
        AppConfig config,
        TranslationStore store,
        GameWindowTracker tracker,
        WindowsOcrService ocr,
        AutoFlaskService autoFlask,
        FileLogger log)
    {
        InitializeComponent();
        _config = config;
        _store = store;
        _tracker = tracker;
        _ocr = ocr;
        _autoFlask = autoFlask;
        _log = log;

        SubtitleText.FontSize = _config.SubtitleFontSize;
        SubtitlePanel.Margin = new Thickness(0, 0, 0, _config.SubtitleMarginBottom);
        SubtitlePanel.MaxWidth = _config.SubtitleMaxWidth;
        TooltipText.FontSize = _config.TooltipFontSize;

        _tick = new DispatcherTimer { Interval = TimeSpan.FromMilliseconds(50) };
        _tick.Tick += OnTick;
        _tick.Start();
    }

    private (double X, double Y) DpiScale
    {
        get
        {
            var src = PresentationSource.FromVisual(this);
            if (src?.CompositionTarget != null)
            {
                var m = src.CompositionTarget.TransformToDevice;
                return (m.M11, m.M22);
            }

            return (1.0, 1.0);
        }
    }

    public void SyncToGame()
    {
        var rect = _tracker.GetGameRect();
        if (rect == null)
        {
            Hide();
            return;
        }

        var r = rect.Value;
        var (dpiX, dpiY) = DpiScale;
        // GetWindowRect = pixel vật lý; WPF Left/Width = DIP.
        Left = r.Left / dpiX;
        Top = r.Top / dpiY;
        Width = r.Width / dpiX;
        Height = r.Height / dpiY;
        Topmost = true;
        Show();

        var helper = new WindowInteropHelper(this);
        if (helper.Handle != IntPtr.Zero)
        {
            NativeMethods.SetWindowPos(
                helper.Handle,
                NativeMethods.HwndTopmost,
                0, 0, 0, 0,
                NativeMethods.SwpNomove | NativeMethods.SwpNosize | NativeMethods.SwpNoactivate | NativeMethods.SwpShowwindow);
        }
    }

    private void OnTick(object? sender, EventArgs e)
    {
        if (!_tracker.HasTarget)
        {
            SubtitlePanel.Visibility = Visibility.Collapsed;
            TooltipPanel.Visibility = Visibility.Collapsed;
            return;
        }

        _ = _autoFlask.TickAsync(); // đọc HUD luôn; chỉ gửi phím khi bật trong bảng auto

        if (!_tracker.IsGameForeground())
        {
            TooltipPanel.Visibility = Visibility.Collapsed;
            return;
        }

        _ = RunSubtitleScanAsync();
        _ = RunTooltipScanAsync();
    }

    private async Task RunSubtitleScanAsync()
    {
        if (!_config.SubtitlesOn || NativeMethods.IsKeyDown(NativeMethods.VkControl))
            return;

        var now = DateTime.UtcNow;
        if ((now - _lastSubtitleOcr).TotalMilliseconds < _config.OcrSubtitleIntervalMs)
            return;

        var rect = _tracker.GetGameRect();
        if (rect == null)
            return;

        var r = rect.Value;
        var bandHeight = Math.Clamp((int)(r.Height * 0.18), 80, 280);
        var region = new Rectangle(r.Left, r.Bottom - bandHeight, r.Width, bandHeight);

        _lastSubtitleOcr = now;
        var text = await _ocr.RecognizeRegionAsync(region);
        if (string.IsNullOrWhiteSpace(text))
        {
            SubtitlePanel.Visibility = Visibility.Collapsed;
            return;
        }

        var key = TextNormalizer.ForLookup(text);
        if (key == _lastSubtitleKey)
            return;
        _lastSubtitleKey = key;

        var vi = _store.LookupSubtitle(text);
        if (vi == null)
        {
            SubtitlePanel.Visibility = Visibility.Collapsed;
            return;
        }

        SubtitleText.Text = vi;
        SubtitlePanel.Visibility = Visibility.Visible;
    }

    private Task RunTooltipScanAsync()
    {
        // Overlay không sửa được chữ bên trong tooltip gốc của game.
        TooltipPanel.Visibility = Visibility.Collapsed;
        return Task.CompletedTask;
    }

    private async Task RunTooltipScanAsync_Disabled()
    {
        if (!_config.CtrlTranslateOn)
        {
            TooltipPanel.Visibility = Visibility.Collapsed;
            return;
        }

        if (!NativeMethods.IsKeyDown(NativeMethods.VkControl))
        {
            TooltipPanel.Visibility = Visibility.Collapsed;
            _lastTooltipKey = null;
            _cachedTooltipEnglish = null;
            _cachedTooltipBounds = null;
            return;
        }

        if (_tooltipScanBusy)
            return;

        NativeMethods.GetCursorPos(out var cursor);
        var pt = new System.Drawing.Point(cursor.X, cursor.Y);
        var moved = Math.Abs(pt.X - _lastCursorX) + Math.Abs(pt.Y - _lastCursorY) > _config.TooltipMouseMovePx;
        var now = DateTime.UtcNow;

        string? text = null;
        var needOcr = moved
            || _cachedTooltipEnglish == null
            || (now - _cachedTooltipAt).TotalMilliseconds > _config.OcrTooltipMaxRefreshMs;

        if (needOcr)
        {
            if ((now - _lastTooltipOcr).TotalMilliseconds < _config.OcrTooltipDebounceMs)
            {
                if (_cachedTooltipEnglish != null)
                    text = _cachedTooltipEnglish;
                else
                    return;
            }
            else
            {
                // PoE2: tooltip item túi thường nằm TRÊN và TRÁI con trỏ — vùng OCR phải cao lên trên.
                var game = _tracker.GetGameRect();
                const int enW = 780;
                const int enH = 760;
                var left = pt.X - enW + 40;
                var top = pt.Y - enH + 80;
                if (game != null)
                {
                    left = Math.Clamp(left, game.Value.Left + 2, Math.Max(game.Value.Left, game.Value.Right - enW));
                    top = Math.Clamp(top, game.Value.Top + 2, Math.Max(game.Value.Top, game.Value.Bottom - enH));
                }

                var region = new Rectangle(left, top, enW, enH);
                _lastTooltipOcr = now;
                _lastCursorX = pt.X;
                _lastCursorY = pt.Y;
                _tooltipScanBusy = true;
                try
                {
                    TooltipPanel.Visibility = Visibility.Collapsed;
                    SubtitlePanel.Visibility = Visibility.Collapsed;
                    await Dispatcher.InvokeAsync(() => { }, DispatcherPriority.Render);
                    await Task.Delay(16);

                    var cap = await _ocr.RecognizeCaptureAsync(region);
                    if (cap != null && !string.IsNullOrWhiteSpace(cap.Value.Text))
                    {
                        text = cap.Value.Text;
                        _cachedTooltipEnglish = text;
                        _cachedTooltipAt = now;
                        _cachedTooltipBounds = cap.Value.TextBoundsScreen;
                        _log.Info($"tooltip-ocr: {TextNormalizer.ForLookup(text)[..Math.Min(TextNormalizer.ForLookup(text).Length, 120)]}");
                    }
                }
                finally
                {
                    _tooltipScanBusy = false;
                }
            }
        }
        else
        {
            text = _cachedTooltipEnglish;
        }

        if (string.IsNullOrWhiteSpace(text))
        {
            TooltipPanel.Visibility = Visibility.Collapsed;
            return;
        }

        var key = TextNormalizer.ForLookup(text);
        if (key == _lastTooltipKey)
        {
            ShowTooltipPanel(pt);
            return;
        }

        _lastTooltipKey = key;
        var lines = _store.TranslateTooltipLines(text);
        TooltipText.Text = lines.Count == 0
            ? "「Chưa dịch」"
            : string.Join(Environment.NewLine, lines);
        ShowTooltipPanel(pt);
    }

    /// <summary>Phủ bản VI lên đúng ô tooltip EN (che chữ gốc khi giữ Ctrl).</summary>
    private void ShowTooltipPanel(System.Drawing.Point screenPt)
    {
        var gameRect = _tracker.GetGameRect();
        if (gameRect == null)
            return;

        var g = gameRect.Value;
        var (dpiX, dpiY) = DpiScale;
        var gameW = g.Width / dpiX;
        var gameH = g.Height / dpiY;

        // Nới hộp OCR để che cả khung trang trí tooltip PoE.
        const int padPx = 28;

        double relX;
        double relY;
        double panelW;
        double panelH;

        if (_cachedTooltipBounds is { } box && box.Width > 40 && box.Height > 40)
        {
            var left = box.Left - padPx;
            var top = box.Top - padPx;
            var w = box.Width + padPx * 2;
            var h = box.Height + padPx * 2;
            relX = (left - g.Left) / dpiX;
            relY = (top - g.Top) / dpiY;
            panelW = w / dpiX;
            panelH = h / dpiY;
        }
        else
        {
            var cursorX = (screenPt.X - g.Left) / dpiX;
            var cursorY = (screenPt.Y - g.Top) / dpiY;
            panelW = 420;
            panelH = 280;
            relX = cursorX - panelW - 24;
            relY = cursorY - panelH - 12;
        }

        panelW = Math.Clamp(panelW, 280, Math.Max(280, gameW - 16));
        panelH = Math.Clamp(panelH, 120, Math.Max(120, gameH - 16));
        relX = Math.Clamp(relX, 4, Math.Max(4, gameW - panelW - 4));
        relY = Math.Clamp(relY, 4, Math.Max(4, gameH - panelH - 4));

        TooltipPanel.Width = panelW;
        TooltipPanel.MinHeight = panelH;
        TooltipPanel.Margin = new Thickness(relX, relY, 0, 0);
        TooltipPanel.Visibility = Visibility.Visible;
    }
}
