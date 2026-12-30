using System.Drawing;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;
using PoE2VietHoa.Config;

namespace PoE2VietHoa.Services;

internal enum GlobeKind
{
    Life,
    Mana
}

internal readonly record struct OrbLayout(double X, double Y, double W, double H);

internal readonly record struct HudGlobeSample(
    bool InGameHud,
    int? LifePct,
    int? ManaPct,
    int LifeLiquidPx,
    int ManaLiquidPx,
    bool Calibrated);

internal static class HudGlobeSampler
{
    private const double StripY = 0.72;
    private const double StripH = 0.28;

    private static OrbLayout? _cachedLife;
    private static OrbLayout? _cachedMana;
    private static bool _armed;
    public static string LastDebug { get; private set; } = "";

    public static void ResetCalibration()
    {
        _cachedLife = null;
        _cachedMana = null;
        _armed = false;
    }

    public static HudGlobeSample Sample(NativeMethods.Rect client, AppConfig config)
    {
        TryCalibrate(client);

        var life = _cachedLife ?? ConfigLife(config);
        var mana = _cachedMana ?? ConfigMana(config);

        using var lifeBmp = CaptureOrb(client, life);
        using var manaBmp = CaptureOrb(client, mana);

        var lifeFill = MeasureFill(lifeBmp, GlobeKind.Life);
        var manaFill = MeasureFill(manaBmp, GlobeKind.Mana);
        LastDebug =
            $"client={client.Width}x{client.Height}@{client.Left},{client.Top} " +
            $"lifePx={CenterRgb(lifeBmp)} manaPx={CenterRgb(manaBmp)}";

        // Login/menu khong co qua mau do. Khong arm chi vi pixel xanh (nen login / skill).
        if (lifeFill.FluidRows >= 12)
            _armed = true;
        else if (lifeFill.FluidRows < 4)
            _armed = false;

        return new HudGlobeSample(
            _armed,
            lifeFill.Percent,
            manaFill.Percent,
            lifeFill.FluidRows,
            manaFill.FluidRows,
            _cachedLife != null && _cachedMana != null);
    }

    private static void TryCalibrate(NativeMethods.Rect client)
    {
        if (_cachedLife != null && _cachedMana != null)
            return;

        var w = client.Width;
        var h = Math.Max(32, (int)(client.Height * StripH));
        var y = client.Top + (int)(client.Height * StripY);

        using var strip = new Bitmap(w, h, PixelFormat.Format32bppArgb);
        using (var g = Graphics.FromImage(strip))
            g.CopyFromScreen(client.Left, y, 0, 0, strip.Size, CopyPixelOperation.SourceCopy);

        var lifePeak = FindPeakColumn(strip, GlobeKind.Life, 0, Math.Max(8, (int)(w * 0.14)));
        // PoE2: mana trái hơn, Spirit sát góc phải — không gộp vùng 0.86–1.0 (trước đây bắt nhầm Spirit).
        var manaPeak = FindPeakColumn(strip, GlobeKind.Mana, (int)(w * 0.68), Math.Max((int)(w * 0.68) + 8, (int)(w * 0.88)));

        var orbW = Math.Clamp(w * 0.048, 70, 190);
        var orbH = h * 0.78;
        var orbTop = h * 0.18;

        if (lifePeak.Score >= 10)
            _cachedLife = MakeOrbLayout(client, lifePeak.ColumnX, orbW, orbH, orbTop);
        if (manaPeak.Score >= 6)
            _cachedMana = MakeOrbLayout(client, manaPeak.ColumnX, orbW, orbH, orbTop);

        _cachedLife ??= new OrbLayout(0.025, 0.80, 0.075, 0.185);
        _cachedMana ??= new OrbLayout(0.820, 0.80, 0.075, 0.185);
    }

    private static OrbLayout MakeOrbLayout(NativeMethods.Rect client, int peakX, double orbW, double orbH, double orbTopInStrip)
    {
        var stripTop = client.Height * StripY;
        return new OrbLayout(
            Math.Clamp((peakX - orbW / 2) / client.Width, 0, 0.98),
            (stripTop + orbTopInStrip) / client.Height,
            orbW / client.Width,
            orbH / client.Height);
    }

