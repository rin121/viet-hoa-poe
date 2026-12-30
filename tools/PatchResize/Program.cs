using LibBundledGGPK3;
using LibBundle3;

if (args.Length < 2 || !File.Exists(args[0]) || !Directory.Exists(args[1]))
{
    Console.Error.WriteLine("Usage: PatchResize <Content.ggpk> <patched-files-dir>");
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
var count = 0;
foreach (var file in Directory.GetFiles(dir))
{
    var name = Path.GetFileName(file);
    var path = ToGgpkPath(name);
    if (!ggpk.Index.TryGetFile(path, out var fr) || fr is null)
    {
        Console.WriteLine("SKIP unknown " + name + " -> " + path);
        continue;
    }
    var blob = File.ReadAllBytes(file);
    Console.WriteLine($"write {path} {fr.Size} -> {blob.Length}");
    fr.Write(blob);
    count++;
}

Console.WriteLine("Saving index . . .");
ggpk.Index.Save(Oodle.Compressor.Invalid, Oodle.CompressionLevel.Normal);
Console.WriteLine($"Done. Patched {count} files.");
return 0;
