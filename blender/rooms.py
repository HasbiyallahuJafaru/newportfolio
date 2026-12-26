"""The insides: one furnished room for each building.

  blender -b --factory-startup -P blender/rooms.py -- preview <work> <i>
  blender -b --factory-startup -P blender/rooms.py -- bake <work> <i> <size> <spp>

Real-world metres, Z up. The back wall is y=0 and carries the website; the
visitor stands at the open front, y=-DEPTH, looking in. Unlike the town, a room
never turns, so all of its light is baked: sun through the window, lamps, and
every bounce between them.
"""
import bmesh
import bpy
import math
import numpy as np
import os
import random
import sys
import time
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import people  # noqa: E402
import town  # noqa: E402
from town import C, Group, lin  # noqa: E402

W, D, H = 7.2, 6.0, 3.5
SX, SZ, SW, SH = 0.0, 1.98, 3.52, 2.2   # the website on the back wall
RANGE = 1.6                             # brightest value the lightmap can hold

C.update(
    oak="D9B483", oak2="CFA775", walnut="7B4F33", walnut2="6E452C", terrazzo="E9E4DA", concrete="C9CCCB",
    blush="F2D9CB", sagewall="DCE6D3", skywall="D5E8F4", creamwall="F5EDDD", charcoal="2F363B", clayw="E0A98A",
    tealw="1F6E78", plumw="6A4A66", linenw="EFE8DB", navyw="1D3C55", goldw="C99A3C", rose="E7B7B0", moss="5F8A4E",
)


class Room(Group):
    def leg4(self, x, y, z, w, d, h, r=0.02, color="ink"):
        for a in (-1, 1):
            for b in (-1, 1):
                self.cyl(x + a * (w / 2 - r * 2), y + b * (d / 2 - r * 2), z, r, h, color, r2=r * 1.15, seg=10)

    def table(self, x, y, w, d, h=0.74, top="oak", leg="ink"):
        self.leg4(x, y, 0, w, d, h - 0.04, 0.022, leg)
        self.box(x, y, h - 0.045, w, d, 0.045, top, 0.014)

    def round_table(self, x, y, r, h=0.42, top="oak", leg="ink"):
        self.cyl(x, y, 0, r * 0.55, 0.025, leg, seg=28, bevel=0.008)
        self.cyl(x, y, 0.02, 0.035, h - 0.05, leg, seg=14)
        self.cyl(x, y, h - 0.04, r, 0.04, top, seg=40, bevel=0.012)

    def chair(self, x, y, a, color="red", leg="ink"):
        self.at(x, y, a, lambda: (
            self.leg4(0, 0, 0, 0.46, 0.44, 0.44, 0.015, leg),
            self.box(0, 0, 0.43, 0.48, 0.46, 0.07, color, 0.03),
            self.box(0, 0.215, 0.56, 0.46, 0.055, 0.4, color, 0.027),
            self.box(-0.19, 0.215, 0.46, 0.03, 0.03, 0.2, leg, 0), self.box(0.19, 0.215, 0.46, 0.03, 0.03, 0.2, leg, 0)))

    def armchair(self, x, y, a, color="tealw", leg="walnut"):
        self.at(x, y, a, lambda: (
            self.leg4(0, 0, 0, 0.74, 0.7, 0.16, 0.024, leg),
            self.box(0, 0, 0.15, 0.84, 0.8, 0.2, color, 0.07),
            self.box(0, -0.04, 0.33, 0.56, 0.64, 0.15, color, 0.06),
            self.box(0, 0.33, 0.3, 0.84, 0.2, 0.58, color, 0.085),
            self.box(-0.35, -0.03, 0.3, 0.17, 0.74, 0.32, color, 0.07), self.box(0.35, -0.03, 0.3, 0.17, 0.74, 0.32, color, 0.07)))

    def sofa(self, x, y, a, w=2.1, color="tealw", leg="walnut", cushion="ochre"):
        n = 3 if w > 1.8 else 2
        iw = (w - 0.36) / n
        self.at(x, y, a, lambda: (
            self.leg4(0, 0, 0, w - 0.1, 0.76, 0.15, 0.024, leg),
            self.box(0, 0, 0.14, w, 0.88, 0.22, color, 0.07),
            [self.box((k - (n - 1) / 2) * iw, -0.06, 0.34, iw - 0.015, 0.7, 0.16, color, 0.06) for k in range(n)],
            [self.box((k - (n - 1) / 2) * iw, 0.3, 0.42, iw - 0.02, 0.22, 0.46, color, 0.085) for k in range(n)],
            [self.box(s * (w / 2 - 0.09), -0.02, 0.3, 0.18, 0.84, 0.32, color, 0.07) for s in (-1, 1)],
            [self.box(s * (w / 2 - 0.42), 0.12, 0.5, 0.42, 0.14, 0.38, cushion, 0.065, rot=("X", -0.3)) for s in (-1, 1)]))

    def plant(self, x, y, s=1.0, pot="white", kind="palm", seed=1):
        r = random.Random(seed)
        self.cyl(x, y, 0, 0.15 * s, 0.34 * s, pot, r2=0.2 * s, seg=28, bevel=0.012)
        self.cyl(x, y, 0.32 * s, 0.17 * s, 0.03, "walnut2", seg=24)
        if kind == "palm":
            for k in range(3):
                a = k * 2.1
                self.cyl(x + math.cos(a) * 0.04, y + math.sin(a) * 0.04, 0.33 * s, 0.018 * s, (0.6 + 0.12 * k) * s, "moss", seg=8)
                for q in range(6):
                    town._frond(self, x + math.cos(a) * 0.04, y + math.sin(a) * 0.04, (0.9 + 0.12 * k) * s, q * 1.05 + k * 0.5 + r.random() * 0.3, s * r.uniform(0.5, 0.66), ("leaf", "leaf3", "moss")[(q + k) % 3])
        elif kind == "snake":
            for k in range(11):
                a, d = r.random() * 6.28, r.uniform(0, 0.1) * s
                h = r.uniform(0.5, 0.95) * s
                cx, cy = x + math.cos(a) * d, y + math.sin(a) * d
                self.box(cx, cy, 0.3 * s, 0.07 * s, 0.014, h, ("leaf3", "moss", "leaf")[k % 3], 0.006, rot=("Z", a))
        else:
            for k in range(16):
                a, d, z = r.random() * 6.28, r.uniform(0.02, 0.2) * s, r.uniform(0.42, 0.82) * s
                self.ball(x + math.cos(a) * d, y + math.sin(a) * d, z, r.uniform(0.09, 0.14) * s, ("leaf", "leaf2", "moss")[k % 3], sub=2, squash=0.75, jitter=0.07, seed=k + seed)

    def pendant(self, x, y, z=2.35, r=0.2, color="ink", shape="dome"):
        self.cyl(x, y, z, 0.007, H - z, "ink", seg=6)
        if shape == "dome":
            self.cyl(x, y, z - r * 0.55, r, r * 0.62, color, r2=r * 0.32, seg=32)
            self.ball(x, y, z - r * 0.5, r * 0.36, "FFE9C4", sub=3, m="lamp")
        elif shape == "globe":
            self.ball(x, y, z, r, "FFF1D8", sub=3, m="lamp")
            self.cyl(x, y, z + r * 0.86, r * 0.3, r * 0.22, "gold", seg=18)
        elif shape == "tube":
            self.box(x, y, z, 1.7, 0.07, 0.06, color, 0.01)
            self.box(x, y, z - 0.012, 1.64, 0.05, 0.014, "FFF6E6", 0, m="lamp")
        LIGHTS.append((x, y, z - r * 0.8, r))

    def frame(self, x, z, w, h, color="ink", art="cream", y=-0.03, wall="back", depth=0.05):
        def put():
            self.box(0, y, z - h / 2, w, depth, h, color, 0.008)
            self.box(0, y - depth / 2 - 0.002, z - h / 2 + 0.05, w - 0.1, 0.01, h - 0.1, "white", 0)
            if callable(art):
                art(self, 0, y - depth / 2 - 0.012, z, w - 0.24, h - 0.24)
            else:
                self.box(0, y - depth / 2 - 0.01, z - h / 2 + 0.12, w - 0.24, 0.01, h - 0.24, art, 0)
        if wall == "back":
            self.at(x, 0, 0, put)
        else:
            s = -1 if wall == "left" else 1
            self.at(s * W / 2, x, -s * math.pi / 2, put)

    def shelf(self, x, y, w, h, rows, color="oak", d=0.34, a=0.0, back=None, fill=None):
        def put():
            for s in (-1, 1):
                self.box(s * (w / 2 - 0.02), 0, 0, 0.04, d, h, color, 0.006)
            for k in range(rows + 1):
                self.box(0, 0, k * (h - 0.04) / rows, w - 0.06, d, 0.035, color, 0.006)
            if back:
                self.box(0, d / 2 - 0.01, 0, w - 0.04, 0.02, h, back, 0)
            if fill:
                for k in range(rows):
                    fill(self, k, w - 0.14, k * (h - 0.04) / rows + 0.036, (h - 0.04) / rows - 0.05, d)
        self.at(x, y, a, put)

    def rug(self, x, y, w, d, a="red", b="cream", round_=False):
        if round_:
            self.cyl(x, y, 0.001, w / 2, 0.018, a, seg=56, bevel=0.006)
            self.cyl(x, y, 0.017, w / 2 - 0.14, 0.004, b, seg=56)
            self.cyl(x, y, 0.02, w / 2 - 0.2, 0.004, a, seg=56)
        else:
            self.box(x, y, 0.001, w, d, 0.018, a, 0.006)
            self.box(x, y, 0.016, w - 0.24, d - 0.24, 0.006, b, 0)
            self.box(x, y, 0.019, w - 0.34, d - 0.34, 0.006, a, 0)

    def screen_small(self, x, y, z, w, h, a=0.0, content="skywall", stand=True):
        def put():
            self.box(0, 0, z, w + 0.04, 0.035, h + 0.04, "ink", 0.01)
            self.box(0, -0.02, z + 0.02, w, 0.006, h, content, 0, m="lamp")
            if stand:
                self.box(0, 0.03, z - 0.13, 0.05, 0.03, 0.2, "ink", 0.006)
                self.box(0, 0.0, z - 0.14, 0.26, 0.17, 0.014, "ink", 0.004)
        self.at(x, y, a, put)

    def at(self, x, y, a, fn):
        n = len(self.bm.verts)
        fn()
        self.bm.verts.ensure_lookup_table()
        bmesh.ops.transform(self.bm, matrix=Matrix.Translation((x, y, 0)) @ Matrix.Rotation(a, 4, "Z"), verts=self.bm.verts[n:])


