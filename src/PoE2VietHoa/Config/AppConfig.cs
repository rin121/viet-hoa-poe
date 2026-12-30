namespace PoE2VietHoa.Config;

public sealed class AppConfig
{
    public string Locale { get; init; } = "vi";
    public bool SubtitlesOn { get; init; } = true;
    public bool CtrlTranslateOn { get; init; } = true;
    public string Hotkey { get; init; } = "ctrl";

    public int SubtitleFontSize { get; init; } = 22;
    public int SubtitleMarginBottom { get; init; } = 72;
    public int SubtitleMaxWidth { get; init; } = 900;

    public int TooltipFontSize { get; init; } = 16;
    public int TooltipOffsetX { get; init; } = 24;
    public int TooltipOffsetY { get; init; } = 0;
    public int TooltipMaxWidth { get; init; } = 480;

    public int OcrSubtitleIntervalMs { get; init; } = 600;
    public int OcrTooltipDebounceMs { get; init; } = 200;
    public int OcrTooltipMaxRefreshMs { get; init; } = 900;
    public int TooltipMouseMovePx { get; init; } = 14;
    public bool TooltipUseGlossary { get; init; } = false;

    public string? TestedGameExeSha256 { get; init; }

    /// <summary>true = PathOfExile_x64 (patch); false = PathOfExile.exe trực tiếp (khi launcher patch lỗi).</summary>
    public bool UseLauncher { get; init; } = true;

    public bool LaunchPrompt { get; init; } = true;
    public string RememberedLaunch { get; init; } = "vi";

    /// <summary>Thoát overlay khi đã chơi xong và không còn process game.</summary>
    public bool ExitWithGame { get; init; } = true;

    /// <summary>Tự dùng bình khi máu/mana thấp — có rủi ro ToS; mặc định tắt.</summary>
    public bool AutoFlaskOn { get; init; }

    public int AutoFlaskLifeThreshold { get; init; } = 50;
    public int AutoFlaskManaThreshold { get; init; } = 20;
    public int AutoFlaskLifeKey { get; init; } = 1;
    public int AutoFlaskManaKey { get; init; } = 2;
    public int AutoFlaskIntervalMs { get; init; } = 120;
    public int AutoFlaskCooldownMs { get; init; } = 900;

    public bool AutoFlaskDebug { get; init; }

    /// <summary>Phím ẩn/hiện bảng auto (vd. f9, ctrl+shift+f).</summary>
    public string AutoFlaskPanelHotkey { get; init; } = "f9";

    public double LifeOrbX { get; init; } = 0.025;
    public double LifeOrbY { get; init; } = 0.80;
    public double LifeOrbW { get; init; } = 0.075;
    public double LifeOrbH { get; init; } = 0.185;

    public double ManaOrbX { get; init; } = 0.820;
    public double ManaOrbY { get; init; } = 0.80;
    public double ManaOrbW { get; init; } = 0.075;
    public double ManaOrbH { get; init; } = 0.185;

