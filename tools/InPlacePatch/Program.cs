using LibBundledGGPK3;
using LibBundle3.Records;

if (args.Length < 2 || !File.Exists(args[0]) || !Directory.Exists(args[1]))
{
    Console.Error.WriteLine("Usage: InPlacePatch <Content.ggpk> <patched-files-dir>");
    return 1;
}

var ggpkPath = args[0];
var dir = args[1];

static string ToGgpkPath(string fileName)
{
    var n = fileName;
    if (n.StartsWith("Data_StatDescriptions_", StringComparison.OrdinalIgnoreCase))
        return "Data/StatDescriptions/" + n["Data_StatDescriptions_".Length..];
    if (n.StartsWith("Data_Balance_", StringComparison.OrdinalIgnoreCase))
        return "Data/Balance/" + n["Data_Balance_".Length..];
    return n.Replace('_', '/');
}

Console.WriteLine("Opening GGPK . . .");
using var ggpk = new BundledGGPK(ggpkPath, false);
var patchedBundles = new Dictionary<BundleRecord, byte[]>();
var count = 0;

// A "data" subtree keeps real GGPK paths; flat files use the legacy naming.
var tree = Directory.Exists(Path.Combine(dir, "data"));
var files = tree ? Directory.GetFiles(Path.Combine(dir, "data"), "*", SearchOption.AllDirectories) : Directory.GetFiles(dir);
foreach (var file in files)
{
    var name = Path.GetFileName(file);
    var path = tree ? Path.GetRelativePath(dir, file).Replace('\\', '/') : ToGgpkPath(name);
    if (!ggpk.Index.TryGetFile(path, out var fr) || fr is null)
    {
        Console.WriteLine("SKIP unknown " + name + " -> " + path);
        if (tree) return 5;
        continue;
    }
    var blob = File.ReadAllBytes(file);
    if (blob.Length != fr.Size)
    {
        Console.Error.WriteLine($"SIZE MISMATCH {path}: file {blob.Length} vs ggpk {fr.Size}");
        return 2;
    }
    if (!patchedBundles.TryGetValue(fr.BundleRecord, out var bundleData))
    {
        if (!fr.BundleRecord.TryGetBundle(out var bundle) || bundle is null)
        {
            Console.Error.WriteLine("Cannot open bundle for " + path);
            return 3;
        }
        using (bundle)
            bundleData = bundle.ReadWithoutCache();
        patchedBundles[fr.BundleRecord] = bundleData;
        Console.WriteLine($"loaded bundle {fr.BundleRecord.Path} ({bundleData.Length})");
    }
    blob.CopyTo(bundleData.AsSpan(fr.Offset, fr.Size));
    Console.WriteLine($"queued {path} ({blob.Length})");
    count++;
}

foreach (var (br, data) in patchedBundles)
{
    if (!br.TryGetBundle(out var bundle) || bundle is null)
    {
        Console.Error.WriteLine("Cannot rewrite bundle " + br.Path);
        return 4;
    }
    using (bundle)
    {
        Console.WriteLine($"Saving {br.Path} . . .");
        bundle.Save(data);
    }
}

Console.WriteLine($"Done. Patched {count} files in {patchedBundles.Count} bundles.");
return 0;
