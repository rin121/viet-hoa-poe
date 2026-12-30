using LibBundle3;

if (args.Length < 2)
{
    Console.Error.WriteLine("Usage: CdnExtract <Bundles2Dir> <outDir> [path...]");
    return 1;
}

var bundlesDir = Path.GetFullPath(args[0]);
var outDir = args[1];
Directory.CreateDirectory(outDir);
var names = args.Skip(2).ToArray();
if (names.Length == 0)
    names = ["Data/Balance/CurrencyItems.datc64"];

var indexPath = Path.Combine(bundlesDir, "_.index.bin");
var factory = new DriveBundleFactory(bundlesDir);
using var index = new LibBundle3.Index(indexPath, false, factory);
var found = 0;
foreach (var path in names)
{
    if (!index.TryGetFile(path, out var fr) || fr is null)
    {
        Console.WriteLine("MISS " + path);
        continue;
    }
    Console.WriteLine($"HIT  {path} size={fr.Size} bundle={fr.BundleRecord.Path} offset={fr.Offset}");
    try
    {
        var dest = Path.Combine(outDir, path.Replace('/', '_'));
        File.WriteAllBytes(dest, fr.Read().ToArray());
        Console.WriteLine($"OK   wrote {dest} {new FileInfo(dest).Length}");
        found++;
    }
    catch (Exception ex)
    {
        Console.WriteLine("NEED_BUNDLE " + fr.BundleRecord.Path + " :: " + ex.GetType().Name + " " + ex.Message);
    }
}
return found == 0 ? 2 : 0;

