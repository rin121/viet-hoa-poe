using System.Text.RegularExpressions;

namespace PoE2VietHoa.Services;

/// <summary>
/// Dịch offline theo glossary + mẫu câu PoE (chấp nhận OCR cắt cụt).
/// </summary>
public sealed partial class OfflineTooltipTranslator
{
    private readonly IReadOnlyDictionary<string, string> _glossary;
    private readonly IReadOnlyDictionary<string, string> _exactLines;
    private readonly List<(string En, string Vi)> _phrases;

    /// <summary>Nhãn EN (prefix) → VI. OCR hay mất đuôi: "critical hit c", "attacks per", "unide".</summary>
    private static readonly (string Prefix, string Vi, bool KeepTrailingNumber)[] LabelPrefixes =
    [
        ("critical hit chance", "Tỉ lệ chí mạng", true),
        ("critical hit", "Tỉ lệ chí mạng", true),
        ("critical h", "Tỉ lệ chí mạng", true),
        ("attacks per second", "Đòn đánh mỗi giây", true),
        ("attacks per", "Đòn đánh mỗi giây", true),
        ("attacks p", "Đòn đánh mỗi giây", true),
        ("physical damage", "Sát thương vật lý", true),
        ("physical damag", "Sát thương vật lý", true),
        ("physical dama", "Sát thương vật lý", true),
        ("physical dam", "Sát thương vật lý", true),
        ("physical da", "Sát thương vật lý", true),
        ("physical d", "Sát thương vật lý", true),
        ("item level", "Cấp độ vật phẩm", true),
        ("item leve", "Cấp độ vật phẩm", true),
        ("item lev", "Cấp độ vật phẩm", true),
        ("stack size", "Số lượng chồng", true),
        ("amount in inventory", "Số lượng trong túi", true),
        ("requirements", "Yêu cầu", true),
        ("unidentified", "Chưa giám định", false),
        ("unidentifie", "Chưa giám định", false),
        ("unidentifi", "Chưa giám định", false),
        ("unidentif", "Chưa giám định", false),
        ("unidenti", "Chưa giám định", false),
        ("unident", "Chưa giám định", false),
        ("uniden", "Chưa giám định", false),
        ("unide", "Chưa giám định", false),
        ("unid", "Chưa giám định", false),
        ("one hand sword", "Kiếm một tay", false),
        ("quarterstaff", "Gậy dài", false),
        ("wrapped quarterstaff", "Gậy dài bọc", false),
        ("shortsword", "Kiếm ngắn", false),
        ("martial weapon", "Vũ khí cận chiến", false),
        ("wand or staff", "Đũa hoặc gậy", false),
    ];

    public OfflineTooltipTranslator(
        IReadOnlyDictionary<string, string> glossary,
        IReadOnlyDictionary<string, string> exactLines)
    {
        _glossary = glossary;
        _exactLines = exactLines;
        _phrases = glossary
            .Where(kv => kv.Key.Contains(' '))
            .OrderByDescending(kv => kv.Key.Length)
            .Select(kv => (kv.Key, kv.Value))
            .ToList();
    }

    public IReadOnlyList<string> TranslateOcrBlock(string englishBlock)
    {
        var lines = SplitOcrLines(englishBlock);
        if (lines.Count == 0)
            return [];

        var result = new List<string>();
        var seen = new HashSet<string>(StringComparer.OrdinalIgnoreCase);

        foreach (var line in lines)
        {
            if (IsNoise(line))
                continue;

            var vi = TranslateOneLine(line);
            if (string.IsNullOrWhiteSpace(vi))
                continue;
            if (!seen.Add(vi))
                continue;
            result.Add(vi);
        }

        return result;
    }

    public string TranslateOneLine(string englishLine)
    {
        var raw = englishLine.Trim();
        if (raw.Length < 2)
            return raw;

        var key = TextNormalizer.ForLookup(raw);
        if (_exactLines.TryGetValue(key, out var exact))
            return exact;

        foreach (var (en, vi) in _exactLines.OrderByDescending(kv => kv.Key.Length))
        {
            if (en.Length >= 6 && (key.Contains(en, StringComparison.Ordinal) || en.Contains(key, StringComparison.Ordinal)))
                return vi;
        }

        if (TryPrefixLabel(key, raw, out var prefixed))
            return prefixed;

        if (TryPattern(raw, out var patterned))
            return patterned;

        // Base type: "quarterstaff: item level 3"
        var typeIlvl = WeaponTypeItemLevel().Match(raw);
        if (typeIlvl.Success)
        {
            var typeVi = ApplyGlossary(typeIlvl.Groups[1].Value.Trim());
            return $"{typeVi} · Cấp độ vật phẩm {typeIlvl.Groups[2].Value}";
        }

        var glossed = ApplyGlossary(raw);
        if (!string.Equals(glossed, raw, StringComparison.OrdinalIgnoreCase)
            && !string.Equals(TextNormalizer.ForLookup(glossed), key, StringComparison.Ordinal))
            return glossed;

        if (LooksLikePureStats(raw))
            return raw;

        return $"「Chưa dịch」 {raw}";
    }

