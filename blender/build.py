"""Build the town and do one job with it.

  blender -b --factory-startup -P blender/build.py -- <job> <work dir> [options]

Jobs
  preview <name>    quick Cycles still from a named camera
  still <name>      finished Cycles still
  bake <size> <spp> sky-light lightmap (EXR) and the GLB that matches it

UV packing is not repeatable between runs, so the lightmap and the geometry
must always come out of the same process. That is why there is no separate
export job.

<work dir> holds sign.ttf, cond.ttf and tex/screen_XX.jpg.
"""
import bmesh
import bpy
import numpy as np
import json
import math
import os
import sys
import time
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import town  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:]
job, work, opts = argv[0], argv[1], argv[2:]

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"

t0 = time.time()
static, shop, moving, canopy, protos = town.build(work, people=job != "bake")
tris = sum(len(p.vertices) - 2 for o in bpy.data.objects if o.type == "MESH" for p in o.data.polygons)
print(f"TOWN built in {time.time() - t0:.1f}s, {tris} tris")


def smooth_normals(ob):
    """Weighted normals make the one-segment bevels read as soft edges."""
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    bpy.context.view_layer.objects.active = ob
    with bpy.context.temp_override(object=ob, active_object=ob, selected_editable_objects=[ob]):
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(50), keep_sharp_edges=True)
    m = ob.modifiers.new("wn", "WEIGHTED_NORMAL")
    m.keep_sharp = True
    with bpy.context.temp_override(object=ob, active_object=ob):
        bpy.ops.object.modifier_apply(modifier="wn")


