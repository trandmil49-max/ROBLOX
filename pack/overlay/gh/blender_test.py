"""Runs INSIDE Blender (blender -b --python gh/blender_test.py -- <out.png>): a tiny render to prove that Blender can
draw on this machine. Prints BLENDER_OK <version> <engine> <mean brightness> or BLENDER_FAIL <reason>."""
import sys, os
import bpy

out = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else '/tmp/blender_test.png'
try:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    eng = None
    for name in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE'):
        try:
            sc.render.engine = name; eng = name; break
        except Exception:
            continue
    if eng is None:
        print('BLENDER_FAIL no EEVEE engine in this Blender'); sys.exit(0)
    sc.render.resolution_x = 96; sc.render.resolution_y = 96; sc.render.resolution_percentage = 100
    sc.render.filepath = out; sc.render.image_settings.file_format = 'PNG'
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (0.4, 0.6, 0.9, 1)
    bpy.ops.mesh.primitive_cube_add(size=2, location=(0, 0, 0))
    bpy.ops.object.light_add(type='SUN', location=(3, -3, 5))
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
    cam.location = (4, -4, 3); cam.rotation_euler = (1.1, 0, 0.78)
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(out)
    px = list(img.pixels)
    mean = sum(px[0::4]) / max(1, len(px) // 4)
    if mean < 0.03:
        print('BLENDER_FAIL render came out black'); sys.exit(0)
    print('BLENDER_OK', bpy.app.version_string, eng, round(mean, 3))
except Exception as e:
    print('BLENDER_FAIL', repr(e))
