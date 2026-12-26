"""The people of the town, built on real anatomy.

  blender -b --factory-startup -P blender/people.py -- <human dir> <out.glb> [far]

<human dir> holds MakeHuman's public-domain (CC0) body: base.obj, the .target
morphs, weights.game_engine.json and skin.png (see blender/skin.mjs). Each
person is that body morphed to an African man, woman or child with a face of
their own, stood in a relaxed pose, and dressed: fitted clothes are offset from
the body, loose ones are hung from it.

Every figure is 1.75 tall with joints at the same heights, feet on z=0, facing
-Y. The first UV set is (limb / 8, how much the vertex follows that limb), so
one vertex shader can walk everybody with bending joints. The second is the
skin texture, zero on cloth. "far" writes the skin into the vertex colours
instead, for figures seen from across the street.
"""
import bmesh
import bpy
import json
import math
import numpy as np
import os
import random
import sys
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import town  # noqa: E402
from town import C, lin  # noqa: E402

BODY, LEG_L, LEG_R, ARM_L, ARM_R, HEAD, CLOTH = range(7)
KNEE, HIP, SHOULDER, NECK = 0.50, 0.93, 1.44, 1.52
SCALE = 0.43
TONE = 2.1  # skin colours are stored divided by this; see components/gl/surface.ts
DIR = os.environ.get("HUMAN_DIR", "")

C.update(
    hair="14100E", denim="34506E", khaki="A58A5E", linen="EFE9DC", mint="8FC4B2", lilac="8069A3", coral="D9614C",
    royal="24418F", maroon="701D31", tan="7A4C2D", ank1="E8A11C", ank2="17606A", ank3="B92C3A", char="2C3238",
    pale="D3DFE8", tie="1D2F63",
)

_B = {}
SEEN = set()


def base():
    """The template: vertices, faces, UVs, who follows which bone."""
    if _B:
        return _B
    V, T, F, U, G, g = [], [], [], [], [], ""
    joints = {}
    for l in open(f"{DIR}/base.obj"):
        p = l.split()
        if not p:
            continue
        if p[0] == "v":
            V.append([float(x) for x in p[1:4]])
        elif p[0] == "vt":
            T.append([float(x) for x in p[1:3]])
        elif p[0] == "g":
            g = p[1]
        elif p[0] == "f":
            vs = [int(q.split("/")[0]) - 1 for q in p[1:]]
            if g.startswith("joint-"):
                joints.setdefault(g[6:], set()).update(vs)
            elif g in ("body", "helper-l-eye", "helper-r-eye"):
                F.append(vs)
                U.append([int(q.split("/")[1]) - 1 for q in p[1:]])
                G.append(g)
    n = len(V)
    W = {}
    for k, v in json.load(open(f"{DIR}/weights.game_engine.json"))["weights"].items():
        a = np.zeros(n)
        for i, w in v:
            if i < n:
                a[i] = w
        W[k] = a
    _B.update(V=np.array(V), T=np.array(T), F=F, U=U, G=G, W=W, J={k: sorted(v) for k, v in joints.items()})
    img = bpy.data.images.load(f"{DIR}/skin.png")
    w, h = img.size
    px = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(px)
    _B["skin"] = px.reshape(h, w, 4)[..., :3]
    return _B


_T = {}


def target(name):
    if name not in _T:
        a = np.zeros_like(base()["V"])
        for l in open(f"{DIR}/{name}.target"):
            p = l.split()
            if len(p) == 4 and p[0].isdigit():
                a[int(p[0])] += [float(x) for x in p[1:]]
        _T[name] = a
    return _T[name]


def turn(P, w, pivot, axis, angle):
    """Rotate P about pivot, each point by its own share of the angle."""
    a = (w * angle)[:, None]
    k = np.array(axis, float)
    k /= np.linalg.norm(k)
    r = P - pivot
    return pivot + r * np.cos(a) + np.cross(k, r) * np.sin(a) + k * (r @ k)[:, None] * (1 - np.cos(a))


def ease(x, a, b):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


