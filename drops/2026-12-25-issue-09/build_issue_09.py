import math
import os
import sys
import bpy
from mathutils import Vector

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
DROPS_DIR = os.path.dirname(OUT_DIR)
if DROPS_DIR not in sys.path:
    sys.path.insert(0, DROPS_DIR)

from blender_render_accel import configure_blender_render

FRAMES_DIR = os.path.join(OUT_DIR, "frames")
COVER_PATH = os.path.join(OUT_DIR, "cover.png")
GLB_PATH = os.path.join(OUT_DIR, "xrono_glyph.glb")

TOTAL_FRAMES = 72  # 3.0 seconds @ 24 fps


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_pbr_mat(name, base_color, metallic=0.0, roughness=0.4, noise_scale=18.0, bump_strength=0.07, emission=None, emission_strength=0.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*base_color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic

    tex_coord = nodes.new(type="ShaderNodeTexCoord")
    noise = nodes.new(type="ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = noise_scale
    noise.inputs["Detail"].default_value = 5.0

    ramp = nodes.new(type="ShaderNodeValToRGB")
    lo = max(0.08, roughness - 0.1)
    hi = min(0.95, roughness + 0.1)
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (lo, lo, lo, 1.0)
    ramp.color_ramp.elements[1].position = 0.8
    ramp.color_ramp.elements[1].color = (hi, hi, hi, 1.0)

    bump = nodes.new(type="ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = 0.015

    links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
    links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], bsdf.inputs["Roughness"])
    links.new(noise.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    if emission is not None and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def add_polygon_tube(name, sides, radius, z, tube_r, mat, parent):
    curve_data = bpy.data.curves.new(name=name, type="CURVE")
    curve_data.dimensions = "3D"
    curve_data.bevel_depth = tube_r
    curve_data.bevel_resolution = 5
    spline = curve_data.splines.new("POLY")
    spline.points.add(sides - 1)
    for i in range(sides):
        ang = (i / sides) * math.tau
        spline.points[i].co = (math.cos(ang) * radius, math.sin(ang) * radius, z, 1.0)
    spline.use_cyclic_u = True
    obj = bpy.data.objects.new(name, curve_data)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    obj.parent = parent
    return obj


def build_scene():
    clear_scene()
    os.makedirs(FRAMES_DIR, exist_ok=True)
    scene = bpy.context.scene

    mat_floor = make_pbr_mat("SlateFloor", (0.065, 0.075, 0.09), metallic=0.04, roughness=0.68, noise_scale=5.0, bump_strength=0.12)
    mat_fr4 = make_pbr_mat("MatteFR4", (0.04, 0.046, 0.055), metallic=0.08, roughness=0.45, noise_scale=24.0, bump_strength=0.06)
    mat_enig = make_pbr_mat("ENIGGold", (0.90, 0.68, 0.28), metallic=0.95, roughness=0.22, noise_scale=32.0, bump_strength=0.04)
    mat_mint = make_pbr_mat("PolyMint", (0.24, 0.94, 0.70), metallic=0.0, roughness=0.2, emission=(0.24, 0.94, 0.70), emission_strength=3.6)
    mat_amber = make_pbr_mat("PolyAmber", (0.98, 0.62, 0.20), metallic=0.0, roughness=0.2, emission=(0.98, 0.62, 0.20), emission_strength=3.4)
    mat_sky = make_pbr_mat("PolySky", (0.45, 0.78, 1.0), metallic=0.0, roughness=0.2, emission=(0.45, 0.78, 1.0), emission_strength=3.2)

    # Studio backdrop floor
    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, 0))
    bpy.context.active_object.data.materials.append(mat_floor)

    # Circular matte-black FR-4 PCB body
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=1.75, depth=0.22, location=(0, 0, 0.11))
    pcb = bpy.context.active_object
    mod = pcb.modifiers.new("Bevel", "BEVEL")
    mod.width = 0.03
    mod.segments = 3
    pcb.data.materials.append(mat_fr4)

    # ENIG exposed gold perimeter ring
    bpy.ops.mesh.primitive_torus_add(major_segments=64, minor_segments=16, major_radius=1.62, minor_radius=0.035, location=(0, 0, 0.225))
    bpy.context.active_object.data.materials.append(mat_enig)

    # 16 ENIG gold step pads around the cycle
    for i in range(16):
        ang = (i / 16.0) * math.tau
        bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.055, depth=0.03, location=(math.cos(ang) * 1.44, math.sin(ang) * 1.44, 0.23))
        bpy.context.active_object.data.materials.append(mat_enig if i % 4 else mat_mint)

    # Rotating rig for inscribed Euclidean polygons (3, 5, 7)
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0, 0, 0.25))
    rig = bpy.context.active_object

    p3 = add_polygon_tube("Euclid3", 3, 1.24, 0.26, 0.032, mat_mint, rig)
    p5 = add_polygon_tube("Euclid5", 5, 0.96, 0.44, 0.028, mat_amber, rig)
    p7 = add_polygon_tube("Euclid7", 7, 0.68, 0.62, 0.024, mat_sky, rig)

    # Central ENIG brass spindle cap
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.16, depth=0.72, location=(0, 0, 0.44))
    bpy.context.active_object.data.materials.append(mat_enig)

    # Keyframes: smooth 360-degree counter-rotation across 72 frames (3.0s)
    scene.frame_start = 1
    scene.frame_end = TOTAL_FRAMES
    p3.rotation_euler = (0, 0, 0)
    p3.keyframe_insert("rotation_euler", frame=1)
    p3.rotation_euler = (0, 0, math.tau)
    p3.keyframe_insert("rotation_euler", frame=TOTAL_FRAMES + 1)

    p5.rotation_euler = (0, 0, 0)
    p5.keyframe_insert("rotation_euler", frame=1)
    p5.rotation_euler = (0, 0, -math.tau)
    p5.keyframe_insert("rotation_euler", frame=TOTAL_FRAMES + 1)

    p7.rotation_euler = (0, 0, 0)
    p7.keyframe_insert("rotation_euler", frame=1)
    p7.rotation_euler = (0, 0, math.tau)
    p7.keyframe_insert("rotation_euler", frame=TOTAL_FRAMES + 1)

    # Lighting
    bpy.ops.object.light_add(type="AREA", location=(3.6, -3.4, 3.8))
    key = bpy.context.active_object
    key.data.energy = 420
    key.data.size = 3.0
    key.data.color = (1.0, 0.90, 0.76)
    key.rotation_euler = (0.68, 0.16, 0.78)

    bpy.ops.object.light_add(type="AREA", location=(-3.6, 3.2, 2.5))
    rim = bpy.context.active_object
    rim.data.energy = 240
    rim.data.size = 2.6
    rim.data.color = (0.40, 0.96, 0.82)
    rim.rotation_euler = (-0.72, 0.12, -2.35)

    bpy.ops.object.camera_add(location=(3.1, -3.3, 3.45))
    cam = bpy.context.active_object
    direction = Vector((0.0, 0.0, 0.35)) - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = 42
    scene.camera = cam

    world = bpy.data.worlds.new("XronoWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.03, 0.04, 0.05, 1.0)
    bg.inputs["Strength"].default_value = 0.85

    cfg = configure_blender_render(scene, mode="eevee", width=1280, height=720, eevee_samples=24, shadow_pool_size="1024", shadow_resolution_scale=0.5)
    print("ACCEL_CONFIG:", cfg)

    bpy.ops.export_scene.gltf(filepath=GLB_PATH, export_format="GLB")
    scene.frame_set(12)
    scene.render.filepath = COVER_PATH
    bpy.ops.render.render(write_still=True)

    scene.render.resolution_x = 960
    scene.render.resolution_y = 540
    scene.render.filepath = os.path.join(FRAMES_DIR, "frame_")
    bpy.ops.render.render(animation=True)
    print("ISSUE_09_BLENDER_DONE")


if __name__ == "__main__":
    build_scene()
