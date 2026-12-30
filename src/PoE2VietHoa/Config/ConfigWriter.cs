using PoE2VietHoa.UI;

namespace PoE2VietHoa.Config;

public static class ConfigWriter
{
    public static void ApplyLaunchRemember(string packageDir, LaunchChoice choice)
    {
        var path = Path.Combine(packageDir, "config.ini");
        if (!File.Exists(path))
            File.Copy(Path.Combine(packageDir, "config.defaults.ini"), path);

        var lines = File.ReadAllLines(path).ToList();
        Upsert(lines, "launch_prompt", "off");
        Upsert(lines, "remembered_launch", choice == LaunchChoice.EnglishOnly ? "english" : "vi");
        File.WriteAllLines(path, lines);
    }

    public static void SetAutoFlask(string packageDir, bool enabled) =>
        UpsertIni(packageDir, "auto_flask", enabled ? "on" : "off");

    public static void SetAutoFlaskRules(
        string packageDir,
        int lifeThreshold,
        int manaThreshold,
        int lifeKey,
        int manaKey)
    {
        var path = Path.Combine(packageDir, "config.ini");
        if (!File.Exists(path))
            File.Copy(Path.Combine(packageDir, "config.defaults.ini"), path);

        var lines = File.ReadAllLines(path).ToList();
        Upsert(lines, "auto_flask_life_threshold", lifeThreshold.ToString());
        Upsert(lines, "auto_flask_mana_threshold", manaThreshold.ToString());
        Upsert(lines, "auto_flask_life_key", lifeKey.ToString());
        Upsert(lines, "auto_flask_mana_key", manaKey.ToString());
        File.WriteAllLines(path, lines);
    }

    public static void SetAutoFlaskPanelHotkey(string packageDir, string hotkey) =>
        UpsertIni(packageDir, "auto_flask_panel_hotkey", hotkey.Trim().ToLowerInvariant());

    private static void UpsertIni(string packageDir, string key, string value)
    {
        var path = Path.Combine(packageDir, "config.ini");
        if (!File.Exists(path))
            File.Copy(Path.Combine(packageDir, "config.defaults.ini"), path);

        var lines = File.ReadAllLines(path).ToList();
        Upsert(lines, key, value);
        File.WriteAllLines(path, lines);
    }

    private static void Upsert(List<string> lines, string key, string value)
    {
        var prefix = key + "=";
        for (var i = 0; i < lines.Count; i++)
        {
            var t = lines[i].Trim();
            if (t.StartsWith('#') || !t.StartsWith(prefix, StringComparison.OrdinalIgnoreCase))
                continue;
            lines[i] = $"{key}={value}";
            return;
        }

        lines.Add($"{key}={value}");
    }
}