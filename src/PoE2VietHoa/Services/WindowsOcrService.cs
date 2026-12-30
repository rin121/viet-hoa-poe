using System.Drawing;
using System.Drawing.Imaging;
using System.IO;
using System.Runtime.InteropServices.WindowsRuntime;
using System.Text;
using Windows.Graphics.Imaging;
using Windows.Media.Ocr;
using Windows.Storage.Streams;

namespace PoE2VietHoa.Services;

public readonly record struct OcrLineHit(string Text, Rectangle BoundsScreen);

public readonly record struct OcrCapture(string Text, Rectangle TextBoundsScreen, IReadOnlyList<OcrLineHit> Lines);

public sealed class WindowsOcrService(FileLogger log)
{
    private OcrEngine? _engine;
    private readonly SemaphoreSlim _gate = new(1, 1);

    private Task<OcrEngine?> GetEngineAsync()
    {
        if (_engine != null)
            return Task.FromResult<OcrEngine?>(_engine);
        _engine = OcrEngine.TryCreateFromLanguage(new Windows.Globalization.Language("en"))
                  ?? OcrEngine.TryCreateFromUserProfileLanguages();
        if (_engine == null)
            log.Warn("Windows OCR không khả dụng trên máy này.");
        return Task.FromResult(_engine);
    }

    public async Task<string?> RecognizeRegionAsync(Rectangle region)
    {
        var cap = await RecognizeCaptureAsync(region);
        return cap?.Text;
    }

    /// <summary>
    /// OCR số máu/mana trên HUD. Làm rõ chữ sáng rồi phóng to để giữ dấu /.
    /// </summary>
    public async Task<IReadOnlyList<string>> RecognizeVitalLinesAsync(Rectangle region, int threshold = 140)
    {
        if (region.Width < 8 || region.Height < 8)
            return Array.Empty<string>();

        await _gate.WaitAsync();
        try
        {
            using var src = new Bitmap(region.Width, region.Height, PixelFormat.Format32bppArgb);
            using (var g = Graphics.FromImage(src))
            {
                g.CopyFromScreen(region.Left, region.Top, 0, 0, src.Size, CopyPixelOperation.SourceCopy);
            }

            using var prepared = PrepareVitalBitmap(src, threshold);
            var engine = await GetEngineAsync();
            if (engine is null)
                return Array.Empty<string>();

            using var stream = await EncodePngAsync(prepared);
            var decoder = await BitmapDecoder.CreateAsync(stream);
            var software = await decoder.GetSoftwareBitmapAsync();
            var result = await engine.RecognizeAsync(software);
            if (result?.Lines is not { Count: > 0 })
            {
                if (!string.IsNullOrWhiteSpace(result?.Text))
                    return new[] { result.Text.Trim() };
                return Array.Empty<string>();
            }

            var lines = new List<(double Y, string Text)>();
            foreach (var line in result.Lines)
            {
                var t = line.Text?.Trim();
                if (string.IsNullOrWhiteSpace(t))
                    continue;
                double y = 0;
                var n = 0;
                foreach (var word in line.Words)
                {
                    y += word.BoundingRect.Y;
                    n++;
                }
                lines.Add((n > 0 ? y / n : 0, t));
            }

            lines.Sort((a, b) => a.Y.CompareTo(b.Y));
            return lines.Select(x => x.Text).ToList();
        }
        catch (Exception ex)
        {
            log.Warn($"OCR vital lỗi: {ex.GetType().Name}: {ex.Message}");
            return Array.Empty<string>();
        }
        finally
        {
            _gate.Release();
        }
    }

    private static async Task<InMemoryRandomAccessStream> EncodePngAsync(Bitmap bitmap)
    {
        using var ms = new MemoryStream();
        bitmap.Save(ms, ImageFormat.Png);
        var stream = new InMemoryRandomAccessStream();
        var writer = new DataWriter(stream);
        writer.WriteBytes(ms.ToArray());
        await writer.StoreAsync();
        await writer.FlushAsync();
        writer.DetachStream();
        writer.Dispose();
        stream.Seek(0);
        return stream;
    }

    private static Bitmap PrepareVitalBitmap(Bitmap src, int threshold)
    {
        const int scale = 4;
        const int pad = 16;
        var dst = new Bitmap(src.Width * scale + pad * 2, src.Height * scale + pad * 2, PixelFormat.Format32bppArgb);
        var srcRect = new Rectangle(0, 0, src.Width, src.Height);
        var dstRect = new Rectangle(0, 0, dst.Width, dst.Height);
        var srcData = src.LockBits(srcRect, ImageLockMode.ReadOnly, PixelFormat.Format32bppArgb);
        var dstData = dst.LockBits(dstRect, ImageLockMode.WriteOnly, PixelFormat.Format32bppArgb);
        try
        {
            var srcStride = srcData.Stride;
            var dstStride = dstData.Stride;
            var srcBytes = new byte[Math.Abs(srcStride) * src.Height];
            var dstBytes = new byte[Math.Abs(dstStride) * dst.Height];
            System.Runtime.InteropServices.Marshal.Copy(srcData.Scan0, srcBytes, 0, srcBytes.Length);

            for (var y = 0; y < src.Height; y++)
            {
                var row = y * srcStride;
                for (var x = 0; x < src.Width; x++)
                {
                    var i = row + x * 4;
                    var lum = (srcBytes[i] + srcBytes[i + 1] + srcBytes[i + 2]) / 3;
                    var on = lum > threshold;
                    byte v = on ? (byte)255 : (byte)0;
                    for (var dy = 0; dy < scale; dy++)
                    {
                        var dstRow = (pad + y * scale + dy) * dstStride;
                        for (var dx = 0; dx < scale; dx++)
                        {
                            var di = dstRow + (pad + x * scale + dx) * 4;
                            dstBytes[di] = v;
                            dstBytes[di + 1] = v;
                            dstBytes[di + 2] = v;
                            dstBytes[di + 3] = 255;
                        }
                    }
                }
            }

            System.Runtime.InteropServices.Marshal.Copy(dstBytes, 0, dstData.Scan0, dstBytes.Length);
        }
        finally
        {
            src.UnlockBits(srcData);
            dst.UnlockBits(dstData);
        }

        return dst;
    }

