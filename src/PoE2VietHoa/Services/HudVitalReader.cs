using System.Drawing;
using System.Text.RegularExpressions;

namespace PoE2VietHoa.Services;

internal readonly record struct VitalReading(int Current, int Max, int Percent, string Raw);

internal static class HudVitalReader
{
    // Đo tr뿯½n client 3440x1369, neo theo chi뿯ẽu cao v뿯½ HUD PoE scale theo height.
    private const double RefHeight = 1369.0;
    private const double LifeLeft = 60.0;
    private const double LifeTop = 1028.0;
    private const double LifeWidth = 280.0;
    private const double LifeHeight = 70.0;
    // client 3440×1369 — số mana/spirit trên quả, neo theo height + mép phải.
    private const double ManaRightInset = 110.0;
    private const double ManaTop = 1028.0;
    private const double ManaWidth = 240.0;
    private const double ManaHeight = 88.0;
    private const double ManaTextHeightFrac = 0.20;

    private static readonly Regex Fraction = new(
        @"(\d{1,5})\s*[/|]\s*(\d{1,5})",
        RegexOptions.Compiled);

    public static Rectangle LifeRegion(NativeMethods.Rect client)
    {
        var s = client.Height / RefHeight;
        return Clamp(client,
            client.Left + (int)Math.Round(LifeLeft * s),
            client.Top + (int)Math.Round(LifeTop * s),
            Math.Max(24, (int)Math.Round(LifeWidth * s)),
            Math.Max(16, (int)Math.Round(LifeHeight * s)));
    }

    public static Rectangle LifeRegion(NativeMethods.Rect client, OrbLayout orb) =>
        TextRegionBelowOrb(client, orb);

    public static Rectangle ManaRegion(NativeMethods.Rect client)
    {
        var s = client.Height / RefHeight;
        var w = Math.Max(28, (int)Math.Round(ManaWidth * s));
        var h = Math.Max(20, (int)Math.Round(ManaHeight * s));
        var rightInset = (int)Math.Round(ManaRightInset * s);
        return Clamp(client,
            client.Right - rightInset - w,
            client.Top + (int)Math.Round(ManaTop * s),
            w,
            h);
    }

    public static Rectangle ManaRegion(NativeMethods.Rect client, OrbLayout orb) =>
        TextRegionBelowOrb(client, orb);

    /// <summary>Vùng chữ current/max ngay dưới quả (theo layout quả).</summary>
    public static Rectangle TextRegionBelowOrb(NativeMethods.Rect client, OrbLayout orb)
    {
        var w = Math.Max(28, (int)(client.Width * orb.W * 1.35));
        var h = Math.Max(14, (int)(client.Height * orb.H * ManaTextHeightFrac));
        var cx = client.Left + (int)(client.Width * (orb.X + orb.W * 0.5));
        var y = client.Top + (int)(client.Height * (orb.Y + orb.H * 0.68));
        return Clamp(client, cx - w / 2, y, w, h);
    }

    /// <summary>D뿯½ng đ뿯ẽu c뿯½ ph뿯½n s뿯ẽ l뿯½ m뿯½u. D뿯½ng khi뿯½n ph뿯½a d뿯ƽ뿯ẽi b뿯ẽ b뿯ẽ qua.</summary>
    public static VitalReading? ParseLife(IReadOnlyList<string> lines)
    {
        foreach (var line in lines)
        {
            if (LooksLikeShieldLine(line))
                continue;
            var hit = ParseFraction(line);
            if (hit != null)
                return hit;
        }

        return null;
    }

    private static bool LooksLikeShieldLine(string line)
    {
        var k = line.ToLowerInvariant();
        return k.Contains("khi") || k.Contains("shield");
    }

