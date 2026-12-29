# Generates a simple placeholder castle as a .glb file (no external tools needed).
# This is ONLY a stand-in to prove the QR -> phone -> AR pipeline works.
# The real model will come from Blender later.
#
# Usage (from the project folder):
#   powershell -ExecutionPolicy Bypass -File tools\make-placeholder-castle.ps1

param(
    [string]$Out = (Join-Path $PSScriptRoot "..\models\castle-placeholder.glb"),
    [double]$Scale = 0.025   # 1:40 scale -> ~1.4 m across, a "tabletop" model
)

$code = @"
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Text;

public class V3 {
    public double X, Y, Z;
    public V3(double x, double y, double z) { X = x; Y = y; Z = z; }
    public static V3 operator -(V3 a, V3 b) { return new V3(a.X - b.X, a.Y - b.Y, a.Z - b.Z); }
    public static V3 Cross(V3 a, V3 b) { return new V3(a.Y*b.Z - a.Z*b.Y, a.Z*b.X - a.X*b.Z, a.X*b.Y - a.Y*b.X); }
    public static double Dot(V3 a, V3 b) { return a.X*b.X + a.Y*b.Y + a.Z*b.Z; }
    public V3 Norm() { double l = Math.Sqrt(X*X + Y*Y + Z*Z); return l == 0 ? this : new V3(X/l, Y/l, Z/l); }
}

public class Part {
    public string Name;
    public double[] Color;
    public double Roughness;
    public List<float> Pos = new List<float>();
    public List<float> Nrm = new List<float>();
    public List<uint> Idx = new List<uint>();
    public Part(string name, double r, double g, double b, double rough) { Name = name; Color = new double[] { r, g, b, 1 }; Roughness = rough; }

    void Vert(V3 p, V3 n) { Pos.Add((float)p.X); Pos.Add((float)p.Y); Pos.Add((float)p.Z); Nrm.Add((float)n.X); Nrm.Add((float)n.Y); Nrm.Add((float)n.Z); }

    // Polygon (convex, planar). Winding is fixed up so the face points along 'outward'.
    public void Poly(V3[] pts, V3 outward) {
        V3 n = V3.Cross(pts[1] - pts[0], pts[2] - pts[0]).Norm();
        if (V3.Dot(n, outward) < 0) { Array.Reverse(pts); n = new V3(-n.X, -n.Y, -n.Z); }
        uint b = (uint)(Pos.Count / 3);
        foreach (var p in pts) Vert(p, n);
        for (int i = 1; i < pts.Length - 1; i++) { Idx.Add(b); Idx.Add(b + (uint)i); Idx.Add(b + (uint)i + 1); }
    }

    // Axis-aligned box from min corner to max corner.
    public void Box(double x0, double y0, double z0, double x1, double y1, double z1) {
        Poly(new[] { new V3(x1,y0,z0), new V3(x1,y1,z0), new V3(x1,y1,z1), new V3(x1,y0,z1) }, new V3(1,0,0));
        Poly(new[] { new V3(x0,y0,z0), new V3(x0,y0,z1), new V3(x0,y1,z1), new V3(x0,y1,z0) }, new V3(-1,0,0));
        Poly(new[] { new V3(x0,y1,z0), new V3(x0,y1,z1), new V3(x1,y1,z1), new V3(x1,y1,z0) }, new V3(0,1,0));
        Poly(new[] { new V3(x0,y0,z0), new V3(x1,y0,z0), new V3(x1,y0,z1), new V3(x0,y0,z1) }, new V3(0,-1,0));
        Poly(new[] { new V3(x0,y0,z1), new V3(x1,y0,z1), new V3(x1,y1,z1), new V3(x0,y1,z1) }, new V3(0,0,1));
        Poly(new[] { new V3(x0,y0,z0), new V3(x0,y1,z0), new V3(x1,y1,z0), new V3(x1,y0,z0) }, new V3(0,0,-1));
    }

    // Centred box helper.
    public void BoxC(double cx, double cz, double y0, double sx, double sz, double h) {
        Box(cx - sx/2, y0, cz - sz/2, cx + sx/2, y0 + h, cz + sz/2);
    }

