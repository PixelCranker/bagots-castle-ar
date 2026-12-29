"""
Builds the Bagot's Castle tower house in Blender and exports it for phones.

Run (Blender does not need to be opened):
    blender --background --python tools/build_tower.py

Outputs (N = VERSION below):
    models/bagots-tower-vN-tabletop.glb   1:40 scale, for the QR-code demo
    models/bagots-tower-vN-fullsize.glb   real size, for later on-site AR
    build/bagots-tower-vN.blend           editable Blender file (regenerated each run)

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
VERSION = 3
STOREYS = 3          # board says "about four storeys": read as 3 floors + the roof level  ASSUMPTION
STOREY = 4.8         # 3 x 4.8 m keeps the same 14.4 m wall height as 4 x 3.6 m          ASSUMPTION
WALL_TOP = STOREY * STOREYS          # 14.4 m: roof / wall-walk level
CORBEL_PROJ = 0.45   # parapet oversails the wall on an arched corbel table          DRAWING / ASSUMPTION
PARAPET_T = 0.6      # parapet thickness
PARAPET_H = 1.0      # breastwork height above the wall walk
MERLON_H = 0.9
MERLON_W = 0.9
CRENEL_W = 0.6

TURRET_R = 2.25                      # stair turret radius (4.5 m across)            ASSUMPTION (size)
TURRET_Y = HY - 5.8                  # where the cross wall meets the west wall      EVIDENCE (map)
TURRET_TOP = 18.8                    # rises above the parapet                        ASSUMPTION (board drawing)
TURRET_CAP_H = 3.0

DOOR_Y = 0.0                         # ground-floor door, centred on the east wall     EVIDENCE (board: entered from east)
DOOR_W, DOOR_H = 1.4, 2.8
BRIDGE_LEN, BRIDGE_W = 4.5, 1.8      # lowered drawbridge, chains to above the door    ASSUMPTION (board drawing)

CHIMNEY_X0, CHIMNEY_X1 = -1.3, 1.3   # centred projection on the south wall (chimney   ASSUMPTION (board drawing)
CHIMNEY_PROJ = 1.0                   #   breast or garderobe chute), stopping below the top
CHIMNEY_TOP = 11.0                   #   with a sloping top up to CHIMNEY_TOP + 1.2

FLAG_POLE_H = 5.0                    # flag on the north-east corner of the roof       ASSUMPTION (board drawing)
FLAG_L, FLAG_H = 2.4, 1.5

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
    "wood": save_image("wood_color", simple_texture(512, (0.36, 0.24, 0.15), 0.35, ((2, 0.3), (8, 0.3), (128, 0.4)), stripes=(85, 0.45))),
}


def flag_texture(n=256):
    """Placeholder banner: cream cloth with a red cross (swap for Bagot's arms if known)."""
    col = simple_texture(n, (0.90, 0.86, 0.76), 0.15, ((4, 0.5), (32, 0.5)))
    xs = np.arange(n)
    bar = 0.1 * n
    vert = np.abs(xs - n * 0.36) < bar / 2          # cross set towards the pole (hoist)
    horiz = np.abs(xs - n * 0.5) < bar / 2 * 1.4
    mask = vert[None, :] | horiz[:, None]
    col[mask] = np.array([0.62, 0.08, 0.08])
    return col


IMG["flag"] = save_image("flag_color", flag_texture())

# Limewash: a thin off-white coat; the coursing still shows faintly through, with weathering
cream = np.array([0.86, 0.83, 0.76])
dirt = fbm(stone_rgb.shape[0], ((2, 0.5), (8, 0.3), (64, 0.2)))
lime_rgb = (stone_rgb * 0.22 + cream * 0.78) * (0.88 + 0.14 * dirt)[..., None]
IMG["lime"] = save_image("limewash_color", np.clip(lime_rgb, 0, 1))
IMG["lime_n"] = save_image("limewash_normal", normal_from_height(stone_h, 2.5), noncolor=True)

# ---------------------------------------------------------------------------
# Materials
# ---------------------------------------------------------------------------


def material(name, img=None, normal=None, color=(1, 1, 1), rough=0.9, nstrength=0.8, metal=0.0):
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
        bsdf.inputs["Metallic"].default_value = metal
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
    "lime": material("Limewash", IMG["lime"], IMG["lime_n"], rough=0.95),
    "lead": material("Lead", IMG["lead"], rough=0.55),
    "wood": material("Oak", IMG["wood"], rough=0.85),
    "iron": material("Iron", color=(0.10, 0.10, 0.11), rough=0.6, metal=0.7),
    "flag": material("FlagCloth", IMG["flag"], rough=0.95),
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


def round_arch_profile(w, h, steps=10):
    """Round-headed arch of clear width w and total height h."""
    hs = max(0.0, h - w / 2)
    pts = [(-w / 2, 0), (w / 2, 0), (w / 2, hs)]
    for k in range(1, steps):
        a = math.pi * k / steps
        pts.append((w / 2 * math.cos(a), hs + w / 2 * math.sin(a)))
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




def solid(acc, verts, faces):
    vs = [acc.bm.verts.new(Vector(v)) for v in verts]
    for f in faces:
        acc.bm.faces.new([vs[i] for i in f])


def rod(acc, p0, p1, r, seg=8):
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    rot = d.to_track_quat("Z", "Y").to_matrix().to_4x4()
    m = Matrix.Translation((p0 + p1) / 2) @ rot
    bmesh.ops.create_cone(acc.bm, cap_ends=True, cap_tris=False, segments=seg,
                          radius1=r, radius2=r, depth=d.length, matrix=m)


# ---------------------------------------------------------------------------
# STONE: tower, stair turret, south chimney breast
# ---------------------------------------------------------------------------
print("Building masonry...")
st = Acc()
OX, OY = HX + CORBEL_PROJ, HY + CORBEL_PROJ

# Main tower body
st.box(-HX, -HY, 0.0, HX, HY, WALL_TOP - 0.4)
# Plinth (two steps)
st.box(-HX - 0.25, -HY - 0.25, 0.0, HX + 0.25, HY + 0.25, 0.5)
st.box(-HX - 0.12, -HY - 0.12, 0.5, HX + 0.12, HY + 0.12, 0.7)
# String courses marking the floor levels
for k in range(1, STOREYS):
    z = k * STOREY
    st.box(-HX - 0.08, -HY - 0.08, z, HX + 0.08, HY + 0.08, z + 0.15)
# Arched corbel table carrying the oversailing parapet (the band of small arches under the
# battlements in the board's drawing). A solid band is built here; the arches are cut out of
# its underside further down, leaving corbels between them, each with a short tail below.
zc = WALL_TOP - 0.4
TABLE_H = 0.8                 # depth of the arched band
ARCH_SPAN = 1.2               # corbel spacing
CORBEL_W = 0.34
zb = zc - TABLE_H
st.box(-OX, -OY, zb, OX, OY, WALL_TOP)


def facade_box(acc, face, s0, s1, out0, out1, z0, z1):
    """Box on a facade: s along the wall, 'out' measured outwards from the wall face."""
    if face == "S":
        acc.box(s0, -HY - out1, z0, s1, -HY - out0, z1)
    elif face == "N":
        acc.box(s0, HY + out0, z0, s1, HY + out1, z1)
    elif face == "W":
        acc.box(-HX - out1, s0, z0, -HX - out0, s1, z1)
    else:
        acc.box(HX + out0, s0, z0, HX + out1, s1, z1)


ARCHES = []   # (facade, centre, clear width) for the cutter stage
for face, half in (("S", HX), ("N", HX), ("W", HY), ("E", HY)):
    n = max(2, round(2 * half / ARCH_SPAN))
    step = 2 * half / n
    for k in range(n + 1):
        p = -half + k * step
        facade_box(st, face, p - CORBEL_W / 2 + 0.03, p + CORBEL_W / 2 - 0.03, -0.05, CORBEL_PROJ - 0.12, zb - 0.32, zb)
        if k < n:
            c = p + step / 2
            if face == "W" and abs(c - TURRET_Y) < TURRET_R + 0.7:
                continue          # the stair turret rises through here
            ARCHES.append((face, c, step - CORBEL_W))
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
st.cylinder(TX, TURRET_Y, 0.0, TURRET_TOP, TURRET_R)
st.cylinder(TX, TURRET_Y, 0.0, 0.5, TURRET_R + 0.25)
st.cylinder(TX, TURRET_Y, 0.5, 0.7, TURRET_R + 0.12)
for k in range(1, STOREYS):
    st.cylinder(TX, TURRET_Y, k * STOREY, k * STOREY + 0.15, TURRET_R + 0.08)
st.cylinder(TX, TURRET_Y, TURRET_TOP - 0.5, TURRET_TOP, TURRET_R + 0.2)

# Chimney breast / garderobe projection on the south wall, with a sloping top
cx0, cx1, cy = CHIMNEY_X0, CHIMNEY_X1, -HY - CHIMNEY_PROJ
st.box(cx0, cy, 0.0, cx1, -HY + 0.3, CHIMNEY_TOP)
st.box(cx0 - 0.25, cy - 0.25, 0.0, cx1 + 0.25, -HY, 0.5)
st.box(cx0 - 0.12, cy - 0.12, 0.5, cx1 + 0.12, -HY, 0.7)
ct, inner = CHIMNEY_TOP, -HY + 0.3
solid(st, [(cx0, cy, ct), (cx1, cy, ct), (cx1, inner, ct), (cx0, inner, ct),
           (cx0, inner, ct + 1.2), (cx1, inner, ct + 1.2)],
      [(0, 1, 2, 3), (0, 1, 5, 4), (3, 2, 5, 4), (0, 3, 4), (1, 2, 5)])

stone = st.to_object("Masonry", [MAT["stone"]])

# ---------------------------------------------------------------------------
# CUTTERS: windows (dark), door (oak), drawbridge recess (stone)
# ---------------------------------------------------------------------------
win = Acc()
SLIT = rect_profile(0.2, 1.2)
WINDOWS = [
    # (facade, position, sill height, profile)
    # Ground floor (storage): narrow slits
    # South and east walls are symmetrical about the centred chimney breast and door
    *[(f, s, 1.6, SLIT) for f, s in (("S", -4.5), ("S", 4.5), ("N", -4), ("N", 4),
                                      ("W", -6), ("W", -1.5), ("E", -4.5), ("E", 4.5))],
    # First floor (hall): the largest windows
    *[(f, s, 6.0, pointed_profile(1.0, 2.6)) for f, s in (("S", -4.5), ("S", 4.5), ("N", -3), ("N", 3),
                                                           ("W", -6), ("W", -1.5), ("E", -4.5), ("E", 4.5))],
    # Second floor (chambers)
    *[(f, s, 10.9, pointed_profile(0.8, 2.0)) for f, s in (("S", -4.5), ("S", 4.5), ("N", -3.5), ("N", 3.5),
                                                            ("W", -5.5), ("W", -1), ("E", -4.5), ("E", 4.5))],
]
for f, s, z, prof in WINDOWS:
    win.prism(prof, -0.4, 0.55, facade(f, s, z))

# Stair-light slits spiralling up the turret (angle 0 = due west)
for ang, z in ((-35, 2.2), (25, 5.6), (-20, 10.4), (35, 12.6), (0, 15.9)):
    a = math.radians(180 + ang)
    d = Vector((math.cos(a), math.sin(a), 0))
    o = (TX + d.x * TURRET_R, TURRET_Y + d.y * TURRET_R, z)
    win.prism(rect_profile(0.18, 0.9), -0.4, 0.5, frame(o, (-d.y, d.x, 0), (-d.x, -d.y, 0)))

# Slots above the door that the drawbridge chains run through
for dy in (-BRIDGE_W / 2 + 0.1, BRIDGE_W / 2 - 0.1):
    win.prism(rect_profile(0.18, 0.3), -0.4, 0.6, facade("E", DOOR_Y + dy, DOOR_H + 1.95))
windows = win.to_object("WindowCutters", [MAT["dark"]])

door = Acc()
door.prism(pointed_profile(DOOR_W, DOOR_H), -0.4, 0.45, facade("E", DOOR_Y, 0.0))
doors = door.to_object("DoorCutters", [MAT["wood"]])

# Shallow recess the raised drawbridge would sit in, flush with the wall
rec = Acc()
rec.prism(rect_profile(BRIDGE_W + 0.3, DOOR_H + 1.7), -0.4, 0.2, facade("E", DOOR_Y, 0.0))
recess = rec.to_object("RecessCutter", [MAT["stone"]])

# Arches cut into the underside of the corbel table (outside the wall face only)
arc = Acc()
for face, c, width in ARCHES:
    arc.prism(round_arch_profile(width, TABLE_H - 0.28), -(CORBEL_PROJ + 0.3), -0.01, facade(face, c, zb - 0.01))
arches = arc.to_object("ArchCutter", [MAT["stone"]])

for cutter in (windows, doors, recess, arches):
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
rf.cylinder(TX, TURRET_Y, TURRET_TOP, TURRET_TOP + TURRET_CAP_H, TURRET_R + 0.3, r_top=0.0)
roofs = rf.to_object("Roofs", [MAT["lead"]])

# ---------------------------------------------------------------------------
# DRAWBRIDGE (lowered), chains, flag pole
# ---------------------------------------------------------------------------
w = Acc()
bx0, bx1 = HX - 0.2, HX + BRIDGE_LEN
by0, by1 = DOOR_Y - BRIDGE_W / 2, DOOR_Y + BRIDGE_W / 2
w.box(bx0, by0, 0.0, bx1, by1, 0.22)                                   # deck
for y in (by0 + 0.08, by1 - 0.08):                                     # side beams
    w.box(bx0, y - 0.08, 0.22, bx1, y + 0.08, 0.36)
w.box(bx1 - 0.25, by0, 0.22, bx1, by1, 0.36)                           # end beam
# Flag pole on the north-east corner of the roof
PX, PY = HX - rin - 0.5, HY - rin - 0.5
w.cylinder(PX, PY, WALL_TOP, WALL_TOP + FLAG_POLE_H, 0.07, seg=10)
w.cylinder(PX, PY, WALL_TOP + FLAG_POLE_H, WALL_TOP + FLAG_POLE_H + 0.15, 0.12, seg=10)
timber = w.to_object("Timber", [MAT["wood"]])

ir = Acc()
for y in (by0 + 0.1, by1 - 0.1):
    rod(ir, (HX + 0.05, y, DOOR_H + 2.1), (bx1 - 0.15, y, 0.36), 0.035)
    rod(ir, (bx1 - 0.35, y, 0.36), (bx1 - 0.05, y, 0.36), 0.06)          # ring fixing
chains = ir.to_object("Chains", [MAT["iron"]])

# Flag: a gently waving cloth, with its own UVs
fb = bmesh.new()
uvl = fb.loops.layers.uv.new()
NU, NV = 16, 6
top = WALL_TOP + FLAG_POLE_H - 0.1
grid = []
for j in range(NV + 1):
    row = []
    for i in range(NU + 1):
        u, v = i / NU, j / NV
        x = PX - 0.07 - u * FLAG_L
        y = PY + math.sin(u * math.pi * 2.2) * 0.22 * u
        z = top - v * FLAG_H - u * u * 0.15
        row.append(fb.verts.new((x, y, z)))
    grid.append(row)
for j in range(NV):
    for i in range(NU):
        f = fb.faces.new([grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]])
        for loop, (a, b) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
            loop[uvl].uv = (a / NU, 1 - b / NV)