LIGHTS = []
rnd = random.Random(3)


# ── The room itself ─────────────────────────────────────────────────

def shell(g, i, wall="plaster", back=None, floor="oak", ceil="white", trim="white", dado=None, win=True, frame="ink", side=None):
    side = side or wall
    # floor
    if floor in ("oak", "walnut"):
        n = 16
        for k in range(n):
            x = -W / 2 + (k + 0.5) * W / n
            cut = (k * 1.7) % 2.6 + 1.2
            for y0, y1, c in ((0.1, -cut, floor), (-cut, -D - 0.6, floor + "2")):
                g.box(x, (y0 + y1) / 2, -0.05, W / n - 0.006, abs(y1 - y0) - 0.006, 0.05, c if k % 3 else floor, 0.003)
        g.box(0, -D / 2, -0.09, W, D + 1, 0.04, "walnut2", 0)
    elif floor == "tile":
        g.box(0, -D / 2, -0.09, W, D + 1.2, 0.085, "stone", 0)
        for a in range(9):
            for b in range(8):
                g.box(-W / 2 + (a + 0.5) * 0.8, 0.05 - (b + 0.5) * 0.8, -0.012, 0.79, 0.79, 0.012, "white" if (a + b) % 2 else "charcoal", 0.002)
    else:
        g.box(0, -D / 2, -0.05, W, D + 1.2, 0.05, floor, 0)
        if floor == "terrazzo":
            for k in range(420):
                a, s = rnd.random() * 6.28, rnd.uniform(0.012, 0.034)
                g.box(rnd.uniform(-W / 2, W / 2), rnd.uniform(-D - 0.5, 0), 0.0, s, s * rnd.uniform(0.5, 1), 0.0012, ("clay", "sand", "steel", "ochre", "char")[k % 5], 0, rot=("Z", a))
    # back, right, ceiling
    g.box(0, 0.06, -0.05, W + 0.24, 0.12, H + 0.1, back or wall, 0)
    g.box(W / 2 + 0.06, -D / 2 - 0.3, -0.05, 0.12, D + 0.6, H + 0.1, side, 0)
    g.box(0, -D / 2 - 0.3, H, W + 0.24, D + 0.6, 0.1, ceil, 0)
    # left wall, with a tall window
    y0, y1, z0, z1 = -3.7, -1.5, 0.75, 2.85
    x = -W / 2 - 0.06
    if win:
        g.box(x, y1 / 2 + 0.03, -0.05, 0.12, -y1 + 0.06, H + 0.1, side, 0)
        g.box(x, (y0 - D - 0.6) / 2, -0.05, 0.12, D + 0.6 + y0, H + 0.1, side, 0)
        g.box(x, (y0 + y1) / 2, -0.05, 0.12, y1 - y0, z0 + 0.05, side, 0)
        g.box(x, (y0 + y1) / 2, z1, 0.12, y1 - y0, H - z1 + 0.05, side, 0)
        for y in (y0, (2 * y0 + y1) / 3, (y0 + 2 * y1) / 3, y1):
            g.box(x + 0.02, y, z0, 0.1, 0.045, z1 - z0, frame, 0.006)
        for z in (z0, (z0 + z1) / 2 + 0.3, z1 - 0.04):
            # shallower than the uprights: flush faces would bake a black speck at each crossing
            g.box(x + 0.02, (y0 + y1) / 2, z, 0.08, y1 - y0, 0.045, frame, 0.006)
        g.box(x + 0.1, (y0 + y1) / 2, z0 - 0.04, 0.26, y1 - y0 + 0.2, 0.045, trim, 0.012)
    else:
        g.box(x, -D / 2 - 0.3, -0.05, 0.12, D + 0.6, H + 0.1, side, 0)
    # skirting, cornice, dado
    for z, h, t in ((0.0, 0.13, 0.03), (H - 0.1, 0.1, 0.06)):
        g.box(0, -t / 2, z, W, t, h, trim, 0.008)
        for s in (-1, 1):
            g.box(s * (W / 2 - t / 2), -D / 2 - 0.3, z, t, D + 0.6, h, trim, 0.008)
    if dado:
        g.box(0, -0.012, 0.13, W, 0.024, 0.62, dado, 0)
        g.box(0, -0.025, 0.75, W, 0.05, 0.04, trim, 0.008)
        for s in (-1, 1):
            g.box(s * (W / 2 - 0.012), -D / 2 - 0.3, 0.13, 0.024, D + 0.6, 0.6, dado, 0)
    # the website
    g.screen(f"screen_{i:02d}", x=SX, y=-0.09, z=SZ, w=SW, h=SH, frame=frame, border=0.06)


def books(g, k, w, z, h, d, colors=("red", "ochre", "tealw", "cream", "navyw", "clay", "moss")):
    x = -w / 2
    r = random.Random(k * 7 + int(z * 10))
    while x < w / 2 - 0.05:
        t = r.uniform(0.025, 0.055)
        if r.random() < 0.13:
            x += r.uniform(0.06, 0.18)
            continue
        hh = h * r.uniform(0.6, 0.92)
        g.box(x + t / 2, -0.02, z, t - 0.003, d * 0.7, hh, colors[r.randrange(len(colors))], 0.004)
        x += t


# ── The eleven ──────────────────────────────────────────────────────

