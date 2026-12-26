"""The town, modelled in code.

Run through blender/build.py. Everything is in metres-ish units, Z up. A plot
is modelled in local space with its front on y=0 facing -Y, then swung out to
its place on the ring, so every building meets the camera the same way.

Colour lives in a vertex attribute and light lives in one lightmap, so the
whole town is a handful of draw calls in the browser.
"""
import bpy
import bmesh
import math
import random
from mathutils import Matrix, Vector

PLOTS = 11
R_FRONT = 10.2   # radius of the building line
R_ROAD = (11.5, 13.7)
R_EDGE = 14.9
STEP = 2 * math.pi / PLOTS

SCREEN_W, SCREEN_H, SCREEN_Z = 3.36, 2.1, 2.32

C = dict(
    plaster="F6F4F0", stone="DDDCD6", white="FFFFFF", kerb="E6E7E5",
    road="69737D", line="F4F4F0", grass="A3C46F", grass2="8DB35F",
    leaf="4C9A54", leaf2="6DB35A", leaf3="357F49", trunk="8A5A3C",
    earth="C65A3A", earth2="A9452C", earth3="8C3622", clay="C9744F", clay2="B7603D",
    ink="1C2A33", steel="8E9AA3", dark="2B3942", red="E4323F", deepred="B8121F",
    yellow="F8BE22", orange="F5822A", navy="17435E", green="1D6B33", lime="C2EE35",
    tblue="2E9BE0", tblue2="1C7DC0", sky="1F86D6", plum="54304F", cream="F1E6D4",
    gold="D3A64A", black="20201F", teal="1F8E9A", ochre="E0A03A", sand="E2B98C",
    wood="B9814F", tank="2A5FA8", skin1="6B4430", skin2="8A5A3C", solar="25426B",
)


def lin(hexs):
    out = []
    for i in (0, 2, 4):
        v = int(hexs[i:i + 2], 16) / 255
        out.append(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4)
    return (*out, 1.0)


MATS = {}


def mat(name):
    if name in MATS:
        return MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    if name in ("matte", "lamp", "leaf"):
        a = nt.nodes.new("ShaderNodeAttribute")
        a.attribute_name = "Col"
        nt.links.new(a.outputs["Color"], b.inputs["Base Color"])
        b.inputs["Roughness"].default_value = 0.72
    elif name == "glass":
        b.inputs["Base Color"].default_value = lin("9CC3D6")
        b.inputs["Roughness"].default_value = 0.12
        b.inputs["Metallic"].default_value = 0.35
    MATS[name] = m
    return m