class Human:
    def __init__(self, name, female=False, child=False, tone=1.0, weight=0.0, face=(), beard=0.0, out=0.13, slim=0.95, far=False, seed=0):
        self.name, self.female, self.far = name, female, far
        self.r = random.Random(seed)
        b = base()
        sex, age = "female" if female else "male", "child" if child else "young"
        P = b["V"] + target(f"african-{sex}-{age}")
        if weight:
            P = P + target(f"universal-{sex}-{age}-averagemuscle-{'max' if weight > 0 else 'min'}weight") * abs(weight)
        for t, k in face:
            P = P + target(t) * k
        P = np.stack([P[:, 0], -P[:, 2], P[:, 1]], 1) * 0.1
        J = lambda n: P[b["J"][n]].mean(0)
        W = b["W"]
        fingers = [k for k in W if k.split("_")[0] in ("index", "middle", "ring", "pinky", "thumb", "hand")]
        self.arm, self.leg = {}, {}
        for tag, s in (("l", 1), ("r", -1)):
            fore = np.clip(W[f"lowerarm_{tag}"] + sum(W[k] for k in fingers if k.endswith(f"_{tag}")), 0, 1)
            arm = np.clip(W[f"upperarm_{tag}"] + fore, 0, 1)
            # let the shoulders drop and bring the feet under the hips
            cl = np.clip(W[f"clavicle_{tag}"] + arm, 0, 1)
            P = turn(P, cl, J(f"{tag}-clavicle"), (0, 1, 0), 0.23 * s)
            P = P - arm[:, None] * np.array([0.014 * s, 0, 0])
            hip = J(f"{tag}-upper-leg")
            leg = np.clip(W[f"thigh_{tag}"] + W[f"calf_{tag}"] + W[f"foot_{tag}"] + W[f"ball_{tag}"], 0, 1)
            an = J(f"{tag}-ankle")
            lean = math.atan2((an[0] - hip[0]) * s + 0.012, hip[2] - an[2])
            P = turn(P, leg, hip, (0, 1, 0), lean * s)
            P = turn(P, np.clip(W[f"foot_{tag}"] + W[f"ball_{tag}"], 0, 1), J(f"{tag}-ankle"), (0, 1, 0), -lean * s)
            sh, el = J(f"{tag}-shoulder"), J(f"{tag}-elbow")
            d0, d1 = (el - sh) / np.linalg.norm(el - sh), np.array([out * s, 0.05, -1.0])
            d1 /= np.linalg.norm(d1)
            P = turn(P, arm, sh, np.cross(d0, d1), math.acos(float(np.clip(d0 @ d1, -1, 1))))
            el, ha = J(f"{tag}-elbow"), J(f"{tag}-hand")
            d0, d1 = (ha - el) / np.linalg.norm(ha - el), np.array([0.03 * s, -0.24, -1.0])
            d1 /= np.linalg.norm(d1)
            P = turn(P, fore, el, np.cross(d0, d1), math.acos(float(np.clip(d0 @ d1, -1, 1))))
            # fingers fall into a loose curl
            curl = np.clip(sum(W[k] for k in fingers if k.endswith(f"_{tag}") and not k.startswith(("hand", "thumb"))), 0, 1)
            P = turn(P, curl, J(f"{tag}-finger-3-1"), (0, 1, 0), 0.35 * s)
            self.arm[s] = arm
            self.leg[s] = np.clip(W[f"thigh_{tag}"] + W[f"calf_{tag}"] + W[f"foot_{tag}"] + W[f"ball_{tag}"], 0, 1)
        skin = np.unique(np.concatenate([np.array(f) for f, g in zip(b["F"], b["G"]) if g == "body"]))
        P[:, 2] -= P[skin, 2].min()
        # Everyone's joints sit at the same heights, so one walk fits all.
        k = 1.75 / P[skin, 2].max()
        z = [0, J("l-knee")[2], J("l-upper-leg")[2], J("l-shoulder")[2], J("neck")[2]]
        up = P[:, 2] > z[4]
        zz = np.interp(P[:, 2], z, [0, KNEE, HIP, SHOULDER, NECK])
        P[:, 2] = np.where(up, NECK + (P[:, 2] - z[4]) * k, zz)
        P[:, :2] *= k
        P[:, 0] *= np.where(up, 1.0, slim)
        P[:, 1] -= P[skin][np.abs(P[skin, 2] - HIP) < 0.1, 1].mean()
        self.P, self.k = P, k
        self.eye = {s: P[b["J"][f"{t}-eye"]].mean(0) for t, s in (("l", 1), ("r", -1))}
        self.head = np.clip(W["head"] + W["neck_01"] * 0.45, 0, 1)
        self.foot = {1: W["foot_l"] + W["ball_l"], -1: W["foot_r"] + W["ball_r"]}
        self.F = [f for f, g in zip(b["F"], b["G"]) if g == "body"]
        self.U = [u for u, g in zip(b["U"], b["G"]) if g == "body"]
        A = np.array([f if len(f) == 4 else f + f[:1] for f in self.F])
        self.quad = A
        e = np.concatenate([A[:, [0, 1]], A[:, [1, 2]], A[:, [2, 3]], A[:, [3, 0]]])
        self.edge = np.unique(np.sort(e[e[:, 0] != e[:, 1]], 1), axis=0)
        self.limb, self.w = self.follow()
        # Cloth bridges over the body's small forms, so ease them out of the
        # chest before anything is fitted to it.
        a = np.maximum(self.arm[1], self.arm[-1])
        m = (P[:, 2] > 0.8) & (P[:, 2] < 1.43) & (a < 0.6) & (self.head < 0.1)
        self.P = P = np.where(m[:, None], self.soften(P, m, 40 if female else 16), P)
        if female and not child:
            P = self.P = self.P.copy()
            A = self.quad
            area = np.zeros(len(P))
            np.add.at(area, A.ravel(), np.repeat(np.linalg.norm(np.cross(P[A[:, 2]] - P[A[:, 0]], P[A[:, 3]] - P[A[:, 1]]), axis=1), 4))
            q = np.nonzero((P[:, 2] > 1.0) & (P[:, 2] < 1.46) & (a < 0.7) & (P[:, 1] < 0) & (self.head < 0.1))[0]
            d = ((P[q][:, None, [0, 2]] - P[q][None][..., [0, 2]]) ** 2).sum(-1)
            g = np.exp(-d / (2 * 0.034 ** 2)) * area[q][None]
            y = (g * P[q, 1][None]).sum(1) / g.sum(1)
            k = ease(P[q, 2], 1.06, 1.12) * ease(P[q, 2], 1.43, 1.36) * ease(np.abs(P[q, 0]), 0.16, 0.12)
            P[q, 1] += (y - 0.004 - P[q, 1]) * k
        self.N = self.normals(P)
        # texture colour under each vertex, for hairlines and for distance
        uv = np.zeros((len(P), 2))
        uv[A.ravel()] = b["T"][np.array([u if len(u) == 4 else u + u[:1] for u in self.U]).ravel()]
        self.uv = np.stack([uv[:, 0] / 2 + (0.5 if female else 0), uv[:, 1]], 1)
        self.tex = self.sample(self.uv)
        self.tone = np.full((len(P), 3), 1.32) * np.array(tone if hasattr(tone, "__len__") else (tone,) * 3)
        if beard:
            self.beard(beard)
        self.cover = np.zeros(len(P), bool)
        self.v, self.f, self.c, self.l, self.s, self.m = [], [], [], [], [], []

    # ── reading the body ──
    def sample(self, uv):
        t = _B["skin"]
        h, w = t.shape[:2]
        s = t[np.clip((uv[:, 1] * h).astype(int), 0, h - 1), np.clip((uv[:, 0] * w).astype(int), 0, w - 1)]
        return np.where(s <= 0.04045, s / 12.92, ((s + 0.055) / 1.055) ** 2.4)

    def normals(self, P):
        A = self.quad
        fn = np.cross(P[A[:, 2]] - P[A[:, 0]], P[A[:, 3]] - P[A[:, 1]])
        n = np.zeros_like(P)
        for k in range(4):
            np.add.at(n, A[:, k], fn)
        return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)

    def follow(self):
        n = len(self.P)
        limb, w = np.zeros(n, int), np.zeros(n)
        for a, i in ((self.head, HEAD), (self.leg[-1], LEG_L), (self.leg[1], LEG_R), (self.arm[-1], ARM_L), (self.arm[1], ARM_R)):
            m = a > w
            limb[m], w[m] = i, a[m]
        w[w < 0.02] = 0
        limb[w == 0] = BODY
        return limb, w

    def soften(self, P, m, n, k=0.6):
        E = self.edge[m[self.edge[:, 0]] & m[self.edge[:, 1]]]
        cnt = np.zeros(len(P))
        np.add.at(cnt, E[:, 0], 1)
        np.add.at(cnt, E[:, 1], 1)
        for _ in range(n):
            s = np.zeros_like(P)
            np.add.at(s, E[:, 0], P[E[:, 1]])
            np.add.at(s, E[:, 1], P[E[:, 0]])
            ok = cnt > 0
            P = P.copy()
            P[ok] += (s[ok] / cnt[ok][:, None] - P[ok]) * k
        return P

    def beard(self, k):
        P = self.P
        c = (self.eye[1] + self.eye[-1]) / 2
        h = P - c
        low = ease(-h[:, 2], 0.045, 0.075) * ease(P[:, 2], NECK - 0.0, NECK + 0.03)
        mouth = np.exp(-((h[:, 0] / 0.026) ** 2 + ((h[:, 2] + 0.071) / 0.011) ** 2) ** 2)
        self.tone *= (1 - k * low * (1 - mouth) * (h[:, 1] < 0.09))[:, None]

    # ── writing the figure ──
    def put(self, V, F, color, limb, w, uv=None, fine=None):
        """V points, F index lists, color a name / per-face list / per-vertex rgb."""
        i = len(self.v)
        self.v += [tuple(p) for p in V]
        n = len(V)
        limb = np.broadcast_to(limb, n)
        w = np.broadcast_to(w, n)
        self.l += list(zip(limb.tolist(), w.tolist()))
        for j, f in enumerate(F):
            self.f.append([i + q for q in f])
            self.m.append(int(bool(fine and fine[j])))
            if isinstance(color, str):
                self.c.append([lin(C.get(color, color))[:3]] * len(f))
            elif isinstance(color, list):
                self.c.append([lin(C.get(color[j], color[j]))[:3]] * len(f))
            else:
                self.c.append([tuple(color[q]) for q in f])
            self.s.append(uv[j] if uv else [(0.0, 0.0)] * len(f))

    def finish_body(self):
        """The skin that shows, and the eyes."""
        T = base()["T"]
        half = 0.5 if self.female else 0.0
        deep, e = self.cover.copy(), self.edge
        for _ in range(2):  # leave a margin of skin inside every opening
            rim = np.zeros(len(deep), bool)
            rim[e[~deep[e[:, 0]], 1]] = True
            rim[e[~deep[e[:, 1]], 0]] = True
            deep &= ~rim
        self.hide = deep
        keep = [j for j, f in enumerate(self.F) if not all(self.hide[q] for q in f)]
        used = np.unique(np.concatenate([self.F[j] for j in keep]))
        P, e1 = self.P, self.eye[1]
        idx = {q: i for i, q in enumerate(used.tolist())}
        col = self.tone * self.tex if self.far else self.tone / TONE
        SEEN.update(tuple(tuple(T[u]) for u in self.U[j]) + (self.female,) for j in keep)
        uv = None if self.far else [[(T[u][0] / 2 + half, T[u][1]) for u in self.U[j]] for j in keep]
        self.put(self.P[used], [[idx[q] for q in self.F[j]] for j in keep], col[used], self.limb[used], self.w[used], uv,
                 [self.head[f[0]] > 0.9 and P[f[0], 1] < e1[1] + 0.022 and abs(P[f[0], 0]) < 0.054 and e1[2] - 0.088 < P[f[0], 2] < e1[2] + 0.022 for f in (self.F[j] for j in keep)])
        for s, c in self.eye.items():
            r = 0.0128 * self.k / 1.03
            rows, seg, V, F, U = 7, 14, [], [], []
            for i in range(rows + 1):
                a = i / rows * 1.35
                for k in range(seg):
                    t = 2 * math.pi * k / seg
                    o = (math.sin(a) * math.cos(t), -math.cos(a), math.sin(a) * math.sin(t))
                    V.append(c + np.array(o) * r)
                    # the eye picture sits in a spare corner of the skin
                    U.append((0.8475 / 2 + half + o[0] * 0.0355, 0.075 + o[2] * 0.071))
            for i in range(rows):
                for k in range(seg):
                    F.append([(i + 1) * seg + k, (i + 1) * seg + (k + 1) % seg, i * seg + (k + 1) % seg, i * seg + k])
            if self.far:
                self.put(V, F, self.sample(np.array(U)), HEAD, 1.0)
            else:
                self.put(V, F, np.full((len(V), 3), 1 / TONE), HEAD, 1.0, [[U[q] for q in f] for f in F], [True] * len(F))

    # ── fitted clothes ──
    def shell(self, m, off, color, soft=6, crease=0.0, hem=0.006, hide=0.012, level=(), tube=None, shape=None, freq=(16, 16, 7)):
        """Cloth over the vertices in m, off away from the skin."""
        P = self.soften(self.P, m, soft)
        N = self.soften(self.N, m, 3)
        N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
        off = np.broadcast_to(off, len(P)).astype(float)
        gap = ((P - self.P) * N).sum(1)
        P = P + N * (off + np.maximum(0, -gap))[:, None]
        used = np.nonzero(m)[0]
        if tube is not None:
            # trouser legs fall straight from the thigh instead of hugging the calf
            for s in (1, -1):
                leg = m & (self.leg[s] > 0.6) & (P[:, 2] < 0.86)
                zs = np.linspace(0.04, 0.86, 18)
                mid = [self.P[(self.leg[s] > 0.6) & (np.abs(self.P[:, 2] - z) < 0.03)][:, :2] for z in zs]
                mid = np.array([(p.min(0) + p.max(0)) / 2 for p in mid])
                mid[:3] = mid[3]
                q = np.nonzero(leg)[0]
                z = P[q, 2]
                c = np.stack([np.interp(z, zs, mid[:, 0]), np.interp(z, zs, mid[:, 1])], 1)
                d = P[q, :2] - c
                n = np.maximum(np.linalg.norm(d, axis=1), 1e-5)
                R = np.interp(z, [tube, 0.5, 0.86], [0.071, 0.076, 0.092])
                k = ease(z, 0.86, 0.74)
                # no wider than the calf needs, no tighter than the cut
                want = np.maximum(R, np.minimum(n, R + 0.008))
                P[q, :2] = c + d / n[:, None] * (n + (want - n) * k)[:, None]
        if crease:
            for q in used:
                p = P[q]
                k = noise.noise(Vector((p[0] * freq[0], p[1] * freq[1], p[2] * freq[2] + 3.1 * self.r.random() * 0))) + 0.5 * noise.noise(Vector((p[0] * 31, p[1] * 31, p[2] * 40)))
                bend = 0.5 + 1.3 * math.exp(-((p[2] - 1.17) / 0.07) ** 2) + 1.2 * math.exp(-((p[2] - KNEE) / 0.08) ** 2) + 1.4 * math.exp(-((p[2] - 0.13) / 0.06) ** 2)
                P[q] = p + N[q] * crease * k * bend * min(1.0, 0.35 + abs(p[2] - 0.95) * 6)
        if shape:
            P[used] = shape(P[used])
        F = [f for f in self.F if all(m[q] for q in f)]
        idx = {q: i for i, q in enumerate(used.tolist())}
        # turn the open edges in, so cloth has thickness
        cnt = {}
        for f in F:
            for a, b in zip(f, f[1:] + f[:1]):
                cnt[(a, b)] = cnt.get((a, b), 0) + 1
        rim = [(a, b) for a, b in cnt if (b, a) not in cnt]
        for q in {x for e in rim for x in e}:
            for z, sleeve in level:
                if abs(P[q][2] - z) < 0.09 and sleeve == (self.limb[q] in (ARM_L, ARM_R) and self.w[q] > 0.5):
                    P[q] = (P[q][0], P[q][1], z)
        V, L, w = list(P[used]), list(self.limb[used]), list(self.w[used])
        inner, fold = {}, {}
        for q in {x for e in rim for x in e}:
            fold[q] = len(V)
            V.append(P[q])
            L.append(self.limb[q])
            w.append(self.w[q])
            inner[q] = len(V)
            V.append(P[q] - N[q] * max(hem, off[q] * 0.9))
            L.append(self.limb[q])
            w.append(self.w[q])
        G = [[idx[q] for q in f] for f in F] + [[fold[b], fold[a], inner[a], inner[b]] for a, b in rim]
        if callable(color):
            col = [color(np.mean([V[q] for q in f], 0)) for f in G]
        else:
            col = color
        self.put(V, G, col, np.array(L), np.array(w))
        if hide:
            self.cover |= m
        return P

    # ── hung clothes ──
    def support(self, z, m, seg, cy, band=0.03):
        p = self.P[m & (np.abs(self.P[:, 2] - z) < band)]
        a = np.arange(seg) * 2 * math.pi / seg
        u = np.stack([np.cos(a), np.sin(a)], 1)
        if len(p) < 3:
            return None
        h = ((p[:, :2] - [0, cy]) @ u.T).max(0)
        # the outline of the hull itself, from its supporting lines
        c = np.cos(a[:, None] - a[None, :])
        return np.where(c > 0.15, h[None, :] / np.maximum(c, 0.15), 9).min(1)

    def drape(self, z0, hem, m, color, slack=0.018, flare=0.03, folds=0.02, seg=72, rows=26, n=11, cling=0.10, grow=9.0, band=0.03, yoke=None, bvh=None, neck=0.0, under=None, trunk=False, hang=None, close=True, sway=True, cy=0.0, limb=None):
        """Hang cloth from height z0 down to hem over the body parts in m. It
        never tucks back in faster than cling, and folds deepen as it falls."""
        ang = np.arange(seg) * 2 * math.pi / seg
        ph = [self.r.uniform(0, 6.28) for _ in range(4)]
        r, rings, zs = None, [], []
        for i in range(rows + 1):
            t = i / rows
            z = z0 + (hem - z0) * t
            h = self.support(z, m, seg, cy, band)
            dz = (z0 - hem) / rows
            if h is None:
                h = np.zeros(seg)
            h = h + slack * min(1.0, 0.35 + t * 4)
            r = h if r is None else np.minimum(np.maximum(h, r - cling * dz), r + grow * dz)
            for _ in range(2):
                a = (np.roll(r, 1) + r * 2 + np.roll(r, -1)) / 4
                r = a if grow < 9 else np.maximum(h * 0.985, a)
            rings.append(r.copy())
            zs.append(z)
        V = []
        for i, (z, r) in enumerate(zip(zs, rings)):
            fall = float(ease(z, min(z0 - 0.12, HIP + 0.12), hem))
            wob = np.sin(ang * n + ph[0] + 0.7 * np.sin(z * 4 + ph[1])) * 0.6 + np.sin(ang * (n * 2 - 3) + ph[2] + z * 2.5) * 0.4
            wob = np.sign(wob) * np.abs(wob) ** 0.8
            small = np.array([noise.noise(Vector((math.cos(a) * 3, math.sin(a) * 3, z * 9 + ph[3]))) for a in ang]) * 0.006
            q = r + flare * fall + folds * fall * wob + small * (1 if i > 2 else 0)
            zz = np.full(seg, z)
            if hang is not None:
                top = z0 - 0.18
                h = hang(ang)
                zz = np.where(z < top, top + (h - top) * (top - z) / (top - hem), z)
            V += [(math.cos(a) * x, cy + math.sin(a) * x, y) for a, x, y in zip(ang, q, zz)]
        if yoke:
            # over the shoulders the cloth lies on what is underneath
            self.surface(True)
            self.bvh = bvh or self.bvh
            R = np.hypot(np.array(V[:seg])[:, 0], np.array(V[:seg])[:, 1] - cy)
            ts = np.sin(np.linspace(0, 0.93, 9) * math.pi / 2)
            Z = np.zeros((9, seg))
            for i, t in enumerate(ts):
                for k, a in enumerate(ang):
                    x = yoke + (R[k] - yoke) * t
                    hit = self.bvh.ray_cast(Vector((math.cos(a) * x, cy + math.sin(a) * x, 1.515)), Vector((0, 0, -1)))[0]
                    Z[i, k] = max(hit.z if hit else z0, z0) + slack * (0.35 + 0.4 * t)
            for _ in range(3):
                Z = (np.roll(Z, 1, 1) + 2 * Z + np.roll(Z, -1, 1)) / 4
                Z[1:-1] = (Z[:-2] + 2 * Z[1:-1] + Z[2:]) / 4
            Z = np.minimum.accumulate(Z, 0)
            top = [(math.cos(a) * (yoke + (R[k] - yoke) * t), cy + math.sin(a) * (yoke + (R[k] - yoke) * t), Z[i, k]) for i, t in enumerate(ts) for k, a in enumerate(ang)]
            if neck:  # and up the neck, under the scarf round the face
                top = [(x * 0.95, cy + (y - cy) * 0.95, z + neck) for x, y, z in top[:seg]] + top
                rows += 1
            V = top + V
            if under:
                self.cull(under, trunk)
            for j, p in enumerate(V):  # stay clear of what is underneath
                loc, nrm, _, dist = self.bvh.find_nearest(Vector(p))
                if (Vector(p) - loc).dot(nrm) < 0.012 and dist < 0.06 and p[2] > z0 - 0.2:
                    V[j] = tuple(loc + nrm * 0.014)
            G = np.array(V).reshape(-1, seg, 3)
            for _ in range(2):  # and even out where it was pushed
                M = (np.roll(G, 1, 1) + np.roll(G, -1, 1)) / 4 + G / 2
                M[1:-1] = M[1:-1] / 2 + (G[:-2] + G[2:]) / 4
                k = ease(G[..., 2], z0 - 0.32, z0 - 0.2)[..., None]
                G = G + (M - G) * k
            V = [tuple(p) for p in G.reshape(-1, 3)]
            rows += 9
        F, col = [], []
        for i in range(rows):
            for k in range(seg):
                F.append([(i + 1) * seg + k, (i + 1) * seg + (k + 1) % seg, i * seg + (k + 1) % seg, i * seg + k])
                col.append(color(i, k) if callable(color) else color)
        # the inside of the hem
        o, last = len(V) + seg, rows * seg
        V = [tuple(p) for p in V] + [tuple(p) for p in V[last:last + seg]]
        for k in range(seg):
            x, y, z = V[last + k]
            V.append((x * 0.93, cy + (y - cy) * 0.93, z + 0.03))
        for k in range(seg):
            F.append([o + k, o + (k + 1) % seg, o - seg + (k + 1) % seg, o - seg + k])
            col.append(color(rows - 1, k) if callable(color) else color)
        V = np.array(V)
        if limb is not None:
            L, w = np.full(len(V), limb), np.ones(len(V))
        else:
            low = (V[:, 2] < HIP) & sway
            L, w = np.where(low, CLOTH, BODY), np.ones(len(V))
        self.put(V, F, col, L, w)

    # ── things laid on a surface ──
    def cull(self, z, trunk=False):
        """Drop cloth nobody will see, before something is hung over it."""
        keep = [not all(self.v[q][2] > z and math.hypot(self.v[q][0], self.v[q][1] - 0.02) > 0.1 and (not trunk or self.l[q][1] < 0.3 or self.l[q][0] not in (ARM_L, ARM_R)) for q in f) for f in self.f]
        for k in ("f", "c", "s", "m"):
            setattr(self, k, [a for a, b in zip(getattr(self, k), keep) if b])

    def surface(self, skin=False):
        n = len(self.v)
        V = [Vector(v) for v in self.v] + ([Vector(p) for p in self.P] if skin else [])
        self.bvh = BVHTree.FromPolygons(V, self.f + ([[n + q for q in f] for f in self.F] if skin else []))

    def strap(self, xz, r, color, lift=0.006, seg=6, back=()):
        """A cord lying on the front of whatever is worn, through x,z points,
        then on over the shoulder through any plain x,y,z points."""
        pts = []
        for (x0, z0), (x1, z1) in zip(xz, xz[1:]):
            for i in range(5):
                t = i / 5
                pts.append((x0 + (x1 - x0) * t, z0 + (z1 - z0) * t))
        pts.append(xz[-1])
        out = []
        for x, z in pts:
            hit = self.bvh.ray_cast(Vector((x, -1, z)), Vector((0, 1, 0)))[0]
            out.append((x, (hit.y if hit else 0) - lift, z, r))
        for x, y in back:
            hit = self.bvh.ray_cast(Vector((x, y, 1.62)), Vector((0, 0, -1)))[0]
            out.append((x, y, (hit.z if hit else 1.45) + lift, r))
        self.tube(out, color, seg=seg)

    def lay(self, xs, zs, color, thick=0.004, back=False, limb=None, bulge=0.0, n=7, taut=0):
        """A panel pressed onto the front: a placket, a bib, a pocket. xs is a
        width, or a function of height giving (left, right)."""
        s = 1 if back else -1
        nz, nx = max(2, int(abs(zs[1] - zs[0]) / 0.025) + 1), n
        V, F, col, L, w = [], [], [], [], []
        for i in range(nz + 1):
            z = zs[0] + (zs[1] - zs[0]) * i / nz
            a, b = xs(z) if callable(xs) else (-xs / 2, xs / 2)
            for k in range(nx + 1):
                x = a + (b - a) * k / nx
                hit = self.bvh.ray_cast(Vector((x, s, z)), Vector((0, -s, 0)))
                y = hit[0].y if hit[0] else 0.0
                e = 0.0 if i in (0, nz) or k in (0, nx) else 1.0
                V.append((x, y + s * (thick * (0.1 + 0.9 * e) + bulge * e), z))
                f = self.f[hit[2]][0] if hit[0] else 0
                L.append(limb if limb is not None else self.l[f][0])
                w.append(1.0 if limb is not None else self.l[f][1])
        Y = np.array([p[1] for p in V]).reshape(nz + 1, nx + 1) * s
        for _ in range(taut):  # stretch over hollows
            M = np.pad(Y, 1, mode="edge")
            Y = np.maximum(Y, (M[:-2, 1:-1] + M[2:, 1:-1] + M[1:-1, :-2] + M[1:-1, 2:]) / 4)
        V = [(p[0], y * s, p[2]) for p, y in zip(V, Y.ravel())]
        for i in range(nz):
            for k in range(nx):
                a = i * (nx + 1) + k
                F.append([a, a + 1, a + nx + 2, a + nx + 1] if not back else [a, a + nx + 1, a + nx + 2, a + 1])
                col.append(color(i, k) if callable(color) else color)
        self.put(V, F, col, np.array(L), np.array(w))

    def tube(self, pts, color, limb=BODY, seg=8, w=1.0):
        P = [Vector(p[:3]) for p in pts]
        V, F = [], []
        a = None
        for i, p in enumerate(P):
            ax = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
            a = (a - ax * a.dot(ax)).normalized() if a else ax.orthogonal().normalized()
            b = ax.cross(a)
            for k in range(seg):
                t = 2 * math.pi * k / seg
                V.append(p + (a * math.cos(t) + b * math.sin(t)) * pts[i][3])
        for i in range(len(P) - 1):
            for k in range(seg):
                F.append([i * seg + k, i * seg + (k + 1) % seg, (i + 1) * seg + (k + 1) % seg, (i + 1) * seg + k])
        F += [list(range(seg))[::-1], [(len(P) - 1) * seg + k for k in range(seg)]]
        self.put(V, F, color, limb, w)

    def blob(self, c, r, color, limb=BODY, rough=0.0, sub=3, w=1.0, box=0.0, freq=40):
        b = bmesh.new()
        bmesh.ops.create_icosphere(b, subdivisions=sub, radius=1)
        V = []
        for v in b.verts:
            p = v.co.copy()
            if box:
                p = Vector([math.copysign(abs(q) ** (1 - box), q) for q in p])
            p = Vector((p.x * r[0], p.y * r[1], p.z * r[2]))
            if rough:
                p *= 1 + rough * noise.noise(p * freq)
            V.append(Vector(c) + p)
        F = [[v.index for v in f.verts] for f in b.faces]
        b.free()
        self.put(V, F, color, limb, w)

    # ── wardrobe ──
    def z(self, lo, hi):
        return (self.P[:, 2] > lo) & (self.P[:, 2] < hi)

    def trunk(self):
        return (np.maximum(self.arm[1], self.arm[-1]) < 0.5) & (self.head < 0.3)

    def lower(self):
        return (np.maximum(self.arm[1], self.arm[-1]) < 0.3) & (self.head < 0.3)

    def throat(self, z=1.505):
        """Everything a neckline leaves out: the neck and head above it."""
        P = self.P
        ring = P[(np.abs(P[:, 2] - 1.545) < 0.02) & (self.head > 0.4)]
        cy = (ring[:, 1].min() + ring[:, 1].max()) / 2
        up = P[:, 2] > z + 0.02 + 0.42 * (P[:, 1] - cy)
        return up & (np.hypot(P[:, 0], P[:, 1] - cy) < 0.092) | (self.head > 0.8)

    def shirt(self, color, sleeve=0.45, loose=0.012, bottom=0.86, neck=1.505, crease=0.008):
        """sleeve: 1 to the wrist, 0.45 to above the elbow, 0 none."""
        a = np.maximum(self.arm[1], self.arm[-1])
        far = np.abs(self.P[:, 0])
        cut = {1.0: 0.905, 0.45: 1.215, 0: 9}[sleeve]
        m = np.where(a > 0.5, self.P[:, 2] > cut, self.P[:, 2] > bottom) & ~self.throat(neck)
        off = loose + np.where(a > 0.5, 0.004 + (0.012 if sleeve == 0.45 else 0.0) * ease(self.P[:, 2], 1.36, 1.2), 0) + (0.006 if bottom > 0.9 else 0.02) * ease(self.P[:, 2], 1.15, 0.98) * (a < 0.5)
        return self.shell(m, off, color, soft=14, crease=crease, level=((cut, True), (bottom, False)))

    def trousers(self, color, bottom=0.05, loose=0.014, crease=0.010):
        m = self.z(bottom, 1.03) & (np.maximum(self.arm[1], self.arm[-1]) < 0.3)
        return self.shell(m, loose + 0.022 * ease(self.P[:, 2], 0.62, 0.3), color, soft=16, crease=crease, level=((bottom, False), (1.02, False)), tube=bottom)

    def shoes(self, color, sole="black", top=0.085):
        """Lofted round the foot, so toes never print through."""
        seg = 28
        a = np.arange(seg) * 2 * math.pi / seg
        u = np.stack([np.cos(a), np.sin(a)], 1)
        c = np.maximum(np.cos(a[:, None] - a[None, :]), 0.12)
        P = self.P
        for s in (1, -1):
            foot = P[(self.foot[s] > 0.3) & (P[:, 2] < 0.16)]
            toe, heel = foot[:, 1].min(), foot[:, 1].max()
            V, col = [], []
            rings = [(0.0, 0.004, sole), (0.004, 0.009, sole), (0.016, 0.009, sole), (0.0165, 0.005, color), (0.03, 0.006, color)]
            rings += [(0.03 + (top - 0.03) * t, 0.006, color) for t in (0.25, 0.5, 0.75, 1)] + [(top - 0.012, -0.004, color)]
            for z, o, cc in rings:
                # what is still under this height: the shoe slopes up from the toes
                p = foot[(foot[:, 2] > z - 0.004) & (foot[:, 2] < max(z + 0.022, 0.05))]
                mid = (p[:, :2].min(0) + p[:, :2].max(0)) / 2
                h = ((p[:, :2] - mid) @ u.T).max(0)
                R = np.where(np.cos(a[:, None] - a[None, :]) > 0.12, h[None, :] / c, 9).min(1) + o
                for _ in range(2):
                    R = (np.roll(R, 1) + 2 * R + np.roll(R, -1)) / 4 + 0.0006
                q = np.concatenate([mid + u * R[:, None], np.full((seg, 1), z)], 1)
                q[:, 2] += np.where(q[:, 1] < toe + 0.05, 0.006 * (toe + 0.05 - q[:, 1]) / 0.05, 0) * (z < 0.02)
                V.append(q)
                col.append(cc)
            F = [[i * seg + k, i * seg + (k + 1) % seg, (i + 1) * seg + (k + 1) % seg, (i + 1) * seg + k] for i in range(len(V) - 1) for k in range(seg)]
            cl = [col[min(i + 1, len(V) - 1)] if i != 2 else sole for i in range(len(V) - 1) for _ in range(seg)]
            F.append(list(range(seg))[::-1]); cl.append(sole)
            self.put(np.concatenate(V), F, cl, LEG_R if s > 0 else LEG_L, 1.0)
            self.cover |= (self.foot[s] > 0.3) & (P[:, 2] < top + 0.012)

    def hair(self, h=0.012, rough=0.004, edge=0.017, color="hair"):
        """Lift the scalp wherever the photographed skin says there is hair."""
        lum = self.tex @ [0.3, 0.6, 0.1]
        m = (lum < edge) & (self.head > 0.9) & (self.P[:, 2] > self.eye[1][2] - 0.05) & (self.P[:, 1] > self.eye[1][1] + 0.012)
        e = self.edge
        for _ in range(2):  # fill pinholes
            c = np.zeros(len(m))
            np.add.at(c, e[:, 0], m[e[:, 1]])
            np.add.at(c, e[:, 1], m[e[:, 0]])
            m |= (c >= 3) & (self.head > 0.9) & (self.P[:, 1] > self.eye[1][1] + 0.012)
        d = m.astype(float)
        for _ in range(5):
            s, n = np.zeros(len(m)), np.zeros(len(m))
            for a, b in ((0, 1), (1, 0)):
                np.add.at(s, e[:, a], d[e[:, b]])
                np.add.at(n, e[:, a], 1)
            d = np.where(m, np.minimum(d, s / np.maximum(n, 1)), 0)
        off = -0.003 + (h + 0.004) * ease(d, 0.45, 0.95)
        P = self.soften(self.P, m, 2) + self.N * off[:, None]
        for q in np.nonzero(m)[0]:
            p = Vector(P[q])
            P[q] = P[q] + self.N[q] * rough * (noise.noise(p * 90) + noise.noise(p * 210)) * float(ease(d[q], 0.4, 1))
        used = np.nonzero(m)[0]
        idx = {q: i for i, q in enumerate(used.tolist())}
        self.put(P[used], [[idx[q] for q in f] for f in self.F if all(m[q] for q in f)], color, self.limb[used], self.w[used])

    def crown(self):
        """Middle of the skull, seen from above, and its top."""
        p = self.P[(self.head > 0.95) & (self.P[:, 2] > self.eye[1][2] + 0.05)]
        return float((p[:, 1].min() + p[:, 1].max()) / 2), float(p[:, 2].max())

    def hat(self, color, z0, z1, slack=0.006, taper=0.05, seg=48, rows=7, dome=0.0):
        cy, top = self.crown()
        m = self.head > 0.95
        r0 = self.support(self.eye[1][2] + z0, m, seg, cy, 0.012) + slack
        ang = np.arange(seg) * 2 * math.pi / seg
        V, F, col = [], [], []
        prof = [(i / rows, 1 - taper * i / rows) for i in range(rows + 1)] + [(1.03 + dome * 0.6, 0.86), (1.05 + dome * 0.9, 0.5), (1.06 + dome, 0.02)]
        for t, k in prof:
            for a, r in zip(ang, r0):
                V.append((math.cos(a) * r * k, cy + math.sin(a) * r * k + 0.004 * t, self.eye[1][2] + z0 + (z1 - z0) * t + (0.012 * math.sin(a) if t <= 1 else 0.012 * math.sin(a) * k)))
        for i in range(len(prof) - 1):
            for k in range(seg):
                F.append([i * seg + k, i * seg + (k + 1) % seg, (i + 1) * seg + (k + 1) % seg, (i + 1) * seg + k])
                col.append(color(i, k) if callable(color) else color)
        self.put(V, F, col, HEAD, 1.0)

    def collar(self, color, h=0.03, slack=0.004, z=1.487, open_=0.0):
        m = (self.head > 0.1) & (self.head < 0.75) & (np.maximum(self.arm[1], self.arm[-1]) < 0.1)
        cy = float(self.P[m & (np.abs(self.P[:, 2] - z - 0.02) < 0.02), 1].mean())
        seg = 40
        ang = np.arange(seg) * 2 * math.pi / seg
        r = self.support(z + 0.02, m & (np.abs(self.P[:, 0]) < 0.09), seg, cy, 0.02) + slack
        V = []
        for dz, k in ((-0.02, 0.012), (0.0, 0.007), (h, 0.002), (h + 0.003, -0.003), (h * 0.3, -0.004)):
            V += [(math.cos(a) * (q + k), cy + math.sin(a) * (q + k), z + dz + 0.018 * math.sin(a)) for a, q in zip(ang, r)]
        F = [[i * seg + k, i * seg + (k + 1) % seg, (i + 1) * seg + (k + 1) % seg, (i + 1) * seg + k] for i in range(4) for k in range(seg)
             if not (open_ and abs(((ang[k] + ang[1] / 2) - 1.5 * math.pi)) < open_)]
        self.put(V, F, color, BODY, 1.0)

    def finish(self):
        me = bpy.data.meshes.new(f"who_{self.name}")
        me.from_pydata([tuple(map(float, v)) for v in self.v], [], self.f)
        me.materials.append(town.mat("matte"))
        if not self.far:  # faces keep every vertex when the file is packed
            me.materials.append(town.mat("face"))
            me.polygons.foreach_set("material_index", self.m)
        me.polygons.foreach_set("use_smooth", [True] * len(self.f))
        nl = len(me.loops)
        vi = np.empty(nl, int)
        me.loops.foreach_get("vertex_index", vi)
        L = np.array(self.l, float)
        for nm, uv in (("UVMap", np.stack([L[vi, 0] / 8, L[vi, 1]], 1)), ("Skin", np.array([u for s in self.s for u in s], float))):
            me.uv_layers.new(name=nm).data.foreach_set("uv", uv.ravel())
        c = np.ones((nl, 4), np.float32)
        c[:, :3] = np.array([q for s in self.c for q in s])
        me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER").data.foreach_set("color", np.clip(c, 0, 1).ravel())
        ob = bpy.data.objects.new(me.name, me)
        bpy.context.collection.objects.link(ob)
        return ob