def r_credible(g):
    """A community room: seedlings on the bench, chairs in a ring."""
    shell(g, 0, wall="sagewall", back="green", floor="oak", trim="white", frame="lime", dado="white")
    g.rug(1.0, -2.75, 2.9, 2.9, "lime", "cream", True)
    for k in range(6):
        a = k * math.pi / 3 + 0.5
        g.chair(1.0 + math.cos(a) * 1.15, -2.75 + math.sin(a) * 1.15, a - math.pi / 2, ("orange", "yellow", "green", "red", "tblue", "lime")[k])
    g.table(-2.45, -0.62, 1.9, 0.62, 0.86, "oak", "white")
    for k in range(6):
        x = -3.2 + k * 0.3
        g.cyl(x, -0.62 + 0.1 * (k % 2), 0.86, 0.07, 0.13, "clay", r2=0.09, seg=20)
        g.cyl(x, -0.62 + 0.1 * (k % 2), 0.98, 0.008, 0.1 + 0.04 * (k % 3), "leaf", seg=6)
        for s in (-1, 1):
            g.ball(x + s * 0.045, -0.62 + 0.1 * (k % 2), 1.1 + 0.04 * (k % 3), 0.05, ("leaf2", "lime")[k % 2], sub=2, squash=0.45)
    g.cyl(-1.62, -0.6, 0.86, 0.1, 0.17, "tblue", r2=0.085, seg=22, bevel=0.01)
    g.cyl(-1.5, -0.6, 0.93, 0.014, 0.2, "tblue", axis="X", seg=8)
    # donation box
    g.box(2.95, -0.7, 0, 0.5, 0.5, 0.92, "white", 0.03); g.box(2.95, -0.7, 0.92, 0.42, 0.42, 0.4, "green", 0.03); g.box(2.95, -0.7, 1.32, 0.2, 0.03, 0.012, "ink", 0)
    g.text("GIVE", 2.95, -0.92, 1.12, 0.14, "white", 0.01)
    def leafart(q, x, y, z, w, h):
        q.box(x, y, z - h / 2, w, 0.01, h, ("blush", "skywall", "creamwall")[int(abs(x * 7 + z * 9)) % 3], 0)
        q.cyl(x, y - 0.006, z - h * 0.05, w * 0.3, 0.01, "leaf2", axis="Y", seg=30); q.box(x, y - 0.01, z - h * 0.42, 0.02, 0.01, h * 0.4, "green", 0)
    for k, y in enumerate((-0.95, -1.95, -2.95)):
        g.frame(y, 1.95, 0.75, 0.95, "oak", leafart, wall="right")
    g.plant(3.05, -4.05, 1.35, "white", "palm", 3); g.plant(-3.05, -4.6, 1.2, "clay", "bush", 5)
    for x, y in ((-2.5, -1.7), (2.55, -1.9)):
        g.pendant(x, y, 2.75, 0.24, "white")


def r_inbookings(g):
    """Front desk: a wall of keys, and a month with the days filling up."""
    shell(g, 1, wall="plaster", back="navyw", floor="terrazzo", frame="orange", side="linenw")
    g.box(2.35, -1.45, 0, 2.0, 0.62, 1.02, "orange", 0.04); g.box(2.35, -1.45, 1.02, 2.16, 0.74, 0.05, "white", 0.015)
    for k in range(9):
        g.box(1.45 + k * 0.225, -1.775, 0.08, 0.06, 0.03, 0.86, "F79A4C", 0.01)
    g.screen_small(2.7, -1.35, 1.22, 0.46, 0.3, math.pi + 0.25)
    g.cyl(1.7, -1.55, 1.07, 0.07, 0.02, "gold", seg=20); g.ball(1.7, -1.55, 1.09, 0.055, "gold", sub=3, squash=0.8)
    # keys
    g.box(2.75, -0.05, 0.98, 1.35, 0.08, 1.75, "walnut", 0.015)
    for r in range(5):
        for c in range(5):
            x, z = 2.22 + c * 0.265, 1.08 + r * 0.33
            g.box(x, -0.095, z, 0.22, 0.02, 0.27, "walnut2", 0.004)
            if (r * 5 + c) % 4 != 1:
                g.cyl(x, -0.12, z + 0.19, 0.035, 0.012, "gold", axis="Y", seg=16); g.box(x, -0.12, z + 0.05, 0.018, 0.012, 0.11, "gold", 0); g.box(x + 0.02, -0.12, z + 0.06, 0.03, 0.012, 0.016, "gold", 0)
    # the month
    def month(q, x, y, z, w, h):
        for r in range(5):
            for c in range(7):
                on = (r * 7 + c) in (2, 3, 4, 8, 11, 12, 13, 16, 17, 18, 19, 20, 24, 25, 26, 27)
                q.box(x - w / 2 + (c + 0.5) * w / 7, y, z + h / 2 - (r + 1) * h / 5 + 0.01, w / 7 - 0.025, 0.02, h / 5 - 0.025, "orange" if on else "skywall", 0.006)
    g.frame(-2.3, 1.85, 2.3, 1.65, "navyw", month, wall="right")
    g.sofa(-2.65, -1.05, 0.0, 1.55, "navyw", "walnut", "orange"); g.rug(-1.9, -2.35, 2.3, 1.7, "navyw", "cream")
    g.armchair(-2.75, -2.55, math.pi / 2 + 0.2, "orange"); g.round_table(-1.75, -2.3, 0.4, 0.4, "white")
    g.box(-1.75, -2.3, 0.4, 0.3, 0.22, 0.02, "cream", 0.004); g.box(-1.72, -2.32, 0.42, 0.26, 0.2, 0.018, "tblue", 0.004)
    # luggage
    for x, y, h, c in ((0.75, -1.35, 0.68, "tealw"), (0.42, -1.6, 0.5, "red")):
        g.box(x, y, 0.05, 0.42, 0.25, h, c, 0.05); g.box(x, y, h + 0.03, 0.2, 0.03, 0.18, "steel", 0.008)
        for s in (-1, 1):
            g.box(x + s * 0.11, y - 0.127, 0.1, 0.025, 0.01, h - 0.1, "ink", 0); g.cyl(x + s * 0.15, y, 0.035, 0.035, 0.04, "black", axis="Y", seg=12)
    g.plant(-0.62 - 1.0, -0.5, 1.15, "white", "snake", 2); g.plant(3.1, -4.3, 1.4, "orange", "palm", 6)
    for k in range(3):
        g.pendant(1.7 + k * 0.65, -1.45, 2.35, 0.17, "gold", "globe")
    g.pendant(-1.9, -2.3, 2.7, 0.3, "orange")


def r_salesbot(g):
    """Stock room of a shop that sells while its owner is out."""
    shell(g, 2, wall="skywall", back="tblue2", floor="concrete", frame="white", trim="white")
    cols = ("red", "yellow", "white", "orange", "lime", "tblue", "plum", "leaf2")
    def stock(q, k, w, z, h, d):
        r = random.Random(k + 40)
        x = -w / 2
        while x < w / 2 - 0.12:
            bw = r.uniform(0.13, 0.24)
            q.box(x + bw / 2, 0, z, bw - 0.02, d * 0.75, h * r.uniform(0.45, 0.85), cols[r.randrange(8)], 0.012)
            x += bw
    g.shelf(-2.75, -0.24, 1.5, 2.6, 5, "white", 0.4, 0, "skywall", stock)
    g.shelf(2.75, -0.24, 1.5, 2.6, 5, "white", 0.4, 0, "skywall", stock)
    g.shelf(3.32, -2.3, 2.3, 2.6, 5, "white", 0.4, -math.pi / 2, "skywall", stock)
    # packing bench
    g.table(1.55, -2.1, 2.1, 0.85, 0.88, "wood", "white")
    for x, y, s, c in ((1.0, -2.05, 0.34, "wood"), (1.45, -2.0, 0.26, "sand"), (2.2, -2.1, 0.3, "wood")):
        g.box(x, y, 0.88, s, s * 0.8, s * 0.7, c, 0.01); g.box(x, y, 0.88 + s * 0.7, s * 0.18, s * 0.81, 0.004, "cream", 0)
    g.cyl(1.8, -2.32, 0.92, 0.05, 0.06, "ochre", axis="X", seg=18)
    # the phone that takes the orders
    g.box(0.72, -2.28, 0.88, 0.1, 0.09, 0.03, "ink", 0.008); g.box(0.72, -2.27, 0.9, 0.17, 0.02, 0.32, "ink", 0.018, rot=("X", -0.2)); g.box(0.72, -2.285, 0.925, 0.145, 0.008, 0.275, "skywall", 0, rot=("X", -0.2), m="lamp")
    # parcels ready to go
    r = random.Random(8)
    for k, (x, y, z, s) in enumerate(((-2.9, -4.5, 0, 0.62), (-2.25, -4.65, 0, 0.5), (-2.8, -4.5, 0.5, 0.46), (-2.95, -1.05, 0, 0.5), (-2.4, -1.0, 0, 0.42), (-2.9, -1.05, 0.4, 0.36), (2.95, -4.35, 0, 0.6), (2.9, -4.4, 0.48, 0.44))):
        g.box(x, y, z, s, s * 0.86, s * 0.8, ("wood", "sand")[k % 2], 0.014, rot=("Z", r.uniform(-0.15, 0.15))); g.box(x, y, z + s * 0.8, s * 0.14, s * 0.84, 0.004, "tblue", 0, rot=("Z", 0))
    # paper planes in flight
    for x, y, z, s, a in ((-2.5, -2.3, 2.75, 0.5, 0.5), (0.3, -2.9, 3.15, 0.3, 0.2), (2.5, -2.7, 2.7, 0.42, 0.9)):
        b = bmesh.new()
        tip, l, rr, m1, m2 = [b.verts.new(p) for p in ((s, 0, 0.12 * s), (-s * 0.6, s * 0.62, 0.1 * s), (-s * 0.6, -s * 0.62, 0.1 * s), (-s * 0.45, 0.07 * s, 0), (-s * 0.45, -0.07 * s, 0))]
        keel = b.verts.new((-s * 0.4, 0, -0.26 * s))
        for f in ((tip, l, m1), (tip, m2, rr), (tip, m1, keel), (tip, keel, m2)):
            b.faces.new(f)
        bmesh.ops.transform(b, matrix=Matrix.Translation((x, y, z)) @ Matrix.Rotation(a, 4, "Z") @ Matrix.Rotation(-0.3, 4, "Y"), verts=b.verts)
        g._absorb(town._thick(b, 0.012), "white"); g.cyl(x, y, z, 0.004, H - z, "steel", seg=5)
    for y in (-1.6, -3.4):
        g.pendant(-0.2, y, 2.95, 0.1, "white", "tube")
    g.rug(-0.9, -2.9, 1.9, 1.5, "tblue2", "white")


