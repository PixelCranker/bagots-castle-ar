"""
Builds the Bagot's Castle tower house (version 1) in Blender and exports it for phones.

Run (Blender does not need to be opened):
    blender --background --python tools/build_tower.py

Outputs:
    models/bagots-tower-v1-tabletop.glb   1:40 scale, for the QR-code demo
    models/bagots-tower-v1-fullsize.glb   real size, for later on-site AR
    build/bagots-tower-v1.blend           editable Blender file (regenerated each run)

Every number below comes from docs/reconstruction-notes.md, which says whether it is
EVIDENCE or an ASSUMPTION. Change a number here, re-run, and the model updates.
"""

import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
MODELS = os.path.join(ROOT, "models")
BUILD = os.path.join(ROOT, "build")
TEX = os.path.join(BUILD, "textures")
os.makedirs(MODELS, exist_ok=True)
os.makedirs(TEX, exist_ok=True)

# ---------------------------------------------------------------------------
# DIMENSIONS (metres). x = east(+)/west(-), y = north(+)/south(-), z = up.
# ---------------------------------------------------------------------------
HX = 15.8 / 2        # half external width E-W   (12.8 internal + 2 x 1.5 walls)   EVIDENCE
HY = 19.1 / 2        # half external length N-S  (16.1 internal + 2 x 1.5 walls)   EVIDENCE
STOREY = 3.6         # storey height                                               ASSUMPTION
STOREYS = 4          # "about four storeys high" - site interpretation board        EVIDENCE
WALL_TOP = STOREY * STOREYS          # 14.4 m: roof / wall-walk level
CORBEL_PROJ = 0.25   # parapet oversails the wall on corbels                         ASSUMPTION
PARAPET_T = 0.6      # parapet thickness
PARAPET_H = 1.0      # breastwork height above the wall walk
MERLON_H = 0.9
MERLON_W = 0.9
CRENEL_W = 0.6

TURRET_R = 2.25                      # stair turret radius (4.5 m across)            ASSUMPTION (size)
TURRET_Y = HY - 5.8                  # where the cross wall meets the west wall      EVIDENCE (map)
TURRET_TOP = 18.8                    # rises above the parapet                        ASSUMPTION (board drawing)
TURRET_CAP_H = 3.0

FB_X0, FB_X1 = HX, HX + 4.0          # forebuilding on the east side                  ASSUMPTION (board: entry from east)
FB_Y0, FB_Y1 = -4.5, 0.5
FB_TOP = 7.4

DITCH_X0, DITCH_X1 = 18.0, 24.0      # ditch east of the tower, crossed by a bridge   ASSUMPTION (position)
DITCH_DEPTH = 2.4
GROUND = (-20.0, 28.0, -22.0, 22.0)  # diorama base extent (x0, x1, y0, y1)

TABLETOP_SCALE = 1 / 40

# ---------------------------------------------------------------------------
# Scene reset
# ---------------------------------------------------------------------------
for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob, do_unlink=True)
for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.images):
    for block in list(coll):
        coll.remove(block)

# ---------------------------------------------------------------------------
# Procedural textures (tileable), generated with numpy and saved as PNG
# ---------------------------------------------------------------------------
RNG = np.random.default_rng(1390)


def periodic_noise(n, cells):
    g = RNG.random((cells, cells))
    x = np.arange(n) * cells / n
    i0 = np.floor(x).astype(int)
    f = x - i0
    f = f * f * (3 - 2 * f)
    i1 = (i0 + 1) % cells
    rows = g[i0] * (1 - f)[:, None] + g[i1] * f[:, None]
    return rows[:, i0] * (1 - f)[None, :] + rows[:, i1] * f[None, :]


def fbm(n, octaves=((4, 0.5), (16, 0.3), (64, 0.2))):
    return sum(w * periodic_noise(n, c) for c, w in octaves)