# ── The cast ────────────────────────────────────────────────────────

def hula(a, b, c):
    def f(i, k):
        if i in (1, 4):
            return b if k % 4 < 2 else a
        if i in (2, 3):
            return c if (k + i) % 4 < 2 else a
        return a
    return f


def p_kaftan(far):
    h = Human("kaftan", tone=1.25, face=(("head-oval", 0.6), ("smile", 0.35), ("chin-height-incr", 0.3)), beard=0.5, far=far, seed=1)
    h.shoes("tan", "ink"); h.trousers("linen", bottom=0.06)
    h.shirt("linen", 1.0, loose=0.014, bottom=1.1, crease=0.008)
    h.drape(1.33, 0.43, h.trunk() & (np.maximum(h.arm[1], h.arm[-1]) < 0.3), "linen", yoke=0.078, under=1.16, trunk=True, cy=0.02, slack=0.028, flare=0.035, folds=0.018)
    h.collar("linen", 0.024, 0.006, z=1.497)
    h.surface(); h.lay(0.034, (1.10, 1.465), "gold", 0.004, taut=30); h.lay(0.02, (1.112, 1.462), "linen", 0.0065, taut=30)
    h.finish_body(); h.hair(0.004); h.hat(hula("white", "ank3", "green"), 0.052, 0.155)
    return h