def world(strength, color=(0.80, 0.90, 1.0)):
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = next(n for n in nt.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value = (*color, 1)
    bg.inputs[1].default_value = strength
    return nt, bg


def cull_hidden(ob):
    """Drop faces nobody can see: undersides at ground level, and the tops of
    the soil layers. They would eat a third of the lightmap."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    dead = []
    for f in bm.faces:
        z = f.calc_center_median().z
        if (f.normal.z < -0.98 and z < 0.13) or (f.normal.z > 0.98 and z < -0.1):
            dead.append(f)
    bmesh.ops.delete(bm, geom=dead, context="FACES")
    bm.to_mesh(ob.data)
    bm.free()


def unwrap(objs):
    """One shared lightmap UV layer across every object."""
    for o in bpy.data.objects:
        o.select_set(False)
    for o in objs:
        uv = o.data.uv_layers.new(name="Light")
        o.data.uv_layers.active = uv
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.0, area_weight=0.0,
                             correct_aspect=False, scale_to_bounds=False)
    bpy.ops.uv.average_islands_scale()
    bpy.ops.uv.pack_islands(rotate=True, rotate_method="CARDINAL", margin_method="ADD", margin=0.001, shape_method="AABB")
    bpy.ops.object.mode_set(mode="OBJECT")


lit = static + shop


def surfaces(objs):
    """Give the finished pictures the same scanned materials as the browser."""
    here = os.path.dirname(os.path.abspath(__file__))
    with open(f"{here}/surfaces.json") as f:
        T = json.load(f)
    # metres per repeat, relief, share of the scan's colour, roughness: as in surface.ts
    SPEC = {0: (1, 0, 0, .42), 1: (3.2, .12, .75, .8), 2: (2.6, .3, 1, .9), 3: (3.4, .25, 1, .9), 4: (1.9, .3, .8, .8), 5: (2.6, .4, .85, .9),
            6: (1.3, .1, .95, .5), 7: (.42, .15, .8, .9), 8: (2.4, .35, .9, .95), 9: (.9, .4, .7, .9), 10: (2.6, .15, .8, .7), 14: (1, 0, 0, .28)}
    key = lambda c: tuple(round(v, 3) for v in c[:3])
    look = {}
    for scheme in ("people", "town"):
        for n, k in T[scheme].items():
            if n in T["colours"]:
                look[key(town.lin(T["colours"][n]))] = k
    mats = {}
    for k, (tile, relief, share, rough) in SPEC.items():
        m = mats[k] = bpy.data.materials.new(f"surf_{k}")
        m.use_nodes = True
        nt = m.node_tree
        N, L = nt.nodes.new, nt.links.new
        b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        b.inputs["Roughness"].default_value = rough
        b.inputs["Metallic"].default_value = 1.0 if k == 14 else 0.0
        a = N("ShaderNodeAttribute")
        a.attribute_name = "Col"
        L(a.outputs["Color"], b.inputs["Base Color"])
        if not share:
            continue
        co, mp, im = N("ShaderNodeTexCoord"), N("ShaderNodeMapping"), N("ShaderNodeTexImage")
        mp.inputs["Scale"].default_value = (2.3 / tile,) * 3
        im.image = bpy.data.images.load(f"{work}/surf/{k}.png", check_existing=True)
        im.image.colorspace_settings.name = "Non-Color"
        im.projection, im.projection_blend = "BOX", 0.15
        L(co.outputs["Object"], mp.inputs[0])
        L(mp.outputs[0], im.inputs[0])
        # stored as sqrt(ratio / 4): square it and multiply by four
        sq, x4, mx, mul = (N("ShaderNodeVectorMath"), N("ShaderNodeVectorMath"), N("ShaderNodeMix"), N("ShaderNodeMix"))
        sq.operation, x4.operation = "MULTIPLY", "SCALE"
        x4.inputs["Scale"].default_value = 4.0
        L(im.outputs[0], sq.inputs[0]); L(im.outputs[0], sq.inputs[1]); L(sq.outputs[0], x4.inputs[0])
        mx.data_type = mul.data_type = "RGBA"
        mul.blend_type = "MULTIPLY"
        mx.inputs[0].default_value, mul.inputs[0].default_value = share, 1.0
        mx.inputs[6].default_value = (1, 1, 1, 1)
        L(x4.outputs[0], mx.inputs[7]); L(a.outputs["Color"], mul.inputs[6]); L(mx.outputs[2], mul.inputs[7])
        L(mul.outputs[2], b.inputs["Base Color"])
        bp = N("ShaderNodeBump")
        bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = relief * 2, 0.01
        L(im.outputs[0], bp.inputs["Height"])
        L(bp.outputs[0], b.inputs["Normal"])
    for o in objs:
        me = o.data
        slot = {}
        plain = o.name.split(".")[0] in ("keke", "car", "cube")
        matte = [i for i, m in enumerate(me.materials) if m.name == "matte"]
        col = me.color_attributes["Col"].data
        for p in me.polygons:
            if p.material_index not in matte:
                continue
            k = 0 if plain else 9 if o.name.startswith("tree_") else look.get(key(col[p.loop_start].color), 0)
            k = k if k in mats else 0
            if k not in slot:
                me.materials.append(mats[k])
                slot[k] = len(me.materials) - 1
            p.material_index = slot[k]

if job == "bake":
    for o in lit:
        cull_hidden(o)
    for o in lit + moving:
        smooth_normals(o)
    unwrap(lit)
    print(f"TOWN unwrapped at {time.time() - t0:.1f}s")

if job == "bake":
    size, spp = int(opts[0]), int(opts[1])
    world(1.0, (1, 1, 1))
    # Geometry first, while the materials are still clean.
    for o in bpy.data.objects:
        o.select_set(o is not canopy)
    # Trees go out as one model each plus a list of places: x, y, z, turn, size.
    for kind, o in protos.items():
        at = []
        for m in town.TREES.get(kind, []):
            p, q, s = m.decompose()
            at += [round(v, 3) for v in (p.x, p.z, -p.y, q.to_euler().z, s.x)]
        o["at"] = at
    bpy.ops.export_scene.gltf(filepath=f"{work}/town_raw.glb", export_format="GLB", use_selection=True,
                              export_vertex_color="NAME", export_vertex_color_name="Col",
                              export_all_vertex_colors=False, export_apply=True, export_yup=True,
                              export_materials="EXPORT", export_animations=False, export_extras=True)
    img = bpy.data.images.new("light", size, size, float_buffer=True, alpha=True)
    img.generated_color = (0, 0, 0, 0)
    for m in bpy.data.materials:
        n = m.node_tree.nodes.new("ShaderNodeTexImage")
        n.image = img
        m.node_tree.nodes.active = n
    sc.cycles.samples = spp
    sc.cycles.max_bounces = 3
    sc.cycles.diffuse_bounces = 2
    sc.render.bake.margin = 0  # per-object margins overwrite the neighbours
    sc.render.bake.use_clear = False
    for o in moving + list(protos.values()):
        o.hide_render = True

    def bake(objs):
        for o in bpy.data.objects:
            o.select_set(False)
        for o in objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        bpy.ops.object.bake(type="DIFFUSE", pass_filter={"DIRECT", "INDIRECT"}, use_clear=False)

    # The empty plot must be lit as empty ground, so the shop is baked second.
    for o in shop:
        o.hide_render = True
    bake(static)
    for o in shop:
        o.hide_render = o.name == "plot_sign"
    bake([o for o in shop if o.name != "plot_sign"])
    for o in shop:
        o.hide_render = o.name != "plot_sign"
    bake([o for o in shop if o.name == "plot_sign"])

    # Grow every island into the empty texels around it, all at once.
    px = np.empty(size * size * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    px = px.reshape(size, size, 4)
    rgb, on = px[..., :3], px[..., 3] > 0.5
    for _ in range(8):
        acc, cnt = np.zeros_like(rgb), np.zeros((size, size), np.float32)
        for ax, d in ((0, 1), (0, -1), (1, 1), (1, -1)):
            m = np.roll(on, d, ax)
            acc += np.roll(rgb, d, ax) * m[..., None]
            cnt += m
        new = ~on & (cnt > 0)
        rgb[new] = acc[new] / cnt[new][:, None]
        on = on | new
    rgb[~on] = 0.6
    px[..., 3] = 1
    img.pixels.foreach_set(px.ravel())
    img.update()
    print(f"TOWN {on.mean():.0%} of the lightmap in use")
    img.filepath_raw = f"{work}/light_{size}.exr"
    img.file_format = "OPEN_EXR"
    img.save()
    print(f"TOWN baked at {time.time() - t0:.1f}s")

else:  # stills
    name = opts[0]
    canopy.hide_render = True
    for kind, o in protos.items():
        for m in town.TREES.get(kind, []):
            c = o.copy()
            c.matrix_world = m
            sc.collection.objects.link(c)
        o.hide_render = True
    for o in lit + moving:
        smooth_normals(o)
    surfaces(lit + moving + list(protos.values()))
    for i in range(11):
        m = bpy.data.materials.get(f"screen_{i:02d}")
        p = f"{work}/tex/screen_{i:02d}.jpg"
        if not m or not os.path.exists(p):
            continue
        nt = m.node_tree
        b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(p)
        uv = nt.nodes.new("ShaderNodeUVMap")
        uv.uv_map = "UVMap"
        nt.links.new(uv.outputs[0], t.inputs[0])
        b.inputs["Base Color"].default_value = (0.01, 0.01, 0.01, 1)
        nt.links.new(t.outputs[0], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = 0.95
        b.inputs["Roughness"].default_value = 0.35
    bpy.data.objects["cube"].location = (0, 0, 7.75)
    bpy.data.objects["cube"].rotation_euler = (0, 0, 0.5)
    # Traffic
    src = [bpy.data.objects["keke"], bpy.data.objects["car"]]
    for k, a in enumerate((-1.25, -2.4, 0.35, 1.7, 3.0)):
        o = src[k % 2]
        if k > 1:
            o = o.copy()
            sc.collection.objects.link(o)
        lane = 12.05 if k % 2 == 0 else 13.15
        o.location = (math.cos(a) * lane, math.sin(a) * lane, 0.02)
        o.rotation_euler = (0, 0, a + (math.pi / 2 if k % 2 == 0 else -math.pi / 2))

    def plot_cam(i, x, y, z, tx, ty, tz):
        M = town.plot_xf(i)
        return M @ Vector((x, y, z)), M @ Vector((tx, ty, tz))

    # name: (eye, target, lens, resolution, f-stop or 0, open shop?, plot the sun follows)
    V = {
        "hero": ((3, -36, 21), (0, 0, 1.2), 45, (1600, 1000), 0, False, 0),
        "web": (*plot_cam(10, -4.6, -10.2, 3.3, 0.1, 0.4, 2.55), 46, (1400, 1200), 3.2, True, 10),
        "booking": (*plot_cam(8, 5.6, -12.4, 4.2, 0.1, 0.8, 3.5), 46, (1400, 1200), 3.2, True, 8),
        "bot": (*plot_cam(2, -4.4, -10.4, 3.0, 0.1, 0.4, 2.85), 44, (1400, 1200), 3.2, True, 2),
        "contact": (*plot_cam(10, 0.0, -17.5, 7.5, 0.0, 3.0, 1.9), 40, (2000, 1440), 0, False, 10),
        "og": (*plot_cam(0, 5.5, -24.5, 14.0, 5.6, 8.0, 2.4), 42, (1200, 630), 0, True, 0),
    }
    for i in range(10):
        V[f"p{i}"] = (*plot_cam(i, 1.6, -9.5, 3.4, 0, 0.6, 2.7), 40, (700, 560), 0, True, i)
    for i, (x, y) in enumerate(((3.4, -10.0), (-3.2, -10.4), (3.2, -10.0))):
        V[f"client{i}"] = (*plot_cam(i, x, y, 3.2, 0, 0.4, 2.75), 42, ((1200, 960), (760, 950), (760, 950))[i], 3.2, True, i)
    V["p10"] = (*plot_cam(10, 1.6, -9.5, 3.4, 0, 0.6, 2.5), 40, (700, 560), 0, True, 10)
    eye, tgt, lens, res, fstop, open_shop, sunplot = V[name]
    eye, tgt = Vector(eye), Vector(tgt)
    for o in shop:
        o.hide_render = (o.name == "plot_sign") == open_shop

    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.location = eye
    cam.rotation_euler = (tgt - eye).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    if name == "contact":
        cam.data.shift_y = 0.11  # headroom, without tilting the verticals
    if fstop:
        cam.data.dof.use_dof = True
        cam.data.dof.focus_distance = (town.plot_xf(sunplot) @ Vector((0, -0.1, 2.3)) - eye).length
        cam.data.dof.aperture_fstop = fstop / 18  # miniature scale

    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sc.collection.objects.link(sun)
    sun.data.energy = 4.6
    sun.data.angle = math.radians(1.2)
    sun.data.color = (1.0, 0.93, 0.82)
    face = -math.pi / 2 + sunplot * town.STEP
    az = face - math.radians(48)
    el = math.radians(46)
    d = Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)))
    sun.rotation_euler = d.to_track_quat("Z", "Y").to_euler()

    nt, bg = world(0.55)
    if os.path.exists(f"{work}/sky.hdr"):
        env, co, mp = nt.nodes.new("ShaderNodeTexEnvironment"), nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping")
        env.image = bpy.data.images.load(f"{work}/sky.hdr")
        mp.inputs["Rotation"].default_value[2] = -sunplot * town.STEP
        nt.links.new(co.outputs["Generated"], mp.inputs[0])
        nt.links.new(mp.outputs[0], env.inputs[0])
        # its own sun would double ours
        cl = nt.nodes.new("ShaderNodeVectorMath")
        cl.operation = "MINIMUM"
        cl.inputs[1].default_value = (1.6, 1.6, 1.6)
        nt.links.new(env.outputs[0], cl.inputs[0])
        nt.links.new(cl.outputs[0], bg.inputs[0])
        bg.inputs[1].default_value = 0.85
    # The camera sees the page's sky colour; the scene is lit by the bluer one.
    lp = nt.nodes.new("ShaderNodeLightPath")
    mix = nt.nodes.new("ShaderNodeMixShader")
    flat = nt.nodes.new("ShaderNodeBackground")
    flat.inputs[0].default_value = town.lin("DCEBF4")
    out = next(n for n in nt.nodes if n.type == "OUTPUT_WORLD")
    nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs[0])
    nt.links.new(bg.outputs[0], mix.inputs[1])
    nt.links.new(flat.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs[0])

    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.view_settings.exposure = 0.35
    quick = job == "preview"
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 40 if quick else 100
    sc.cycles.samples = 10 if quick else 40
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4 if quick else 6
    sc.render.image_settings.file_format = "PNG"
    sc.render.filepath = f"{work}/{job}_{name}.png"
    bpy.ops.render.render(write_still=True)
    print(f"TOWN rendered {name} at {time.time() - t0:.1f}s")
