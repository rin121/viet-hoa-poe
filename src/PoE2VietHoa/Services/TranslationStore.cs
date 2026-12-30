using System.Text.Json;
using PoE2VietHoa.Config;

namespace PoE2VietHoa.Services;

public sealed class TranslationStore
{
    private readonly Dictionary<string, string> _subtitles = new(StringComparer.OrdinalIgnoreCase);
    private readonly Dictionary<string, string> _tooltipLines = new(StringComparer.OrdinalIgnoreCase);
    private readonly List<ItemCard> _itemCards = [];
    private readonly Dictionary<string, string> _glossary = new(StringComparer.OrdinalIgnoreCase);
    private readonly FileLogger? _missLog;
    private OfflineTooltipTranslator? _offline;

    private TranslationStore(FileLogger? missLog)
    {
        _missLog = missLog;
    }

    public int TooltipLineCount => _tooltipLines.Count + _itemCards.Count;

    public int SubtitleCount => _subtitles.Count;

    public static TranslationStore Load(string packageDir, AppConfig config, FileLogger log)
    {
        var missPath = Path.Combine(packageDir, "logs", "tooltip-misses.log");
        var missLog = new FileLogger(missPath);
        var store = new TranslationStore(missLog);
        store.LoadSubtitles(Path.Combine(packageDir, "data", "subtitles.vi.json"));
        store.LoadTooltips(Path.Combine(packageDir, "data", "tooltips.vi.json"));
        store.LoadGlossary(Path.Combine(packageDir, "data", "glossary.vi.json"));
        store._offline = new OfflineTooltipTranslator(store._glossary, store._tooltipLines);
        log.Info($"Đã nạp {store.TooltipLineCount} mục tooltips ({store._itemCards.Count} thẻ item), {store._glossary.Count} glossary, {store.SubtitleCount} phụ đề — dịch offline mẫu câu bật.");
        return store;
    }

    public string? LookupSubtitle(string englishBlock)
    {
        var norm = TextNormalizer.ForLookup(englishBlock);
        if (_subtitles.TryGetValue(norm, out var full))
            return full;

        foreach (var line in TextNormalizer.SplitLines(englishBlock))
        {
            var key = TextNormalizer.ForLookup(line);
            if (_subtitles.TryGetValue(key, out var vi))
                return vi;
        }

        return null;
    }

    public IReadOnlyList<string> TranslateTooltipLines(string englishBlock)
    {
        var blob = TextNormalizer.ForLookup(englishBlock);
        if (blob.Length < 4)
        {
            _missLog?.Info(blob.Length == 0 ? "(ocr trống)" : blob);
            return ["「Chưa dịch」", "(OCR chưa đọc được tooltip)"];
        }

        // 1) Thẻ item đủ dòng (ưu tiên chất lượng)
        var card = FindItemCard(blob);
        if (card != null)
            return card.Replace("\r\n", "\n").Split('\n');

        // 2) Dịch offline từng dòng OCR (từ điển + mẫu câu + glossary) — phủ mọi item
        if (_offline != null)
        {
            var offline = _offline.TranslateOcrBlock(englishBlock);
            if (offline.Count > 0)
            {
                if (offline.All(l => l.StartsWith('「')))
                {
                    var miss = blob.Length > 160 ? blob[..160] : blob;
                    _missLog?.Info(miss);
                }

                return offline;
            }
        }

        var missAll = blob.Length > 160 ? blob[..160] : blob;
        _missLog?.Info(missAll);
        return ["「Chưa dịch」", "(Không đọc được tooltip — giữ Ctrl và rê lại)"];
    }

    private string? FindItemCard(string blob)
    {
        ItemCard? best = null;
        var bestHits = 0;

        foreach (var card in _itemCards)
        {
            // Bắt buộc thấy tên / token đặc trưng — không dùng mod chung (physical damage…) để nhận nhầm item khác.
            var nameHit = blob.Contains(card.Name, StringComparison.Ordinal)
                          || WordsInOrder(blob, card.Name, 0.75, out _);
            if (!nameHit)
            {
                nameHit = card.Fingerprints.Any(fp =>
                    !IsGenericStatFingerprint(fp)
                    && fp.Length >= 5
                    && (blob.Contains(fp, StringComparison.Ordinal) || WordsInOrder(blob, fp, 0.75, out _)));
            }

            if (!nameHit)
                continue;

            var hits = 3;
            foreach (var fp in card.Fingerprints)
            {
                if (fp.Length < 4)
                    continue;
                if (blob.Contains(fp, StringComparison.Ordinal) || WordsInOrder(blob, fp, 0.7, out _))
                    hits++;
            }

            if (hits > bestHits)
            {
                bestHits = hits;
                best = card;
            }
        }

        return best?.Text;
    }

