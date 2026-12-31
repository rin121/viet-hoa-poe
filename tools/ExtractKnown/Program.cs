using LibBundledGGPK3;

if (args.Length < 2)
{
    Console.Error.WriteLine("Usage: ExtractKnown <Content.ggpk> <outDir> [path...]");
    return 1;
}

if (args[0] == "--bundles")
{
    using var g = new BundledGGPK(args[1], false);
    var lines = new List<string>();
    foreach (var path in File.ReadAllLines(args[2]).Where(s => s.Length > 0))
        if (g.Index.TryGetFile(path, out var fr) && fr is not null)
            lines.Add(path + "\t" + fr.BundleRecord.Path);
    File.WriteAllLines(args[3], lines);
    return 0;
}

if (args[0] == "--tree")
{
    using var g = new BundledGGPK(args[1], false);
    foreach (var path in File.ReadAllLines(args[3]).Where(s => s.Length > 0))
    {
        if (!g.Index.TryGetFile(path, out var fr) || fr is null) { Console.Error.WriteLine("MISS " + path); return 2; }
        var dest = Path.Combine(args[2], path);
        Directory.CreateDirectory(Path.GetDirectoryName(dest)!);
        File.WriteAllBytes(dest, fr.Read().ToArray());
    }
    return 0;
}

var ggpkPath = args[0];
var outDir = args[1];
Directory.CreateDirectory(outDir);
var names = args.Skip(2).ToArray();
if (names.Length == 0)
{
    names =
    [
        "Data/Balance/ItemClasses.datc64",
        "Data/ItemClasses.datc64",
        "Data/Balance/Mods.datc64",
        "Data/Mods.datc64",
        "Data/Balance/Words.datc64",
        "Data/Words.datc64",
        "Data/StatDescriptions/stat_descriptions.csd",
        "Data/Balance/ClientStrings.datc64",
        "Data/Balance/BaseItemTypes.datc64",
        "Data/Balance/ItemInherentSkills.datc64",
        "Data/Balance/ItemSpirit.datc64",
        "Data/Balance/Tags.datc64",
        "Data/Tags.datc64",
        "Data/Balance/Stats.datc64",
        "Data/StatDescriptions/gem_stat_descriptions.csd",
        "Data/StatDescriptions/passive_skill_stat_descriptions.csd",
        "Data/StatDescriptions/atlas_stat_descriptions.csd",
        "Data/Balance/FlavourText.datc64",
        "Data/FlavourText.datc64",
        "Data/Balance/ItemFlavourText.datc64",
        "Metadata/StatDescriptions/stat_descriptions.txt",
        "Data/Balance/ModType.datc64",
    ];
}

Console.WriteLine("Opening GGPK...");
using var ggpk = new BundledGGPK(ggpkPath, false);
var found = 0;
foreach (var path in names)
{
    if (!ggpk.Index.TryGetFile(path, out var fr) || fr is null)
    {
        Console.WriteLine("MISS " + path);
        continue;
    }
    var dest = Path.Combine(outDir, path.Replace('/', '_'));
    Directory.CreateDirectory(Path.GetDirectoryName(dest)!);
    File.WriteAllBytes(dest, fr.Read().ToArray());
    Console.WriteLine($"OK   {path}  {fr.Size}  bundle={fr.BundleRecord.Path}");
    found++;
}
Console.WriteLine($"Extracted {found}/{names.Length}");
return found == 0 ? 2 : 0;