me = bpy.data.meshes.new("Flag")
fb.to_mesh(me)
fb.free()
me.materials.append(MAT["flag"])
flag = bpy.data.objects.new("Flag", me)
bpy.context.scene.collection.objects.link(flag)

# ---------------------------------------------------------------------------
# Apply modifiers, assign UVs
# ---------------------------------------------------------------------------
print("Applying booleans...")
dg = bpy.context.evaluated_depsgraph_get()
me = bpy.data.meshes.new_from_object(stone.evaluated_get(dg))
stone.modifiers.clear()
old = stone.data
stone.data = me
bpy.data.meshes.remove(old)
for ob in (windows, doors, recess, arches):
    bpy.data.objects.remove(ob, do_unlink=True)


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


for ob, tile in ((stone, 2.4), (roofs, 2.4), (timber, 2.4), (chains, 2.4)):
    assign_uvs(ob, tile)
    for poly in ob.data.polygons:
        poly.use_smooth = False

# ---------------------------------------------------------------------------
# Export
# ---------------------------------------------------------------------------
name = f"bagots-tower-v{VERSION}"
root = bpy.data.objects.new(f"BagotsTower_v{VERSION}", None)
bpy.context.scene.collection.objects.link(root)
parts = [stone, roofs, timber, chains, flag]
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


def set_finish(mat):
    """Swap the wall finish (bare sandstone or limewash) on the masonry."""
    for i, m in enumerate(stone.data.materials):
        if m in (MAT["stone"], MAT["lime"]):
            stone.data.materials[i] = mat


for finish, mat in (("bare", MAT["stone"]), ("limewash", MAT["lime"])):
    set_finish(mat)
    export(os.path.join(MODELS, f"{name}-{finish}-tabletop.glb"), TABLETOP_SCALE)
    export(os.path.join(MODELS, f"{name}-{finish}-fullsize.glb"), 1.0)
set_finish(MAT["stone"])
root.scale = (1, 1, 1)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BUILD, f"{name}.blend"))
print("Done.")