    private static bool IsGenericStatFingerprint(string fp) =>
        fp.StartsWith("physical", StringComparison.Ordinal)
        || fp.StartsWith("critical", StringComparison.Ordinal)
        || fp.StartsWith("attacks", StringComparison.Ordinal)
        || fp.StartsWith("unide", StringComparison.Ordinal)
        || fp.StartsWith("item level", StringComparison.Ordinal)
        || fp.StartsWith("stack size", StringComparison.Ordinal)
        || fp.StartsWith("amount in", StringComparison.Ordinal);

    private static bool WordsInOrder(string haystack, string needle, double minRatio, out int firstPos)
    {
        firstPos = -1;
        var words = needle.Split(' ', StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries)
            .Where(w => w.Length >= 3)
            .ToArray();
        if (words.Length == 0)
            return false;
        if (words.Length == 1)
        {
            firstPos = haystack.IndexOf(words[0], StringComparison.Ordinal);
            return firstPos >= 0;
        }

        var pos = 0;
        var found = 0;
        foreach (var w in words)
        {
            var i = haystack.IndexOf(w, pos, StringComparison.Ordinal);
            if (i < 0)
                continue;
            if (firstPos < 0)
                firstPos = i;
            found++;
            pos = i + w.Length;
        }

        return found >= Math.Max(2, (int)Math.Ceiling(words.Length * minRatio));
    }

    private void LoadSubtitles(string path)
    {
        if (!File.Exists(path))
            return;
        using var doc = JsonDocument.Parse(File.ReadAllText(path));
        if (!doc.RootElement.TryGetProperty("entries", out var entries))
            return;
        foreach (var entry in entries.EnumerateArray())
        {
            if (!entry.TryGetProperty("key", out var k) || !entry.TryGetProperty("text", out var t))
                continue;
            _subtitles[TextNormalizer.ForLookup(k.GetString())] = t.GetString() ?? "";
        }
    }

    private void LoadTooltips(string path)
    {
        if (!File.Exists(path))
            return;
        using var doc = JsonDocument.Parse(File.ReadAllText(path));
        if (doc.RootElement.TryGetProperty("lines", out var lines))
        {
            foreach (var prop in lines.EnumerateObject())
                RegisterTooltipKey(prop.Name, prop.Value.GetString() ?? "");
        }

        if (!doc.RootElement.TryGetProperty("items", out var items))
            return;

        foreach (var item in items.EnumerateObject())
        {
            var name = TextNormalizer.ForLookup(item.Name);
            if (string.IsNullOrEmpty(name) || item.Value.ValueKind != JsonValueKind.Object)
                continue;

            if (!item.Value.TryGetProperty("text", out var textEl))
            {
                foreach (var line in item.Value.EnumerateObject())
                    RegisterTooltipKey(line.Name, line.Value.GetString() ?? "");
                continue;
            }

            var fps = new List<string> { name };
            if (item.Value.TryGetProperty("match", out var matchEl) && matchEl.ValueKind == JsonValueKind.Array)
            {
                foreach (var m in matchEl.EnumerateArray())
                {
                    var s = TextNormalizer.ForLookup(m.GetString());
                    if (!string.IsNullOrEmpty(s))
                        fps.Add(s);
                }
            }

            _itemCards.Add(new ItemCard(name, textEl.GetString() ?? "", fps));
        }
    }

    private void RegisterTooltipKey(string en, string vi)
    {
        if (string.IsNullOrWhiteSpace(en))
            return;
        _tooltipLines[TextNormalizer.ForLookup(en)] = vi;
    }

    private void LoadGlossary(string path)
    {
        if (!File.Exists(path))
            return;
        using var doc = JsonDocument.Parse(File.ReadAllText(path));
        if (!doc.RootElement.TryGetProperty("terms", out var terms))
            return;
        foreach (var prop in terms.EnumerateObject())
            _glossary[TextNormalizer.ForLookup(prop.Name)] = prop.Value.GetString() ?? "";
    }

    private sealed record ItemCard(string Name, string Text, List<string> Fingerprints);
}
