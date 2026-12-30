using PoE2VietHoa.Config;

namespace PoE2VietHoa.Services;

public sealed class AutoFlaskService(AppConfig config, GameWindowTracker tracker, WindowsOcrService ocr, FileLogger log)
{
    public bool IsEnabled { get; private set; } = config.AutoFlaskOn;
    public int LifeThreshold { get; private set; } = config.AutoFlaskLifeThreshold;
    public int ManaThreshold { get; private set; } = config.AutoFlaskManaThreshold;
    public int LifeKey { get; private set; } = config.AutoFlaskLifeKey;
    public int ManaKey { get; private set; } = config.AutoFlaskManaKey;
    public string HudLifeText { get; private set; } = "—";
    public string HudManaText { get; private set; } = "—";

    public event Action<bool>? EnabledChanged;
    public event Action? RulesChanged;

    private DateTime _lastTick = DateTime.MinValue;
    private DateTime _lastLifePress = DateTime.MinValue;
    private DateTime _lastManaPress = DateTime.MinValue;
    private DateTime _lastDebugLog = DateTime.MinValue;
    private int _lifeStable;
    private int _manaStable;
    private bool _lifeArmed = true;
    private bool _manaArmed = true;
    private bool _busy;
    private int _lifeMax;
    private int _manaMax;
    private int _lifeMaxPending;
    private int _manaMaxPending;
    private int _lifeMaxPendingCount;
    private int _manaMaxPendingCount;

    public async Task TickAsync()
    {
        if (_busy)
            return;

        if (!tracker.HasTarget)
        {
            _lifeStable = 0;
            _manaStable = 0;
            return;
        }

        if (NativeMethods.IsKeyDown(NativeMethods.VkControl))
            return;

        var now = DateTime.UtcNow;
        var interval = Math.Max(config.AutoFlaskIntervalMs, 400);
        if ((now - _lastTick).TotalMilliseconds < interval)
            return;

        _lastTick = now;
        _busy = true;
        try
        {
            var rect = tracker.GetClientScreenRect() ?? tracker.GetGameRect();
            if (rect == null)
                return;

            var client = rect.Value;
            // Số máu/mana nằm trên HUD cố định (không theo quả — OCR dưới quả hay rỗng).
            var lifeRegion = HudVitalReader.LifeRegion(client);
            var manaRegion = HudVitalReader.ManaRegion(client);
            var lifeLines = await ocr.RecognizeVitalLinesAsync(lifeRegion);
            var manaLines = await ocr.RecognizeVitalLinesAsync(manaRegion);
            var life = AcceptMax(HudVitalReader.ParseLife(lifeLines), ref _lifeMax, ref _lifeMaxPending, ref _lifeMaxPendingCount);
            var mana = AcceptMax(HudVitalReader.ParseMana(manaLines), ref _manaMax, ref _manaMaxPending, ref _manaMaxPendingCount);
            if (life == null)
            {
                lifeLines = await ocr.RecognizeVitalLinesAsync(lifeRegion, 165);
                life = AcceptMax(HudVitalReader.ParseLife(lifeLines), ref _lifeMax, ref _lifeMaxPending, ref _lifeMaxPendingCount);
            }
            if (mana == null)
            {
                manaLines = await ocr.RecognizeVitalLinesAsync(manaRegion, 165);
                mana = AcceptMax(HudVitalReader.ParseMana(manaLines), ref _manaMax, ref _manaMaxPending, ref _manaMaxPendingCount);
            }

            if (mana == null)
            {
                HudGlobeSampler.EnsureCalibrated(client);
                var (_, manaOrb) = HudGlobeSampler.GetOrbLayouts(client, config);
                manaRegion = HudVitalReader.ManaRegion(client, manaOrb);
                manaLines = await ocr.RecognizeVitalLinesAsync(manaRegion, 140);
                mana = AcceptMax(HudVitalReader.ParseMana(manaLines), ref _manaMax, ref _manaMaxPending, ref _manaMaxPendingCount);
            }

            _lifeStable = life != null ? Math.Min(8, _lifeStable + 1) : 0;
            _manaStable = mana != null ? Math.Min(8, _manaStable + 1) : 0;

            if (config.AutoFlaskDebug && (now - _lastDebugLog).TotalSeconds >= 4)
            {
                _lastDebugLog = now;
                log.Info(
                    $"Auto flask dbg: Life={Format(life)} [{string.Join(" / ", lifeLines)}] " +
                    $"Mana={Format(mana)} [{string.Join(" / ", manaLines)}] " +
                    $"fg={tracker.IsGameProcessForeground()}");
            }

            // Chỉ bơm khi đọc được số HUD. Màn login không có các số này.
            if (!tracker.IsGameProcessForeground())
                return;

            HudLifeText = Format(life);
            HudManaText = Format(mana);

            if (!IsEnabled)
                return;

            if (_lifeStable >= 2 && life != null)
                TryUseFlask(GlobeKind.Life, LifeThreshold, LifeKey, life.Value, ref _lastLifePress, ref _lifeArmed, now, retryWhileLowMs: 2000);

            if (_manaStable >= 2 && mana != null)
                TryUseFlask(GlobeKind.Mana, ManaThreshold, ManaKey, mana.Value, ref _lastManaPress, ref _manaArmed, now, retryWhileLowMs: 2000);
        }
        finally
        {
            _busy = false;
        }
    }