    // Vertical n-sided prism (towers).
    public void Prism(double cx, double cz, double y0, double y1, double r, int n) {
        var top = new V3[n];
        for (int i = 0; i < n; i++) {
            double a0 = 2*Math.PI*i/n + Math.PI/n, a1 = 2*Math.PI*(i+1)/n + Math.PI/n;
            var p0 = new V3(cx + r*Math.Cos(a0), y0, cz + r*Math.Sin(a0));
            var p1 = new V3(cx + r*Math.Cos(a1), y0, cz + r*Math.Sin(a1));
            double am = (a0 + a1) / 2;
            Poly(new[] { p0, p1, new V3(p1.X, y1, p1.Z), new V3(p0.X, y1, p0.Z) }, new V3(Math.Cos(am), 0, Math.Sin(am)));
            top[i] = new V3(p0.X, y1, p0.Z);
        }
        Poly(top, new V3(0,1,0));
    }

    // Ring of merlons (battlements) around a tower top.
    public void TowerMerlons(double cx, double cz, double y0, double r, int count, double size, double h) {
        for (int i = 0; i < count; i++) {
            double a = 2*Math.PI*i/count;
            BoxC(cx + (r - size/2)*Math.Cos(a), cz + (r - size/2)*Math.Sin(a), y0, size, size, h);
        }
    }

    // Merlons along a straight wall top (x or z direction).
    public void WallMerlons(double xA, double zA, double xB, double zB, double y0, double thick, double size, double gap, double h) {
        double dx = xB - xA, dz = zB - zA, len = Math.Sqrt(dx*dx + dz*dz);
        int count = (int)Math.Floor(len / (size + gap));
        double start = (len - (count*size + (count-1)*gap)) / 2 + size/2;
        for (int i = 0; i < count; i++) {
            double t = (start + i*(size + gap)) / len;
            double cx = xA + dx*t, cz = zA + dz*t;
            bool alongX = Math.Abs(dx) > Math.Abs(dz);
            BoxC(cx, cz, y0, alongX ? size : thick, alongX ? thick : size, h);
        }
    }

    // Square-based pyramid / cone roof.
    public void Cone(double cx, double cz, double y0, double h, double r, int n) {
        var apex = new V3(cx, y0 + h, cz);
        for (int i = 0; i < n; i++) {
            double a0 = 2*Math.PI*i/n + Math.PI/n, a1 = 2*Math.PI*(i+1)/n + Math.PI/n, am = (a0+a1)/2;
            var p0 = new V3(cx + r*Math.Cos(a0), y0, cz + r*Math.Sin(a0));
            var p1 = new V3(cx + r*Math.Cos(a1), y0, cz + r*Math.Sin(a1));
            Poly(new[] { p0, p1, apex }, new V3(Math.Cos(am), r/h, Math.Sin(am)));
        }
    }

    // Pitched (gable) roof running along X.
    public void GableX(double x0, double x1, double zc, double depth, double y0, double h) {
        double za = zc - depth/2, zb = zc + depth/2;
        V3 a = new V3(x0,y0,za), b = new V3(x1,y0,za), c = new V3(x1,y0+h,zc), d = new V3(x0,y0+h,zc);
        V3 e = new V3(x0,y0,zb), f = new V3(x1,y0,zb);
        Poly(new[] { a, b, c, d }, new V3(0, 1, -1));
        Poly(new[] { e, f, c, d }, new V3(0, 1, 1));
        Poly(new[] { a, e, d }, new V3(-1, 0, 0));
        Poly(new[] { b, f, c }, new V3(1, 0, 0));
    }
}