def r_zoomguru(g):
    """Interview studio: two chairs, a microphone and a quiet ceiling."""
    shell(g, 3, wall="D9ECF8", back="sky", floor="oak", frame="white", dado="white")
    g.rug(0.95, -2.7, 3.2, 3.2, "sky", "white", True)
    g.armchair(-0.05, -2.75, math.pi / 2 - 0.35, "white", "oak"); g.armchair(1.95, -2.75, -math.pi / 2 + 0.35, "lime", "oak")
    g.round_table(0.95, -2.45, 0.34, 0.46, "white", "white")
    g.cyl(0.82, -2.4, 0.46, 0.032, 0.11, "skywall", r2=0.038, seg=16); g.cyl(1.08, -2.42, 0.46, 0.032, 0.11, "skywall", r2=0.038, seg=16)
    # boom microphone
    g.cyl(2.75, -3.25, 0, 0.2, 0.025, "ink", seg=26, bevel=0.006); g.cyl(2.75, -3.25, 0.02, 0.018, 1.75, "ink", seg=10)
    g._absorb_tube([(2.95, -3.35, 1.62), (2.75, -3.25, 1.76), (1.35, -2.75, 1.98)], 0.014, "ink")
    g.cyl(1.35, -2.75, 1.66, 0.055, 0.2, "ink", seg=20, bevel=0.012); g.ball(1.35, -2.75, 1.65, 0.075, "steel", sub=3); g.cyl(1.35, -2.75, 1.7, 0.062, 0.025, "lime", seg=20)
    # acoustic panels
    for k in range(5):
        for r in range(4):
            c = ("sky", "white", "A9D4F0", "lime")[(k * 2 + r) % 4 if (k + r) % 4 else 1]
            g.box(W / 2 - 0.04, -0.75 - k * 0.72, 0.9 + r * 0.6, 0.07, 0.66, 0.54, c, 0.025)
    # clouds
    for cx, cy, cz, s in ((-2.6, -1.9, 2.75, 0.9), (2.35, -2.9, 2.95, 1.0), (2.85, -1.0, 2.9, 0.7)):
        for dx, dz, r in ((-0.34, -0.03, 0.2), (-0.08, 0.05, 0.28), (0.24, 0.0, 0.23), (0.45, -0.05, 0.15)):
            g.ball(cx + dx * s, cy, cz + dz * s, r * s, "white", sub=3)
        g.cyl(cx, cy, cz, 0.004, H - cz, "steel", seg=5); LIGHTS.append((cx, cy, cz - 0.35 * s, 0.2))
    # camera and score board
    g.table(-2.7, -0.75, 1.5, 0.62, 0.74, "white", "oak"); g.screen_small(-2.75, -0.7, 0.9, 0.72, 0.42, 0.15, "9ED4F5"); g.chair(-2.65, -1.35, math.pi + 0.3, "sky", "oak")
    for k in range(4):
        g.box(2.38 + k * 0.27, -0.12, 0.55, 0.19, 0.14, 0.35 + 0.28 * k, ("sky", "A9D4F0", "white", "lime")[k], 0.02)
    g.box(2.8, -0.14, 0.5, 1.25, 0.2, 0.05, "white", 0.012)
    g.plant(-3.05, -4.5, 1.35, "white", "palm", 9); g.plant(3.1, -4.55, 1.1, "sky", "snake", 4)


def r_ytclipper(g):
    """Edit suite, lights low."""
    shell(g, 4, wall="4A5157", back="black", floor="walnut", frame="lime", trim="black", ceil="3A4046", side="565E64")
    # timeline, running the length of the desk
    g.table(2.3, -1.35, 2.3, 0.82, 0.76, "walnut", "black")
    for k, (x, a) in enumerate(((1.95, 0.12), (2.85, -0.14))):
        g.screen_small(x, -1.12, 0.94, 0.8, 0.42, a, ("DDF59A", "E9F1F4", "F6B7A8")[k])
    g.box(2.2, -1.52, 0.76, 0.62, 0.2, 0.025, "stone", 0.008); g.box(2.7, -1.52, 0.76, 0.07, 0.11, 0.03, "white", 0.012)
    g.at(2.1, -2.15, math.pi + 0.35, lambda: (g.cyl(0, 0, 0.0, 0.3, 0.04, "black", seg=5, smooth=False), g.cyl(0, 0, 0.04, 0.03, 0.42, "steel", seg=12), g.box(0, 0, 0.45, 0.52, 0.5, 0.1, "lime", 0.04), g.box(0, 0.25, 0.6, 0.48, 0.08, 0.6, "lime", 0.035)))
    r = random.Random(6)
    for row, z in enumerate((2.62, 2.36, 2.1)):
        y = -0.55
        while y > -4.6:
            w = r.uniform(0.25, 0.8)
            g.box(W / 2 - 0.035, y - w / 2, z - 0.9, 0.05, w - 0.03, 0.2, (("lime", "DDF59A"), ("tblue", "skywall"), ("orange", "sand"))[row][r.random() < 0.4], 0.02)
            y -= w
    g.box(W / 2 - 0.05, -2.35, 1.1, 0.08, 0.025, 0.95, "red", 0); g.box(W / 2 - 0.05, -2.35, 2.05, 0.09, 0.12, 0.1, "red", 0.02)
    # softbox, clapper, reels
    g.cyl(-2.7, -1.0, 0, 0.018, 2.0, "black", seg=8)
    for a in (0.4, 2.5, 4.6):
        g.box(-2.7 + 0.16 * math.cos(a), -1.0 + 0.16 * math.sin(a), 0.0, 0.34, 0.025, 0.03, "black", 0, rot=("Z", a))
    g.at(-2.7, -1.0, 0.6, lambda: (g.box(0, 0, 1.8, 0.86, 0.28, 0.66, "black", 0.03), g.box(0, -0.145, 1.84, 0.78, 0.01, 0.58, "FFF3DA", 0, m="lamp"))); LIGHTS.append((-2.3, -1.6, 1.9, 0.4))
    g.sofa(-2.55, -3.95, math.pi / 2, 1.9, "5A646B", "black", "lime"); g.rug(-1.35, -3.2, 2.2, 1.9, "566067", "lime")
    for x, z, s in ((2.75, 1.4, 0.3), (2.95, 2.3, 0.24)):
        g.cyl(x, -0.06, z, s, 0.05, "steel", axis="Y", seg=36)
        for k in range(5):
            g.cyl(x + math.cos(k * 1.257) * s * 0.58, -0.09, z + math.sin(k * 1.257) * s * 0.58, s * 0.24, 0.03, "black", axis="Y", seg=18)
        g.cyl(x, -0.09, z, s * 0.14, 0.03, "lime", axis="Y", seg=16)
    g.at(-2.75, -0.35, 0.12, lambda: (g.box(0, 0, 0, 0.8, 0.06, 0.52, "black", 0.012), g.box(0, 0, 0.55, 0.8, 0.06, 0.12, "white", 0.012, rot=("Y", -0.12)), [g.box(-0.28 + k * 0.2, -0.034, 0.55 + k * 0.024, 0.09, 0.01, 0.12, "black", 0, rot=("Y", 0.35)) for k in range(4)]))
    for y in (-1.7, -3.6):
        g.pendant(0.6, y, 2.95, 0.1, "black", "tube")
    g.plant(3.05, -4.75, 1.3, "black", "palm", 12)


