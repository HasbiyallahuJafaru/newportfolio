"""Trees with real leaves.

One model of each kind, about 1000 leaves of two triangles. The town only
stores where each copy stands, so forty trees download as five and draw in a
handful of calls. A leaf's normal points out of the crown rather than off its
own surface, which is what makes a mass of flat leaves shade like a tree.

In the light bake, plain blobs stand in for the crowns (see town.tree).
"""
import bmesh
import bpy
import math
import random
from mathutils import Matrix, Vector
from town import lin, mat

UP = Vector((0, 0, 1))


class Plant:
    def __init__(self, seed):
        self.r = random.Random(seed)
        self.v, self.n, self.f, self.c, self.m = [], [], [], [], []

    def leaf(self, p, d, face, n, ln, w, col, k=1.0):
        """A folded diamond from p along d. face: which way the blade looks."""
        side = d.cross(face)
        side = side.normalized() if side.length > 1e-4 else d.orthogonal().normalized()
        lift = side.cross(d) * w * 0.28
        i = len(self.v)
        mid = p + d * ln * 0.45
        self.v += [p, mid + side * w / 2 + lift, p + d * ln, mid - side * w / 2 + lift]
        self.n += [n] * 4
        self.f += [(i, i + 1, i + 2), (i, i + 2, i + 3)]
        self.c += [tuple(x * k for x in lin(col)[:3])] * 2
        self.m += [0, 0]

    def solid(self, rows, col, seg=8, m=1, k=1.0):
        """Tube through (centre, radius) rows: trunks, and dark crown cores."""
        i = len(self.v)
        for j, (p, r) in enumerate(rows):
            ax = (rows[min(j + 1, len(rows) - 1)][0] - rows[max(j - 1, 0)][0]).normalized()
            a = ax.orthogonal().normalized()
            b = ax.cross(a)
            for s in range(seg):
                t = 2 * math.pi * s / seg
                o = a * math.cos(t) + b * math.sin(t)
                self.v.append(p + o * r)
                self.n.append(o)
        c = tuple(x * k for x in lin(col)[:3])
        for j in range(len(rows) - 1):
            for s in range(seg):
                q = i + j * seg + s
                w = i + j * seg + (s + 1) % seg
                self.f += [(q, w, w + seg), (q, w + seg, q + seg)]
                self.c += [c] * 2
                self.m += [m] * 2

    def crown(self, clumps, count, ln, w, cols, droop=0.35, centre=None, core="2C5A2E"):
        total = sum(r.x * r.x for _, r in clumps)
        centre = centre or sum((c for c, _ in clumps), Vector()) / len(clumps)
        low = min(c.z - r.z for c, r in clumps)
        high = max(c.z + r.z for c, r in clumps)
        for c, r in clumps:
            self.solid([(c + UP * r.z * z, max(0.012, r.x * 0.68 * math.sqrt(max(0, 1 - z * z / 0.6)))) for z in (-0.77, -0.4, 0.1, 0.5, 0.77)], core, 7, 0, 0.8)
            made = 0
            while made < count * r.x * r.x / total:
                o = Vector((self.r.gauss(0, 1), self.r.gauss(0, 1), self.r.gauss(0, 1))).normalized()
                deep = self.r.random() ** 2 * 0.3
                p = c + Vector((o.x * r.x, o.y * r.y, o.z * r.z)) * (1.04 - deep)
                made += 1
                if any(((p - c2).x / r2.x) ** 2 + ((p - c2).y / r2.y) ** 2 + ((p - c2).z / r2.z) ** 2 < 0.62 for c2, r2 in clumps if c2 is not c):
                    continue
                n = (o * 0.75 + (p - centre).normalized() * 0.55 + UP * 0.12).normalized()
                d = (o.cross(Vector((self.r.gauss(0, 1), self.r.gauss(0, 1), self.r.gauss(0, 1)))).normalized() + o * 0.55 - UP * droop).normalized()
                shade = (0.55 + 0.45 * (p.z - low) / (high - low)) * (1 - deep * 1.5) * self.r.uniform(0.82, 1.15)
                self.leaf(p, d, (o + Vector((self.r.gauss(0, 0.35), self.r.gauss(0, 0.35), self.r.gauss(0, 0.35)))).normalized(), n,
                          ln * self.r.uniform(0.75, 1.25), w * self.r.uniform(0.8, 1.2), self.r.choice(cols), shade)

    def finish(self, name):
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(v) for v in self.v], [], self.f)
        me.materials.append(mat("leaf"))
        me.materials.append(mat("matte"))
        me.polygons.foreach_set("material_index", self.m)
        me.polygons.foreach_set("use_smooth", [True] * len(self.f))
        a = me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
        a.data.foreach_set("color", [x for c in self.c for _ in range(3) for x in (*c, 1.0)])
        me.uv_layers.new(name="UVMap")
        me.normals_split_custom_set_from_vertices([tuple(n) for n in self.n])
        ob = bpy.data.objects.new(name, me)
        bpy.context.collection.objects.link(ob)
        return ob


def V(*a):
    return Vector(a)


MANGO = ("3F7F3A", "4C9242", "5FA447", "37703A")
NEEM = ("5C9B45", "76B24E", "4D8C40", "8ABF58")
PALM = ("4F9440", "68A84A", "3F7F3C")


