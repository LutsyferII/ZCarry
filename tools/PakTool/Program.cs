using LSLib.LS;
using LSLib.LS.Enums;
using System.Collections;

static class Program
{
    static int Main(string[] args)
    {
        if (args.Length == 0) { Console.WriteLine("usage: list|extract|read|pack|defaults ..."); return 1; }
        try
        {
            switch (args[0])
            {
                case "list": return List(args[1], args.Length > 2 ? args[2] : null);
                case "extract": return Extract(args[1], args[2], args.Length > 3 ? args[3] : null);
                case "read": return ReadFile(args[1], args[2], args[3]);
                case "pack": return Pack(args[1], args[2]);
                case "defaults": return Defaults();
                case "probe": return Probe(args[1]);
                case "lsf2lsx": return Lsf2Lsx(args[1], args[2]);
                case "lsx2lsf": return Lsx2Lsf(args[1], args[2]);
                case "loca-build": return LocaBuild(args[1], args[2]);
                case "loca-dump": return LocaDump(args[1], args[2]);
                case "lsfver": return LsfVer();
            }
        }
        catch (Exception ex) { Console.Error.WriteLine("ERR: " + ex); return 2; }
        return 1;
    }

    static int LsfVer()
    {
        foreach (var v in Enum.GetValues(typeof(LSFVersion)))
            Console.WriteLine($"LSFVersion.{v} = {(int)v}");
        foreach (var v in Enum.GetValues(typeof(LocaFormat)))
            Console.WriteLine($"LocaFormat.{v} = {(int)v}");
        foreach (var v in Enum.GetValues(typeof(PackageVersion)))
            Console.WriteLine($"PackageVersion.{v} = {(int)v}");
        return 0;
    }

    static int Lsf2Lsx(string inPath, string outPath)
    {
        Directory.CreateDirectory(Path.GetDirectoryName(Path.GetFullPath(outPath))!);
        using var input = File.OpenRead(inPath);
        var rsrc = new LSFReader(input, true).Read();
        using var output = File.Create(outPath);
        var w = new LSXWriter(output) { PrettyPrint = true, Version = LSXVersion.V4 };
        w.Write(rsrc);
        Console.WriteLine($"lsf2lsx ok -> {outPath}");
        return 0;
    }

    static int Lsx2Lsf(string inPath, string outPath)
    {
        Directory.CreateDirectory(Path.GetDirectoryName(Path.GetFullPath(outPath))!);
        using var input = File.OpenRead(inPath);
        var rsrc = new LSXReader(input).Read();
        using var output = File.Create(outPath);
        var w = new LSFWriter(output) { Version = LSFVersion.VerBG3Patch3 };
        w.Write(rsrc);
        Console.WriteLine($"lsx2lsf ok -> {outPath}");
        return 0;
    }

    // TSV: key \t value  (one per line; lines starting with # ignored; \n and \\t escapes supported)
    static int LocaBuild(string inPath, string outPath)
    {
        var res = new LocaResource { Entries = new List<LocalizedText>() };
        foreach (var raw in File.ReadAllLines(inPath, System.Text.Encoding.UTF8))
        {
            if (raw.Length == 0 || raw.StartsWith("#")) continue;
            int tab = raw.IndexOf('\t');
            if (tab < 0) { Console.Error.WriteLine("bad line: " + raw); return 3; }
            string key = raw.Substring(0, tab).Trim();
            string val = raw.Substring(tab + 1).Replace("\\n", "\n").Replace("\\t", "\t");
            res.Entries.Add(new LocalizedText { Key = key, Version = 1, Text = val });
        }
        Directory.CreateDirectory(Path.GetDirectoryName(Path.GetFullPath(outPath))!);
        LocaUtils.Save(res, outPath, LocaFormat.Loca);
        Console.WriteLine($"loca-build {res.Entries.Count} entries -> {outPath} ({new FileInfo(outPath).Length} bytes)");
        return 0;
    }

    static int LocaDump(string inPath, string outPath)
    {
        var res = LocaUtils.Load(inPath, LocaFormat.Loca);
        using var f = new StreamWriter(outPath, false, new System.Text.UTF8Encoding(false));
        foreach (var e in res.Entries) f.WriteLine(e.Key + "\t" + (e.Text ?? "").Replace("\n", "\\n"));
        Console.WriteLine($"loca-dump {res.Entries.Count} entries -> {outPath}");
        return 0;
    }