def r_iklima(g):
    """A gallery with the lights on the pictures and nothing in the way."""
    shell(g, 5, wall="white", back="white", floor="concrete", frame="black", trim="white")
    def dunes(cols):
        def art(q, x, y, z, w, h):
            q.box(x, y, z - h / 2, w, 0.01, h, cols[0], 0)
            q.cyl(x + w * 0.2, y - 0.004, z + h * 0.18, min(w, h) * 0.13, 0.008, cols[1], axis="Y", seg=36)
            for k, (hh, c) in enumerate(((0.52, cols[2]), (0.36, cols[3]), (0.2, cols[4]))):
                pts = [(x - w / 2, z - h / 2)] + [(x - w / 2 + w * t / 14, z - h / 2 + h * (hh + 0.07 * math.sin(t * 0.55 + k * 2.1))) for t in range(15)] + [(x + w / 2, z - h / 2)]
                q.poly(pts[::-1], y - 0.008 - k * 0.004, y - 0.004 - k * 0.004, c)
        return art
    sets = (("F6D8B8", "F08A4B", "D98E5F", "A9563A", "5C2C27"), ("CFE3EA", "FFFFFF", "7FA9B5", "3F7280", "1E3F4C"), ("F3C9C0", "F7E9C9", "C97B84", "7D4460", "3A2440"), ("F2E3B6", "E8A93B", "B7A35A", "6D7F45", "33472F"))
    for k, (y, w, h) in enumerate(((-0.95, 1.05, 1.4), (-2.3, 1.25, 0.95), (-3.7, 1.05, 1.4))):
        g.frame(y, 1.75, w, h, "black", dunes(sets[k]), wall="right")
    g.frame(-2.72, 1.85, 0.95, 1.25, "black", dunes(sets[3])); g.frame(2.75, 1.85, 0.95, 1.25, "black", dunes(sets[1]))
    g.frame(-0.75, 1.75, 0.7, 0.95, "black", dunes(sets[2]), wall="left"); g.frame(-4.5, 1.75, 0.8, 1.05, "black", dunes(sets[0]), wall="left")
    # bench
    g.box(1.1, -2.75, 0.36, 1.9, 0.52, 0.12, "walnut", 0.03); g.box(0.4, -2.75, 0, 0.07, 0.44, 0.36, "black", 0.01); g.box(1.8, -2.75, 0, 0.07, 0.44, 0.36, "black", 0.01)
    # camera on its tripod
    for a in (0.6, 2.7, 4.8):
        g._absorb_tube([(-2.35 + 0.34 * math.cos(a), -2.75 + 0.34 * math.sin(a), 0), (-2.35, -2.75, 1.25)], 0.018, "black")
    g.at(-2.35, -2.75, 0.5, lambda: (g.box(0, 0, 1.25, 0.34, 0.2, 0.24, "black", 0.035), g.cyl(0, -0.17, 1.36, 0.085, 0.17, "charcoal", axis="Y", seg=28), g.cyl(0, -0.265, 1.36, 0.065, 0.012, "steel", axis="Y", seg=28), g.box(0, 0, 1.48, 0.14, 0.13, 0.06, "black", 0.015)))
    # plinths
    for x, y, h, c in ((2.85, -4.4, 1.0, "clay"), (-3.0, -4.75, 0.8, "ochre")):
        g.box(x, y, 0, 0.42, 0.42, h, "white", 0.01); g.cyl(x, y, h, 0.09, 0.16, c, r2=0.15, seg=28); g.cyl(x, y, h + 0.16, 0.15, 0.14, c, r2=0.06, seg=28)
    # track lights
    for x in (-1.9, 1.9):
        g.box(x, -2.4, H - 0.1, 0.05, 4.4, 0.04, "black", 0)
        for k in range(4):
            y = -0.9 - k * 1.1
            g.cyl(x, y, H - 0.32, 0.055, 0.2, "black", seg=18); g.cyl(x, y, H - 0.326, 0.044, 0.008, "FFF3DA", seg=18, m="lamp"); LIGHTS.append((x, y, H - 0.42, 0.1))


def r_memorial(g):
    """A quiet room. Candles, flowers, somewhere to sit."""
    shell(g, 6, wall="creamwall", back="cream", floor="oak", frame="plum", trim="white", dado="plumw")
    g.rug(1.0, -3.0, 1.5, 4.2, "plumw", "cream")
    for y in (-2.5, -3.9):
        for x in (-0.55, 2.55):
            g.box(x, y, 0.4, 1.5, 0.42, 0.06, "walnut", 0.02); g.box(x, y + 0.2, 0.55, 1.5, 0.05, 0.4, "walnut", 0.02)
            for s in (-1, 1):
                g.box(x + s * 0.66, y, 0, 0.07, 0.4, 0.4, "walnut2", 0.012); g.box(x + s * 0.66, y + 0.2, 0.4, 0.05, 0.05, 0.5, "walnut2", 0.008)
    def bouquet(x, y, z, s=1.0, seed=0):
        r = random.Random(seed)
        g.cyl(x, y, z, 0.08 * s, 0.24 * s, "white", r2=0.1 * s, seg=26, bevel=0.01)
        for k in range(26):
            a, d, h = r.random() * 6.28, r.uniform(0, 0.21) * s, r.uniform(0.3, 0.56) * s
            g.ball(x + math.cos(a) * d, y + math.sin(a) * d, z + h, r.uniform(0.04, 0.068) * s, ("white", "white", "blush", "lilac", "leaf3", "moss")[k % 6], sub=2, squash=0.82, jitter=0.05, seed=k)
    for x in (-2.75, 2.75):
        g.box(x, -0.5, 0, 0.62, 0.5, 0.86, "white", 0.02); g.box(x, -0.5, 0.86, 0.72, 0.6, 0.05, "plumw", 0.012); bouquet(x, -0.5, 0.91, 1.15, int(x * 4) + 20)
    # candles under the page
    g.box(0, -0.38, 0.0, 3.2, 0.44, 0.56, "white", 0.02); g.box(0, -0.38, 0.56, 3.3, 0.52, 0.04, "plumw", 0.01)
    r = random.Random(2)
    for k in range(17):
        x, h = -1.45 + k * 0.181, r.uniform(0.08, 0.2)
        y = -0.38 + r.uniform(-0.12, 0.12)
        g.cyl(x, y, 0.6, 0.032, h, "cream", seg=16, bevel=0.005); g.ball(x, y, 0.6 + h + 0.035, 0.017, "FFD98A", sub=2, squash=1.9, m="lamp")
    LIGHTS.append((-0.8, -0.75, 1.0, 0.25)); LIGHTS.append((0.8, -0.75, 1.0, 0.25))
    # tribute cards on a line, one for each message
    for row in range(3):
        g.box(W / 2 - 0.03, -2.2, 2.55 - row * 0.52, 0.006, 3.4, 0.006, "walnut", 0)
        for k in range(9):
            g.box(W / 2 - 0.035, -0.65 - k * 0.385, 2.23 - row * 0.52, 0.008, 0.25, 0.32, ("white", "blush", "cream", "lilac", "skywall")[(k * 2 + row) % 5], 0, rot=("X", r.uniform(-0.05, 0.05)))
    g.plant(3.1, -4.95, 1.4, "white", "palm", 14); g.plant(-3.1, -4.6, 1.3, "plumw", "palm", 15)
    for x in (-1.6, 1.0, 3.0 - 0.4):
        g.pendant(x, -2.6, 2.7, 0.16, "gold", "globe")