def round_(seed, cols):
    t = Plant(seed)
    t.solid([(V(0, 0, -0.03), 0.085), (V(0.01, 0, 0.12), 0.06), (V(-0.015, 0.02, 0.6), 0.05), (V(0.01, 0, 1.0), 0.04)], "8A6A50", 9)
    clumps = [(V(0, 0, 1.52), V(0.46, 0.46, 0.4))]
    for k in range(5):
        a = k * 1.257 + t.r.uniform(-0.25, 0.25)
        q = V(math.cos(a) * 0.33, math.sin(a) * 0.33, 1.22 + t.r.uniform(-0.1, 0.2))
        clumps.append((q, V(0.31, 0.31, 0.26)))
        t.solid([(V(0, 0, 0.8), 0.03), (q * 0.5 + V(0, 0, 0.5), 0.022), (q, 0.014)], "8A6A50", 5)
    t.crown(clumps, 2300, 0.105, 0.058, cols)
    return t


def palm(seed):
    t = Plant(seed)
    bend = [V(0.10 * (z / 2.1) ** 2, 0.03 * math.sin(z), z) for z in (-0.03, 0.1, 0.5, 0.95, 1.4, 1.8, 2.08)]
    t.solid(list(zip(bend, (0.1, 0.075, 0.062, 0.056, 0.052, 0.05, 0.062))), "9A8266", 10)
    top = bend[-1]
    n = 15
    for k in range(n):
        a = k * 2.39996
        rise = 0.95 - 1.25 * k / n
        out = V(math.cos(a), math.sin(a), 0)
        L = t.r.uniform(0.92, 1.12)
        pts = []
        p, d = top.copy(), (out + UP * rise).normalized()
        for _ in range(11):
            pts.append((p.copy(), d.copy()))
            p = p + d * L / 10
            d = (d - UP * 0.155).normalized()
        t.solid([(q, 0.011 * (1.1 - i / 11)) for i, (q, _) in enumerate(pts[::2])], "8FA85A", 4, 0)
        col = PALM[k % 3]
        for i in range(1, 10):
            for h in (0.0, 0.5):
                q = pts[i][0].lerp(pts[i + 1][0], h) if i < 10 else pts[i][0]
                d = pts[i][1]
                side = d.cross(UP).normalized()
                f = (i + h) / 10.5
                ln = 0.34 * math.sin(math.pi * min(1, 0.16 + f * 0.8)) ** 0.7
                for s in (-1, 1):
                    ld = (side * s * 0.85 + d * (0.5 + 0.5 * f) - UP * (0.28 + t.r.uniform(0, 0.16))).normalized()
                    t.leaf(q, ld, UP + d * 0.1, (UP * 0.8 + out * 0.5 + side * s * 0.25).normalized(), ln, 0.036, col, t.r.uniform(0.8, 1.12) * (0.75 + 0.35 * f))
    return t


def cypress(seed):
    t = Plant(seed)
    t.solid([(V(0, 0, -0.03), 0.06), (V(0, 0, 0.35), 0.045)], "8A6A50", 7)
    r = lambda z: 0.27 * math.sin(math.pi * min(1, (0.1 + z / 2.15) ** 0.62)) ** 0.75
    t.solid([(V(0, 0, 0.2 + z), max(0.01, r(z) * 0.8)) for z in (0, 0.2, 0.6, 1.1, 1.6, 1.95)], "24482C", 9, 0)
    for _ in range(1150):
        z, a = t.r.random() ** 1.15 * 1.98, t.r.random() * 6.283
        o = V(math.cos(a), math.sin(a), 0)
        t.leaf(o * r(z) * t.r.uniform(0.82, 1.03) + V(0, 0, 0.2 + z), (UP + o * 0.35 + V(t.r.gauss(0, 0.2), t.r.gauss(0, 0.2), 0)).normalized(), o,
               (o + UP * 0.25).normalized(), 0.12, 0.034, t.r.choice(("2F6338", "3A7340", "295832")), t.r.uniform(0.75, 1.2))
    return t


def bush(seed):
    t = Plant(seed)
    t.crown([(V(0, 0, 0.35), V(0.9, 0.9, 0.62)), (V(0.5, 0.3, 0.25), V(0.6, 0.6, 0.45))], 260, 0.42, 0.2, MANGO + NEEM, 0.1)
    return t


def baobab(seed):
    t = Plant(seed)
    t.solid([(V(0, 0, -0.02), 0.46), (V(0, 0, 0.1), 0.4), (V(0, 0, 0.7), 0.35), (V(0, 0, 1.3), 0.3), (V(0, 0, 1.55), 0.16)], "A98468", 14)
    clumps = [(V(0, 0, 2.12), V(0.42, 0.42, 0.2))]
    for k in range(7):
        a = k * 0.8976
        q = V(math.cos(a) * 0.68, math.sin(a) * 0.68, 1.93 + 0.12 * (k % 2))
        t.solid([(V(math.cos(a) * 0.14, math.sin(a) * 0.14, 1.3), 0.12), (q * 0.55 + V(0, 0, 0.75), 0.06), (q, 0.025)], "A98468", 6)
        clumps.append((q, V(0.34, 0.34, 0.17)))
    t.crown(clumps, 1700, 0.12, 0.06, MANGO, 0.1)
    return t


def tuft(seed):
    t = Plant(seed)
    for k in range(9):
        a = k * 2.4 + t.r.random()
        o = V(math.cos(a), math.sin(a), 0)
        t.leaf(o * t.r.uniform(0, 0.05), (UP + o * t.r.uniform(0.15, 0.7)).normalized(), o, UP, t.r.uniform(0.07, 0.15), 0.014, t.r.choice(("7FA648", "93B455", "6B963F")), t.r.uniform(0.8, 1.15))
    return t


def prototypes():
    return {"round": round_(3, MANGO).finish("tree_round"), "neem": round_(8, NEEM).finish("tree_neem"), "palm": palm(2).finish("tree_palm"),
            "cypress": cypress(1).finish("tree_cypress"), "bush": bush(4).finish("tree_bush"), "baobab": baobab(6).finish("tree_baobab"),
            "tuft": tuft(5).finish("tree_tuft")}