public static class CastleBuilder {
    public static void Build(string outPath, double scale) {
        var stone  = new Part("Stone",      0.66, 0.60, 0.50, 0.95);
        var tower  = new Part("TowerStone", 0.58, 0.53, 0.45, 0.95);
        var roof   = new Part("Roof",       0.22, 0.24, 0.28, 0.80);
        var wood   = new Part("Wood",       0.35, 0.22, 0.12, 0.90);
        var grass  = new Part("Grass",      0.30, 0.48, 0.22, 1.00);
        var water  = new Part("Water",      0.18, 0.33, 0.42, 0.15);

        // --- Ground: island, moat, outer bank (units = metres, real-world-ish) ---
        double isl = 20, moatOut = 24, bank = 28;
        grass.Box(-isl, -1.2, -isl, isl, 0, isl);
        water.Box(-bank, -1.4, -bank, bank, -0.7, bank);
        grass.Box(-bank, -1.4, -bank, bank, -0.2, -moatOut);   // north bank
        grass.Box(-bank, -1.4, moatOut, bank, -0.2, bank);     // south bank
        grass.Box(-bank, -1.4, -moatOut, -moatOut, -0.2, moatOut); // west bank
        grass.Box(moatOut, -1.4, -moatOut, bank, -0.2, moatOut);   // east bank
        wood.Box(-1.8, -0.35, isl - 0.5, 1.8, -0.05, moatOut + 0.5); // bridge

        // --- Curtain walls around a 30 m courtyard ---
        double h = 8, t = 1.6, half = 15, gate = 2.2;
        stone.Box(-half, 0, -half - t/2, half, h, -half + t/2);       // north
        stone.Box(-half - t/2, 0, -half, -half + t/2, h, half);       // west
        stone.Box(half - t/2, 0, -half, half + t/2, h, half);         // east
        stone.Box(-half, 0, half - t/2, -gate, h, half + t/2);        // south-left
        stone.Box(gate, 0, half - t/2, half, h, half + t/2);          // south-right
        stone.WallMerlons(-half, -half, half, -half, h, t, 0.9, 0.8, 0.9);
        stone.WallMerlons(-half, -half, -half, half, h, t, 0.9, 0.8, 0.9);
        stone.WallMerlons(half, -half, half, half, h, t, 0.9, 0.8, 0.9);
        stone.WallMerlons(-half, half, -gate - 3, half, h, t, 0.9, 0.8, 0.9);
        stone.WallMerlons(gate + 3, half, half, half, h, t, 0.9, 0.8, 0.9);

        // --- Corner towers ---
        double tr = 3.6, th = 12.5;
        foreach (var c in new[] { new[]{-half,-half}, new[]{half,-half}, new[]{-half,half}, new[]{half,half} }) {
            tower.Prism(c[0], c[1], 0, th, tr, 8);
            tower.TowerMerlons(c[0], c[1], th, tr, 10, 0.9, 0.9);
        }
        // The tallest (NW) tower gets a roof, like a lookout
        roof.Cone(-half, -half, th + 0.9, 5, tr + 0.3, 8);

        // --- Gatehouse on the south side ---
        double gx = 3.2;
        tower.Prism(-gx - 0.6, half + 0.8, 0, 11, 2.4, 8);
        tower.Prism( gx + 0.6, half + 0.8, 0, 11, 2.4, 8);
        tower.TowerMerlons(-gx - 0.6, half + 0.8, 11, 2.4, 8, 0.8, 0.8);
        tower.TowerMerlons( gx + 0.6, half + 0.8, 11, 2.4, 8, 0.8, 0.8);
        stone.Box(-gx, 4.2, half - t/2 - 0.3, gx, 10, half + t/2 + 1.0);   // block over gate
        stone.WallMerlons(-gx, half + 1.0, gx, half + 1.0, 10, 0.6, 0.8, 0.7, 0.8);
        wood.Box(-gate, 0, half - 0.1, gate, 4.2, half + 0.1);             // gate doors

        // --- Great hall range along the north wall ---
        stone.Box(-10, 0, -half + t/2, 10, 7, -half + t/2 + 7);
        roof.GableX(-10.4, 10.4, -half + t/2 + 3.5, 7.8, 7, 3.5);
        stone.BoxC(6, -half + t/2 + 3.5, 7, 1.2, 1.2, 4.5);              // chimney

        // --- Small domestic range along the east wall ---
        stone.Box(half - t/2 - 5, 0, -6, half - t/2, 5.5, 9);
        roof.Box(half - t/2 - 5.3, 5.5, -6.3, half - t/2 + 0.1, 6.0, 9.3);

        Write(outPath, scale, new[] { stone, tower, roof, wood, grass, water });
    }

    static string F(double v) { return v.ToString("0.######", CultureInfo.InvariantCulture); }