class Group:
    """Collects parts into one mesh object."""

    def __init__(self, name, xf=None):
        self.name, self.xf = name, xf or Matrix()
        self.bm = bmesh.new()
        self.col = self.bm.loops.layers.float_color.new("Col")
        self.uv = self.bm.loops.layers.uv.new("UVMap")
        self.slots = []

    def _slot(self, m):
        if m not in self.slots:
            self.slots.append(m)
        return self.slots.index(m)

    def _absorb(self, part, color, m="matte", smooth=False):
        me = bpy.data.meshes.new("tmp")
        part.to_mesh(me)
        part.free()
        n = len(self.bm.faces)
        self.bm.from_mesh(me)
        bpy.data.meshes.remove(me)
        self.bm.faces.ensure_lookup_table()
        c, s = lin(C.get(color, color)), self._slot(m)
        for f in self.bm.faces[n:]:
            f.material_index = s
            f.smooth = smooth
            for l in f.loops:
                l[self.col] = c

    def box(self, x, y, z, w, d, h, color="plaster", bevel=0.03, rot=None, m="matte"):
        """Centred on x,y; sits on z."""
        b = bmesh.new()
        bmesh.ops.create_cube(b, size=1)
        bmesh.ops.scale(b, vec=(w, d, h), verts=b.verts)
        bv = min(bevel, w * 0.3, d * 0.3, h * 0.3)
        if bv > 0.004:
            bmesh.ops.bevel(b, geom=b.edges[:], offset=bv, segments=2 if bv > 0.05 else 1,
                            profile=0.5, affect="EDGES")
        T = Matrix.Translation((x, y, z + h / 2))
        if rot:
            T = T @ Matrix.Rotation(rot[1], 4, rot[0])
        bmesh.ops.transform(b, matrix=T, verts=b.verts)
        self._absorb(b, color, m)

    def cyl(self, x, y, z, r, h, color="plaster", r2=None, seg=20, bevel=0.0, axis="Z", m="matte", smooth=True):
        b = bmesh.new()
        bmesh.ops.create_cone(b, cap_ends=True, segments=seg, radius1=r,
                              radius2=r if r2 is None else r2, depth=h)
        if bevel:
            e = [e for e in b.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-5]
            bmesh.ops.bevel(b, geom=e, offset=bevel, segments=2, profile=0.5, affect="EDGES")
        T = Matrix.Translation((x, y, z + (h / 2 if axis == "Z" else 0)))
        if axis != "Z":
            T = T @ Matrix.Rotation(math.pi / 2, 4, "Y" if axis == "X" else "X")
        bmesh.ops.transform(b, matrix=T, verts=b.verts)
        caps = [f for f in b.faces if len(f.verts) > 6]
        self._absorb(b, color, m, smooth=False)
        if smooth:
            for f in self.bm.faces[-1 * (seg + 2 + (seg * 4 if bevel else 0)):]:
                f.smooth = len(f.verts) <= 6
        del caps

    def ball(self, x, y, z, r, color="leaf", sub=2, squash=1.0, jitter=0.0, seed=0, m="matte"):
        b = bmesh.new()
        bmesh.ops.create_icosphere(b, subdivisions=sub, radius=r)
        rnd = random.Random(seed)
        for v in b.verts:
            v.co *= 1 + rnd.uniform(-jitter, jitter)
            v.co.z *= squash
            v.co += Vector((x, y, z))
        self._absorb(b, color, m, smooth=jitter == 0)

    def poly(self, pts, y0, y1, color, m="matte", bevel=0.0):
        """Extrude an XZ outline from y0 to y1."""
        b = bmesh.new()
        vs = [b.verts.new((p[0], y0, p[1])) for p in pts]
        f = b.faces.new(vs)
        r = bmesh.ops.extrude_face_region(b, geom=[f])
        bmesh.ops.translate(b, vec=(0, y1 - y0, 0), verts=[g for g in r["geom"] if isinstance(g, bmesh.types.BMVert)])
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        if bevel:
            bmesh.ops.bevel(b, geom=b.edges[:], offset=bevel, segments=1, affect="EDGES")
        self._absorb(b, color, m)

    def poly_side(self, pts, x0, x1, color, m="matte"):
        """Extrude a YZ outline from x0 to x1."""
        b = bmesh.new()
        f = b.faces.new([b.verts.new((x0, p[0], p[1])) for p in pts])
        r = bmesh.ops.extrude_face_region(b, geom=[f])
        bmesh.ops.translate(b, vec=(x1 - x0, 0, 0), verts=[g for g in r["geom"] if isinstance(g, bmesh.types.BMVert)])
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        self._absorb(b, color, m)

    def ring(self, r0, r1, z0, z1, color, seg=132, a0=0.0, a1=2 * math.pi, m="matte"):
        b = bmesh.new()
        n = max(1, int(seg * (a1 - a0) / (2 * math.pi)))
        full = abs(a1 - a0 - 2 * math.pi) < 1e-6
        rows = []
        for i in range(n if full else n + 1):
            a = a0 + (a1 - a0) * i / n
            c, s = math.cos(a), math.sin(a)
            rows.append([b.verts.new((r * c, r * s, z)) for r, z in ((r0, z0), (r1, z0), (r1, z1), (r0, z1))])
        for i in range(n):
            p, q = rows[i], rows[(i + 1) % len(rows)]
            for k in range(4):
                b.faces.new((p[k], q[k], q[(k + 1) % 4], p[(k + 1) % 4]))
        if not full:
            b.faces.new(rows[0]); b.faces.new(rows[-1])
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        self._absorb(b, color, m)

    def text(self, s, x, y, z, size, color="ink", depth=0.05, font="sign", rot_z=0.0, tilt=math.pi / 2, align="CENTER"):
        cu = bpy.data.curves.new("t", "FONT")
        cu.body, cu.size, cu.align_x, cu.align_y = s, size, align, "CENTER"
        cu.font = FONTS[font]
        cu.extrude, cu.resolution_u = depth / 2, 3
        ob = bpy.data.objects.new("t", cu)
        bpy.context.collection.objects.link(ob)
        dg = bpy.context.evaluated_depsgraph_get()
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
        b = bmesh.new()
        b.from_mesh(me)
        T = Matrix.Translation((x, y, z)) @ Matrix.Rotation(rot_z, 4, "Z") @ Matrix.Rotation(tilt, 4, "X")
        bmesh.ops.transform(b, matrix=T, verts=b.verts)
        bmesh.ops.dissolve_limit(b, angle_limit=0.02, verts=b.verts, edges=b.edges)
        self._absorb(b, color)
        bpy.data.objects.remove(ob)
        bpy.data.meshes.remove(me)

    def screen(self, mname, x=0.0, y=-0.1, z=SCREEN_Z, w=SCREEN_W, h=SCREEN_H, frame="ink", border=0.07):
        """The website itself: a UV-mapped quad in a frame."""
        self.box(x, y + 0.075, z - h / 2 - border, w + border * 2, 0.13, h + border * 2, frame, 0.02)
        b = bmesh.new()
        vs = [b.verts.new(p) for p in ((x - w / 2, y, z - h / 2), (x + w / 2, y, z - h / 2),
                                       (x + w / 2, y, z + h / 2), (x - w / 2, y, z + h / 2))]
        b.faces.new(vs)
        n = len(self.bm.faces)
        self._absorb(b, "white", mname)
        self.bm.faces.ensure_lookup_table()
        f = self.bm.faces[n]
        for l, uv in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
            l[self.uv].uv = uv

    def window(self, x, z, w, h, y=0.0, frame="white", sill=True):
        self.box(x, y - 0.01, z, w + 0.1, 0.08, h + 0.1, frame, 0.012)
        self.box(x, y - 0.045, z + 0.05, w, 0.03, h, "white", 0, m="glass")
        if sill:
            self.box(x, y - 0.06, z - 0.04, w + 0.18, 0.12, 0.05, frame, 0.01)

    def door(self, x, w, h, y=0.0, color="ink", frame="white", glass=True):
        self.box(x, y - 0.01, 0.12, w + 0.12, 0.08, h + 0.06, frame, 0.012)
        self.box(x, y - 0.04, 0.12, w, 0.05, h, color, 0.01)
        if glass:
            for s in (-1, 1):
                self.box(x + s * w * 0.24, y - 0.065, 0.27, w * 0.36, 0.02, h - 0.28, "white", 0, m="glass")

    def awning(self, x, z, w, d, a, b, n=9, y=0.0, drop=0.32):
        sw = w / n
        for i in range(n):
            cx = x - w / 2 + sw * (i + 0.5)
            col = a if i % 2 == 0 else b
            self.poly_side([(y, z), (y - d, z - drop), (y - d, z - drop - 0.05), (y, z - 0.05)], cx - sw / 2, cx + sw / 2, col)
            self.box(cx, y - d, z - drop - 0.16, sw, 0.03, 0.16, col, 0)

    def finish(self):
        me = bpy.data.meshes.new(self.name)
        bmesh.ops.transform(self.bm, matrix=self.xf, verts=self.bm.verts)
        self.bm.to_mesh(me)
        self.bm.free()
        for s in self.slots:
            me.materials.append(mat(s))
        ob = bpy.data.objects.new(self.name, me)
        bpy.context.collection.objects.link(ob)
        return ob


FONTS = {}


def plot_xf(i, r=R_FRONT):
    a = -math.pi / 2 + i * STEP
    return Matrix.Rotation(a + math.pi / 2, 4, "Z") @ Matrix.Translation((0, -r, 0.0))


# ── Street furniture ────────────────────────────────────────────────

TREES = {}       # kind: [(matrix), ...] for the leafy models in trees.py
CANOPY = []      # one group of blobs that shade the ground in the light bake


def tree(g, x, y, z=0.0, s=1.0, seed=0, kind="round"):
    r = random.Random(seed)
    if CANOPY:
        m = g.xf @ Matrix.Translation((x, y, z)) @ Matrix.Rotation(seed * 1.7, 4, "Z") @ Matrix.Scale(s, 4)
        TREES.setdefault("neem" if kind == "round" and seed % 3 == 1 else kind, []).append(m)
        p = g.xf @ Vector((x, y, z))
        g, (x, y, z) = CANOPY[0], p
    if kind == "round":
        g.cyl(x, y, z, 0.07 * s, 0.95 * s, "trunk", r2=0.045 * s, seg=7)
        cols = ("leaf", "leaf2", "leaf3")
        for k in range(4):
            a = k * 2.2 + r.random()
            d = (0.0 if k == 0 else 0.28) * s
            g.ball(x + math.cos(a) * d, y + math.sin(a) * d, z + (1.3 + (0.22 if k == 0 else r.uniform(-0.2, 0.05))) * s,
                   (0.5 if k == 0 else 0.36) * s, cols[(seed + k) % 3], sub=2, squash=0.86, jitter=0.05, seed=seed * 9 + k)
    elif kind == "cypress":
        g.cyl(x, y, z, 0.05 * s, 0.3 * s, "trunk", seg=7)
        g.cyl(x, y, z + 0.22 * s, 0.27 * s, 0.8 * s, "leaf3", r2=0.24 * s, seg=9, smooth=False)
        g.cyl(x, y, z + 1.0 * s, 0.24 * s, 1.1 * s, "leaf3", r2=0.02 * s, seg=9, smooth=False)
    elif kind == "palm":
        g.cyl(x, y, z, 0.075 * s, 2.1 * s, "trunk", r2=0.05 * s, seg=8)
        for k in range(9):
            a = k * math.pi * 2 / 9 + r.random() * 0.25
            _frond(g, x, y, z + 2.08 * s, a, s * r.uniform(0.92, 1.08), "leaf" if k % 2 else "leaf2")
        g.ball(x, y, z + 2.06 * s, 0.1 * s, "wood", sub=1)
    elif kind == "baobab":
        g.cyl(x, y, z, 0.42 * s, 1.5 * s, "clay", r2=0.27 * s, seg=12)
        for k in range(6):
            a = k * math.pi / 3
            g.cyl(x + math.cos(a) * 0.3 * s, y + math.sin(a) * 0.3 * s, z + 1.4 * s, 0.07 * s, 0.42 * s, "clay", r2=0.04 * s, seg=6)
            g.ball(x + math.cos(a) * 0.62 * s, y + math.sin(a) * 0.62 * s, z + 1.95 * s, 0.36 * s,
                   "leaf" if k % 2 else "leaf2", sub=1, squash=0.55, jitter=0.06, seed=seed + k)
        g.ball(x, y, z + 2.05 * s, 0.45 * s, "leaf3", sub=2, squash=0.55, jitter=0.05, seed=seed)