def r_pdfgee(g):
    """The records office, minus the paperwork."""
    shell(g, 7, wall="linenw", back="charcoal", floor="tile", frame="red", trim="white")
    for k, x in enumerate((-3.1, -2.52, 2.4, 2.98)):
        g.box(x, -0.36, 0, 0.55, 0.62, 1.36, ("steel", "red", "steel", "steel")[k], 0.015)
        for q in range(4):
            g.box(x, -0.685, 0.04 + q * 0.33, 0.49, 0.03, 0.3, ("B4BEC4", "F05560", "B4BEC4", "B4BEC4")[k], 0.01); g.box(x, -0.71, 0.2 + q * 0.33, 0.16, 0.025, 0.02, "white", 0.004); g.box(x, -0.703, 0.255 + q * 0.33, 0.1, 0.004, 0.05, "white", 0)
    r = random.Random(3)
    def stack(x, y, z, n, w=0.3):
        for k in range(n):
            g.box(x + r.uniform(-0.012, 0.012), y + r.uniform(-0.012, 0.012), z + k * 0.022, w, w * 1.38, 0.019, ("white", "white", "cream", "white", "skywall")[k % 5], 0.002, rot=("Z", r.uniform(-0.1, 0.1)))
    stack(-3.08, -0.36, 1.36, 14); stack(2.45, -0.36, 1.36, 9); stack(3.0, -0.38, 1.36, 18)
    g.table(1.35, -2.35, 2.4, 1.0, 0.76, "white", "red")
    stack(0.5, -2.3, 0.76, 11); stack(2.2, -2.25, 0.76, 5); g.screen_small(1.35, -2.15, 0.93, 0.7, 0.42, 0, "F9C9C6")
    # the stamp
    g.cyl(1.85, -2.6, 0.76, 0.09, 0.035, "ink", seg=26); g.cyl(1.85, -2.6, 0.79, 0.075, 0.05, "red", seg=26); g.cyl(1.85, -2.6, 0.83, 0.024, 0.11, "walnut", seg=16); g.ball(1.85, -2.6, 0.97, 0.045, "walnut", sub=3)
    g.chair(1.2, -3.15, math.pi - 0.2, "red", "ink")
    # a page as big as the door, folded at the corner
    def page():
        z = 0.72
        g.poly([(0, z), (1.25, z), (1.25, z + 1.45), (0.95, z + 1.75), (0, z + 1.75)], -0.02, 0.02, "white", bevel=0.004)
        g.poly([(0.95, z + 1.75), (0.95, z + 1.45), (1.25, z + 1.45)], -0.035, -0.022, "stone")
        g.box(0.52, -0.03, z + 0.42, 0.8, 0.012, 0.3, "red", 0.01)
        g.text("PDF", 0.52, -0.045, z + 0.57, 0.24, "white", 0.012)
        for k in range(4):
            g.box(0.6 - (0.12 if k == 0 else 0), -0.025, z + 0.86 + k * 0.17, 0.95 - (0.25 if k == 0 else 0), 0.01, 0.055, "steel", 0)
    g.at(W / 2 - 0.09, -1.1, -math.pi / 2, page)
    # padlock: files stay on this machine
    g.box(W / 2 - 0.14, -3.55, 1.25, 0.2, 0.72, 0.6, "gold", 0.05)
    g._absorb_tube([(W / 2 - 0.14, -3.55 + 0.23 * math.cos(a), 1.85 + 0.3 * math.sin(a) + 0.05) for a in (math.pi * k / 12 for k in range(13))], 0.045, "steel")
    g.cyl(W / 2 - 0.25, -3.55, 1.6, 0.06, 0.03, "ink", axis="X", seg=20); g.box(W / 2 - 0.25, -3.55, 1.42, 0.03, 0.05, 0.16, "ink", 0)
    g.armchair(-2.7, -2.4, math.pi / 2, "red", "ink"); g.rug(-2.1, -2.6, 1.8, 2.2, "charcoal", "red"); g.plant(-3.05, -4.5, 1.3, "red", "snake", 7); g.plant(3.1, -4.95, 1.3, "white", "palm", 17)
    for y in (-1.8, -3.8):
        g.pendant(1.3, y, 2.95, 0.1, "white", "tube"); g.pendant(-1.6, y, 2.95, 0.1, "white", "tube")


def r_bliss(g):
    """Hotel lobby after dark, gold on black."""
    shell(g, 8, wall="E9DFC9", back="2A2724", floor="tile", frame="gold", trim="gold", side="EADFC8", dado="2A2724")
    g.box(2.35, -1.5, 0, 2.1, 0.66, 1.04, "2A2724", 0.03); g.box(2.35, -1.5, 1.04, 2.24, 0.78, 0.05, "gold", 0.012)
    for k in range(13):
        g.box(1.4 + k * 0.158, -1.845, 0.12, 0.03, 0.03, 0.8, "gold", 0.008)
    g.cyl(1.7, -1.6, 1.09, 0.065, 0.018, "gold", seg=20); g.ball(1.7, -1.6, 1.105, 0.052, "gold", sub=3, squash=0.8)
    g.cyl(3.0, -1.45, 1.09, 0.06, 0.2, "white", r2=0.075, seg=22)
    for k in range(9):
        g.ball(3.0 + 0.09 * math.cos(k * 0.7), -1.45 + 0.09 * math.sin(k * 0.7), 1.38 + 0.03 * (k % 3), 0.06, ("red", "white", "blush")[k % 3], sub=2, jitter=0.04, seed=k)
    # lift
    g.box(-2.72, -0.05, 0, 1.3, 0.1, 2.5, "gold", 0.012)
    for s in (-1, 1):
        g.box(-2.72 + s * 0.27, -0.11, 0.02, 0.52, 0.03, 2.3, "D9B765", 0.006)
    g.cyl(-2.72, -0.1, 2.72, 0.13, 0.03, "gold", axis="Y", seg=28); g.box(-2.72, -0.125, 2.71, 0.1, 0.01, 0.02, "red", 0, rot=("Y", 0.7))
    # sitting area
    g.rug(-1.35, -2.75, 2.9, 2.3, "deepred", "gold"); g.sofa(-2.6, -2.9, math.pi / 2, 2.0, "deepred", "gold", "gold"); g.armchair(-0.35, -3.1, -math.pi / 2 - 0.25, "deepred", "gold"); g.round_table(-1.4, -2.75, 0.42, 0.42, "white", "gold")
    g.cyl(-1.4, -2.75, 0.42, 0.05, 0.12, "gold", r2=0.065, seg=20); g.ball(-1.4, -2.75, 0.62, 0.1, "leaf2", sub=2, jitter=0.08, seed=2)
    # luggage trolley
    g.box(3.0, -3.2, 0.14, 0.62, 1.1, 0.05, "deepred", 0.012)
    for sx in (-1, 1):
        g._absorb_tube([(3.0 + sx * 0.27, -3.7, 0.17), (3.0 + sx * 0.27, -3.7, 1.5), (3.0 + sx * 0.27, -3.55, 1.72), (3.0 + sx * 0.27, -2.85, 1.72), (3.0 + sx * 0.27, -2.7, 1.5), (3.0 + sx * 0.27, -2.7, 0.17)], 0.018, "gold")
        for y in (-3.62, -2.78):
            g.cyl(3.0 + sx * 0.25, y, 0.07, 0.07, 0.04, "black", axis="X", seg=16)
    g.box(3.0, -3.4, 0.19, 0.46, 0.3, 0.6, "walnut", 0.04); g.box(3.0, -2.98, 0.19, 0.44, 0.26, 0.42, "navyw", 0.04); g.box(3.0, -2.98, 0.62, 0.4, 0.24, 0.24, "tealw", 0.05)
    # chandelier
    x, y, z = -0.3, -2.3, 2.75
    g.cyl(x, y, z, 0.012, H - z, "gold", seg=8)
    for n, r, dz in ((14, 0.62, 0.0), (9, 0.38, 0.2)):
        g._absorb_tube([(x + r * math.cos(2 * math.pi * k / 40), y + r * math.sin(2 * math.pi * k / 40), z + dz) for k in range(41)], 0.014, "gold")
        for k in range(n):
            a = 2 * math.pi * k / n
            g.cyl(x + r * math.cos(a), y + r * math.sin(a), z + dz, 0.02, 0.07, "gold", seg=10); g.ball(x + r * math.cos(a), y + r * math.sin(a), z + dz + 0.1, 0.034, "FFE2A8", sub=2, squash=1.4, m="lamp")
    LIGHTS.append((x, y, z - 0.2, 0.5))
    for k in range(3):
        g.pendant(1.7 + k * 0.65, -1.5, 2.3, 0.12, "gold", "globe")
    for y in (-0.55, -2.2, -3.9):
        g.box(W / 2 - 0.05, y, 1.75, 0.08, 0.12, 0.42, "gold", 0.02); g.box(W / 2 - 0.12, y, 1.82, 0.09, 0.09, 0.28, "FFE2A8", 0.02, m="lamp"); LIGHTS.append((W / 2 - 0.35, y, 2.0, 0.12))
    g.plant(1.1, -0.35, 0.62, "gold", "snake", 21); g.plant(-3.1, -4.85, 1.45, "gold", "palm", 22)