def p_riga(far):
    h = Human("riga", tone=0.95, weight=0.45, face=(("head-round", 0.6), ("nose-scale-horiz-incr", 0.5), ("head-age-incr", 0.6), ("smile", 0.3)), beard=0.62, far=far, seed=2, out=0.2)
    h.shoes("ink", "black"); h.trousers("pale", bottom=0.06)
    h.drape(1.2, 0.5, h.trunk(), "pale", slack=0.015, flare=0.02, folds=0.01)
    arms = (np.maximum(h.arm[1], h.arm[-1]) > 0.02) & (h.P[:, 2] > 0.76)
    m = (h.trunk() | arms) & (h.head < 0.35)
    h.shirt("pale", 1.0, loose=0.012, bottom=1.25)
    # open at the sides, gathered up over the arms
    h.drape(1.35, 0.34, m, "tblue2", yoke=0.074, cy=0.02, slack=0.03, flare=0.035, folds=0.03, n=9, cling=0.02, under=1.04,
            hang=lambda a: 0.34 + 0.56 * np.abs(np.cos(a)) ** 7)
    h.collar("white", 0.018, 0.006, z=1.499)
    h.surface()
    h.lay(lambda z: (-0.095, 0.095), (1.08, 1.42), "white", 0.004, n=10, taut=40)
    h.lay(lambda z: (-0.07, 0.07), (1.105, 1.395), "royal", 0.007, n=10, taut=40)
    h.lay(lambda z: (-0.045, 0.045), (1.135, 1.365), "white", 0.010, n=10, taut=40)
    h.lay(lambda z: (-0.018, 0.018), (1.16, 1.455), "royal", 0.013, taut=40)
    h.finish_body(); h.hair(0.004); h.hat(hula("royal", "white", "gold"), 0.052, 0.16)
    return h