def _frond(g, x, y, z, a, s, color):
    """One arching palm leaf, folded along its spine."""
    b = bmesh.new()
    c, q = math.cos(a), math.sin(a)
    rows = []
    for d, h, w in ((0.0, 0.0, 0.05), (0.28, 0.17, 0.17), (0.62, 0.15, 0.2), (0.92, -0.06, 0.13), (1.08, -0.3, 0.01)):
        cx, cy = x + c * d * s, y + q * d * s
        rows.append([b.verts.new((cx - q * w * s * k, cy + c * w * s * k, z + (h - abs(k) * w * 0.55) * s)) for k in (-1, 0, 1)])
    for p, n in zip(rows, rows[1:]):
        for k in (0, 1):
            b.faces.new((p[k], n[k], n[k + 1], p[k + 1]))
    g._absorb(_thick(b, 0.02), color)


def lamp(g, x, y, z=0.0):
    g.cyl(x, y, z, 0.07, 0.12, "ink", seg=10)
    g.cyl(x, y, z, 0.025, 1.5, "ink", seg=8)
    g.ball(x, y, z + 1.58, 0.11, "white", sub=2, m="lamp")


def tank(g, x, y, z, color="tank"):
    for dx in (-0.2, 0.2):
        for dy in (-0.2, 0.2):
            g.box(x + dx, y + dy, z, 0.04, 0.04, 0.4, "steel", 0)
    g.box(x, y, z + 0.38, 0.56, 0.56, 0.04, "steel", 0)
    g.cyl(x, y, z + 0.42, 0.26, 0.5, color, seg=18, bevel=0.05)
    g.cyl(x, y, z + 0.92, 0.09, 0.05, color, seg=12)


def ac(g, x, y, z):
    g.box(x, y, z, 0.42, 0.3, 0.3, "stone", 0.02)
    g.cyl(x, y - 0.155, z + 0.15, 0.11, 0.02, "steel", axis="Y", seg=14)


def solar(g, x, y, z, n=3):
    for i in range(n):
        g.box(x + (i - (n - 1) / 2) * 0.52, y, z + 0.16, 0.48, 0.72, 0.03, "solar", 0, rot=("X", 0.32))


def crate(g, x, y, z, s=0.26, color="wood"):
    g.box(x, y, z, s, s, s * 0.8, color, 0.012)
    g.box(x, y, z + s * 0.8, s * 0.2, s * 1.01, 0.006, "cream", 0)


def base(g, w=4.3, d=2.4):
    g.box(0, d / 2 - 0.12, 0, w + 0.24, d + 0.42, 0.12, "stone", 0.025)


# ── The ten addresses ───────────────────────────────────────────────

def b_credible(g):
    base(g)
    g.box(0, 1.2, 0.12, 4.1, 2.2, 3.5, "plaster")
    # gable with a green roof
    g.poly([(-2.05, 3.6), (2.05, 3.6), (0, 4.75)], 0.12, 2.28, "plaster")
    for s in (-1, 1):
        L = math.hypot(2.35, 1.31)
        g.box(s * 1.13, 1.16, 4.08, L, 2.72, 0.11, "green", 0.02, rot=("Y", s * math.atan2(1.31, 2.35)))
    g.box(0, 1.16, 4.76, 0.24, 2.76, 0.1, "lime", 0.02)
    g.cyl(0, 0.08, 4.12, 0.26, 0.1, "lime", axis="Y", seg=28)
    # a seedling, for We Plant Hope
    g.box(0, 0.0, 3.98, 0.035, 0.03, 0.22, "green", 0)
    g.ball(-0.075, 0.0, 4.2, 0.075, "green", sub=2, squash=0.6)
    g.ball(0.075, 0.0, 4.24, 0.075, "green", sub=2, squash=0.6)
    # colonnade
    for x in (-1.95, -0.72, 0.72, 1.95):
        g.cyl(x, -0.42, 0.12, 0.085, 0.92, "white", seg=16)
        g.box(x, -0.42, 0.12, 0.24, 0.24, 0.08, "white", 0.015)
    g.box(0, -0.25, 1.02, 4.3, 0.56, 0.12, "green", 0.02)
    g.door(0, 0.8, 0.8, color="green")
    for x in (-1.32, 1.32):
        g.window(x, 0.42, 0.62, 0.46)
    for s in (-1, 1):
        g.box(s * 1.5, -0.98, 0.0, 1.0, 0.34, 0.2, "wood", 0.02)
        for k in range(4):
            g.ball(s * 1.5 + (k - 1.5) * 0.23, -0.98, 0.27, 0.12, ("leaf2", "lime", "leaf")[k % 3], sub=1, seed=k, jitter=0.05)
    g.screen("screen_00", y=-0.16)


def b_inbookings(g):
    base(g)
    g.box(0, 1.2, 0.12, 4.2, 2.2, 3.55, "white", 0.1)
    g.box(0, 1.2, 3.62, 4.34, 2.34, 0.16, "navy", 0.03)
    # upper floor, set back: rooms, some of them taken
    g.box(-0.55, 1.35, 3.78, 2.7, 1.6, 1.25, "navy", 0.05)
    for r in range(2):
        for c in range(5):
            on = (r * 5 + c) in (1, 4, 7)
            g.box(-1.55 + c * 0.5, 0.53, 3.92 + r * 0.54, 0.36, 0.06, 0.38, "orange" if on else "white", 0.015, m="matte" if on else "glass")
    g.box(-0.55, 1.35, 5.03, 2.8, 1.7, 0.08, "white", 0.02)
    ac(g, -1.3, 1.4, 5.11)
    # the key
    g.cyl(1.42, 0.62, 4.62, 0.36, 0.1, "orange", axis="Y", seg=30)
    g.cyl(1.42, 0.55, 4.62, 0.17, 0.06, "white", axis="Y", seg=24)
    g.box(1.42, 0.62, 3.78, 0.13, 0.1, 0.55, "orange", 0.02)
    g.box(1.54, 0.62, 3.86, 0.16, 0.1, 0.09, "orange", 0.015)
    g.box(1.54, 0.62, 4.03, 0.12, 0.1, 0.09, "orange", 0.015)
    g.awning(0, 1.22, 4.2, 0.6, "orange", "white", 11, y=-0.02, drop=0.2)
    g.door(-1.2, 0.72, 0.74, color="navy")
    g.window(0.75, 0.42, 1.9, 0.44)
    g.box(0.75, -0.18, 0.36, 2.0, 0.3, 0.06, "orange", 0.01)
    g.screen("screen_01", y=-0.1, frame="navy")


