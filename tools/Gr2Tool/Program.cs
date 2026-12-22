// Convert a mesh between BG3 GR2 and glTF/GLB/DAE using LSLib (same code path as
// Norbyte's ExportTool), so image-to-3D models can be exported from Blender as GLB
// and turned into a game-ready GR2 without a Blender GR2 add-on.
//
// Usage:
//   Gr2Tool <input.glb|input.gltf|input.dae|input.gr2> <output.gr2|output.glb|output.dae>
//
// BG3 settings: 64-bit GR2, Tag_DOSEE, LSMv3 model info.
using System;
using System.IO;
using System.Linq;
using LSLib.Granny;
using LSLib.Granny.Model;
using LSLib.LS.Enums;

class Program
{
    class RefCmp : System.Collections.Generic.IEqualityComparer<object>
    {
        public new bool Equals(object a, object b) => ReferenceEquals(a, b);
        public int GetHashCode(object o) => System.Runtime.CompilerServices.RuntimeHelpers.GetHashCode(o);
    }

    static bool Simple(object v) => v == null || v is string || v.GetType().IsPrimitive || v.GetType().IsEnum || v is decimal;

    static void DumpObj(object obj, int ind, int maxDepth, System.Collections.Generic.HashSet<object> seen)
    {
        string pad = new string(' ', ind * 2);
        if (obj == null) { Console.WriteLine(pad + "null"); return; }
        if (Simple(obj)) { Console.WriteLine(pad + obj); return; }
        var t = obj.GetType();
        if (obj is System.Collections.IEnumerable en && !(obj is string))
        {
            if (!seen.Add(obj)) { Console.WriteLine(pad + "<cycle>"); return; }
            var items = new System.Collections.Generic.List<object>();
            foreach (var x in en) items.Add(x);
            Console.WriteLine(pad + t.Name + " count=" + items.Count);
            if (ind < maxDepth)
                for (int i = 0; i < items.Count && i < 3; i++)
                {
                    Console.WriteLine(pad + " [" + i + "]");
                    DumpObj(items[i], ind + 1, maxDepth, seen);
                }
            return;
        }
        if (!seen.Add(obj)) { Console.WriteLine(pad + "<cycle>"); return; }
        Console.WriteLine(pad + t.FullName);
        if (ind >= maxDepth) return;
        Action<string, object> field = (name, v) =>
        {
            if (Simple(v)) Console.WriteLine(pad + " ." + name + " = " + (v ?? "null"));
            else
            {
                Console.WriteLine(pad + " ." + name + ":");
                DumpObj(v, ind + 1, maxDepth, seen);
            }
        };
        foreach (var fl in t.GetFields(System.Reflection.BindingFlags.Public | System.Reflection.BindingFlags.Instance))
            field(fl.Name, fl.GetValue(obj));
        foreach (var p in t.GetProperties(System.Reflection.BindingFlags.Public | System.Reflection.BindingFlags.Instance))
        {
            if (p.GetIndexParameters().Length > 0) continue;
            object v;
            try { v = p.GetValue(obj); } catch (Exception e) { v = "<err " + e.GetType().Name + ">"; }
            field(p.Name, v);
        }
    }

