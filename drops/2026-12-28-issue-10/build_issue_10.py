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
GLB_PATH = os.path.join(OUT_DIR, "iridescent_fm.glb")

TOTAL_FRAMES = 96  # 4.0s @ 24fps


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_iridescent_mat(name, base_color=(0.12, 0.14, 0.18)):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*base_color, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.88
    bsdf.inputs["Roughness"].default_value = 0.18

    lw = nodes.new(type="ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35
    ramp = nodes.new(type="ShaderNodeValToRGB")
    elems = ramp.color_ramp.elements
    elems[0].position = 0.1
    elems[0].color = (0.18, 0.90, 0.72, 1.0)
    e_mid = ramp.color_ramp.elements.new(0.5)
    e_mid.color = (0.98, 0.62, 0.24, 1.0)
    elems[-1].position = 0.88
    elems[-1].color = (0.58, 0.45, 0.98, 1.0)

    links.new(lw.outputs["Facing"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    if "Emission Color" in bsdf.inputs:
        links.new(ramp.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = 0.9
    return mat


def make_pbr_mat(name, base_color, metallic=0.0, roughness=0.4, noise_scale=18.0, bump_strength=0.07):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*base_color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness

    tc = nodes.new(type="ShaderNodeTexCoord")
    noise = nodes.new(type="ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = noise_scale
    noise.inputs["Detail"].default_value = 5.0
    bump = nodes.new(type="ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = 0.015
    links.new(tc.outputs["Object"], noise.inputs["Vector"])
    links.new(noise.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def add_wire(name, p0, p1, arch_z, mat, radius=0.018):
    cd = bpy.data.curves.new(name=name, type="CURVE")
    cd.dimensions = "3D"
    cd.bevel_depth = radius
    cd.bevel_resolution = 5
    sp = cd.splines.new("BEZIER")
    sp.bezier_points.add(1)
    b0, b1 = sp.bezier_points[0], sp.bezier_points[1]
    b0.co = p0
    b1.co = p1
    b0.handle_left_type = b0.handle_right_type = "FREE"
    b1.handle_left_type = b1.handle_right_type = "FREE"
    b0.handle_left = p0
    b0.handle_right = (p0[0] + (p1[0] - p0[0]) * 0.35, p0[1], max(p0[2], p1[2]) + arch_z)
    b1.handle_left = (p1[0] - (p1[0] - p0[0]) * 0.35, p1[1], max(p0[2], p1[2]) + arch_z)
    b1.handle_right = p1
    obj = bpy.data.objects.new(name, cd)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    return obj


def build_scene():
    clear_scene()
    os.makedirs(FRAMES_DIR, exist_ok=True)
    scene = bpy.context.scene

    mat_floor = make_pbr_mat("ObsidianFloor", (0.045, 0.052, 0.065), metallic=0.05, roughness=0.65, noise_scale=5.0, bump_strength=0.12)
    mat_slab = make_pbr_mat("SlateBase", (0.055, 0.065, 0.078), metallic=0.18, roughness=0.38, noise_scale=18.0, bump_strength=0.08)
    mat_brass = make_pbr_mat("BrushedBrass", (0.88, 0.62, 0.26), metallic=0.95, roughness=0.24, noise_scale=28.0, bump_strength=0.05)
    mat_silver = make_pbr_mat("SilverWhisker", (0.86, 0.90, 0.95), metallic=0.96, roughness=0.16, noise_scale=22.0, bump_strength=0.02)
    mat_crystal = make_iridescent_mat("CassiteriteFoil")

    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, 0))
    bpy.context.active_object.data.materials.append(mat_floor)

    # Turntable pivot
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0, 0, 0.0))
    rig = bpy.context.active_object

    # Circular beveled slab plinth
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=1.55, depth=0.24, location=(0, 0, 0.12))
    plinth = bpy.context.active_object
    mod = plinth.modifiers.new("Bevel", "BEVEL")
    mod.width = 0.03
    mod.segments = 3
    plinth.data.materials.append(mat_slab)
    plinth.parent = rig

    # Brass collar ring
    bpy.ops.mesh.primitive_torus_add(major_segments=64, minor_segments=16, major_radius=1.08, minor_radius=0.04, location=(0, 0, 0.25))
    collar = bpy.context.active_object
    collar.data.materials.append(mat_brass)
    collar.parent = rig

    # Faceted cassiterite crystal cluster (7 angled crystal spires)
    specs = [
        ((0.0, 0.0, 0.88), (0.34, 0.34, 0.72), (0.06, -0.04, 0.2)),
        ((0.36, 0.18, 0.68), (0.22, 0.22, 0.48), (0.18, 0.28, 0.8)),
        ((-0.34, 0.22, 0.64), (0.20, 0.20, 0.44), (0.22, -0.26, 1.4)),
        ((0.18, -0.34, 0.60), (0.19, 0.19, 0.40), (-0.28, 0.18, 0.5)),
        ((-0.26, -0.28, 0.56), (0.17, 0.17, 0.36), (-0.24, -0.22, 2.1)),
        ((0.52, -0.14, 0.48), (0.14, 0.14, 0.28), (-0.12, 0.42, 1.1)),
        ((-0.52, -0.04, 0.46), (0.14, 0.14, 0.26), (0.08, -0.44, 0.3)),
    ]
    for loc, sc, rot in specs:
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1.0, location=loc)
        cr = bpy.context.active_object
        cr.scale = sc
        cr.rotation_euler = rot
        bpy.ops.object.transform_apply(scale=True)
        cr.data.materials.append(mat_crystal)
        cr.parent = rig

    # Two brass binding posts & silver cat's-whisker wire probes touching the crystal
    for sx, tip in [(-1.08, (-0.18, 0.0, 0.96)), (1.08, (0.24, 0.12, 0.80))]:
        bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.085, depth=0.36, location=(sx, 0.0, 0.42))
        post = bpy.context.active_object
        post.data.materials.append(mat_brass)
        post.parent = rig
        w = add_wire("Whisker", (sx, 0.0, 0.60), tip, 0.38, mat_silver)
        w.parent = rig

    # Keyframes: smooth 360 turntable across 96 frames (4.0s @ 24fps)
    scene.frame_start = 1
    scene.frame_end = TOTAL_FRAMES
    rig.rotation_euler = (0, 0, 0)
    rig.keyframe_insert("rotation_euler", frame=1)
    rig.rotation_euler = (0, 0, math.tau)
    rig.keyframe_insert("rotation_euler", frame=TOTAL_FRAMES + 1)

    # Studio 3-point lighting
    bpy.ops.object.light_add(type="AREA", location=(4.0, -3.5, 3.8))
    key = bpy.context.active_object
    key.data.energy = 440
    key.data.size = 3.0
    key.data.color = (1.0, 0.92, 0.82)
    key.rotation_euler = (0.72, 0.18, 0.78)

    bpy.ops.object.light_add(type="AREA", location=(-4.0, 3.2, 2.8))
    rim = bpy.context.active_object
    rim.data.energy = 280
    rim.data.size = 2.6
    rim.data.color = (0.42, 0.94, 0.86)
    rim.rotation_euler = (-0.72, 0.12, -2.35)

    bpy.ops.object.camera_add(location=(3.8, -4.0, 2.55))
    cam = bpy.context.active_object
    direction = Vector((0.0, 0.0, 0.72)) - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = 45
    scene.camera = cam

    world = bpy.data.worlds.new("CrystalWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.025, 0.032, 0.044, 1.0)
    bg.inputs["Strength"].default_value = 0.85

    cfg = configure_blender_render(scene, mode="eevee", width=1280, height=720, eevee_samples=24, shadow_pool_size="1024", shadow_resolution_scale=0.5)
    print("ACCEL_CONFIG:", cfg)

    bpy.ops.export_scene.gltf(filepath=GLB_PATH, export_format="GLB")
    scene.frame_set(16)
    scene.render.filepath = COVER_PATH
    bpy.ops.render.render(write_still=True)

    scene.render.resolution_x = 960
    scene.render.resolution_y = 540
    scene.render.filepath = os.path.join(FRAMES_DIR, "frame_")
    bpy.ops.render.render(animation=True)
    print("ISSUE_10_BLENDER_DONE")


if __name__ == "__main__":
    build_scene()