def b_salesbot(g):
    base(g)
    g.box(0, 1.2, 0.12, 4.1, 2.2, 3.5, "tblue", 0.16)
    g.box(0, 1.2, 3.6, 3.7, 1.8, 0.12, "white", 0.03)
    # paper plane
    y = 0.9
    g.poly([(-1.3, 4.95), (1.15, 5.85), (-0.3, 4.62)], y - 0.09, y + 0.09, "white", bevel=0.02)
    g.poly([(-0.02, 4.72), (1.15, 5.85), (0.62, 4.02)], y - 0.09, y + 0.09, "white", bevel=0.02)
    g.poly([(-0.36, 4.62), (1.0, 5.68), (-0.02, 4.7), (-0.24, 4.08)], y - 0.02, y + 0.16, "steel")
    g.cyl(0.3, y + 0.12, 3.7, 0.045, 0.8, "ink", seg=10)
    # hatch and counter: the shop that serves itself
    g.box(0, -0.02, 0.42, 3.0, 0.08, 0.72, "white", 0.02)
    g.box(0, 0.0, 0.48, 2.8, 0.1, 0.6, "dark", 0.0)
    g.box(0, -0.22, 0.42, 3.2, 0.44, 0.08, "wood", 0.015)
    for i, (x, col) in enumerate(((-1.1, "red"), (-0.75, "yellow"), (-0.42, "white"), (0.3, "orange"), (0.65, "lime"), (1.05, "red"))):
        g.box(x, -0.16, 0.5, 0.2, 0.16, 0.22 + 0.06 * (i % 3), col, 0.02)
    g.awning(0, 1.25, 4.0, 0.66, "white", "tblue2", 9, y=-0.04, drop=0.2)
    crate(g, 1.62, -0.62, 0.0, 0.36); crate(g, 1.55, -0.6, 0.29, 0.28); crate(g, 1.2, -0.78, 0.0, 0.3)
    g.screen("screen_02", y=-0.1, frame="white")


def _thick(b, t):
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    bmesh.ops.solidify(b, geom=b.faces[:], thickness=t)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    return b


def b_zoomguru(g):
    base(g)
    g.box(0, 1.2, 0.12, 4.2, 2.2, 3.6, "sky", 0.28)
    g.box(0, 1.2, 0.12, 4.24, 2.24, 0.95, "white", 0.06)
    # clouds on the roof
    for x, y, z, r in ((-1.35, 1.0, 3.95, 0.42), (-0.9, 1.15, 4.12, 0.55), (-0.35, 1.0, 3.95, 0.42),
                       (0.65, 1.5, 3.9, 0.36), (1.05, 1.45, 4.05, 0.46), (1.5, 1.5, 3.9, 0.34)):
        g.ball(x, y, z, r, "white", sub=3)
    # microphone
    g.cyl(0.35, 0.75, 3.7, 0.24, 0.08, "ink", seg=24)
    g.cyl(0.35, 0.75, 3.75, 0.035, 0.75, "ink", seg=10)
    g.cyl(0.35, 0.75, 4.42, 0.2, 0.32, "ink", seg=24, bevel=0.03)
    g.ball(0.35, 0.75, 4.92, 0.29, "steel", sub=3)
    g.cyl(0.35, 0.75, 4.72, 0.225, 0.06, "lime", seg=24)
    g.door(0, 0.9, 0.78, color="lime", y=-0.02)
    for x in (-1.35, 1.35):
        g.window(x, 0.34, 0.95, 0.52, y=-0.02, sill=False)
    g.screen("screen_03", y=-0.12, frame="white")


def b_ytclipper(g):
    base(g)
    g.box(0, 1.2, 0.12, 4.2, 2.2, 3.5, "stone")
    g.box(0, 1.2, 3.62, 4.32, 2.32, 0.14, "black", 0.03)
    # clapperboard
    g.box(-0.25, 0.8, 3.76, 2.5, 0.16, 1.15, "black", 0.02)
    for k in range(5):
        g.poly([(-1.42 + k * 0.5, 4.92), (-1.17 + k * 0.5, 4.92), (-1.02 + k * 0.5, 5.14), (-1.27 + k * 0.5, 5.14)], 0.71, 0.74, "white")
    g.box(-0.25, 0.8, 4.9, 2.5, 0.16, 0.26, "black", 0.02)
    g.box(-0.12, 0.8, 5.36, 2.52, 0.16, 0.26, "black", 0.02, rot=("Y", -0.2))
    for k in range(5):
        g.box(-1.1 + k * 0.5, 0.71, 5.29 + k * 0.1, 0.2, 0.04, 0.24, "white", 0, rot=("Y", 0.35))
    g.poly([(-0.55, 4.02), (-0.55, 4.72), (0.1, 4.37)], 0.66, 0.74, "lime")
    # blade sign
    g.box(2.24, -0.28, 1.5, 0.16, 0.62, 2.7, "lime", 0.03)
    for k, ch in enumerate("CLIPS"):
        g.text(ch, 2.33, -0.28, 3.85 - k * 0.5, 0.42, "black", 0.03, rot_z=math.pi / 2)
        g.text(ch, 2.15, -0.28, 3.85 - k * 0.5, 0.42, "black", 0.03, rot_z=-math.pi / 2)
    # marquee canopy with bulbs
    g.box(0, -0.4, 0.98, 4.1, 0.84, 0.15, "black", 0.02)
    for k in range(14):
        g.ball(-1.9 + k * 0.292, -0.82, 1.055, 0.042, "white", sub=1, m="lamp")
    for x in (-0.95, 0.95):
        g.door(x, 0.86, 0.74, color="black", frame="lime")
    g.box(0, -0.12, 0.12, 0.5, 0.3, 0.72, "lime", 0.03)
    g.screen("screen_04", y=-0.1, frame="black")