    public void SetEnabled(bool enabled, string packageDir)
    {
        if (IsEnabled == enabled)
            return;

        IsEnabled = enabled;
        Config.ConfigWriter.SetAutoFlask(packageDir, enabled);
        log.Info(enabled ? "Auto flask: bật (giao diện)." : "Auto flask: tắt (giao diện).");
        EnabledChanged?.Invoke(enabled);
    }

    public bool TryApplyRules(int lifeThreshold, int manaThreshold, int lifeKey, int manaKey, string packageDir)
    {
        lifeThreshold = Math.Clamp(lifeThreshold, 1, 99);
        manaThreshold = Math.Clamp(manaThreshold, 1, 99);
        if (lifeKey is < 1 or > 5 || manaKey is < 1 or > 5)
            return false;

        LifeThreshold = lifeThreshold;
        ManaThreshold = manaThreshold;
        LifeKey = lifeKey;
        ManaKey = manaKey;
        Config.ConfigWriter.SetAutoFlaskRules(packageDir, lifeThreshold, manaThreshold, lifeKey, manaKey);
        log.Info($"Auto flask: luu nguong Mau<{lifeThreshold}% phim {lifeKey}, Mana<{manaThreshold}% phim {manaKey}.");
        RulesChanged?.Invoke();
        return true;
    }

    private void TryUseFlask(
        GlobeKind kind,
        int threshold,
        int keyDigit,
        VitalReading reading,
        ref DateTime lastPress,
        ref bool armed,
        DateTime now,
        int retryWhileLowMs)
    {
        // Hồi lại trên ngưỡng thì mở lại bình.
        if (reading.Percent >= threshold)
        {
            armed = true;
            return;
        }

        var waitedRetry = retryWhileLowMs > 0
            && lastPress != DateTime.MinValue
            && (now - lastPress).TotalMilliseconds >= retryWhileLowMs;

        // Máu: sau 2s mà vẫn dưới ngưỡng thì uống thêm 1 bình, rồi lặp lại.
        if (!armed && !waitedRetry)
            return;

        if ((now - lastPress).TotalMilliseconds < config.AutoFlaskCooldownMs)
            return;

        if (!NativeMethods.TryTapDigitKey(tracker.GamePid, keyDigit))
        {
            log.Warn($"Auto flask: khong gui duoc phim {keyDigit} (game chua focus hoac SendInput bi chan).");
            return;
        }

        armed = false;
        lastPress = now;
        log.Info($"Auto flask: {kind} {reading.Current}/{reading.Max} ({reading.Percent}%) < {threshold}% key {keyDigit}");
    }

    private static VitalReading? AcceptMax(
        VitalReading? reading,
        ref int lastMax,
        ref int pendingMax,
        ref int pendingCount)
    {
        if (reading == null)
            return null;

        var max = reading.Value.Max;
        if (lastMax > 0 && (max > lastMax * 2 || max * 2 < lastMax))
        {
            if (max == pendingMax)
                pendingCount++;
            else
            {
                pendingMax = max;
                pendingCount = 1;
            }

            // Bỏ số OCR lệch hẳn so với máu/mana tối đa vừa đọc ổn định.
            if (pendingCount < 3)
                return null;
        }

        pendingCount = 0;
        lastMax = max;
        return reading;
    }

    private static string Format(VitalReading? reading) =>
        reading == null ? "?" : $"{reading.Value.Current}/{reading.Value.Max} ({reading.Value.Percent}%)";
}