    public static AppConfig Load(string packageDir)
    {
        var defaults = IniFile.Read(Path.Combine(packageDir, "config.defaults.ini"));
        var userPath = Path.Combine(packageDir, "config.ini");
        var user = File.Exists(userPath) ? IniFile.Read(userPath) : new Dictionary<string, string>();

        string Get(string key, string fallback) =>
            user.TryGetValue(key, out var v) && !string.IsNullOrWhiteSpace(v) ? v.Trim() : fallback;

        return new AppConfig
        {
            Locale = Get("locale", defaults.GetValueOrDefault("locale", "vi")),
            SubtitlesOn = ParseBool(Get("subtitles", defaults.GetValueOrDefault("subtitles", "on"))),
            CtrlTranslateOn = ParseBool(Get("ctrl_translate", defaults.GetValueOrDefault("ctrl_translate", "on"))),
            Hotkey = Get("hotkey", defaults.GetValueOrDefault("hotkey", "ctrl")),
            SubtitleFontSize = ParseInt(Get("subtitle_font_size", defaults.GetValueOrDefault("subtitle_font_size", "22"))),
            SubtitleMarginBottom = ParseInt(Get("subtitle_margin_bottom", defaults.GetValueOrDefault("subtitle_margin_bottom", "72"))),
            SubtitleMaxWidth = ParseInt(Get("subtitle_max_width", defaults.GetValueOrDefault("subtitle_max_width", "900"))),
            TooltipFontSize = ParseInt(Get("tooltip_font_size", defaults.GetValueOrDefault("tooltip_font_size", "16"))),
            TooltipOffsetX = ParseInt(Get("tooltip_offset_x", defaults.GetValueOrDefault("tooltip_offset_x", "24"))),
            TooltipOffsetY = ParseInt(Get("tooltip_offset_y", defaults.GetValueOrDefault("tooltip_offset_y", "0"))),
            TooltipMaxWidth = ParseInt(Get("tooltip_max_width", defaults.GetValueOrDefault("tooltip_max_width", "480"))),
            OcrSubtitleIntervalMs = ParseInt(Get("ocr_subtitle_interval_ms", defaults.GetValueOrDefault("ocr_subtitle_interval_ms", "600"))),
            OcrTooltipDebounceMs = ParseInt(Get("ocr_tooltip_debounce_ms", defaults.GetValueOrDefault("ocr_tooltip_debounce_ms", "200"))),
            OcrTooltipMaxRefreshMs = ParseInt(Get("ocr_tooltip_max_refresh_ms", defaults.GetValueOrDefault("ocr_tooltip_max_refresh_ms", "900"))),
            TooltipMouseMovePx = ParseInt(Get("tooltip_mouse_move_px", defaults.GetValueOrDefault("tooltip_mouse_move_px", "14"))),
            TooltipUseGlossary = ParseBool(Get("tooltip_use_glossary", defaults.GetValueOrDefault("tooltip_use_glossary", "off"))),
            TestedGameExeSha256 = NullIfEmpty(Get("tested_game_exe_sha256", defaults.GetValueOrDefault("tested_game_exe_sha256", ""))),
            UseLauncher = ParseLaunchMode(Get("launch_mode", defaults.GetValueOrDefault("launch_mode", "client"))),
            LaunchPrompt = ParseBool(Get("launch_prompt", defaults.GetValueOrDefault("launch_prompt", "on"))),
            RememberedLaunch = Get("remembered_launch", defaults.GetValueOrDefault("remembered_launch", "vi")).ToLowerInvariant(),
            ExitWithGame = ParseBool(Get("exit_with_game", defaults.GetValueOrDefault("exit_with_game", "on"))),
            AutoFlaskOn = ParseBool(Get("auto_flask", defaults.GetValueOrDefault("auto_flask", "off"))),
            AutoFlaskLifeThreshold = ClampPercent(ParseInt(Get("auto_flask_life_threshold", defaults.GetValueOrDefault("auto_flask_life_threshold", "50")))),
            AutoFlaskManaThreshold = ClampPercent(ParseInt(Get("auto_flask_mana_threshold", defaults.GetValueOrDefault("auto_flask_mana_threshold", "20")))),
            AutoFlaskLifeKey = ParseInt(Get("auto_flask_life_key", defaults.GetValueOrDefault("auto_flask_life_key", "1")), 1),
            AutoFlaskManaKey = ParseInt(Get("auto_flask_mana_key", defaults.GetValueOrDefault("auto_flask_mana_key", "2")), 2),
            AutoFlaskIntervalMs = Math.Max(50, ParseInt(Get("auto_flask_interval_ms", defaults.GetValueOrDefault("auto_flask_interval_ms", "120")))),
            AutoFlaskCooldownMs = Math.Max(200, ParseInt(Get("auto_flask_cooldown_ms", defaults.GetValueOrDefault("auto_flask_cooldown_ms", "900")))),
            AutoFlaskDebug = ParseBool(Get("auto_flask_debug", defaults.GetValueOrDefault("auto_flask_debug", "off"))),
            AutoFlaskPanelHotkey = Get("auto_flask_panel_hotkey", defaults.GetValueOrDefault("auto_flask_panel_hotkey", "f9")),
            LifeOrbX = ParseDouble(Get("life_orb_x", defaults.GetValueOrDefault("life_orb_x", "0.025")), 0.025),
            LifeOrbY = ParseDouble(Get("life_orb_y", defaults.GetValueOrDefault("life_orb_y", "0.80")), 0.80),
            LifeOrbW = ParseDouble(Get("life_orb_w", defaults.GetValueOrDefault("life_orb_w", "0.075")), 0.075),
            LifeOrbH = ParseDouble(Get("life_orb_h", defaults.GetValueOrDefault("life_orb_h", "0.185")), 0.185),
            ManaOrbX = ParseDouble(Get("mana_orb_x", defaults.GetValueOrDefault("mana_orb_x", "0.820")), 0.820),
            ManaOrbY = ParseDouble(Get("mana_orb_y", defaults.GetValueOrDefault("mana_orb_y", "0.80")), 0.80),
            ManaOrbW = ParseDouble(Get("mana_orb_w", defaults.GetValueOrDefault("mana_orb_w", "0.075")), 0.075),
            ManaOrbH = ParseDouble(Get("mana_orb_h", defaults.GetValueOrDefault("mana_orb_h", "0.185")), 0.185)
        };
    }

    private static int ClampPercent(int v) => Math.Clamp(v, 1, 99);

    private static double ParseDouble(string v, double fallback) =>
        double.TryParse(v, System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out var d)
            ? d
            : fallback;

    private static bool ParseBool(string v) =>
        v.Equals("on", StringComparison.OrdinalIgnoreCase)
        || v.Equals("true", StringComparison.OrdinalIgnoreCase)
        || v == "1";

    private static int ParseInt(string v, int fallback = 0) =>
        int.TryParse(v, out var n) ? n : fallback;

    private static string? NullIfEmpty(string v) =>
        string.IsNullOrWhiteSpace(v) ? null : v.Trim().ToLowerInvariant();

    private static bool ParseLaunchMode(string v) =>
        !v.Equals("client", StringComparison.OrdinalIgnoreCase)
        && !v.Equals("direct", StringComparison.OrdinalIgnoreCase);
}