    public async Task<OcrCapture?> RecognizeCaptureAsync(Rectangle region)
    {
        if (region.Width < 8 || region.Height < 8)
            return null;

        await _gate.WaitAsync();
        try
        {
            using var src = new Bitmap(region.Width, region.Height, PixelFormat.Format32bppArgb);
            using (var g = Graphics.FromImage(src))
            {
                g.CopyFromScreen(region.Left, region.Top, 0, 0, src.Size, CopyPixelOperation.SourceCopy);
            }

            var engine = await GetEngineAsync();
            if (engine is null)
                return null;

            using var stream = await EncodePngAsync(src);
            var decoder = await BitmapDecoder.CreateAsync(stream);
            var software = await decoder.GetSoftwareBitmapAsync();
            var result = await engine.RecognizeAsync(software);
            if (result == null)
                return null;

            var hits = new List<OcrLineHit>();
            if (result.Lines is { Count: > 0 })
            {
                foreach (var line in result.Lines)
                {
                    var t = line.Text?.Trim();
                    if (string.IsNullOrWhiteSpace(t))
                        continue;

                    double minX = double.MaxValue, minY = double.MaxValue, maxX = 0, maxY = 0;
                    var any = false;
                    foreach (var word in line.Words)
                    {
                        var b = word.BoundingRect;
                        minX = Math.Min(minX, b.X);
                        minY = Math.Min(minY, b.Y);
                        maxX = Math.Max(maxX, b.X + b.Width);
                        maxY = Math.Max(maxY, b.Y + b.Height);
                        any = true;
                    }

                    var bounds = any
                        ? new Rectangle(
                            region.Left + (int)Math.Floor(minX),
                            region.Top + (int)Math.Floor(minY),
                            Math.Max(4, (int)Math.Ceiling(maxX - minX)),
                            Math.Max(4, (int)Math.Ceiling(maxY - minY)))
                        : region;
                    hits.Add(new OcrLineHit(t, bounds));
                }
            }
            else if (!string.IsNullOrWhiteSpace(result.Text))
            {
                hits.Add(new OcrLineHit(result.Text.Trim(), region));
            }

            if (hits.Count == 0)
                return null;

            var cluster = PickTooltipCluster(hits);
            var sb = new StringBuilder();
            foreach (var h in cluster)
            {
                if (sb.Length > 0)
                    sb.Append('\n');
                sb.Append(h.Text);
            }

            var union = Union(cluster.Select(h => h.BoundsScreen));
            return new OcrCapture(sb.ToString(), union, cluster);
        }
        catch (Exception ex)
        {
            log.Warn($"OCR lỗi: {ex.Message}");
            return null;
        }
        finally
        {
            _gate.Release();
        }
    }

    /// <summary>Giữ cụm dòng giống tooltip item; bỏ nhãn map / HUD.</summary>
    private static List<OcrLineHit> PickTooltipCluster(List<OcrLineHit> hits)
    {
        var tip = hits.Where(h => LooksLikeTooltipLine(h.Text)).ToList();
        if (tip.Count >= 2)
            return tip;
        return hits;
    }

    private static bool LooksLikeTooltipLine(string text)
    {
        var k = TextNormalizer.ForLookup(text);
        if (k.Length < 2)
            return false;
        if (k is "well" or "waypoint" or "inspect" or "compare" or "price check")
            return false;

        if (k.Any(char.IsDigit))
            return true;

        string[] keys =
        [
            "damage", "chance", "second", "level", "unident", "rune", "stack",
            "armour", "armor", "evasion", "quarterstaff", "sword", "staff", "wand",
            "requirement", "physical", "critical", "attack", "inventory", "augment",
            "socket", "energy", "shield", "increased", "adds ", "item"
        ];
        return keys.Any(x => k.Contains(x, StringComparison.Ordinal));
    }

    private static Rectangle Union(IEnumerable<Rectangle> rects)
    {
        var list = rects.ToList();
        var l = list.Min(r => r.Left);
        var t = list.Min(r => r.Top);
        var rgt = list.Max(r => r.Right);
        var b = list.Max(r => r.Bottom);
        return new Rectangle(l, t, Math.Max(8, rgt - l), Math.Max(8, b - t));
    }
}