def p_shirt(far):
    h = Human("shirt", tone=0.85, face=(("head-square", 0.5), ("chin-width-incr", 0.4), ("smile", 0.6), ("mouth-scale-horiz-incr", 0.3)), beard=0.25, far=far, seed=3)
    h.shoes("white", "white", 0.1); h.trousers("denim"); h.shirt("orange", 0.45, 0.014);
    h.finish_body(); h.hair(0.012, 0.005)
    return h


def belt(h, color="black", z=1.005):
    h.drape(z + 0.02, z - 0.02, h.trunk(), color, slack=0.02, flare=0, folds=0, rows=3, sway=False, limb=BODY)


def p_office(far):
    h = Human("office", tone=1.45, weight=-0.3, face=(("head-oval", 0.8), ("nose-width3-incr", 0.4), ("smile", 0.35)), far=far, seed=4)
    h.shoes("black", "black"); h.shirt("pale", 1.0, 0.013, bottom=0.985); h.trousers("char", loose=0.019); belt(h)
    h.collar("white", 0.03, 0.005, open_=0.12)
    h.surface(); h.lay(0.026, (1.0, 1.46), "white", 0.003, taut=30)
    for s in (-1, 1):
        h.strap([(0.0, 1.14), (s * 0.03, 1.25), (s * 0.07, 1.43)], 0.0035, "red", 0.004, 5, back=[(s * 0.078, 0.0), (s * 0.07, 0.04)])
    h.blob((0, -0.146, 1.09), (0.034, 0.004, 0.05), "white", box=0.7, sub=2)
    h.finish_body(); h.hair(0.007)
    glasses(h)
    return h


