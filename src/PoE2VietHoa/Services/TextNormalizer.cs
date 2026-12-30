using System.Text;
using System.Text.RegularExpressions;

namespace PoE2VietHoa.Services;

public static partial class TextNormalizer
{
    public static string ForLookup(string? text)
    {
        if (string.IsNullOrWhiteSpace(text))
            return string.Empty;

        var s = text.Trim().ToLowerInvariant();
        s = Whitespace().Replace(s, " ");
        s = s.Trim(' ', '.', ',', ':', ';', '"', '\'', '—', '-');
        return s;
    }

    public static IEnumerable<string> SplitLines(string? block)
    {
        if (string.IsNullOrWhiteSpace(block))
            yield break;

        foreach (var part in block.Split('\n', StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries))
        {
            var line = part.Trim();
            if (line.Length >= 2)
                yield return line;
        }
    }

    [GeneratedRegex(@"\s+")]
    private static partial Regex Whitespace();
}