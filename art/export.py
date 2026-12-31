"""blender --background --factory-startup --python-exit-code 1 --python art/export.py"""
import math
from pathlib import Path

import bpy
from mathutils import Vector

if not bpy.app.background or bpy.data.filepath:
    raise RuntimeError("Export from a fresh background session only")
out = Path(__file__).resolve().parents[1] / "src/Ultra"
for sub in ("icons", "assets/src"):
    (out / sub).mkdir(parents=True, exist_ok=True)
scene = bpy.context.scene
if bpy.app.version < (4, 0, 0):
    raise RuntimeError('Use Blender 4.0 or newer')
scene.unit_settings.system = 'METRIC'
scene.unit_settings.scale_length = 1


def material(name, color, roughness, metal=0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    node = m.node_tree.nodes.get("Principled BSDF")
    node.inputs['Base Color'].default_value = (*color, 1)
    node.inputs['Roughness'].default_value = roughness
    node.inputs['Metallic'].default_value = metal
    return m


oak = material("Heartwood", (.24, .078, .025), .74)
bark = material("Smoked oak", (.075, .028, .018), .82)
brass = material("Hammered brass", (.62, .27, .065), .36, .68)
iron = material("Blue iron", (.046, .089, .106), .54, .51)
amber = material("Amber", (1, .36, .024), .26)


def clear():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)


def part(name, mat, xyz, dims, sides=0, rotation=(0, 0, 0), bevel=0):
    if sides:
        bpy.ops.mesh.primitive_cylinder_add(vertices=sides, radius=.5, depth=1)
    else:
        bpy.ops.mesh.primitive_cube_add(size=1)
    obj = bpy.context.object
    obj.name = name
    obj.scale = dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.location, obj.rotation_euler = xyz, rotation
    obj.data.materials.append(mat)
    if bevel:
        edge = obj.modifiers.new("Worn edges", 'BEVEL')
        edge.width, edge.segments = bevel, 2
        bpy.ops.object.modifier_apply(modifier=edge.name)
    return obj


def seal(z, far):
    for i, (d, h, mat) in enumerate(((.43, .06, brass), (.36, .07, amber))):
        part("Seal", mat, (0, 0, z + .03 + .027*i), (d, d, h), 8 if far else 16,
             bevel=0 if far else .008)
    if not far:
        for x, a in ((-.051, -.52), (.051, .52)):
            part("Leaf", brass, (x, 0, z+.096), (.052, .18, .018),
                 rotation=(0, 0, a), bevel=.006)


def press(far):
    edge = 0 if far else .012
    n = 8 if far else 16
    for sign in (-1, 1):
        x = sign*.59
        part("Shoe", bark, (x, 0, .08), (.24, .86, .16), bevel=edge)
        part("Post", oak, (x, 0, .80), (.16, .19, 1.36), bevel=edge)
        for z in (.22, .63, 1.31):
            part("Strap", iron, (x, 0, z), (.18, .21, .08), bevel=edge/2)
            if not far:
                part("Stud", brass, (x, -.109, z), (.043, .043, .023), 8, (math.pi/2, 0, 0))
    part("Trestle", bark, (0, 0, .54), (1.19, .23, .14), bevel=edge)
    part("Crown", bark, (0, 0, 1.48), (1.49, .25, .15), bevel=edge)
    for i in range(1 if far else 5):
        part("Plank", oak if i%2 == 0 else bark, (0, 0 if far else (i-2)*.16, .71),
             (1.43, .8 if far else .158, .10), bevel=edge)
    part("Die", iron, (0, 0, .795), (.62, .62, .07), n, bevel=edge)
    seal(.83, far)
    part("Ram", brass, (0, 0, 1.11), (.51, .51, .10), n, bevel=edge)
    part("Screw", iron, (0, 0, 1.43), (.116, .116, .56), n)
    if not far:
        for i in range(6):
            part("Thread", brass, (0, 0, 1.19 + i*.036), (.145, .145, .015), 12, (0, .09, 0))
    part("Handle", oak, (0, 0, 1.66), (1.0, .072, .072), bevel=edge)
    for x in (-.48, .48):
        part("Grip", brass, (x, 0, 1.66), (.092, .092, .12), n, bevel=edge)


def export(filename):
    # Bake transforms and combine by material so even a many-part asset has few primitives.
    bpy.ops.object.select_all(action='SELECT')
    bpy.context.view_layer.objects.active = next(iter(scene.objects))
    bpy.ops.object.join()
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.editmode_toggle()
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.quads_convert_to_tris()
    bpy.ops.uv.smart_project(island_margin=.016)
    bpy.ops.object.editmode_toggle()
    bpy.ops.export_scene.gltf(filepath=str(out/'assets/src'/filename), export_format='GLB',
                              export_yup=True, export_texcoords=True, export_normals=True,
                              export_tangents=True, export_materials='EXPORT', use_selection=True)


def icon(name, target_z, size):
    target = Vector((0, 0, target_z))
    bpy.ops.object.camera_add(location=(2.9, -5.4, target_z + (5.5 if name == "amber" else 2.35)))
    camera = scene.camera = bpy.context.object
    camera.data.type, camera.data.ortho_scale = 'ORTHO', size
    camera.rotation_euler = (target-camera.location).to_track_quat('-Z','Y').to_euler()
    for pos, watts, color in [((-3,-4,5), 850, (1,.83,.59)), ((3,0,4), 550, (.67,.82,1)),
                              ((-1,3,2), 550, (1,.56,.24))]:
        bpy.ops.object.light_add(type='AREA', location=pos)
        lamp = bpy.context.object
        lamp.data.energy, lamp.data.size, lamp.data.color = watts, 3, color
        lamp.rotation_euler = (target-lamp.location).to_track_quat('-Z','Y').to_euler()
    scene.render.engine = 'CYCLES'
    scene.cycles.use_denoising = False
    scene.cycles.samples = 32
    scene.render.film_transparent = True
    scene.render.resolution_percentage = 100
    scene.render.resolution_x = scene.render.resolution_y = 256
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.filepath = str(out/"icons"/(name+".png"))
    bpy.ops.render.render(write_still=True)


clear()
press(False)
export('press.glb')
icon('press', .85, 2.48)
clear()
press(True)
export('press-far.glb')
clear()
seal(0, False)
icon('amber', .05, .52)
