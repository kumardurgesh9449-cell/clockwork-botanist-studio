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
GLB_PATH = os.path.join(OUT_DIR, "weasel_fold.glb")

TOTAL_FRAMES = 72  # 3.0s @ 24fps


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_pbr_mat(name, base_color, metallic=0.0, roughness=0.4, noise_scale=18.0, bump_strength=0.06, emission=None, emission_strength=0.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*base_color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic

    tc = nodes.new(type="ShaderNodeTexCoord")
    noise = nodes.new(type="ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = noise_scale
    noise.inputs["Detail"].default_value = 5.0
    ramp = nodes.new(type="ShaderNodeValToRGB")
    lo, hi = max(0.08, roughness - 0.1), min(0.95, roughness + 0.1)
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (lo, lo, lo, 1.0)
    ramp.color_ramp.elements[1].position = 0.8
    ramp.color_ramp.elements[1].color = (hi, hi, hi, 1.0)
    bump = nodes.new(type="ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = 0.015

    links.new(tc.outputs["Object"], noise.inputs["Vector"])
    links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], bsdf.inputs["Roughness"])
    links.new(noise.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    if emission is not None and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def add_bevel(obj, width=0.03, segments=3):
    mod = obj.modifiers.new("Bevel", "BEVEL")
    mod.width = width
    mod.segments = segments


def build_scene():
    clear_scene()
    os.makedirs(FRAMES_DIR, exist_ok=True)
    scene = bpy.context.scene

    mat_floor = make_pbr_mat("SlateFloor", (0.045, 0.052, 0.062), metallic=0.05, roughness=0.66, noise_scale=5.0, bump_strength=0.12)
    mat_chassis = make_pbr_mat("MatteAnodized", (0.035, 0.04, 0.048), metallic=0.45, roughness=0.38, noise_scale=22.0, bump_strength=0.05)
    mat_walnut = make_pbr_mat("WalnutCheek", (0.16, 0.09, 0.05), metallic=0.02, roughness=0.44, noise_scale=12.0, bump_strength=0.09)
    mat_brass = make_pbr_mat("BrushedBrass", (0.88, 0.62, 0.25), metallic=0.95, roughness=0.25, noise_scale=30.0, bump_strength=0.04)
    mat_amber = make_pbr_mat("WeaselAmber", (0.98, 0.58, 0.16), metallic=0.0, roughness=0.18, emission=(0.98, 0.58, 0.16), emission_strength=4.2)
    mat_mint = make_pbr_mat("ScopeMint", (0.24, 0.94, 0.70), metallic=0.0, roughness=0.18, emission=(0.24, 0.94, 0.70), emission_strength=3.6)

    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, 0))
    bpy.context.active_object.data.materials.append(mat_floor)

    # Turntable pivot
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0, 0, 0.0))
    rig = bpy.context.active_object

    # Main matte-black Buchla/Weasel chassis
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.20))
    body = bpy.context.active_object
    body.scale = (3.4, 2.0, 0.36)
    bpy.ops.object.transform_apply(scale=True)
    add_bevel(body, width=0.04, segments=3)
    body.data.materials.append(mat_chassis)
    body.parent = rig

    # Walnut side cheeks
    for sx in (-1.75, 1.75):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(sx, 0, 0.22))
        cheek = bpy.context.active_object
        cheek.scale = (0.14, 2.08, 0.44)
        bpy.ops.object.transform_apply(scale=True)
        add_bevel(cheek, width=0.02, segments=2)
        cheek.data.materials.append(mat_walnut)
        cheek.parent = rig

    # 6 glowing amber slider tracks + animated fader caps
    scene.frame_start = 1
    scene.frame_end = TOTAL_FRAMES
    for i in range(6):
        sx = -1.25 + i * 0.32
        bpy.ops.mesh.primitive_cube_add(size=1, location=(sx, -0.15, 0.39))
        slot = bpy.context.active_object
        slot.scale = (0.05, 1.05, 0.02)
        bpy.ops.object.transform_apply(scale=True)
        slot.data.materials.append(mat_amber if i % 2 == 0 else mat_brass)
        slot.parent = rig

        bpy.ops.mesh.primitive_cube_add(size=1, location=(sx, -0.4, 0.44))
        cap = bpy.context.active_object
        cap.scale = (0.16, 0.14, 0.09)
        bpy.ops.object.transform_apply(scale=True)
        add_bevel(cap, width=0.012, segments=2)
        cap.data.materials.append(mat_amber)
        cap.parent = rig

        # Smooth opposing slider waves across 72 frames
        phase = i * 0.9
        for f in (1, 24, 48, 73):
            t = (f - 1) / 72.0
            cap.location.y = -0.15 + 0.36 * math.sin(t * math.tau + phase)
            cap.keyframe_insert("location", frame=f)

    # Complex oscillator brass dials + glowing mint wavefolder scope window on right
    for ky in (0.42, -0.05):
        bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.22, depth=0.18, location=(1.08, ky, 0.46))
        dial = bpy.context.active_object
        add_bevel(dial, width=0.02, segments=2)
        dial.data.materials.append(mat_brass)
        dial.parent = rig

    bpy.ops.mesh.primitive_cube_add(size=1, location=(1.08, -0.58, 0.40))
    scope = bpy.context.active_object
    scope.scale = (0.72, 0.34, 0.04)
    bpy.ops.object.transform_apply(scale=True)
    scope.data.materials.append(mat_mint)
    scope.parent = rig

    # Subtle camera-facing turntable sway
    for f, rz in [(1, -0.22), (36, 0.22), (73, -0.22)]:
        rig.rotation_euler = (0, 0, rz)
        rig.keyframe_insert("rotation_euler", frame=f)

    # Lighting
    bpy.ops.object.light_add(type="AREA", location=(3.8, -3.6, 3.8))
    key = bpy.context.active_object
    key.data.energy = 440
    key.data.size = 3.0
    key.data.color = (1.0, 0.89, 0.74)
    key.rotation_euler = (0.70, 0.18, 0.78)

    bpy.ops.object.light_add(type="AREA", location=(-3.8, 3.2, 2.6))
    rim = bpy.context.active_object
    rim.data.energy = 260
    rim.data.size = 2.6
    rim.data.color = (0.40, 0.96, 0.82)
    rim.rotation_euler = (-0.72, 0.12, -2.35)

    bpy.ops.object.camera_add(location=(2.8, -3.65, 2.75))
    cam = bpy.context.active_object
    direction = Vector((0.0, 0.0, 0.32)) - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = 42
    scene.camera = cam

    world = bpy.data.worlds.new("WeaselWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.025, 0.032, 0.042, 1.0)
    bg.inputs["Strength"].default_value = 0.85

    cfg = configure_blender_render(scene, mode="eevee", width=1280, height=720, eevee_samples=20, shadow_pool_size="1024", shadow_resolution_scale=0.5)
    print("ACCEL_CONFIG:", cfg)

    bpy.ops.export_scene.gltf(filepath=GLB_PATH, export_format="GLB")
    scene.frame_set(14)
    scene.render.filepath = COVER_PATH
    bpy.ops.render.render(write_still=True)

    scene.render.resolution_x = 960
    scene.render.resolution_y = 540
    scene.render.filepath = os.path.join(FRAMES_DIR, "frame_")
    bpy.ops.render.render(animation=True)
    print("ISSUE_12_BLENDER_DONE")


if __name__ == "__main__":
    build_scene()