def r_hulul(g):
    """Where the stories get put together: a small cinema and a big map."""
    shell(g, 9, wall="F3E7D3", back="tealw", floor="oak", frame="white", trim="white", dado="tealw")
    for r_, y in enumerate((-2.35, -3.55)):
        for k in range(3):
            x = -0.15 + k * 1.0
            g.at(x, y, math.pi, lambda: (g.box(0, 0, 0.0, 0.76, 0.5, 0.2, "charcoal", 0.02), g.box(0, -0.02, 0.24, 0.6, 0.6, 0.18, "ochre", 0.07), g.box(0, 0.27, 0.36, 0.62, 0.2, 0.68, "ochre", 0.08), g.box(-0.37, 0, 0.2, 0.13, 0.62, 0.42, "clay", 0.05), g.box(0.37, 0, 0.2, 0.13, 0.62, 0.42, "clay", 0.05)))
    # projector
    g.cyl(3.05, -4.6, 0, 0.03, 1.15, "ink", seg=10)
    for a in (0.6, 2.7, 4.8):
        g._absorb_tube([(3.05 + 0.32 * math.cos(a), -4.6 + 0.32 * math.sin(a), 0), (3.05, -4.6, 0.6)], 0.016, "ink")
    g.at(3.05, -4.6, 2.9, lambda: (g.box(0, 0, 1.15, 0.3, 0.52, 0.3, "steel", 0.03), g.cyl(0, 0.33, 1.3, 0.075, 0.18, "ink", axis="Y", seg=22), g.cyl(0, 0.05, 1.66, 0.2, 0.05, "charcoal", axis="X", seg=28), g.cyl(0, -0.25, 1.6, 0.17, 0.05, "charcoal", axis="X", seg=28)))
    # the map: pins and thread
    def story(q, x, y, z, w, h):
        q.box(x, y, z - h / 2, w, 0.012, h, "sand", 0)
        r = random.Random(12)
        for k, c in enumerate(("moss", "ochre", "clay", "leaf2", "goldw")):
            pts = [(x + (k - 2) * w * 0.17 + math.cos(a) * w * r.uniform(0.09, 0.14), z + (r.random() - 0.5) * 0.12 + math.sin(a) * h * r.uniform(0.2, 0.32)) for a in (6.283 * t / 11 for t in range(11))]
            q.poly(pts[::-1], y - 0.014 - k * 0.001, y - 0.006, c)
        pins = [(x + r.uniform(-0.42, 0.42) * w, z + r.uniform(-0.36, 0.36) * h) for _ in range(9)]
        for (a, b), (c_, d) in zip(pins, pins[1:]):
            q._absorb_tube([(a, y - 0.05, b), (c_, y - 0.05, d)], 0.004, "red")
        for a, b in pins:
            q.ball(a, y - 0.05, b, 0.026, "red", sub=2)
    g.frame(-2.4, 1.85, 2.9, 1.75, "walnut", story, wall="right")
    g.shelf(-2.72, -0.22, 1.45, 2.7, 6, "walnut", 0.36, 0, "tealw", lambda q, k, w, z, h, d: books(q, k, w, z, h, d))
    g.shelf(2.78, -0.22, 1.3, 1.1, 2, "walnut", 0.36, 0, None, lambda q, k, w, z, h, d: books(q, k + 9, w, z, h, d))
    g.box(2.55, -0.22, 1.1, 0.24, 0.24, 0.28, "clay", 0.02); g.cyl(3.0, -0.22, 1.1, 0.08, 0.2, "ochre", r2=0.12, seg=26); g.cyl(3.0, -0.22, 1.3, 0.12, 0.1, "ochre", r2=0.05, seg=26)
    g.table(-2.75, -2.55, 0.8, 1.5, 0.75, "walnut", "ink"); g.screen_small(-2.85, -2.5, 0.92, 0.62, 0.38, math.pi / 2, "FBE3B8"); g.chair(-2.1, -2.55, -math.pi / 2, "tealw")
    # a baobab, potted
    g.cyl(-3.0, -4.7, 0, 0.3, 0.42, "clay", r2=0.36, seg=30, bevel=0.015); town.tree(g, -3.0, -4.7, 0.4, 0.62, 5, "baobab")
    g.rug(0.85, -3.0, 3.3, 2.7, "clay", "sand")
    for x, y in ((-2.6, -2.5), (2.75, -1.6)):
        g.pendant(x, y, 2.7, 0.26, "ochre")


def r_yours(g):
    """The shop from plot eleven, fitted out and waiting for a name."""
    shell(g, 11, wall="white", back="FBE3E1", floor="terrazzo", frame="red", trim="red")
    g.box(1.75, -1.95, 0, 2.5, 0.68, 0.94, "white", 0.04); g.box(1.75, -1.95, 0.94, 2.62, 0.8, 0.05, "wood", 0.015)
    for k in range(10):
        g.box(0.62 + k * 0.25, -2.305, 0.06, 0.125, 0.02, 0.84, "red", 0.004)
    g.screen_small(2.45, -1.85, 1.14, 0.42, 0.28, math.pi + 0.2, "FFD9D5"); g.box(1.95, -2.05, 0.99, 0.13, 0.19, 0.05, "ink", 0.012); g.box(1.95, -2.02, 1.035, 0.1, 0.09, 0.008, "skywall", 0, m="lamp")
    for k, c in enumerate(("orange", "yellow", "leaf2", "tblue")):
        g.cyl(0.75 + k * 0.24, -1.95, 0.99, 0.075, 0.2, "white", seg=22, bevel=0.012); g.cyl(0.75 + k * 0.24, -1.95, 1.03, 0.077, 0.1, c, seg=22); g.cyl(0.75 + k * 0.24, -1.95, 1.19, 0.06, 0.03, c, seg=22)
    cols = ("red", "yellow", "orange", "tblue", "leaf2", "white")
    def goods(q, k, w, z, h, d):
        n = 5 + k % 2
        for j in range(n):
            x, c = (j - (n - 1) / 2) * w / n, cols[(j + k * 2) % 6]
            if (j + k) % 3 == 0:
                q.cyl(x, 0, z, 0.06, h * 0.55, c, seg=20, bevel=0.01); q.cyl(x, 0, z + h * 0.55, 0.03, h * 0.14, "white", seg=14)
            else:
                q.box(x, 0, z, 0.16, 0.18, h * (0.5 + 0.14 * (j % 3)), c, 0.018)
    g.shelf(-2.75, -0.24, 1.45, 2.4, 4, "wood", 0.36, 0, "white", goods); g.shelf(2.75, -0.24, 1.45, 2.4, 4, "wood", 0.36, 0, "white", goods); g.shelf(3.34, -3.0, 2.2, 1.9, 3, "wood", 0.36, -math.pi / 2, "white", goods)
    for x, y, s in ((-2.8, -4.5, 0.6), (-2.2, -4.7, 0.44), (-2.75, -4.55, 0.4)):
        g.box(x, y, 0.48 if s == 0.4 else 0, s, s * 0.85, s * 0.78, "wood", 0.012); g.box(x, y, (0.48 if s == 0.4 else 0) + s * 0.78, s * 0.15, s * 0.86, 0.004, "red", 0)
    g.rug(-0.9, -3.1, 1.8, 1.3, "red", "white"); g.plant(-1.55, -0.45, 1.1, "red", "bush", 31); g.plant(3.1, -4.9, 1.35, "white", "palm", 32)
    for k in range(3):
        g.pendant(1.95 + k * 0.6, -1.95, 2.35, 0.17, "red")
    g.pendant(-2.5, -2.4, 2.7, 0.24, "red")
    for k in range(16):
        t = (k + 0.5) / 16
        x, z = -W / 2 + W * t, H - 0.2 - 0.32 * math.sin(math.pi * t)
        g.poly([(x - 0.12, z), (x + 0.12, z), (x, z - 0.26)], -1.02, -1.0, cols[k % 5])


