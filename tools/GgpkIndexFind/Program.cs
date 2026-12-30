using System.Text;
using LibBundledGGPK3;

if (args.Length >= 2 && args[0] == "match-size")
{
    if (args.Length < 3 || !int.TryParse(args[1], out var wantSize))
    {
        Console.Error.WriteLine("Usage: GgpkIndexFind match-size <bytes> <Content.ggpk> [paths.txt]");
        return 1;
    }

    using var ggpk = new BundledGGPK(args[2], false);
    var paths = args.Length >= 4 && File.Exists(args[3])
        ? File.ReadAllLines(args[3]).Where(l => !string.IsNullOrWhiteSpace(l) && !l.StartsWith('#')).ToArray()
        : Array.Empty<string>();
    foreach (var path in paths)
    {
        if (!ggpk.Index.TryGetFile(path, out var fr) || fr is null)
            continue;
        if (fr.Size == wantSize)
            Console.WriteLine(path + "\t" + fr.Size);
    }

    return 0;
}

if (args.Length >= 2 && args[0] == "resolve-hash")
{
    if (args.Length < 3 || !ulong.TryParse(args[1], out var want) || !File.Exists(args[2]))
    {
        Console.Error.WriteLine("Usage: GgpkIndexFind resolve-hash <pathHash> <Content.ggpk> [paths.txt]");
        return 1;
    }

    using var ggpk = new BundledGGPK(args[2], false);
    var paths = args.Length >= 4 && File.Exists(args[3])
        ? File.ReadAllLines(args[3]).Where(l => !string.IsNullOrWhiteSpace(l) && !l.StartsWith('#')).ToArray()
        : Array.Empty<string>();
    foreach (var path in paths)
    {
        if (ggpk.Index.NameHash(path) == want)
        {
            Console.WriteLine(path);
            return 0;
        }
    }

    Console.Error.WriteLine("hash not resolved");
    return 2;
}

if (args.Length < 2)
{
    Console.Error.WriteLine("Usage: GgpkIndexFind <Content.ggpk> <utf16 substring> [dumpDir]");
    Console.Error.WriteLine("       GgpkIndexFind match-size <bytes> <Content.ggpk> [paths.txt]");
    Console.Error.WriteLine("       GgpkIndexFind resolve-hash <pathHash> <Content.ggpk> [paths.txt]");
    return 1;
}

var needle = Encoding.Unicode.GetBytes(args[1]);
using var scanGgpk = new BundledGGPK(args[0], false);
var n = 0;
var scanned = 0;
foreach (var fr in scanGgpk.Index.Files.Values)
{
    if (fr.Size is < 10 or > 30_000_000)
        continue;
    scanned++;
    byte[] data;
    try
    {
        data = fr.Read().ToArray();
    }
    catch
    {
        continue;
    }

    if (data.AsSpan().IndexOf(needle) >= 0)
    {
        var path = fr.Path ?? ("hash:" + fr.PathHash);
        Console.WriteLine(path + "\t" + fr.Size);
        if (args.Length >= 3)
        {
            var dump = Path.Combine(args[2], fr.PathHash + "_" + fr.Size + ".bin");
            Directory.CreateDirectory(args[2]);
            File.WriteAllBytes(dump, data);
            Console.Error.WriteLine("dumped " + dump);
        }

        if (++n >= 80)
            break;
    }
}

Console.Error.WriteLine($"scanned {scanned} files, matches {n}");
return 0;