def glasses(h, color="black"):
    for s in (-1, 1):
        e = h.eye[s]
        y = e[1] - 0.024
        h.tube([(e[0] + 0.023 * math.copysign(abs(math.cos(a)) ** 0.7, math.cos(a)), y - 0.0 + abs(math.cos(a)) * 0.002, e[2] - 0.002 + 0.017 * math.copysign(abs(math.sin(a)) ** 0.7, math.sin(a)), 0.0017)
                for a in [2 * math.pi * k / 20 for k in range(21)]], color, HEAD, 5)
        h.tube([(e[0] + s * 0.023, y + 0.002, e[2] + 0.004, 0.0017), (s * 0.074, e[1] + 0.02, e[2] + 0.004, 0.0017), (s * 0.077, e[1] + 0.095, e[2] + 0.0, 0.0017)], color, HEAD, 5)
    a, b = h.eye[-1], h.eye[1]
    h.tube([(a[0] + 0.023, a[1] - 0.024, a[2] + 0.003, 0.0016), (0, a[1] - 0.028, a[2] + 0.005, 0.0016), (b[0] - 0.023, b[1] - 0.024, b[2] + 0.003, 0.0016)], color, HEAD, 5)


def pack(h, color, pocket):
    h.surface()
    for s in (-1, 1):
        h.strap([(s * 0.165, 1.12), (s * 0.135, 1.24), (s * 0.108, 1.36), (s * 0.1, 1.43)], 0.011, color, 0.004,
                back=[(s * 0.1, -0.03), (s * 0.1, 0.0), (s * 0.098, 0.04), (s * 0.095, 0.08)])
    y = max(h.bvh.ray_cast(Vector((x, 1, z)), Vector((0, -1, 0)))[0].y for x in (-0.08, 0, 0.08) for z in (1.15, 1.3))
    h.blob((0, y + 0.06, 1.23), (0.14, 0.08, 0.2), color, box=0.45)
    h.blob((0, y + 0.13, 1.14), (0.105, 0.032, 0.085), pocket, box=0.5)