def b_iklima(g):
    base(g)
    g.box(0, 1.2, 0.12, 4.2, 2.2, 3.5, "sand")
    # north-light roof
    for k in range(3):
        x = -1.38 + k * 1.38
        g.poly([(x - 0.66, 3.62), (x + 0.66, 3.62), (x + 0.66, 4.42)], 0.2, 2.2, "clay")
        g.box(x + 0.67, 1.2, 3.72, 0.03, 1.8, 0.58, "white", 0, m="glass")
    # camera on a tripod in the forecourt
    for a in (0.5, 2.6, 4.7):
        g.box(-1.55 + 0.13 * math.cos(a), -0.85 + 0.13 * math.sin(a), 0.0, 0.035, 0.035, 0.62, "black", 0)
    g.box(-1.55, -0.85, 0.6, 0.42, 0.24, 0.27, "black", 0.03)
    g.cyl(-1.55, -1.02, 0.74, 0.1, 0.16, "steel", axis="Y", seg=20)
    g.box(-1.55, -0.85, 0.87, 0.16, 0.14, 0.07, "black", 0.015)
    g.door(0, 1.05, 0.82, color="black", frame="clay")
    for x in (-1.35, 1.35):
        g.box(x, -0.02, 0.3, 0.85, 0.06, 0.62, "gold", 0.015)
        g.box(x, -0.05, 0.36, 0.73, 0.04, 0.5, "cream", 0)
        g.ball(x, -0.05, 0.62, 0.13, "earth", sub=2, squash=1.0)
    g.box(0, -0.16, 1.0, 1.5, 0.36, 0.07, "clay", 0.015)
    g.screen("screen_05", y=-0.1, frame="black")


def b_memorial(g):
    base(g)
    # pavilion: four columns, a flat roof and a wall that carries the page
    g.box(0, 1.35, 0.12, 4.1, 1.9, 0.1, "cream", 0.02)
    g.box(0, 0.42, 0.12, 4.0, 0.42, 3.4, "cream", 0.03)
    for x in (-1.85, 1.85):
        for y in (1.25, 2.15):
            g.cyl(x, y, 0.2, 0.11, 3.2, "cream", seg=20)
    g.box(0, 1.2, 3.5, 4.4, 2.4, 0.2, "cream", 0.03)
    g.box(0, 1.2, 3.7, 3.9, 1.95, 0.14, "plum", 0.03)
    # arch and eternal light on the roof
    n = 18
    for k in range(n):
        a = math.pi * k / (n - 1)
        g.box(0.62 * math.cos(a), 1.0, 4.45 + 0.62 * math.sin(a), 0.13, 0.26, 0.14, "cream", 0.01, rot=("Y", -a + math.pi / 2))
    for s in (-1, 1):
        g.box(s * 0.62, 1.0, 3.84, 0.14, 0.26, 0.66, "cream", 0.01)
    g.cyl(0, 1.0, 3.84, 0.15, 0.24, "plum", seg=18)
    g.ball(0, 1.0, 4.26, 0.13, "yellow", sub=2, squash=1.5, m="lamp")
    # garden
    for s in (-1, 1):
        g.box(s * 1.35, -0.5, 0.0, 1.35, 0.4, 0.34, "leaf3", 0.05)
        for k in range(5):
            g.ball(s * 1.35 + (k - 2) * 0.26, -0.5, 0.37, 0.075, ("white", "plum", "cream")[k % 3], sub=1)
        tree(g, s * 2.35, 0.15, 0, 1.45, 3, "cypress")
    g.box(0, 0.16, 0.12, 0.95, 0.06, 0.8, "plum", 0.01)
    for x in (-0.28, 0, 0.28):
        g.cyl(x, -0.12, 0.12, 0.05, 0.16 + 0.07 * (x == 0), "white", seg=12)
        g.ball(x, -0.12, 0.35 + 0.07 * (x == 0), 0.04, "yellow", sub=1, squash=1.5, m="lamp")
    g.screen("screen_06", y=0.1, frame="plum")