    private static bool TryPrefixLabel(string key, string raw, out string vi)
    {
        vi = "";
        foreach (var (prefix, labelVi, keepNum) in LabelPrefixes.OrderByDescending(p => p.Prefix.Length))
        {
            if (!key.StartsWith(prefix, StringComparison.Ordinal)
                && !key.Contains(prefix, StringComparison.Ordinal))
                continue;

            if (!keepNum)
            {
                vi = labelVi;
                return true;
            }

            var num = TrailingNumber().Match(raw);
            vi = num.Success ? $"{labelVi}: {num.Groups[1].Value}" : labelVi;
            return true;
        }

        return false;
    }

    private bool TryPattern(string line, out string vi)
    {
        vi = "";

        var m = ColonIncreased().Match(line);
        if (m.Success)
        {
            vi = $"{ApplyGlossary(m.Groups[1].Value.Trim())}: Tăng {m.Groups[2].Value}% {ApplyGlossary(m.Groups[3].Value.Trim())}";
            return true;
        }

        m = IncreasedStat().Match(line);
        if (m.Success)
        {
            vi = $"Tăng {m.Groups[1].Value}% {ApplyGlossary(m.Groups[2].Value.Trim())}";
            return true;
        }

        m = AddsDamage().Match(line);
        if (m.Success)
        {
            vi = $"Thêm {m.Groups[1].Value} đến {m.Groups[2].Value} {ApplyGlossary(m.Groups[3].Value.Trim())}";
            return true;
        }

        m = ReducedStat().Match(line);
        if (m.Success)
        {
            vi = $"Giảm {m.Groups[1].Value}% {ApplyGlossary(m.Groups[2].Value.Trim())}";
            return true;
        }

        return false;
    }

    private string ApplyGlossary(string text)
    {
        var current = text;
        foreach (var (en, vi) in _phrases)
        {
            if (current.Contains(en, StringComparison.OrdinalIgnoreCase))
            {
                current = Regex.Replace(current, Regex.Escape(en), vi, RegexOptions.IgnoreCase);
            }
        }

        foreach (var (en, vi) in _glossary
                     .Where(kv => !kv.Key.Contains(' '))
                     .OrderByDescending(kv => kv.Key.Length))
        {
            if (en.Length < 3)
                continue;
            current = Regex.Replace(current, $@"\b{Regex.Escape(en)}\b", vi, RegexOptions.IgnoreCase);
        }

        return current;
    }

    private static bool LooksLikePureStats(string line)
    {
        var digits = line.Count(char.IsDigit);
        return digits >= Math.Max(1, line.Length / 2);
    }

    private static bool IsNoise(string line)
    {
        var k = TextNormalizer.ForLookup(line);
        if (k.Length == 0)
            return true;

        // HP / số HUD thế giới (vd. 295) — không phải dòng tooltip.
        if (Regex.IsMatch(k, @"^\d{1,4}$"))
            return true;

        if (k is "inspect" or "compare" or "price check" or "alt" or "shift"
            or "well" or "waypoint" or "mud burrow")
            return true;
        if (k.Contains("inspect compare") || k.Contains("price check"))
            return true;
        if (k.StartsWith("ctrl+", StringComparison.Ordinal))
            return true;
        if (k.Contains("poe2 viet") || k.Contains("overlay"))
            return true;

        return false;
    }

    public static List<string> SplitOcrLines(string? block)
    {
        var list = new List<string>();
        if (string.IsNullOrWhiteSpace(block))
            return list;

        if (block.Contains('\n'))
        {
            foreach (var part in block.Split('\n', StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries))
            {
                if (part.Length >= 2)
                    list.Add(part);
            }

            return list;
        }

        var s = Whitespace().Replace(block.Trim(), " ");
        s = SplitBeforeLabels().Replace(s, "\n$1");
        foreach (var part in s.Split('\n', StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries))
        {
            if (part.Length >= 2)
                list.Add(part);
        }

        if (list.Count == 0 && s.Length >= 2)
            list.Add(s);

        return list;
    }

    [GeneratedRegex(@"(\d+(?:[.,]\d+)?\s*%?)\s*$")]
    private static partial Regex TrailingNumber();

    [GeneratedRegex(@"^(.+?):\s*item\s*level\s*(\d+)", RegexOptions.IgnoreCase)]
    private static partial Regex WeaponTypeItemLevel();

    [GeneratedRegex(@"(\d+(?:[.,]\d+)?)\s*%\s*increased\s+(.+)$", RegexOptions.IgnoreCase)]
    private static partial Regex IncreasedStat();

    [GeneratedRegex(@"^(.+?):\s*(\d+(?:[.,]\d+)?)\s*%\s*increased\s+(.+)$", RegexOptions.IgnoreCase)]
    private static partial Regex ColonIncreased();

    [GeneratedRegex(@"adds?\s+(\d+)\s+to\s+(\d+)\s+(.+)$", RegexOptions.IgnoreCase)]
    private static partial Regex AddsDamage();

    [GeneratedRegex(@"(\d+(?:[.,]\d+)?)\s*%\s*reduced\s+(.+)$", RegexOptions.IgnoreCase)]
    private static partial Regex ReducedStat();

    [GeneratedRegex(@"\s+")]
    private static partial Regex Whitespace();

    [GeneratedRegex(
        @"(?=\b(?:stack size|item level|physical damage|critical hit|attacks? per|requirements?|amount in inventory|martial weapon|wand or staff|armour|unide|place into|one hand|quarterstaff)\b)",
        RegexOptions.IgnoreCase)]
    private static partial Regex SplitBeforeLabels();
}