def p_student(far):
    h = Human("student", tone=1.1, weight=-0.5, face=(("head-triangular", 0.5), ("smile", 0.7), ("mouth-lowerlip-volume-incr", 0.4)), far=far, seed=5)
    h.shoes("ank3", "white", 0.1); h.trousers("khaki"); h.shirt("mint", 0.45, 0.016);
    pack(h, "royal", "ank1")
    h.finish_body(); h.hair(0.022, 0.009)
    return h


def p_trader(far):
    h = Human("trader", tone=0.7, face=(("head-fat-incr", 0.3), ("nose-scale-horiz-incr", 0.4), ("smile", 0.5)), beard=0.3, far=far, seed=6)
    h.shoes("tan", "ink"); h.trousers("char"); h.shirt("white", 0.45, 0.014); h.collar("white", 0.024)
    belt(h, "deepred", 1.05)
    h.surface()
    h.lay(lambda z: (-0.1, 0.1) if z > 1.13 else (-0.16, 0.16), (0.56, 1.36), "red", 0.014, n=14, taut=60, limb=None)
    h.surface(); h.lay(0.17, (0.86, 0.98), "deepred", 0.004)
    for s in (-1, 1):
        h.strap([(s * 0.092, 1.35), (s * 0.085, 1.43)], 0.006, "deepred", 0.004, back=[(s * 0.08, 0.0), (s * 0.07, 0.04)])
    h.finish_body(); h.hair(0.004); h.hat("red", 0.045, 0.1, dome=0.75, taper=0.06)
    cy, _ = h.crown()
    e = h.eye[1]
    V, F = [], []
    for i in range(5):
        for k in range(15):
            a = math.pi * (1.18 + 0.64 * k / 14)
            r = 0.088 + i * 0.018
            V.append((math.cos(a) * r * 0.98, cy + math.sin(a) * (r + 0.012 + i * 0.004), e[2] + 0.05 - 0.004 * i - 0.022 * abs(math.cos(a)) ** 2))
    n = len(V)
    V += [(x, y, z - 0.004) for x, y, z in V]
    for i in range(4):
        for k in range(14):
            q = i * 15 + k
            F += [[q, q + 15, q + 16, q + 1], [n + q, n + q + 1, n + q + 16, n + q + 15]]
    h.put(V, F, "deepred", HEAD, 1.0)
    return h


def scarf(h, color):
    c = (h.eye[1] + h.eye[-1]) / 2
    q = h.P - c
    face = (q[:, 1] < 0.062) & ((q[:, 0] / 0.062) ** 2 + ((q[:, 2] + 0.022) / 0.082) ** 2 < 1)
    m = (h.head > 0.12) & ~face & (h.P[:, 2] > 1.44) & (np.maximum(h.arm[1], h.arm[-1]) < 0.1)
    h.surface(True)
    under = h.bvh
    # ears lie flat under it
    P = h.P
    ear = (h.head > 0.9) & (np.abs(q[:, 2] + 0.02) < 0.06) & (q[:, 1] > 0.05)
    h.P = P.copy()
    h.P[ear, 0] = np.clip(P[ear, 0], -0.068, 0.068)
    h.cull(1.2)
    h.shell(m, 0.014 + 0.014 * ease(q[:, 1], 0.0, 0.12), color, soft=30, crease=0.005, hem=0.012, hide=0, freq=(20, 20, 30))
    h.P = P
    h.cover |= m & ((q[:, 1] > 0.045) | (h.head < 0.8))
    h.drape(1.36, 1.1, (h.head < 0.5) & (P[:, 2] > 1.0), color, slack=0.026, flare=0.012, folds=0.014, n=8, rows=16, cling=0.03, yoke=0.066, bvh=under, neck=0.06, cy=0.025, sway=False)


def p_hijab(far):
    h = Human("hijab", female=True, tone=1.15, face=(("head-oval", 0.7), ("smile", 0.5), ("nose-scale-horiz-decr", 0.3)), far=far, seed=7, out=0.2)
    h.shoes("ink", "black")
    h.drape(1.44, 0.035, h.lower(), "plum", slack=0.026, flare=0.075, folds=0.022, rows=30, n=12)
    h.shirt("plum", 1.0, 0.018, bottom=1.2, crease=0.005)
    scarf(h, "lilac"); h.finish_body()
    return h


def ankara(i, k):
    x, y = k % 8, i % 6
    d = abs(x - 3.5) + abs(y - 2.5) * 1.3
    return "ank3" if d < 1.2 else "ank1" if d < 2.8 else "ank2" if d < 4.2 else "cream"


def p_ankara(far):
    h = Human("ankara", female=True, tone=0.8, weight=0.35, face=(("head-round", 0.6), ("smile", 0.7), ("mouth-upperlip-volume-incr", 0.3)), far=far, seed=8, out=0.17)
    h.shoes("gold", "tan")
    print_ = lambda c: ankara(int(c[2] * 60), int(math.atan2(c[1], c[0]) * 72 / 6.283 + 72))
    h.drape(1.08, 0.07, h.lower(), ankara, slack=0.012, flare=0.0, folds=0.007, rows=54, n=7, cling=0.32)
    h.shirt(print_, 0.45, 0.010, bottom=0.98, crease=0.002)
    belt(h, "ank3", 1.085)
    h.finish_body(); h.hair(0.003)
    # gele: wrapped band, then stiff pleats fanned up and back
    cy, top = h.crown()
    h.hat(lambda i, k: "ank1", 0.036, 0.1, slack=0.013, taper=0.03, dome=0.75)
    e = h.eye[1][2]
    for reach, y, spread, lean, base_z in ((0.155, 0.075, 1.75, 0.055, 0.055), (0.125, 0.035, 1.6, 0.03, 0.06), (0.09, -0.005, 1.4, 0.01, 0.065)):
        n, V, F = 56, [], []
        ts = (0.0, 0.3, 0.6, 0.85, 1.0)
        for side in (0, 0.006):
            for t in ts:
                for k in range(n + 1):
                    a = (2 * k / n - 1) * spread
                    d = 0.05 + (reach - 0.0) * t * (1 - 0.18 * abs(a / spread) ** 3) + 0.010 * t * math.sin(k * 0.45 + y * 60)
                    V.append((math.sin(a) * d * 1.05, cy + y + side + lean * t * t + 0.013 * t * math.sin(k * 0.8 + y * 40), e + base_z + math.cos(a) * d * 0.92))
        m = len(ts) * (n + 1)
        for i in range(len(ts) - 1):
            for k in range(n):
                q = i * (n + 1) + k
                F += [[q, q + 1, q + n + 2, q + n + 1], [m + q, m + q + n + 1, m + q + n + 2, m + q + 1]]
        for k in range(n):
            q = (len(ts) - 1) * (n + 1) + k
            F.append([q, q + 1, m + q + 1, m + q])
        h.put(V, F, "ank1", HEAD, 1.0)
    for s in (-1, 1):
        h.blob((s * 0.079, h.eye[1][1] + 0.088, h.eye[1][2] - 0.052), (0.005, 0.007, 0.013), "gold", HEAD, sub=2)
    for k in range(13):
        a = math.pi * (0.06 + 0.88 * k / 12)
        h.blob((0.082 * math.cos(a), -0.03 - 0.075 * math.sin(a), 1.492 - 0.052 * math.sin(a)), (0.0085,) * 3, "ank3", sub=2)
    return h