def stone_texture(n=1024, tile=2.4, course=0.3):
    """Coursed red/grey sandstone ashlar like the surviving walls."""
    ppm = n / tile
    rows = int(round(tile / course))
    # Uneven course heights (like the ruins), summing exactly to the tile height
    hts = RNG.uniform(0.75, 1.3, rows)
    edges = np.round(np.concatenate([[0], np.cumsum(hts)]) / hts.sum() * n).astype(int)
    mortar = 6.0
    palette = np.array([
        [0.55, 0.50, 0.43],   # grey-buff (most common in the photos)
        [0.50, 0.47, 0.41],   # grey-green
        [0.58, 0.46, 0.39],   # pinkish buff
        [0.54, 0.38, 0.31],   # red sandstone
        [0.62, 0.56, 0.47],   # pale buff
    ])
    weights = np.array([0.34, 0.2, 0.2, 0.12, 0.14])
    color = np.zeros((n, n, 3))
    height = np.zeros((n, n))
    xs = np.arange(n)
    for r in range(rows):
        y0, y1 = edges[r], edges[r + 1]
        rh = y1 - y0
        ry = np.arange(rh)
        dy = np.minimum(ry, rh - 1 - ry).astype(float)
        start = RNG.integers(0, n)
        cuts = [start]
        pos = float(start)
        while True:
            step = RNG.uniform(0.45, 1.05) * ppm
            if pos + step > start + n - 0.35 * ppm:
                break
            pos += step
            cuts.append(pos)
        cuts = np.sort(np.array(cuts) % n)
        idx = (np.searchsorted(cuts, xs, side="right") - 1) % len(cuts)
        dx = np.min(np.abs(((xs[:, None] - cuts[None, :]) + n / 2) % n - n / 2), axis=1)
        dist = np.minimum(dx[None, :], dy[:, None])
        cols = palette[RNG.choice(len(palette), size=len(cuts), p=weights)]
        cols = cols * RNG.uniform(0.9, 1.07, (len(cuts), 1))
        color[y0:y1] = cols[idx][None, :, :]
        # worn, rounded arrises: height rises gently away from the joint
        h = np.where(dist < mortar / 2, 0.0, 0.45 + 0.55 * np.clip((dist - mortar / 2) / 22, 0, 1) ** 0.6)
        height[y0:y1] = h
    big = fbm(n, ((2, 0.5), (6, 0.5)))                       # large weathering stains
    mid = fbm(n)                                              # blotches within stones
    grit = fbm(n, ((128, 0.4), (256, 0.3), (512, 0.3)))       # fine grain
    lichen = np.clip((fbm(n, ((8, 0.5), (32, 0.5))) - 0.62) * 4, 0, 1)
    is_mortar = height == 0
    color *= (0.82 + 0.3 * mid)[..., None]
    color *= (0.88 + 0.22 * big)[..., None]
    color *= (0.86 + 0.28 * grit)[..., None]
    color = color * (1 - 0.35 * lichen[..., None]) + np.array([0.40, 0.42, 0.32]) * 0.35 * lichen[..., None]
    color[is_mortar] = np.array([0.36, 0.34, 0.30]) * (0.8 + 0.4 * grit[is_mortar])[:, None]
    color *= (0.72 + 0.28 * np.clip(height / 0.8, 0, 1))[..., None]   # shadowed joints and edges
    height = height * (0.85 + 0.3 * grit) + 0.08 * mid
    return np.clip(color, 0, 1), height


def simple_texture(n, base, var, octaves=((4, 0.5), (16, 0.3), (64, 0.2)), stripes=None):
    noise = fbm(n, octaves)
    col = np.array(base)[None, None, :] * (1 - var / 2 + var * noise)[..., None]
    if stripes:  # (period_px, darkness) vertical seams/planks
        period, dark = stripes
        xs = np.arange(n)
        seam = ((xs % period) < 3).astype(float)
        col *= (1 - dark * seam)[None, :, None]
    return np.clip(col, 0, 1)


def normal_from_height(h, strength):
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * strength
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * strength
    nrm = np.dstack([-dx, -dy, np.ones_like(h)])
    nrm /= np.linalg.norm(nrm, axis=2, keepdims=True)
    return nrm * 0.5 + 0.5


def save_image(name, rgb, noncolor=False):
    n = rgb.shape[0]
    img = bpy.data.images.new(name, n, n, alpha=False)
    if noncolor:
        img.colorspace_settings.name = "Non-Color"
    rgba = np.concatenate([rgb, np.ones((n, n, 1))], axis=2).astype(np.float32)
    img.pixels.foreach_set(rgba.ravel())
    img.filepath_raw = os.path.join(TEX, name + ".png")
    img.file_format = "PNG"
    img.save()
    return img


