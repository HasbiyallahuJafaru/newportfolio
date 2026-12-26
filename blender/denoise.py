"""Denoise a baked lightmap EXR and write a display-encoded PNG.

  blender -b --factory-startup -P blender/denoise.py -- light_4096.exr light.png
"""
import bpy
import sys

src, dst = sys.argv[sys.argv.index("--") + 1:][:2]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
img = bpy.data.images.load(src)
img.colorspace_settings.name = "Linear Rec.709"
sc.camera = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
sc.collection.objects.link(sc.camera)
sc.render.resolution_x, sc.render.resolution_y = img.size
sc.render.engine = "CYCLES"
sc.cycles.samples = 1
ng = bpy.data.node_groups.new("dn", "CompositorNodeTree")
ng.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
i = ng.nodes.new("CompositorNodeImage")
i.image = img
d = ng.nodes.new("CompositorNodeDenoise")
o = ng.nodes.new("NodeGroupOutput")
ng.links.new(i.outputs[0], d.inputs[0])
ng.links.new(d.outputs[0], o.inputs[0])
sc.compositing_node_group = ng
sc.view_settings.view_transform = "Standard"
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGB"
sc.render.image_settings.color_depth = "16"
sc.render.filepath = dst
bpy.ops.render.render(write_still=True)
print("DENOISED", dst)