def p_dress(far):
    h = Human("dress", female=True, tone=1.3, weight=-0.2, face=(("head-triangular", 0.3), ("smile", 0.8), ("forehead-nubian-incr", 0.3)), far=far, seed=9, out=0.3)
    h.shoes("white", "white", 0.075)
    h.drape(1.13, 0.47, h.lower(), "yellow", slack=0.008, flare=0.085, folds=0.028, n=10, cling=0.0)
    h.shirt("yellow", 0.45, 0.009, bottom=1.09, neck=1.485, crease=0.002)
    belt(h, "coral", 1.13)
    h.finish_body(); h.hair(0.006, 0.004)
    cy, top = h.crown()
    h.blob((0, cy + 0.03, top + 0.03), (0.058, 0.06, 0.05), "hair", HEAD, 0.09)
    for s in (-1, 1):
        h.blob((s * 0.079, h.eye[1][1] + 0.088, h.eye[1][2] - 0.058), (0.004, 0.012, 0.012), "gold", HEAD, sub=2)
    return h


def p_blazer(far):
    h = Human("blazer", female=True, tone=1.0, face=(("head-oval", 0.4), ("smile", 0.45), ("chin-prominent-incr", 0.3)), far=far, seed=10)
    h.shoes("maroon", "black", 0.07); h.trousers("ink", 0.07, 0.011); h.shirt("white", 0, 0.004, bottom=0.95, neck=1.48, crease=0.001)
    h.shirt("coral", 1.0, 0.017, bottom=0.89, neck=1.51, crease=0.006)
    h.surface()
    v = lambda z: 0.006 + max(0.0, z - 1.1) * 0.2 + max(0.0, 1.02 - z) * 0.12
    h.lay(lambda z: (-v(z), v(z)), (1.1, 1.49), "white", 0.0025, n=8, taut=20)
    for s in (-1, 1):  # lapels
        e = lambda z: sorted((s * v(z), s * (v(z) + 0.012 + 0.042 * math.sin(min(1.0, max(0.0, (z - 1.1) / 0.3)) * 2.2))))
        h.lay(lambda z: e(z), (1.1, 1.475), "coral", 0.007, n=5, taut=10)
    h.surface()
    h.blob((0.006, h.bvh.ray_cast(Vector((0, -1, 1.085)), Vector((0, 1, 0)))[0].y, 1.085), (0.008, 0.004, 0.008), "maroon", sub=2)
    h.finish_body()
    cy, top = h.crown()
    h.hair(0.004)
    e = h.eye[1]
    b = bmesh.new()
    bmesh.ops.create_icosphere(b, subdivisions=5, radius=1)
    V = []
    for q in b.verts:
        n = q.co
        k = 1 + 0.05 * noise.noise(n * 3.1) + 0.05 * noise.noise(n * 9) + 0.035 * noise.noise(n * 24)
        p = Vector((n.x * 0.142, n.y * 0.135, n.z * 0.132)) * k + Vector((0, cy + 0.03, e[2] + 0.062))
        # it grows back from the hairline and round behind the ears
        line = e[1] + 0.012 + 0.6 * max(0.0, e[2] + 0.075 - p.z)
        p.y = max(p.y, line)
        V.append(p)
    F = [[q.index for q in f.verts] for f in b.faces]
    b.free()
    h.put(V, F, "hair", HEAD, 1.0)
    return h


def p_child(far, girl):
    h = Human("girl" if girl else "boy", female=girl, child=True, tone=1.2 if girl else 1.0, face=(("smile", 0.9),), far=far, seed=11 + girl)
    socks = h.z(0.06, 0.27) & (np.maximum(h.leg[1], h.leg[-1]) > 0.5)
    h.shell(socks, 0.004, "white", soft=2, level=((0.27, False),)); h.shoes("black", "black", 0.075)
    if girl:
        h.shirt("white", 0.45, 0.012, bottom=1.15)
        h.drape(1.34, 0.5, h.lower(), "royal", slack=0.018, flare=0.05, folds=0.018, n=13, cling=0.03)
        h.collar("white", 0.02)
    else:
        h.trousers("royal", 0.57, 0.02); h.shirt("white", 0.45, 0.014); h.collar("white", 0.022)
        h.surface(); h.lay(lambda z: (-0.012 - (1.46 - z) * 0.035, 0.012 + (1.46 - z) * 0.035), (1.1, 1.465), "tie", 0.007)
    pack(h, "ank3", "deepred")
    h.finish_body(); h.hair(0.006, 0.004)
    if girl:
        cy, top = h.crown()
        for s in (-1, 1):
            h.blob((s * 0.082, cy + 0.03, top - 0.02), (0.036,) * 3, "hair", HEAD, 0.1)
            h.blob((s * 0.066, cy + 0.024, top - 0.03), (0.018, 0.018, 0.018), "white", HEAD, sub=2)
    return h


CAST = {
    "kaftan": p_kaftan, "riga": p_riga, "shirt": p_shirt, "office": p_office, "student": p_student, "trader": p_trader,
    "hijab": p_hijab, "ankara": p_ankara, "dress": p_dress, "blazer": p_blazer,
    "boy": lambda far: p_child(far, False), "girl": lambda far: p_child(far, True),
}


def make(name, far=False):
    return CAST[name](far).finish()


_S = {}


def pose(V, L, walk=0.0, seated=False):
    """The same walk as the vertex shader, for pictures and for passengers."""
    V = V.copy()
    limb, w = L[:, 0].astype(int), L[:, 1]
    x = np.array([1.0, 0, 0])
    for i, s in ((LEG_L, 1), (LEG_R, -1)):
        m = limb == i
        if seated:
            if i == LEG_L:  # robes and skirts sit down too
                m |= limb == CLOTH
                w = np.where(limb == CLOTH, ease(V[:, 2], HIP + 0.02, HIP - 0.14), w)
            V[m] = turn(V[m], w[m] * ease(V[m][:, 2], KNEE + 0.05, KNEE - 0.05), np.array([0, 0.0, KNEE]), x, 1.45)
            V[m] = turn(V[m], w[m], np.array([0, 0, HIP]), x, -1.45)
        elif walk:
            back = max(0.0, -s)
            V[m] = turn(V[m], w[m] * ease(V[m][:, 2], KNEE + 0.06, KNEE - 0.06), np.array([0, 0, KNEE]), x, 0.5 * back * walk)
            V[m] = turn(V[m], w[m], np.array([0, 0, HIP]), x, -s * 0.42 * walk)
    for i, s in ((ARM_L, -1), (ARM_R, 1)):
        m = limb == i
        if walk:
            V[m] = turn(V[m], w[m], np.array([0, 0, SHOULDER]), x, -s * 0.35 * walk)
    return V


def stamp(target, name, xf, walk=0.0, seated=False):
    """Copy a figure into another group, mid-stride if asked."""
    if name not in _S:
        ob = make(name, True)
        dec = ob.modifiers.new("d", "DECIMATE")
        dec.ratio = 0.35
        dg = bpy.context.evaluated_depsgraph_get()
        _S[name] = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
        bpy.data.objects.remove(ob)
    me = _S[name].copy()
    n = len(me.vertices)
    V = np.empty(n * 3)
    me.vertices.foreach_get("co", V)
    vi = np.empty(len(me.loops), int)
    me.loops.foreach_get("vertex_index", vi)
    uv = np.empty(len(me.loops) * 2)
    me.uv_layers["UVMap"].data.foreach_get("uv", uv)
    L = np.zeros((n, 2))
    L[vi] = uv.reshape(-1, 2)
    L[:, 0] = np.round(L[:, 0] * 8)
    V = pose(V.reshape(-1, 3), L, walk, seated)
    me.vertices.foreach_set("co", V.ravel())
    me.uv_layers.remove(me.uv_layers["Skin"])
    me.transform(xf)
    k = len(target.bm.faces)
    s = target._slot("matte")
    target.bm.from_mesh(me)
    target.bm.faces.ensure_lookup_table()
    for f in target.bm.faces[k:]:
        f.material_index = s
        f.smooth = True
    bpy.data.meshes.remove(me)


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]
    DIR = a[0]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for who in CAST:
        ob = make(who, "far" in a)
        print("WHO", who, len(ob.data.vertices), sum(len(p.vertices) - 2 for p in ob.data.polygons))
        ob.select_set(True)
    if "far" not in a:
        json.dump([[int(p[-1])] + [round(float(c), 4) for t in p[:-1] for c in t] for p in SEEN], open(f"{DIR}/seen.json", "w"))
    bpy.ops.export_scene.gltf(filepath=a[1], export_format="GLB", use_selection=True, export_vertex_color="NAME",
                              export_vertex_color_name="Col", export_all_vertex_colors=False, export_yup=True, export_animations=False)