def b_pdfgee(g):
    base(g)
    # a stack of sheets, slightly out of true
    r = random.Random(4)
    z = 0.12
    g.box(0, 1.2, z, 4.0, 2.1, 1.0, "dark", 0.03)
    z += 1.0
    tabs = ("red", "yellow", "tblue", "leaf2", "orange")
    for k in range(17):
        dx, dy = r.uniform(-0.05, 0.05), r.uniform(-0.03, 0.03)
        g.box(dx, 1.2 + dy, z, 4.2, 2.24, 0.12, "white" if k % 2 else "plaster", 0.015)
        if k % 3 == 1:
            g.box(2.13 + dx, 0.75 + 0.4 * (k % 2), z + 0.01, 0.16, 0.36, 0.1, tabs[(k // 3) % 5], 0.01)
        z += 0.152
    # the page on top, corner folded
    g.poly([(-1.05, z), (1.05, z), (1.05, z + 1.45), (0.5, z + 2.0), (-1.05, z + 2.0)], 0.85, 1.0, "white", bevel=0.012)
    g.poly([(0.5, z + 2.0), (0.5, z + 1.45), (1.05, z + 1.45)], 0.8, 0.98, "stone")
    g.box(-0.1, 0.83, z + 0.22, 1.55, 0.05, 0.52, "red", 0.02)
    g.text("PDF", -0.1, 0.79, z + 0.49, 0.42, "white", 0.03)
    for k in range(3):
        g.box(-0.2 if k < 2 else -0.45, 0.835, z + 0.98 + k * 0.24, 1.35 if k < 2 else 0.85, 0.04, 0.09, "steel", 0.01)
    g.door(0, 0.95, 0.76, y=0.14, color="red")
    for x in (-1.3, 1.3):
        g.window(x, 0.36, 0.9, 0.5, y=0.14, sill=False)
    g.screen("screen_07", y=-0.1, frame="dark")


def b_bliss(g):
    base(g)
    g.box(0, 1.2, 0.12, 4.2, 2.2, 3.55, "black", 0.03)
    g.box(0, 1.2, 3.66, 4.4, 2.4, 0.12, "gold", 0.02)
    # five floors of rooms over the lobby
    for f in range(4):
        z = 3.78 + f * 0.78
        g.box(0, 1.25, z, 3.5, 1.9, 0.7, "plaster", 0.02)
        g.box(0, 1.2, z + 0.7, 3.66, 2.06, 0.08, "black", 0.012)
        for c in range(5):
            x = -1.36 + c * 0.68
            g.box(x, 0.29, z + 0.12, 0.44, 0.05, 0.5, "white", 0, m="glass")
            g.box(x, 0.18, z + 0.02, 0.56, 0.24, 0.04, "black", 0)
            g.box(x, 0.07, z + 0.05, 0.56, 0.02, 0.18, "gold", 0)
        for s in (-1, 1):
            for c in range(2):
                g.box(s * 1.76, 0.85 + c * 0.8, z + 0.14, 0.04, 0.42, 0.46, "white", 0, m="glass")
    top = 3.78 + 4 * 0.78
    g.box(0, 0.32, top, 2.9, 0.08, 0.5, "black", 0.02)
    g.text("BLISS", 0, 0.26, top + 0.26, 0.46, "gold", 0.06)
    tank(g, 1.15, 1.6, top)
    ac(g, -1.1, 1.6, top); ac(g, -0.55, 1.6, top)
    # porte-cochere
    g.box(0, -0.42, 1.0, 2.5, 0.86, 0.12, "gold", 0.02)
    for x in (-1.12, 1.12):
        g.cyl(x, -0.74, 0.0, 0.05, 1.02, "gold", seg=14)
    g.box(0, -0.62, 0.0, 0.8, 1.0, 0.035, "red", 0)
    g.door(0, 0.95, 0.8, color="gold", frame="gold")
    for x in (-1.45, 1.45):
        g.window(x, 0.34, 0.78, 0.54, frame="gold", sill=False)
        tree(g, x * 1.24, -0.6, 0, 0.5, 5, "palm")
    g.screen("screen_08", y=-0.1, frame="gold")


def b_hulul(g):
    base(g)
    g.box(0, 1.2, 0.12, 4.2, 2.2, 3.5, "teal", 0.05)
    g.box(0, 1.2, 3.62, 4.3, 2.3, 0.12, "white", 0.03)
    # the baobab from their front page, on the roof
    g.cyl(-0.95, 1.2, 3.74, 0.95, 0.16, "ochre", seg=30, bevel=0.03)
    tree(g, -0.95, 1.2, 3.85, 0.92, 7, "baobab")
    # mast and dish
    for k in range(3):
        a = k * 2.094
        g.box(1.25 + 0.16 * math.cos(a), 1.35 + 0.16 * math.sin(a), 3.74, 0.04, 0.04, 2.3, "red", 0)
    for k in range(6):
        g.cyl(1.25, 1.35, 3.95 + k * 0.36, 0.19, 0.03, "white", seg=3, smooth=False)
    g.cyl(1.25, 1.35, 6.0, 0.02, 0.6, "white", seg=8)
    g.ball(1.25, 1.35, 6.62, 0.06, "red", sub=2, m="lamp")
    g.cyl(1.25, 0.62, 4.5, 0.12, 0.14, "white", r2=0.4, axis="Y", seg=26)
    g.cyl(1.25, 0.545, 4.5, 0.33, 0.012, "steel", axis="Y", seg=26)
    g.cyl(1.25, 0.48, 4.5, 0.05, 0.12, "red", axis="Y", seg=12)
    g.box(1.25, 0.85, 4.42, 0.06, 0.4, 0.06, "steel", 0)
    g.door(-1.2, 0.8, 0.78, color="ochre")
    g.window(0.75, 0.34, 2.0, 0.54, sill=False)
    for k in range(3):
        g.box(0.1 + k * 0.65, -0.075, 0.44, 0.5, 0.02, 0.36, ("ochre", "plaster", "earth")[k], 0)
    g.box(0, -0.2, 1.0, 4.2, 0.44, 0.08, "white", 0.02)
    g.screen("screen_09", y=-0.1, frame="white")


# ── Plot eleven: the one that gets built while you scroll ───────────

def plot_eleven():
    xf = plot_xf(10)
    out = []
    g = Group("plot_s0", xf)      # pegged out
    g.box(0, 1.1, 0.0, 4.7, 2.9, 0.05, "earth", 0.015)
    out.append(g.finish())

    g = Group("plot_sign", xf)    # pegs, string and the board; cleared when work starts
    for x in (-2.1, 2.1):
        for y in (-0.1, 2.3):
            g.box(x, y, 0.04, 0.07, 0.07, 0.42, "wood", 0.01)
            g.box(x, y, 0.4, 0.075, 0.075, 0.07, "red", 0.01)
    for y in (-0.1, 2.3):
        g.box(0, y, 0.36, 4.2, 0.015, 0.015, "white", 0)
    for x in (-2.1, 2.1):
        g.box(x, 1.1, 0.36, 0.015, 2.4, 0.015, "white", 0)
    for x in (-1.0, 1.0):
        g.box(x, 0.35, 0.0, 0.09, 0.09, 2.3, "wood", 0.01)
    g.box(0, 0.3, 1.05, 2.7, 0.08, 1.35, "white", 0.03)
    g.box(0, 0.255, 2.12, 2.7, 0.02, 0.28, "red", 0)
    g.text("THIS PLOT IS FREE", 0, 0.24, 2.26, 0.175, "white", 0.008)
    g.text("Your business", 0, 0.25, 1.78, 0.3, "ink", 0.008)
    g.text("goes here", 0, 0.25, 1.38, 0.3, "ink", 0.008)
    out.append(g.finish())

    g = Group("plot_s1", xf)      # foundation + frame
    base(g)
    for x in (-1.95, -0.65, 0.65, 1.95):
        for y in (0.18, 2.2):
            g.box(x, y, 0.12, 0.13, 0.13, 3.35, "wood", 0.012)
    for z in (1.12, 3.4):
        for y in (0.18, 2.2):
            g.box(0, y, z, 4.05, 0.12, 0.13, "wood", 0.012)
        for x in (-1.95, -0.65, 0.65, 1.95):
            g.box(x, 1.2, z, 0.12, 2.1, 0.13, "wood", 0.012)
    for s in (-1, 1):
        g.box(s * 1.3, 2.2, 1.2, 0.08, 0.08, 2.2, "wood", 0, rot=("Y", s * 0.5))
    out.append(g.finish())

    g = Group("plot_s2", xf)      # walls and the front
    g.box(0, 1.2, 0.12, 4.15, 2.24, 3.5, "white", 0.05)
    g.box(0, 1.2, 3.6, 4.35, 2.42, 0.14, "red", 0.03)
    g.box(0, 0.02, 0.12, 4.2, 0.1, 0.3, "red", 0.015)
    g.window(0.72, 0.42, 1.95, 0.5, frame="red", sill=False)
    g.screen("screen_10", y=-0.1, frame="red")
    out.append(g.finish())

    g = Group("plot_s3", xf)      # door, till, stock
    g.door(-1.2, 0.78, 0.86, color="red", frame="white", y=-0.02)
    g.awning(0, 1.24, 4.25, 0.68, "red", "white", 11, y=-0.03, drop=0.2)
    g.box(0.72, -0.28, 0.0, 1.9, 0.34, 0.42, "wood", 0.02)
    g.box(1.35, -0.28, 0.42, 0.26, 0.2, 0.05, "ink", 0.01)
    g.box(1.35, -0.22, 0.46, 0.24, 0.03, 0.2, "ink", 0.01, rot=("X", -0.25))
    for i, col in enumerate(("orange", "yellow", "leaf2", "tblue")):
        g.box(0.0 + i * 0.27, -0.28, 0.42, 0.21, 0.24, 0.1 + 0.05 * (i % 2), col, 0.02)
    crate(g, 1.75, -0.72, 0.0, 0.34); crate(g, 1.42, -0.78, 0.0, 0.26)
    out.append(g.finish())

    g = Group("plot_s4", xf)      # the sign, the lights, open for business
    g.box(0, 0.55, 3.74, 0.08, 0.08, 0.4, "ink", 0)
    for x in (-1.3, 1.3):
        g.box(x, 0.55, 3.74, 0.08, 0.08, 0.4, "ink", 0)
    g.box(0, 0.5, 4.05, 3.5, 0.16, 0.95, "ink", 0.04)
    g.text("OPEN", 0, 0.4, 4.53, 0.78, "yellow", 0.07)
    for k in range(13):
        for z in (4.1, 4.95):
            g.ball(-1.62 + k * 0.27, 0.4, z, 0.035, "white", sub=1, m="lamp")
    tank(g, 1.5, 1.75, 3.74)
    solar(g, -0.7, 1.65, 3.74, 3)
    cols = ("red", "yellow", "leaf2", "tblue", "orange")
    for s in (-1, 1):
        g.cyl(s * 2.45, -1.0, 0.0, 0.03, 2.1, "ink", seg=8)
        lx = s * 2.45
        for k in range(7):
            t = (k + 0.5) / 7
            x = lx + (s * 2.0 - lx) * t
            y = -1.0 + 1.0 * t
            z = 2.1 + 1.45 * t - 0.45 * math.sin(math.pi * t)
            g.poly([(x - 0.1, z), (x + 0.1, z), (x, z - 0.24)], y - 0.01, y + 0.01, cols[k % 5])
    out.append(g.finish())
    return out


# ── The ground the town stands on ───────────────────────────────────

def ground():
    g = Group("ground")
    # cut edge: grass over laterite, like a core sample
    g.ring(0.0001, R_EDGE, -0.16, 0.0, "grass")
    g.ring(0.0001, R_EDGE - 0.03, -0.55, -0.16, "earth")
    g.ring(0.0001, R_EDGE - 0.12, -0.95, -0.55, "earth2")
    g.ring(0.0001, R_EDGE - 0.32, -1.25, -0.95, "earth3")
    g.ring(7.55, R_ROAD[0], 0.0, 0.035, "kerb")
    g.ring(R_ROAD[0], R_ROAD[1], 0.0, 0.012, "road")
    g.ring(R_ROAD[1], R_ROAD[1] + 0.5, 0.0, 0.045, "kerb")
    n = 66
    for i in range(n):
        a = 2 * math.pi * i / n
        g.ring(12.56, 12.64, 0.012, 0.016, "line", seg=264, a0=a, a1=a + math.pi / n)
    # paving joints
    for i in range(110):
        a = 2 * math.pi * i / 110
        g.box(math.cos(a) * 10.95, math.sin(a) * 10.95, 0.035, 1.05, 0.02, 0.003, "stone", 0, rot=("Z", a))
    # zebra crossings
    for p in (1, 4, 7, 10):
        a0 = -math.pi / 2 + (p + 0.5) * STEP
        for k in range(7):
            r = 11.68 + k * 0.29
            g.ring(r, r + 0.16, 0.012, 0.018, "line", seg=264, a0=a0 - 0.035, a1=a0 + 0.035)
    # park
    g.ring(3.2, 4.0, 0.0, 0.03, "sand")
    for k in range(4):
        a = k * math.pi / 2 + 0.4
        g.box(math.cos(a) * 5.8, math.sin(a) * 5.8, 0.0, 3.7, 0.7, 0.028, "sand", 0.0, rot=("Z", a))
    for i in range(PLOTS):
        a = -math.pi / 2 + (i + 0.5) * STEP
        g.box(math.cos(a) * 9.0, math.sin(a) * 9.0, 0.0, 2.7, 0.85, 0.042, "grass2", 0.02, rot=("Z", a))
    ob = g.finish()
    return ob


def scenery():
    g = Group("scenery")
    rnd = random.Random(11)
    kinds = ("round", "palm", "round", "round")
    for i in range(PLOTS):
        a = -math.pi / 2 + (i + 0.5) * STEP
        if i not in (5, 6):
            tree(g, math.cos(a) * 9.9, math.sin(a) * 9.9, 0.05, 0.92 + rnd.random() * 0.2, i, kinds[i % 4])
        for da in (-0.052, 0.052):
            if (i + (da > 0)) % 2:
                lamp(g, math.cos(a + da) * 11.28, math.sin(a + da) * 11.28, 0.03)
    # park trees, kept clear of the paths
    placed = 0
    k = 0
    while placed < 26 and k < 900:
        k += 1
        a, r = rnd.random() * 2 * math.pi, rnd.uniform(4.4, 7.0)
        q = min(abs((a - (j * math.pi / 2 + 0.4) + math.pi) % (2 * math.pi) - math.pi) for j in range(4))
        if q * r < 0.75:
            continue
        x, y = math.cos(a) * r, math.sin(a) * r
        if any((x - px) ** 2 + (y - py) ** 2 < 0.95 for px, py in PARK):
            continue
        PARK.append((x, y))
        tree(g, x, y, 0, rnd.uniform(0.72, 1.2), 40 + placed, ("round", "round", "round", "palm")[placed % 4])
        placed += 1
    # bushes on the outer verge: low, so they never hide a front
    for i in range(48):
        a = rnd.random() * 2 * math.pi
        r = rnd.uniform(14.35, 14.65)
        s = rnd.uniform(0.11, 0.24)
        TREES.setdefault("bush", []).append(Matrix.Translation((math.cos(a) * r, math.sin(a) * r, 0)) @ Matrix.Rotation(i, 4, "Z") @ Matrix.Scale(s, 4))
        CANOPY[0].ball(math.cos(a) * r, math.sin(a) * r, 0.05, s, "leaf", sub=1, squash=0.8, jitter=0.08, seed=i)
    # benches in the park
    for k in range(4):
        a = k * math.pi / 2 + 1.1
        g.box(math.cos(a) * 4.2, math.sin(a) * 4.2, 0.16, 0.24, 0.8, 0.05, "wood", 0.01, rot=("Z", a))
        g.box(math.cos(a) * 4.2, math.sin(a) * 4.2, 0.0, 0.16, 0.6, 0.17, "stone", 0.01, rot=("Z", a))
    return g.finish()


PARK = []


def tower():
    """The middle of town: an earthen Hausa tower with zankwaye on the corners
    and the red square from the wordmark turning on top."""
    g = Group("tower")
    g.cyl(0, 0, 0, 2.9, 0.14, "sand", seg=48, bevel=0.04)
    g.cyl(0, 0, 0.14, 2.3, 0.14, "clay", seg=48, bevel=0.04)

    def tier(z, w0, w1, h, color):
        b = bmesh.new()
        bmesh.ops.create_cone(b, cap_ends=True, segments=4, radius1=w0 / math.sqrt(2), radius2=w1 / math.sqrt(2), depth=h)
        bmesh.ops.transform(b, matrix=Matrix.Translation((0, 0, z + h / 2)) @ Matrix.Rotation(math.pi / 4, 4, "Z"), verts=b.verts)
        bmesh.ops.bevel(b, geom=b.edges[:], offset=0.09, segments=3, profile=0.5, affect="EDGES")
        g._absorb(b, color)

    def pinnacles(z, w, h):
        for sx in (-1, 1):
            for sy in (-1, 1):
                g.cyl(sx * w, sy * w, z - 0.1, 0.19, h, "clay", r2=0.045, seg=12)
        for k in range(4):
            a = k * math.pi / 2
            g.cyl(math.cos(a) * w, math.sin(a) * w, z - 0.1, 0.13, h * 0.55, "clay", r2=0.04, seg=12)

    tier(0.28, 3.0, 2.6, 2.5, "clay"); pinnacles(2.78, 1.16, 0.85)
    tier(2.7, 2.1, 1.75, 2.1, "clay"); pinnacles(4.8, 0.76, 0.7)
    tier(4.72, 1.3, 1.1, 1.5, "clay"); pinnacles(6.2, 0.46, 0.55)
    # relief: interlocked diamonds and bands, white on clay
    for k in range(4):
        R = Matrix.Rotation(k * math.pi / 2, 4, "Z")
        start = len(g.bm.verts)
        for z, y, s in ((3.75, -0.955, 0.52), (1.85, -1.365, 0.6)):
            for q, f in enumerate((1.0, 0.66, 0.32)):
                g.box(0, y - 0.012 * q, z - s * f / 2, s * f, 0.05, s * f, ("cream", "earth2", "cream")[q], 0.0, rot=("Y", math.pi / 4))
            for sx in (-1, 1):
                g.box(sx * s * 1.12, y + 0.0, z - s * 0.21, s * 0.42, 0.05, s * 0.42, "cream", 0.0, rot=("Y", math.pi / 4))
        g.box(0, -0.62, 5.1, 0.3, 0.06, 0.62, "earth3", 0.02)
        g.box(0, -1.45, 0.28, 0.7, 0.1, 0.95, "cream", 0.03)
        g.box(0, -1.48, 0.28, 0.5, 0.1, 0.82, "earth3", 0.02)
        g.bm.verts.ensure_lookup_table()
        bmesh.ops.transform(g.bm, matrix=R, verts=g.bm.verts[start:])
    g.cyl(0, 0, 6.2, 0.05, 1.0, "ink", seg=12)
    return g.finish()


def cube():
    g = Group("cube")
    g.box(0, 0, -0.5, 1.0, 1.0, 1.0, "red", 0.07)
    return g.finish()


def vehicles():
    out = []
    g = Group("keke")     # travels toward +X
    g.box(0.0, 0, 0.17, 1.12, 0.6, 0.09, "ink", 0.02)
    g.box(-0.3, 0, 0.24, 0.55, 0.62, 0.17, "yellow", 0.05)
    for y in (-0.295, 0.295):
        g.box(-0.3, y, 0.36, 0.55, 0.035, 0.2, "yellow", 0.015)
    g.box(0.42, 0, 0.24, 0.26, 0.42, 0.34, "yellow", 0.06)
    g.box(-0.06, 0, 0.92, 1.0, 0.66, 0.08, "yellow", 0.035)
    for x, y in ((-0.52, 0.29), (-0.52, -0.29), (0.36, 0.25), (0.36, -0.25)):
        g.box(x, y, 0.5, 0.035, 0.035, 0.44, "ink", 0)
    g.box(0.4, 0, 0.58, 0.025, 0.46, 0.33, "white", 0, m="glass")
    g.box(-0.55, 0, 0.5, 0.03, 0.56, 0.42, "ink", 0)
    g.box(-0.36, 0, 0.4, 0.36, 0.54, 0.07, "ink", 0.02)
    g.box(0.08, 0, 0.26, 0.2, 0.34, 0.2, "ink", 0.02)
    g.box(0.0, 0.305, 0.3, 0.5, 0.012, 0.06, "green", 0); g.box(0.0, -0.305, 0.3, 0.5, 0.012, 0.06, "green", 0)
    for x, y in ((-0.36, 0.28), (-0.36, -0.28), (0.5, 0.0)):
        g.cyl(x, y, 0.13, 0.13, 0.09, "black", axis="Y", seg=16)
        g.cyl(x, y, 0.13, 0.06, 0.1, "steel", axis="Y", seg=12)
    g.ball(0.565, 0, 0.44, 0.05, "white", sub=2, m="lamp")
    import people
    for who, x, y in (("trader", 0.12, 0.0), ("ankara", -0.33, 0.135), ("kaftan", -0.33, -0.135)):
        people.stamp(g, who, Matrix.Translation((x, y, 0.125)) @ Matrix.Rotation(math.pi / 2, 4, "Z") @ Matrix.Scale(0.41, 4), seated=True)
    out.append(g.finish())
    g = Group("car")
    g.box(0, 0, 0.14, 1.36, 0.64, 0.27, "white", 0.09)
    g.box(-0.08, 0, 0.38, 0.8, 0.56, 0.26, "ink", 0.09)
    g.box(-0.08, 0, 0.6, 0.62, 0.5, 0.05, "white", 0.02)
    g.box(0, 0, 0.24, 1.375, 0.655, 0.05, "green", 0.01)
    for x in (-0.42, 0.42):
        for y in (-0.3, 0.3):
            g.cyl(x, y, 0.13, 0.13, 0.09, "black", axis="Y", seg=16)
            g.cyl(x, y, 0.13, 0.06, 0.1, "steel", axis="Y", seg=12)
    for y in (-0.2, 0.2):
        g.ball(0.67, y, 0.31, 0.05, "white", sub=2, m="lamp")
    out.append(g.finish())
    return out


def crowd():
    """The people, standing still. Only for rendered pictures: in the browser
    they walk (see components/gl/people.ts)."""
    import people
    g = Group("crowd")
    rnd = random.Random(5)
    names = list(people.CAST)
    k = 0
    for i in range(PLOTS):
        for off, r, face in ((0.33, 11.15, 1), (0.41, 10.95, 1), (0.66, 11.2, -1), (0.3 + 0.1 * (i % 3), 10.75, -1)):
            if (i * 3 + k) % 5 == 0:
                k += 1
                continue
            a = -math.pi / 2 + (i + off) * STEP
            who = names[k * 7 % len(names)]
            s = people.SCALE * (0.72 if who in ("boy", "girl") else 1)
            turn = a + (math.pi if face > 0 else 0) + rnd.uniform(-0.25, 0.25)
            people.stamp(g, who, Matrix.Translation((math.cos(a) * r, math.sin(a) * r, 0.036)) @ Matrix.Rotation(turn, 4, "Z") @ Matrix.Scale(s, 4), walk=rnd.uniform(0.5, 1.0))
            k += 1
    return g.finish()


BUILDERS = (b_credible, b_inbookings, b_salesbot, b_zoomguru, b_ytclipper,
            b_iklima, b_memorial, b_pdfgee, b_bliss, b_hulul)


def build(font_dir, people=False):
    for n in ("sign", "cond"):
        FONTS[n] = bpy.data.fonts.load(f"{font_dir}/{n}.ttf")
    static, shop, moving = [], [], []
    CANOPY[:] = [Group("canopy")]
    static.append(ground())
    static.append(scenery())
    static.append(tower())
    for i, fn in enumerate(BUILDERS):
        g = Group(f"b_{i:02d}", plot_xf(i))
        fn(g)
        static.append(g.finish())
    stages = plot_eleven()
    static.append(stages[0])
    shop += stages[1:]
    moving.append(cube())
    moving += vehicles()
    if people:
        moving.append(crowd())
    import trees
    return static, shop, moving, CANOPY.pop().finish(), trees.prototypes()