    static int Main(string[] args)
    {
        if (args[0] == "--health" && args.Length == 2)
        {
            // Sanity-check vertex attributes that could break shading: NaN/zero
            // normals/tangents/binormals and UVs outside [0,1].
            var root = GR2Utils.LoadModel(args[1], new ExporterOptions { InputFormat = ExportFormat.GR2 });
            foreach (var mesh in root.Meshes ?? new System.Collections.Generic.List<Mesh>())
            {
                var vd = mesh.PrimaryVertexData;
                if (vd == null || vd.Vertices == null) continue;
                int badN = 0, badT = 0, badB = 0, badUV = 0, n = vd.Vertices.Count;
                double minN = 9, minT = 9, minB = 9, u0 = 9, u1 = -9, v0 = 9, v1 = -9;
                for (int i = 0; i < n; i++)
                {
                    var v = vd.Vertices[i];
                    var nn = v.Normal.Length; var tn = v.Tangent.Length; var bn = v.Binormal.Length;
                    if (double.IsNaN(nn) || nn < 0.5) badN++; if (double.IsNaN(tn) || tn < 0.5) badT++; if (double.IsNaN(bn) || bn < 0.5) badB++;
                    if (nn < minN) minN = nn; if (tn < minT) minT = tn; if (bn < minB) minB = bn;
                    var uv = v.TextureCoordinates0;
                    if (double.IsNaN(uv.X) || double.IsNaN(uv.Y) || uv.X < -1e-4 || uv.X > 1.0001 || uv.Y < -1e-4 || uv.Y > 1.0001) badUV++;
                    if (uv.X < u0) u0 = uv.X; if (uv.X > u1) u1 = uv.X; if (uv.Y < v0) v0 = uv.Y; if (uv.Y > v1) v1 = uv.Y;
                }
                Console.WriteLine(string.Format(System.Globalization.CultureInfo.InvariantCulture,
                    "mesh {0}: verts={1} badN={2} badT={3} badB={4} badUV={5} minLen N/T/B={6:F3}/{7:F3}/{8:F3} uv=[{9:F3},{10:F3}]x[{11:F3},{12:F3}]",
                    mesh.Name, n, badN, badT, badB, badUV, minN, minT, minB, u0, u1, v0, v1));
            }
            return 0;
        }

        if (args[0] == "--bounds" && args.Length == 2)
        {
            // Print local-space AABB of all vertices as: minx|miny|minz|maxx|maxy|maxz|radius
            var root = GR2Utils.LoadModel(args[1], new ExporterOptions { InputFormat = ExportFormat.GR2 });
            double minx = double.MaxValue, miny = double.MaxValue, minz = double.MaxValue;
            double maxx = double.MinValue, maxy = double.MinValue, maxz = double.MinValue;
            foreach (var mesh in root.Meshes ?? new System.Collections.Generic.List<Mesh>())
            {
                var vd = mesh.PrimaryVertexData;
                if (vd == null || vd.Vertices == null) continue;
                foreach (var v in vd.Vertices)
                {
                    var p = v.Position;
                    if (p.X < minx) minx = p.X; if (p.X > maxx) maxx = p.X;
                    if (p.Y < miny) miny = p.Y; if (p.Y > maxy) maxy = p.Y;
                    if (p.Z < minz) minz = p.Z; if (p.Z > maxz) maxz = p.Z;
                }
            }
            double dx = maxx - minx, dy = maxy - miny, dz = maxz - minz;
            double radius = 0.5 * Math.Sqrt(dx * dx + dy * dy + dz * dz);
            var ic = System.Globalization.CultureInfo.InvariantCulture;
            Console.WriteLine(string.Join("|", new[] { minx, miny, minz, maxx, maxy, maxz, radius }
                .Select(x => x.ToString("R", ic))));
            return 0;
        }

        if (args[0] == "--dump" && args.Length == 2)
        {
            var root = GR2Utils.LoadModel(args[1], new ExporterOptions { InputFormat = ExportFormat.GR2 });
            DumpObj(root, 0, 5, new System.Collections.Generic.HashSet<object>(new RefCmp()));
            return 0;
        }

        if (args[0] == "--info" && args.Length == 2)
        {
            // Dump GR2 structure: model names, mesh names, vertex format.
            var root = GR2Utils.LoadModel(args[1], new ExporterOptions
            {
                InputFormat = ExportFormat.GR2,
            });
            foreach (var m in root.Models ?? new System.Collections.Generic.List<Model>())
            {
                Console.WriteLine("Model: " + m.Name);
                if (m.MeshBindings != null)
                    foreach (var b in m.MeshBindings)
                        Console.WriteLine("  MeshBinding: " + (b.Mesh != null ? b.Mesh.Name : "<null>"));
            }
            foreach (var mesh in root.Meshes ?? new System.Collections.Generic.List<Mesh>())
            {
                var vd = mesh.PrimaryVertexData;
                var tv = mesh.PrimaryTopology;
                Console.WriteLine("Mesh: " + mesh.Name
                    + " verts=" + (vd != null && vd.Vertices != null ? vd.Vertices.Count : 0)
                    + " tris=" + (tv != null && tv.Indices != null ? tv.Indices.Count / 3 : 0));
                if (vd != null && vd.Vertices != null && vd.Vertices.Count > 0)
                {
                    var f = vd.Vertices[0].Format;
                    Console.WriteLine("  format: pos=" + f.PositionType + " nrm=" + f.NormalType
                        + " tan=" + f.TangentType + " binrm=" + f.BinormalType
                        + " uv=" + f.TextureCoordinates + " color=" + f.ColorMaps
                        + " colors=" + f.ColorMapType + " skin=" + f.HasBoneWeights);
                }
            }
            foreach (var mat in root.Materials ?? new System.Collections.Generic.List<Material>())
                Console.WriteLine("Material: " + mat.Name);
            foreach (var tex in root.Textures ?? new System.Collections.Generic.List<Texture>())
                Console.WriteLine("Texture: " + tex.FromFileName);
            return 0;
        }

        // usage: <input> <output> [--name <Name>]
        if (args.Length != 2 && args.Length != 4)
        {
            Console.Error.WriteLine("usage: Gr2Tool <input> <output> [--name <Name>]");
            Console.Error.WriteLine("       Gr2Tool --info <file.gr2>");
            return 2;
        }

        string input = args[0];
        string output = args[1];
        if (!File.Exists(input))
        {
            Console.Error.WriteLine("input not found: " + input);
            return 2;
        }

        // Optional: --name <Name> renames the LSLib "Unnamed" model to Dummy_<Name>
        // and its meshes to <Name>_Mesh, so VisualBank Template/ObjectID can reference
        // the same names vanilla GR2 files use.
        string rename = null;
        if (args.Length == 4)
        {
            if (args[2] != "--name")
            {
                Console.Error.WriteLine("usage: Gr2Tool <input> <output> [--name <Name>]");
                return 2;
            }
            rename = args[3];
        }

        try
        {
            var options = new ExporterOptions
            {
                OutputPath = output,
                InputFormat = GR2Utils.PathExtensionToModelFormat(input),
                OutputFormat = GR2Utils.PathExtensionToModelFormat(output),
            };
            // BG3 defaults: 64-bit, Tag_DOSEE, LSMv3.
            options.LoadGameSettings(Game.BaldursGate3);

            // Even static BG3 items use a dummy skeleton ("Dummy_<Name>" root bone + one
            // bone per mesh) like vanilla/Druid/Moxi GR2; without it the engine crashes
            // when the item is instantiated in the world.
            options.BuildDummySkeleton = true;
            options.FlipUVs = true;
            options.ApplyBasisTransforms = true;
            options.DeduplicateVertices = true;
            options.CompactIndices = true;
            options.RecalculateOBBs = true;
            // Decimated meshes can have zero-area UV triangles; don't fail on them.
            options.IgnoreUVNaN = true;

            var root = GR2Utils.LoadModel(input, options);
            if (rename != null)
            {
                foreach (var model in root.Models ?? new System.Collections.Generic.List<Model>())
                    model.Name = "Dummy_" + rename;
                foreach (var mesh in root.Meshes ?? new System.Collections.Generic.List<Mesh>())
                    mesh.Name = rename + "_Mesh";
            }
            options.Input = root;
            options.InputPath = null;

            new Exporter { Options = options }.Export();
            Console.WriteLine("ok: " + output + " (" + new FileInfo(output).Length + " bytes)");
            return 0;
        }
        catch (Exception e)
        {
            Console.Error.WriteLine("conversion failed: " + e.Message);
            Console.Error.WriteLine(e.StackTrace);
            return 1;
        }
    }
}