def _absorb_tube(self, pts, r, color, seg=10):
    b = bmesh.new()
    P = [Vector(p) for p in pts]
    rings = []
    for i, p in enumerate(P):
        t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        u = t.cross(Vector((0.13, 0.31, 0.94))).normalized()
        v = t.cross(u)
        rings.append([b.verts.new(p + (u * math.cos(a) + v * math.sin(a)) * r) for a in (2 * math.pi * k / seg for k in range(seg))])
    for p, q in zip(rings, rings[1:]):
        for k in range(seg):
            b.faces.new((p[k], p[(k + 1) % seg], q[(k + 1) % seg], q[k]))
    b.faces.new(rings[0][::-1]); b.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    self._absorb(b, color, smooth=True)


Group._absorb_tube = _absorb_tube
ROOMS = (r_credible, r_inbookings, r_salesbot, r_zoomguru, r_ytclipper, r_iklima, r_memorial, r_pdfgee, r_bliss, r_hulul, r_yours)
# Rooms that keep the lights low get less sky and warmer lamps.
MOOD = {4: (0.45, 1.6), 8: (0.6, 1.5), 6: (0.8, 1.1)}


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    job, work, i = argv[0], argv[1], int(argv[2])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine, sc.cycles.device = "CYCLES", "CPU"
    for n in ("sign", "cond"):
        town.FONTS[n] = bpy.data.fonts.load(f"{work}/{n}.ttf")
    t0 = time.time()
    g = Room(f"room_{i:02d}")
    ROOMS[i](g)
    ob = g.finish()
    print(f"ROOM {i} built, {sum(len(p.vertices) - 2 for p in ob.data.polygons)} tris")

    # Lamps glow in the render; in the browser they are simply bright.
    for m in bpy.data.materials:
        b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        if m.name == "lamp":
            a = next(n for n in m.node_tree.nodes if n.type == "ATTRIBUTE")
            m.node_tree.links.new(a.outputs["Color"], b.inputs["Emission Color"])
            b.inputs["Emission Strength"].default_value = 1.6
        elif m.name.startswith("screen"):
            p = f"{work}/tex/{m.name}.jpg"
            b.inputs["Base Color"].default_value = (0.02, 0.02, 0.02, 1)
            b.inputs["Emission Strength"].default_value = 0.9
            if os.path.exists(p):
                t = m.node_tree.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(p)
                u = m.node_tree.nodes.new("ShaderNodeUVMap"); u.uv_map = "UVMap"
                m.node_tree.links.new(u.outputs[0], t.inputs[0]); m.node_tree.links.new(t.outputs[0], b.inputs["Emission Color"])

    day, lampk = MOOD.get(i, (1.0, 1.0))
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value, bg.inputs[1].default_value = (0.86, 0.93, 1.0, 1), 0.78 * day
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); sc.collection.objects.link(sun)
    sun.data.energy, sun.data.angle, sun.data.color = 5.2 * day, math.radians(1.2), (1.0, 0.86, 0.68)
    sun.rotation_euler = Vector((-0.82, -0.12, 0.62)).to_track_quat("Z", "Y").to_euler()
    for x, y, z, r in LIGHTS:
        l = bpy.data.lights.new("lamp", "AREA"); o = bpy.data.objects.new("lamp", l); sc.collection.objects.link(o)
        l.shape, l.size, l.energy, l.color = "DISK", max(0.16, r * 1.5), 15 * lampk * (0.6 + min(r, 0.5)), (1.0, 0.8, 0.56)
        o.location = (x, y, z)
    fill = bpy.data.lights.new("fill", "AREA"); fo = bpy.data.objects.new("fill", fill); sc.collection.objects.link(fo)
    fill.shape, fill.size, fill.size_y, fill.energy, fill.color = "RECTANGLE", 5.5, 2.6, 95 * day, (0.95, 0.97, 1.0)
    fo.location = (0.4, -D - 1.4, 2.5); fo.rotation_euler = (Vector((0, 0, 1.2)) - fo.location).to_track_quat("-Z", "Y").to_euler()

    if job == "preview":
        c = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(c); sc.camera = c
        c.location = (0, -D - 0.9, 1.62); c.rotation_euler = (Vector((0, 0, 1.55)) - c.location).to_track_quat("-Z", "Y").to_euler(); c.data.sensor_fit = "VERTICAL"; c.data.angle = math.radians(38)
        sc.render.resolution_x, sc.render.resolution_y = 800, 450
        sc.cycles.samples, sc.cycles.use_denoising = 8, True
        sc.view_settings.view_transform = "Standard"; sc.render.filepath = f"{work}/room_{i:02d}.png"
        bpy.ops.render.render(write_still=True)
        print(f"ROOM {i} rendered at {time.time() - t0:.0f}s")
        return

    size, spp = int(argv[3]), int(argv[4])
    # Drop the faces against the walls' outsides: nobody can stand there.
    bm = bmesh.new(); bm.from_mesh(ob.data)
    dead = [f for f in bm.faces if (lambda c, n: c.x < -W / 2 - 0.1 or c.x > W / 2 + 0.1 or c.y > 0.1 or c.z > H + 0.05 or c.z < -0.03 or (n.z < -0.98 and c.z < 0.003) or c.y < -D - 0.58)(f.calc_center_median(), f.normal)]
    bmesh.ops.delete(bm, geom=dead, context="FACES"); bm.to_mesh(ob.data); bm.free()
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(50), keep_sharp_edges=True)
    m = ob.modifiers.new("wn", "WEIGHTED_NORMAL"); m.keep_sharp = True
    bpy.ops.object.modifier_apply(modifier="wn")
    ob.data.uv_layers.active = ob.data.uv_layers.new(name="Light")
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.0, area_weight=0.0, correct_aspect=False, scale_to_bounds=False)
    bpy.ops.uv.average_islands_scale()
    bpy.ops.uv.pack_islands(rotate=True, rotate_method="CARDINAL", margin_method="ADD", margin=0.0014, shape_method="AABB")
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.export_scene.gltf(filepath=f"{work}/room_{i:02d}_raw.glb", export_format="GLB", use_selection=True, export_vertex_color="NAME", export_vertex_color_name="Col",
                              export_all_vertex_colors=False, export_apply=True, export_yup=True, export_materials="EXPORT", export_animations=False)
    img = bpy.data.images.new("light", size, size, float_buffer=True, alpha=True); img.generated_color = (0, 0, 0, 0)
    for m in bpy.data.materials:
        if m.use_nodes:
            n = m.node_tree.nodes.new("ShaderNodeTexImage"); n.image = img; m.node_tree.nodes.active = n
    sc.cycles.samples, sc.cycles.max_bounces, sc.cycles.diffuse_bounces = spp, 6, 5
    sc.cycles.sample_clamp_indirect = 4
    sc.render.bake.margin, sc.render.bake.use_clear = 0, False
    bpy.ops.object.bake(type="DIFFUSE", pass_filter={"DIRECT", "INDIRECT"}, use_clear=False)
    px = np.empty(size * size * 4, dtype=np.float32); img.pixels.foreach_get(px); px = px.reshape(size, size, 4)
    rgb, on = px[..., :3], px[..., 3] > 0.5
    for _ in range(6):
        acc, cnt = np.zeros_like(rgb), np.zeros((size, size), np.float32)
        for ax, d in ((0, 1), (0, -1), (1, 1), (1, -1)):
            k = np.roll(on, d, ax); acc += np.roll(rgb, d, ax) * k[..., None]; cnt += k
        new = ~on & (cnt > 0); rgb[new] = acc[new] / cnt[new][:, None]; on = on | new
    print(f"ROOM {i}: {on.mean():.0%} used, median {np.median(rgb[on]):.2f}, p98 {np.percentile(rgb[on], 98):.2f}")
    rgb[~on] = 0.5; rgb /= RANGE; px[..., 3] = 1
    img.pixels.foreach_set(px.ravel()); img.update()
    img.filepath_raw, img.file_format = f"{work}/room_{i:02d}.exr", "OPEN_EXR"; img.save()
    print(f"ROOM {i} baked at {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