print("Generating textures...")
stone_rgb, stone_h = stone_texture()
IMG = {
    "stone": save_image("stone_color", stone_rgb),
    "stone_n": save_image("stone_normal", normal_from_height(stone_h, 6.0), noncolor=True),
    "lead": save_image("lead_color", simple_texture(512, (0.30, 0.32, 0.34), 0.25, stripes=(128, 0.3))),
    "grass": save_image("grass_color", simple_texture(512, (0.30, 0.45, 0.19), 0.45, ((4, 0.4), (32, 0.3), (128, 0.3)))),
    "earth": save_image("earth_color", simple_texture(512, (0.38, 0.29, 0.20), 0.4, ((8, 0.4), (64, 0.3), (256, 0.3)))),
    "gravel": save_image("gravel_color", simple_texture(512, (0.58, 0.53, 0.47), 0.5, ((16, 0.3), (128, 0.3), (256, 0.4)))),
    "wood": save_image("wood_color", simple_texture(512, (0.36, 0.24, 0.15), 0.35, ((2, 0.3), (8, 0.3), (128, 0.4)), stripes=(85, 0.45))),
}

# ---------------------------------------------------------------------------
# Materials
# ---------------------------------------------------------------------------


def material(name, img=None, normal=None, color=(1, 1, 1), rough=0.9, nstrength=0.8):
    m = bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    nt = m.node_tree
    bsdf = next((nd for nd in nt.nodes if nd.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        nt.nodes.clear()
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        nt.links.new(bsdf.outputs[0], out.inputs[0])
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Roughness"].default_value = rough
    if "Metallic" in bsdf.inputs:
        bsdf.inputs["Metallic"].default_value = 0.0
    if img is not None:
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = img
        nt.links.new(t.outputs["Color"], bsdf.inputs["Base Color"])
    if normal is not None:
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = normal
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = nstrength
        nt.links.new(t.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    return m


MAT = {
    "stone": material("Sandstone", IMG["stone"], IMG["stone_n"], rough=0.92),
    "lead": material("Lead", IMG["lead"], rough=0.55),
    "grass": material("Grass", IMG["grass"], rough=1.0),
    "earth": material("Earth", IMG["earth"], rough=1.0),
    "gravel": material("Gravel", IMG["gravel"], rough=1.0),
    "wood": material("Oak", IMG["wood"], rough=0.85),
    "dark": material("WindowOpening", color=(0.035, 0.035, 0.04), rough=1.0),
}

# ---------------------------------------------------------------------------
# Geometry helpers
# ---------------------------------------------------------------------------


class Acc:
    """Accumulates solids into one bmesh."""

    def __init__(self):
        self.bm = bmesh.new()

    def box(self, x0, y0, z0, x1, y1, z1):
        c = Vector(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
        m = Matrix.Translation(c) @ Matrix.Diagonal((abs(x1 - x0), abs(y1 - y0), abs(z1 - z0), 1.0))
        bmesh.ops.create_cube(self.bm, size=1.0, matrix=m)

    def cylinder(self, cx, cy, z0, z1, r, seg=40, r_top=None):
        m = Matrix.Translation((cx, cy, (z0 + z1) / 2))
        bmesh.ops.create_cone(self.bm, cap_ends=True, cap_tris=False, segments=seg,
                              radius1=r, radius2=r if r_top is None else r_top,
                              depth=z1 - z0, matrix=m)

    def prism(self, prof, y0, y1, M):
        """Extrude a 2D profile (x, z) between local y0..y1, transformed by M."""
        bm = self.bm
        front = [bm.verts.new(M @ Vector((x, y0, z))) for x, z in prof]
        back = [bm.verts.new(M @ Vector((x, y1, z))) for x, z in prof]
        bm.faces.new(front)
        bm.faces.new(list(reversed(back)))
        n = len(prof)
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new([front[i], front[j], back[j], back[i]])

    def to_object(self, name, mats):
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces)
        me = bpy.data.meshes.new(name)
        self.bm.to_mesh(me)
        self.bm.free()
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        for m in mats:
            me.materials.append(m)
        return ob


def frame(origin, tangent, inward):
    t, i = Vector(tangent), Vector(inward)
    return Matrix(((t.x, i.x, 0, origin[0]),
                   (t.y, i.y, 0, origin[1]),
                   (0, 0, 1, origin[2]),
                   (0, 0, 0, 1)))


def facade(face, s, z):
    """Frame on a main-tower facade. s = position along the facade (x for S/N, y for W/E)."""
    return {
        "S": frame((s, -HY, z), (1, 0, 0), (0, 1, 0)),
        "N": frame((s, HY, z), (-1, 0, 0), (0, -1, 0)),
        "W": frame((-HX, s, z), (0, -1, 0), (1, 0, 0)),
        "E": frame((HX, s, z), (0, 1, 0), (-1, 0, 0)),
    }[face]


def rect_profile(w, h):
    return [(-w / 2, 0), (w / 2, 0), (w / 2, h), (-w / 2, h)]


def pointed_profile(w, h, steps=8):
    """Equilateral pointed (Gothic) arch, total height h."""
    hs = h - w * math.sin(math.radians(60))
    pts = [(-w / 2, 0), (w / 2, 0), (w / 2, hs)]
    for k in range(1, steps + 1):                       # right arc, centred on left springer
        a = math.radians(60 * k / steps)
        pts.append((-w / 2 + w * math.cos(a), hs + w * math.sin(a)))
    for k in range(1, steps):                           # left arc, centred on right springer
        a = math.radians(120 + 60 * k / steps)
        pts.append((w / 2 + w * math.cos(a), hs + w * math.sin(a)))
    pts.append((-w / 2, hs))
    return pts


def merlons(acc, x0, y0, x1, y1, z0):
    """Merlons along an axis-aligned rectangle edge (x0,y0)-(x1,y1) given as the merlon footprint strip."""
    along_x = abs(x1 - x0) > abs(y1 - y0)
    length = abs(x1 - x0) if along_x else abs(y1 - y0)
    count = max(1, int((length + CRENEL_W) // (MERLON_W + CRENEL_W)))
    gap = (length - count * MERLON_W) / max(1, count - 1) if count > 1 else 0
    for k in range(count):
        a = k * (MERLON_W + gap)
        if along_x:
            xa = min(x0, x1) + a
            acc.box(xa, min(y0, y1), z0, xa + MERLON_W, max(y0, y1), z0 + MERLON_H)
        else:
            ya = min(y0, y1) + a
            acc.box(min(x0, x1), ya, z0, max(x0, x1), ya + MERLON_W, z0 + MERLON_H)


# ---------------------------------------------------------------------------
# STONE: tower, turret, forebuilding, stair, chimney
# ---------------------------------------------------------------------------
print("Building masonry...")
st = Acc()
OX, OY = HX + CORBEL_PROJ, HY + CORBEL_PROJ

# Main tower body (sunk slightly into the ground)
st.box(-HX, -HY, -0.4, HX, HY, WALL_TOP - 0.4)
# Plinth (two steps)
st.box(-HX - 0.25, -HY - 0.25, -0.4, HX + 0.25, HY + 0.25, 0.5)
st.box(-HX - 0.12, -HY - 0.12, 0.5, HX + 0.12, HY + 0.12, 0.7)
# String courses marking the floor levels
for k in range(1, STOREYS):
    z = k * STOREY
    st.box(-HX - 0.08, -HY - 0.08, z, HX + 0.08, HY + 0.08, z + 0.15)
# Corbels and corbel course carrying the oversailing parapet
zc = WALL_TOP - 0.4
st.box(-OX, -OY, zc, OX, OY, WALL_TOP)
spacing = 0.9
for along, half, other in ((0, HX, HY), (1, HY, HX)):
    count = int((2 * half) // spacing)
    for k in range(count + 1):
        p = -half + k * (2 * half) / count
        for side in (-1, 1):
            if along == 0:
                y_in, y_out = sorted((side * other, side * (other + CORBEL_PROJ)))
                st.box(p - 0.17, y_in, zc - 0.5, p + 0.17, y_out, zc)
            else:
                x_in, x_out = sorted((side * other, side * (other + CORBEL_PROJ)))
                st.box(x_in, p - 0.17, zc - 0.5, x_out, p + 0.17, zc)
# Parapet breastwork + merlons
zp0, zp1 = WALL_TOP, WALL_TOP + PARAPET_H
st.box(-OX, -OY, zp0, OX, -OY + PARAPET_T, zp1)            # south
st.box(-OX, OY - PARAPET_T, zp0, OX, OY, zp1)              # north
st.box(-OX, -OY, zp0, -OX + PARAPET_T, OY, zp1)            # west
st.box(OX - PARAPET_T, -OY, zp0, OX, OY, zp1)              # east
merlons(st, -OX, -OY, OX, -OY + PARAPET_T, zp1)
merlons(st, -OX, OY - PARAPET_T, OX, OY, zp1)
merlons(st, -OX, -OY + PARAPET_T, -OX + PARAPET_T, OY - PARAPET_T, zp1)
merlons(st, OX - PARAPET_T, -OY + PARAPET_T, OX, OY - PARAPET_T, zp1)

# Stair turret on the west wall
TX = -HX
st.cylinder(TX, TURRET_Y, -0.4, TURRET_TOP, TURRET_R)
st.cylinder(TX, TURRET_Y, -0.4, 0.5, TURRET_R + 0.25)
st.cylinder(TX, TURRET_Y, 0.5, 0.7, TURRET_R + 0.12)
for k in range(1, STOREYS):
    st.cylinder(TX, TURRET_Y, k * STOREY, k * STOREY + 0.15, TURRET_R + 0.08)
st.cylinder(TX, TURRET_Y, TURRET_TOP - 0.5, TURRET_TOP, TURRET_R + 0.2)

# Forebuilding (entrance block) on the east side
st.box(FB_X0 - 0.5, FB_Y0, -0.4, FB_X1, FB_Y1, FB_TOP)
st.box(FB_X0, FB_Y0 - 0.25, -0.4, FB_X1 + 0.25, FB_Y1 + 0.25, 0.5)
st.box(FB_X0, FB_Y0 - 0.12, 0.5, FB_X1 + 0.12, FB_Y1 + 0.12, 0.7)
st.box(FB_X0, FB_Y0 - 0.08, STOREY, FB_X1 + 0.08, FB_Y1 + 0.08, STOREY + 0.15)
fbt = 0.45
st.box(FB_X1 - fbt, FB_Y0, FB_TOP, FB_X1, FB_Y1, FB_TOP + 0.5)
st.box(FB_X0, FB_Y0, FB_TOP, FB_X1, FB_Y0 + fbt, FB_TOP + 0.5)
st.box(FB_X0, FB_Y1 - fbt, FB_TOP, FB_X1, FB_Y1, FB_TOP + 0.5)
merlons(st, FB_X1 - fbt, FB_Y0, FB_X1, FB_Y1, FB_TOP + 0.5)
merlons(st, FB_X0, FB_Y0, FB_X1 - fbt, FB_Y0 + fbt, FB_TOP + 0.5)
merlons(st, FB_X0, FB_Y1 - fbt, FB_X1 - fbt, FB_Y1, FB_TOP + 0.5)

# External stone stair up to the first-floor door (as in the board's drawing)
SX0, SX1 = FB_X1, FB_X1 + 1.2
LAND_Y0, LAND_Y1 = -1.6, 0.3
st.box(SX0 - 0.1, LAND_Y0, -0.4, SX1, LAND_Y1, STOREY)
risers = 15
rise, tread = STOREY / risers, 0.3
for i in range(1, risers):
    st.box(SX0 - 0.1, LAND_Y0 - tread * i, -0.4, SX1, LAND_Y0 - tread * (i - 1), STOREY - rise * i)

# Chimney stack on the north wall
st.box(1.0, HY - 1.3, WALL_TOP - 1.0, 2.2, HY - 0.4, WALL_TOP + 3.6)
st.box(0.85, HY - 1.45, WALL_TOP + 3.6, 2.35, HY - 0.25, WALL_TOP + 3.85)

stone = st.to_object("Masonry", [MAT["stone"]])

# ---------------------------------------------------------------------------
# CUTTERS: windows (dark) and doors (oak)
# ---------------------------------------------------------------------------
win = Acc()
SLIT = rect_profile(0.2, 1.1)
WINDOWS = [
    # (facade, position, sill height, profile)
    *[(f, s, 1.3, SLIT) for f, s in (("S", -4), ("S", 0), ("S", 4), ("N", -4), ("N", 4),
                                      ("W", -6), ("W", -1.5), ("E", 5.5))],
    *[(f, s, 4.5, pointed_profile(0.9, 2.1)) for f, s in (("S", -3.5), ("S", 3.5), ("N", -3), ("N", 3),
                                                           ("W", -6), ("W", -1.5), ("E", 5.5))],
    *[(f, s, 8.1, pointed_profile(0.8, 1.8)) for f, s in (("S", -4), ("S", 0), ("S", 4), ("N", -3.5),
                                                           ("W", -5), ("E", -2), ("E", 5.5))],
    *[(f, s, 11.6, pointed_profile(0.6, 1.3)) for f, s in (("S", -3.5), ("S", 3.5), ("N", -3), ("N", 3.5),
                                                            ("W", -5.5), ("W", -1), ("E", -2), ("E", 4))],
]
for f, s, z, prof in WINDOWS:
    win.prism(prof, -0.4, 0.55, facade(f, s, z))

# Stair-light slits spiralling up the turret (angle 0 = due west)
for ang, z in ((-35, 2.2), (25, 5.6), (-20, 9.0), (35, 12.4), (0, 15.9)):
    a = math.radians(180 + ang)
    d = Vector((math.cos(a), math.sin(a), 0))
    o = (TX + d.x * TURRET_R, TURRET_Y + d.y * TURRET_R, z)
    win.prism(rect_profile(0.18, 0.9), -0.4, 0.5, frame(o, (-d.y, d.x, 0), (-d.x, -d.y, 0)))

# Forebuilding windows
win.prism(SLIT, -0.4, 0.5, frame((FB_X1, -3.0, 1.3), (0, 1, 0), (-1, 0, 0)))
win.prism(pointed_profile(0.6, 1.4), -0.4, 0.5, frame((FB_X1, -3.0, 4.6), (0, 1, 0), (-1, 0, 0)))
win.prism(SLIT, -0.4, 0.5, frame((FB_X0 + 2.0, FB_Y0, 1.3), (1, 0, 0), (0, 1, 0)))
win.prism(pointed_profile(0.6, 1.4), -0.4, 0.5, frame((FB_X0 + 2.0, FB_Y1, 4.6), (-1, 0, 0), (0, -1, 0)))
windows = win.to_object("WindowCutters", [MAT["dark"]])

door = Acc()
door.prism(pointed_profile(1.1, 2.3), -0.4, 0.35, frame((FB_X1, -0.65, STOREY), (0, 1, 0), (-1, 0, 0)))
doors = door.to_object("DoorCutters", [MAT["wood"]])

for cutter in (windows, doors):
    mod = stone.modifiers.new(cutter.name, "BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.solver = "EXACT"
    mod.object = cutter
    mod.use_self = True
    mod.use_hole_tolerant = True
    if hasattr(mod, "material_mode"):
        mod.material_mode = "TRANSFER"

# ---------------------------------------------------------------------------
# ROOFS
# ---------------------------------------------------------------------------
rf = Acc()
rin = PARAPET_T - CORBEL_PROJ
rf.box(-HX + rin, -HY + rin, WALL_TOP - 0.05, HX - rin, HY - rin, WALL_TOP + 0.05)
rf.box(FB_X0, FB_Y0 + fbt, FB_TOP - 0.05, FB_X1 - fbt, FB_Y1 - fbt, FB_TOP + 0.05)
rf.cylinder(TX, TURRET_Y, TURRET_TOP, TURRET_TOP + TURRET_CAP_H, TURRET_R + 0.3, r_top=0.0)
roofs = rf.to_object("Roofs", [MAT["lead"]])

# ---------------------------------------------------------------------------
# GROUND: grassed platform, ditch, bridge, path
# ---------------------------------------------------------------------------
print("Building ground...")
g = Acc()
gx0, gx1, gy0, gy1 = GROUND
g.box(gx0, gy0, -3.4, gx1, gy1, 0.0)
ground = g.to_object("Ground", [MAT["grass"], MAT["earth"]])

dc = Acc()
slope = 1.6
dc.prism([(DITCH_X0, 0.5), (DITCH_X1, 0.5), (DITCH_X1 - slope, -DITCH_DEPTH), (DITCH_X0 + slope, -DITCH_DEPTH)],
         gy0 - 1, gy1 + 1, Matrix.Identity(4))
ditch_cut = dc.to_object("DitchCutter", [MAT["grass"]])
mod = ground.modifiers.new("Ditch", "BOOLEAN")
mod.operation = "DIFFERENCE"
mod.solver = "EXACT"
mod.object = ditch_cut

BR_Y0, BR_Y1 = -6.7, -4.7
w = Acc()
w.box(DITCH_X0 - 0.6, BR_Y0, -0.02, DITCH_X1 + 0.6, BR_Y1, 0.2)                 # bridge deck
for x in (DITCH_X0 + 0.2, DITCH_X1 - 0.2):                                    # posts
    for y in (BR_Y0 + 0.1, BR_Y1 - 0.1):
        w.box(x - 0.12, y - 0.12, 0.0, x + 0.12, y + 0.12, 1.3)
bridge = w.to_object("Bridge", [MAT["wood"]])

p = Acc()
p.box(SX0 - 0.2, LAND_Y0 - tread * risers - 0.6, -0.02, DITCH_X0 - 0.6, BR_Y1 + 0.2, 0.03)
p.box(SX0 - 0.2, BR_Y0, -0.02, DITCH_X0 - 0.4, BR_Y1, 0.03)
path = p.to_object("Path", [MAT["gravel"]])

# ---------------------------------------------------------------------------
# Apply modifiers, assign materials/UVs
# ---------------------------------------------------------------------------
print("Applying booleans...")
dg = bpy.context.evaluated_depsgraph_get()
for ob in (stone, ground):
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    ob.modifiers.clear()
    old = ob.data
    ob.data = me
    bpy.data.meshes.remove(old)
for ob in (windows, doors, ditch_cut):
    bpy.data.objects.remove(ob, do_unlink=True)

# Ground: grass on top and ditch slopes, earth on the cut sides
for f in ground.data.polygons:
    f.material_index = 0 if f.normal.z > 0.3 else 1


def assign_uvs(ob, tile=2.4):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    uv = bm.loops.layers.uv.verify()
    tc = Vector((TX, TURRET_Y))
    for f in bm.faces:
        n = f.normal
        c = f.calc_center_median()
        rad = Vector((c.x, c.y)) - tc
        on_turret = (abs(n.z) < 0.5 and rad.length > 0.1 and abs(rad.length - TURRET_R) < 0.45
                     and Vector((n.x, n.y)).normalized().dot(rad.normalized()) > 0.85)
        ax = max(range(3), key=lambda i: abs(n[i]))
        for loop in f.loops:
            co = loop.vert.co
            if on_turret:
                d = Vector((co.x, co.y)) - tc
                u = math.atan2(d.y, -d.x) * TURRET_R
                v = co.z
            elif ax == 2:
                u, v = co.x, co.y
            elif ax == 0:
                u, v = co.y, co.z
            else:
                u, v = co.x, co.z
            loop[uv].uv = (u / tile, v / tile)
    bm.to_mesh(ob.data)
    bm.free()


for ob, tile in ((stone, 2.4), (roofs, 2.4), (ground, 4.0), (bridge, 2.4), (path, 3.0)):
    assign_uvs(ob, tile)
    for poly in ob.data.polygons:
        poly.use_smooth = False

# ---------------------------------------------------------------------------
# Export
# ---------------------------------------------------------------------------
root = bpy.data.objects.new("BagotsTower_v1", None)
bpy.context.scene.collection.objects.link(root)
parts = [stone, roofs, ground, bridge, path]
for ob in parts:
    ob.parent = root

tris = sum(sum(len(p.vertices) - 2 for p in ob.data.polygons) for ob in parts)
print(f"Triangles: {tris:,}")


def export(path, scale):
    root.scale = (scale, scale, scale)
    bpy.context.view_layer.update()
    kwargs = dict(filepath=path, export_format="GLB", use_selection=False, export_apply=True, export_yup=True)
    try:
        bpy.ops.export_scene.gltf(**kwargs, export_image_format="JPEG", export_jpeg_quality=88)
    except TypeError:
        bpy.ops.export_scene.gltf(**kwargs)
    print(f"Exported {path} ({os.path.getsize(path) / 1024:,.0f} KB)")


export(os.path.join(MODELS, "bagots-tower-v1-tabletop.glb"), TABLETOP_SCALE)
export(os.path.join(MODELS, "bagots-tower-v1-fullsize.glb"), 1.0)
root.scale = (1, 1, 1)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BUILD, "bagots-tower-v1.blend"))
print("Done.")