    static void Write(string outPath, double scale, Part[] parts) {
        var bin = new MemoryStream();
        var bw = new BinaryWriter(bin);
        var views = new List<string>(); var accs = new List<string>(); var mats = new List<string>(); var prims = new List<string>();

        foreach (var p in parts) {
            int m = mats.Count;
            mats.Add("{\"name\":\"" + p.Name + "\",\"pbrMetallicRoughness\":{\"baseColorFactor\":[" + F(p.Color[0]) + "," + F(p.Color[1]) + "," + F(p.Color[2]) + ",1],\"metallicFactor\":0,\"roughnessFactor\":" + F(p.Roughness) + "}}");

            double[] mn = { double.MaxValue, double.MaxValue, double.MaxValue }, mx = { double.MinValue, double.MinValue, double.MinValue };
            for (int i = 0; i < p.Pos.Count; i++) { int k = i % 3; mn[k] = Math.Min(mn[k], p.Pos[i]); mx[k] = Math.Max(mx[k], p.Pos[i]); }
            int vcount = p.Pos.Count / 3;

            long off = bin.Position; foreach (var f in p.Pos) bw.Write(f);
            views.Add("{\"buffer\":0,\"byteOffset\":" + off + ",\"byteLength\":" + (bin.Position - off) + ",\"target\":34962}");
            int posAcc = accs.Count;
            accs.Add("{\"bufferView\":" + (views.Count-1) + ",\"componentType\":5126,\"count\":" + vcount + ",\"type\":\"VEC3\",\"min\":[" + F(mn[0]) + "," + F(mn[1]) + "," + F(mn[2]) + "],\"max\":[" + F(mx[0]) + "," + F(mx[1]) + "," + F(mx[2]) + "]}");

            off = bin.Position; foreach (var f in p.Nrm) bw.Write(f);
            views.Add("{\"buffer\":0,\"byteOffset\":" + off + ",\"byteLength\":" + (bin.Position - off) + ",\"target\":34962}");
            int nAcc = accs.Count;
            accs.Add("{\"bufferView\":" + (views.Count-1) + ",\"componentType\":5126,\"count\":" + vcount + ",\"type\":\"VEC3\"}");

            off = bin.Position; foreach (var i in p.Idx) bw.Write(i);
            views.Add("{\"buffer\":0,\"byteOffset\":" + off + ",\"byteLength\":" + (bin.Position - off) + ",\"target\":34963}");
            int iAcc = accs.Count;
            accs.Add("{\"bufferView\":" + (views.Count-1) + ",\"componentType\":5125,\"count\":" + p.Idx.Count + ",\"type\":\"SCALAR\"}");

            prims.Add("{\"attributes\":{\"POSITION\":" + posAcc + ",\"NORMAL\":" + nAcc + "},\"indices\":" + iAcc + ",\"material\":" + m + "}");
        }
        while (bin.Length % 4 != 0) bw.Write((byte)0);
        byte[] binBytes = bin.ToArray();

        string s = F(scale);
        string json = "{\"asset\":{\"version\":\"2.0\",\"generator\":\"Bagot's Castle placeholder generator\"},"
            + "\"scene\":0,\"scenes\":[{\"nodes\":[0]}],"
            + "\"nodes\":[{\"name\":\"CastlePlaceholder\",\"mesh\":0,\"scale\":[" + s + "," + s + "," + s + "]}],"
            + "\"meshes\":[{\"name\":\"Castle\",\"primitives\":[" + string.Join(",", prims) + "]}],"
            + "\"materials\":[" + string.Join(",", mats) + "],"
            + "\"accessors\":[" + string.Join(",", accs) + "],"
            + "\"bufferViews\":[" + string.Join(",", views) + "],"
            + "\"buffers\":[{\"byteLength\":" + binBytes.Length + "}]}";
        byte[] jsonBytes = Encoding.UTF8.GetBytes(json);
        int jsonPad = (4 - jsonBytes.Length % 4) % 4;

        Directory.CreateDirectory(Path.GetDirectoryName(Path.GetFullPath(outPath)));
        using (var fs = File.Create(outPath))
        using (var w = new BinaryWriter(fs)) {
            int total = 12 + 8 + jsonBytes.Length + jsonPad + 8 + binBytes.Length;
            w.Write(0x46546C67u); w.Write(2u); w.Write((uint)total);
            w.Write((uint)(jsonBytes.Length + jsonPad)); w.Write(0x4E4F534Au);
            w.Write(jsonBytes); for (int i = 0; i < jsonPad; i++) w.Write((byte)0x20);
            w.Write((uint)binBytes.Length); w.Write(0x004E4942u);
            w.Write(binBytes);
        }
    }
}
"@

$ErrorActionPreference = 'Stop'
Add-Type -TypeDefinition $code -Language CSharp
$full = [System.IO.Path]::GetFullPath($Out)
[CastleBuilder]::Build($full, $Scale)
$size = (Get-Item $full).Length
Write-Host ("Wrote {0} ({1:N0} KB)" -f $full, ($size / 1KB))