    static int Probe(string filter)
    {
        var asm = typeof(Package).Assembly;
        Type[] types;
        try { types = asm.GetTypes(); }
        catch (System.Reflection.ReflectionTypeLoadException ex) { types = ex.Types.Where(t => t != null).ToArray()!; }
        foreach (var t in types.Where(t => System.Text.RegularExpressions.Regex.IsMatch(t.FullName ?? "", filter)).OrderBy(t => t.FullName))
        {
            Console.WriteLine("=== " + t.FullName + " : " + t.BaseType?.Name);
            foreach (var c in t.GetConstructors())
                Console.WriteLine("  ctor(" + string.Join(", ", c.GetParameters().Select(p => p.ParameterType.Name + " " + p.Name)) + ")");
            foreach (var m in t.GetMethods(System.Reflection.BindingFlags.Public | System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.Static | System.Reflection.BindingFlags.DeclaredOnly).Where(m => !m.IsSpecialName))
                Console.WriteLine("  " + (m.IsStatic ? "static " : "") + m.ReturnType.Name + " " + m.Name + "(" + string.Join(", ", m.GetParameters().Select(p => p.ParameterType.Name + " " + p.Name)) + ")");
            if (t.IsEnum) Console.WriteLine("  values: " + string.Join(", ", Enum.GetNames(t)));
            foreach (var p in t.GetProperties(System.Reflection.BindingFlags.Public | System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.Static | System.Reflection.BindingFlags.DeclaredOnly))
                Console.WriteLine("  prop " + p.PropertyType.Name + " " + p.Name + (p.CanWrite ? " {get;set;}" : ""));
            foreach (var f in t.GetFields(System.Reflection.BindingFlags.Public | System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.Static | System.Reflection.BindingFlags.DeclaredOnly))
                Console.WriteLine("  field " + f.FieldType.Name + " " + f.Name);
        }
        return 0;
    }

    static int Defaults()
    {
        var d = new PackageBuildData();
        foreach (var f in typeof(PackageBuildData).GetFields()) Console.WriteLine(f.Name + " = " + (f.GetValue(d) ?? "null"));
        return 0;
    }

    static Package Open(string pak) => new PackageReader().Read(pak, false);

    static IEnumerable<PackagedFileInfo> Files(Package p) => ((IEnumerable)typeof(Package).GetField("Files").GetValue(p)).Cast<PackagedFileInfo>();

    static int List(string pak, string filter)
    {
        using var p = Open(pak);
        int n = 0;
        foreach (var f in Files(p))
        {
            if (filter != null && !f.Name.Contains(filter, StringComparison.OrdinalIgnoreCase)) continue;
            Console.WriteLine($"{f.UncompressedSize,10} {f.SizeOnDisk,10} {f.Name}");
            n++;
        }
        Console.WriteLine($"# total shown {n}");
        return 0;
    }

    static string SafeRel(string name)
    {
        var rel = name.Replace('\\', '/').TrimStart('/');
        if (rel.Contains("..")) throw new Exception("bad path " + name);
        return rel;
    }

    static int Extract(string pak, string outDir, string filter)
    {
        Directory.CreateDirectory(outDir);
        using var p = Open(pak);
        int n = 0;
        foreach (var f in Files(p))
        {
            if (filter != null && !f.Name.Contains(filter, StringComparison.OrdinalIgnoreCase)) continue;
            var dst = Path.Combine(outDir, SafeRel(f.Name).Replace('/', Path.DirectorySeparatorChar));
            Directory.CreateDirectory(Path.GetDirectoryName(dst)!);
            using (var s = f.CreateContentReader())
            using (var o = File.Create(dst)) s.CopyTo(o);
            n++;
        }
        Console.WriteLine($"extracted {n}");
        return 0;
    }

    static int ReadFile(string pak, string entry, string outFile)
    {
        using var p = Open(pak);
        foreach (var f in Files(p))
        {
            if (!string.Equals(f.Name.Replace('\\','/').TrimStart('/'), entry.Replace('\\','/').TrimStart('/'), StringComparison.OrdinalIgnoreCase)) continue;
            using var s = f.CreateContentReader();
            Directory.CreateDirectory(Path.GetDirectoryName(Path.GetFullPath(outFile))!);
            using var o = File.Create(outFile);
            s.CopyTo(o);
            Console.WriteLine("ok " + f.Name + " -> " + outFile);
            return 0;
        }
        Console.Error.WriteLine("not found: " + entry);
        return 3;
    }

    static int Pack(string srcDir, string outPak)
    {
        srcDir = Path.GetFullPath(srcDir);
        var d = new PackageBuildData
        {
            Version = PackageVersion.V18,
            Compression = CompressionMethod.LZ4,
            CompressionLevel = LSCompressionLevel.Default,
            Flags = PackageFlags.AllowMemoryMapping,
            Priority = 0,
            Hash = false
        };
        var list = typeof(PackageBuildData).GetField("Files").GetValue(d);
        var addM = list.GetType().GetMethod("Add");
        int n = 0;
        foreach (var fp in Directory.EnumerateFiles(srcDir, "*", SearchOption.AllDirectories).OrderBy(x => x))
        {
            var rel = Path.GetRelativePath(srcDir, fp).Replace('\\', '/');
            addM.Invoke(list, new object[] { PackageBuildInputFile.CreateFromFilesystem(fp, rel) });
            n++;
        }
        using (var w = PackageWriterFactory.Create(d, outPak)) { w.Write(); }
        Console.WriteLine($"packed {n} files -> {outPak} ({new FileInfo(outPak).Length} bytes)");
        return 0;
    }
}

