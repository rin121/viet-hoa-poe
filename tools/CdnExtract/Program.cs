using LibBundle3;

if (args.Length < 2)
{
    Console.Error.WriteLine("Usage: CdnExtract <Bundles2Dir> <outDir> [path...]");
    Console.Error.WriteLine("       CdnExtract --list <Bundles2Dir> <outFile>");
    Console.Error.WriteLine("       CdnExtract --tree <Bundles2Dir> <outDir> <listFile>");
    return 1;
}

if (args[0] == "--list")
{
    var dir = Path.GetFullPath(args[1]);
    using var idx = new LibBundle3.Index(Path.Combine(dir, "_.index.bin"), false, new DriveBundleFactory(dir));
    idx.ParsePaths();
    using var w = new StreamWriter(args[2]);
    foreach (var fr in idx.Files.Values)
    {
        var p = fr.Path;
        if (p is null) continue;
        var l = p.ToLowerInvariant();
        if ((l.StartsWith("data/balance/") && l.Count(c => c == '/') == 2 && l.EndsWith(".datc64"))
            || (l.StartsWith("data/statdescriptions/") && l.EndsWith(".csd")))
            w.WriteLine($"{p}\t{fr.Size}\t{fr.BundleRecord.Path}");
    }
    return 0;
}

if (args[0] == "--tree")
{
    var dir = Path.GetFullPath(args[1]);
    using var idx = new LibBundle3.Index(Path.Combine(dir, "_.index.bin"), false, new DriveBundleFactory(dir));
    var failed = 0;
    foreach (var path in File.ReadAllLines(args[3]).Where(s => s.Length > 0))
    {
        if (!idx.TryGetFile(path, out var fr) || fr is null) { Console.WriteLine("MISS " + path); failed++; continue; }
        var dest = Path.Combine(args[2], path);
        Directory.CreateDirectory(Path.GetDirectoryName(dest)!);
        File.WriteAllBytes(dest, fr.Read().ToArray());
    }
    return failed == 0 ? 0 : 2;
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