    private static (int ColumnX, int Score) FindPeakColumn(Bitmap strip, GlobeKind kind, int x0, int x1)
    {
        x0 = Math.Clamp(x0, 0, strip.Width - 1);
        x1 = Math.Clamp(x1, x0 + 1, strip.Width);
        var y0 = (int)(strip.Height * 0.28);

        var bestX = (x0 + x1) / 2;
        var best = 0;
        var data = strip.LockBits(new Rectangle(0, 0, strip.Width, strip.Height), ImageLockMode.ReadOnly, PixelFormat.Format32bppArgb);
        try
        {
            var stride = data.Stride;
            var bytes = new byte[stride * strip.Height];
            Marshal.Copy(data.Scan0, bytes, 0, bytes.Length);

            for (var x = x0; x < x1; x++)
            {
                var score = 0;
                for (var y = y0; y < strip.Height; y++)
                {
                    var i = y * stride + x * 4;
                    var rgb = (bytes[i + 2] << 16) | (bytes[i + 1] << 8) | bytes[i];
                    if (IsFluid(rgb, kind))
                        score++;
                }

                if (score > best)
                {
                    best = score;
                    bestX = x;
                }
            }
        }
        finally
        {
            strip.UnlockBits(data);
        }

        return (bestX, best);
    }

    private static OrbLayout ConfigLife(AppConfig c) => new(c.LifeOrbX, c.LifeOrbY, c.LifeOrbW, c.LifeOrbH);
    private static OrbLayout ConfigMana(AppConfig c) => new(c.ManaOrbX, c.ManaOrbY, c.ManaOrbW, c.ManaOrbH);

    /// <summary>Layout quả mana/máu (tự hiệu chỉnh lần đầu) cho OCR số dưới quả.</summary>
    public static (OrbLayout Life, OrbLayout Mana) GetOrbLayouts(NativeMethods.Rect client, AppConfig config)
    {
        TryCalibrate(client);
        return (_cachedLife ?? ConfigLife(config), _cachedMana ?? ConfigMana(config));
    }

    public static void EnsureCalibrated(NativeMethods.Rect client) => TryCalibrate(client);

    private static string CenterRgb(Bitmap bmp)
    {
        var c = bmp.GetPixel(bmp.Width / 2, bmp.Height / 2);
        return $"{c.R},{c.G},{c.B}";
    }

    private static Bitmap CaptureOrb(NativeMethods.Rect client, OrbLayout orb)
    {
        var w = Math.Max(8, (int)(client.Width * orb.W));
        var h = Math.Max(8, (int)(client.Height * orb.H));
        var x = client.Left + (int)(client.Width * orb.X);
        var y = client.Top + (int)(client.Height * orb.Y);

        var bmp = new Bitmap(w, h, PixelFormat.Format32bppArgb);
        using (var g = Graphics.FromImage(bmp))
            g.CopyFromScreen(x, y, 0, 0, bmp.Size, CopyPixelOperation.SourceCopy);
        return bmp;
    }

    private readonly record struct FillMeasure(int Percent, int FluidRows);

    private static FillMeasure MeasureFill(Bitmap bmp, GlobeKind kind)
    {
        var w = bmp.Width;
        var h = bmp.Height;
        var x0 = (int)(w * 0.28);
        var x1 = (int)(w * 0.72);
        var y0 = (int)(h * 0.16);
        var y1 = (int)(h * 0.94);
        if (x1 <= x0 || y1 <= y0)
            return new FillMeasure(0, 0);

        var data = bmp.LockBits(new Rectangle(0, 0, w, h), ImageLockMode.ReadOnly, PixelFormat.Format32bppArgb);
        try
        {
            var stride = data.Stride;
            var bytes = new byte[stride * h];
            Marshal.Copy(data.Scan0, bytes, 0, bytes.Length);

            var fluidRows = 0;
            var total = 0;
            for (var y = y0; y < y1; y++)
            {
                var hits = 0;
                var n = 0;
                for (var x = x0; x < x1; x += 2)
                {
                    n++;
                    var i = y * stride + x * 4;
                    var rgb = (bytes[i + 2] << 16) | (bytes[i + 1] << 8) | bytes[i];
                    if (IsFluid(rgb, kind))
                        hits++;
                }

                total++;
                if (hits >= Math.Max(2, n / 4))
                    fluidRows++;
            }

            var pct = (int)Math.Round(fluidRows * 100.0 / Math.Max(1, total));
            return new FillMeasure(Math.Clamp(pct, 0, 100), fluidRows);
        }
        finally
        {
            bmp.UnlockBits(data);
        }
    }

    private static bool IsFluid(int rgb, GlobeKind kind)
    {
        var r = (rgb >> 16) & 0xff;
        var g = (rgb >> 8) & 0xff;
        var b = rgb & 0xff;

        return kind switch
        {
            GlobeKind.Life => r >= 48 && r >= g + 18 && r >= b + 16 && g < 95,
            GlobeKind.Mana => b >= 42 && b >= r + 18 && b >= g + 4,
            _ => false
        };
    }
}