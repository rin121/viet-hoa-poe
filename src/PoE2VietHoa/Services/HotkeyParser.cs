namespace PoE2VietHoa.Services;

internal static class HotkeyParser
{
    public const uint ModAlt = 0x0001;
    public const uint ModControl = 0x0002;
    public const uint ModShift = 0x0004;

    public static bool TryParse(string? text, out uint modifiers, out uint virtualKey)
    {
        modifiers = 0;
        virtualKey = 0;
        if (string.IsNullOrWhiteSpace(text))
            return false;

        var parts = text.Trim().ToLowerInvariant().Split('+', StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries);
        if (parts.Length == 0)
            return false;

        string? keyToken = null;
        foreach (var part in parts)
        {
            switch (part)
            {
                case "ctrl":
                case "control":
                    modifiers |= ModControl;
                    break;
                case "shift":
                    modifiers |= ModShift;
                    break;
                case "alt":
                    modifiers |= ModAlt;
                    break;
                default:
                    if (keyToken != null)
                        return false;
                    keyToken = part;
                    break;
            }
        }

        if (keyToken == null)
            return false;

        if (keyToken.StartsWith('f') && int.TryParse(keyToken[1..], out var fn) && fn is >= 1 and <= 24)
        {
            virtualKey = (uint)(0x70 + fn - 1);
            return true;
        }

        if (keyToken.Length == 1)
        {
            var c = keyToken[0];
            if (c is >= 'a' and <= 'z')
            {
                virtualKey = (uint)(0x41 + (c - 'a'));
                return true;
            }

            if (c is >= '0' and <= '9')
            {
                virtualKey = (uint)(0x30 + (c - '0'));
                return true;
            }
        }

        return false;
    }

    public static string Describe(uint modifiers, uint virtualKey)
    {
        var parts = new List<string>();
        if ((modifiers & ModControl) != 0)
            parts.Add("Ctrl");
        if ((modifiers & ModShift) != 0)
            parts.Add("Shift");
        if ((modifiers & ModAlt) != 0)
            parts.Add("Alt");

        parts.Add(DescribeKey(virtualKey));
        return string.Join("+", parts);
    }

    private static string DescribeKey(uint vk) =>
        vk switch
        {
            >= 0x70 and <= 0x87 => $"F{vk - 0x70 + 1}",
            >= 0x41 and <= 0x5A => ((char)('A' + (vk - 0x41))).ToString(),
            >= 0x30 and <= 0x39 => ((char)('0' + (vk - 0x30))).ToString(),
            _ => $"0x{vk:X}"
        };
}