    public static VitalReading? ParseMana(IReadOnlyList<string> lines)
    {
        var candidates = new List<VitalReading>();
        foreach (var line in lines)
        {
            if (LooksLikeSpiritLine(line))
                continue;
            if (LooksLikeManaLine(line))
            {
                var labeled = ParseFraction(line);
                if (labeled != null)
                    return labeled;
            }

            var hit = ParseFraction(line);
            if (hit != null)
                candidates.Add(hit.Value);
        }

        if (candidates.Count == 0)
            return ParseFraction(string.Join(" ", lines.Where(l => !LooksLikeSpiritLine(l))));

        var manaPool = candidates.Where(c => c.Max > 100).ToList();
        if (manaPool.Count > 0)
            return manaPool.MaxBy(c => c.Max);

        return candidates.MaxBy(c => c.Max);
    }

    private static bool LooksLikeManaLine(string line)
    {
        var k = line.ToLowerInvariant();
        return k.Contains("mana") || k.Contains("vana");
    }

    private static bool LooksLikeSpiritLine(string line)
    {
        var k = line.ToLowerInvariant();
        return k.Contains("spirit") || k.Contains("tinh linh");
    }

    public static VitalReading? ParseFraction(string? text)
    {
        if (string.IsNullOrWhiteSpace(text))
            return null;

        var norm = NormalizeDigits(text);
        var m = Fraction.Match(norm);
        if (m.Success
            && int.TryParse(m.Groups[1].Value, out var cur)
            && int.TryParse(m.Groups[2].Value, out var max)
            && TryMake(cur, max, norm, out var reading))
            return reading;

        // OCR đ뿯½i khi nu뿯ẽt d뿯ẽu / khi đ뿯ẽy: 86186 -> 86/86. Ch뿯ẽ nh뿯ẽn khi hai n뿯ẽa b뿯ẽng nhau.
        var digits = new string(norm.Where(char.IsDigit).ToArray());
        if (digits.Length >= 2 && digits.Length % 2 == 0)
        {
            var half = digits.Length / 2;
            if (digits[..half] == digits[half..]
                && int.TryParse(digits[..half], out var same)
                && TryMake(same, same, norm, out reading))
                return reading;
        }

        // OCR dính current+max: 82182 -> 82/182
        if (digits.Length >= 4)
        {
            VitalReading? splitBest = null;
            for (var i = 1; i < digits.Length; i++)
            {
                if (!int.TryParse(digits[..i], out var curPart) || !int.TryParse(digits[i..], out var maxPart))
                    continue;
                if (TryMake(curPart, maxPart, norm, out var candidate)
                    && (splitBest == null || maxPart > splitBest.Value.Max))
                    splitBest = candidate;
            }

            if (splitBest != null)
                return splitBest;
        }

        return null;
    }

    private static bool TryMake(int cur, int max, string raw, out VitalReading reading)
    {
        reading = default;
        if (max <= 0 || max > 200000 || cur < 0 || cur > max)
            return false;
        var pct = (int)Math.Round(cur * 100.0 / max);
        reading = new VitalReading(cur, max, Math.Clamp(pct, 0, 100), raw);
        return true;
    }

    private static string NormalizeDigits(string text)
    {
        var chars = text.ToCharArray();
        for (var i = 0; i < chars.Length; i++)
        {
            chars[i] = chars[i] switch
            {
                'O' or 'o' or 'О' => '0',
                'I' or 'l' when i > 0 && char.IsDigit(chars[i - 1]) => '1',
                'S' or 's' => '5',
                'B' => '8',
                _ => chars[i]
            };
        }

        return new string(chars);
    }

    private static Rectangle Clamp(NativeMethods.Rect client, int x, int y, int w, int h)
    {
        var left = Math.Max(client.Left, x);
        var top = Math.Max(client.Top, y);
        var right = Math.Min(client.Right, x + w);
        var bottom = Math.Min(client.Bottom, y + h);
        return new Rectangle(left, top, Math.Max(0, right - left), Math.Max(0, bottom - top));
    }
}
