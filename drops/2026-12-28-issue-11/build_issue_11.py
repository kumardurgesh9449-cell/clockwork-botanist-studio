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
GLB_PATH = os.path.join(OUT_DIR, "optic_iris.glb")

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


def build_scene():
    clear_scene()
    os.makedirs(FRAMES_DIR, exist_ok=True)
    scene = bpy.context.scene

    mat_floor = make_pbr_mat("ObsidianFloor", (0.04, 0.048, 0.06), metallic=0.05, roughness=0.68, noise_scale=5.0, bump_strength=0.12)
    mat_barrel = make_pbr_mat("AnodizedBarrel", (0.055, 0.065, 0.078), metallic=0.62, roughness=0.34, noise_scale=24.0, bump_strength=0.05)
    mat_brass = make_pbr_mat("BrushedBrass", (0.88, 0.61, 0.25), metallic=0.95, roughness=0.25, noise_scale=30.0, bump_strength=0.04)
    mat_blade = make_pbr_mat("GunmetalBlade", (0.14, 0.16, 0.19), metallic=0.86, roughness=0.30, noise_scale=32.0, bump_strength=0.03)
    mat_mint = make_pbr_mat("OpticCore", (0.24, 0.94, 0.72), metallic=0.0, roughness=0.12, emission=(0.24, 0.94, 0.72), emission_strength=4.5)
    mat_amber = make_pbr_mat("FocusRing", (0.98, 0.62, 0.20), metallic=0.0, roughness=0.2, emission=(0.98, 0.62, 0.20), emission_strength=3.0)

    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, 0))
    bpy.context.active_object.data.materials.append(mat_floor)

    # Outer lens barrel housing
    bpy.ops.mesh.primitive_torus_add(major_segments=64, minor_segments=24, major_radius=1.42, minor_radius=0.24, location=(0, 0, 0.26))
    barrel = bpy.context.active_object
    barrel.data.materials.append(mat_barrel)

    # Knurled brass outer bezel ring
    bpy.ops.mesh.primitive_torus_add(major_segments=64, minor_segments=16, major_radius=1.52, minor_radius=0.05, location=(0, 0, 0.48))
    bpy.context.active_object.data.materials.append(mat_brass)

    # Amber focus indicator dot ring
    bpy.ops.mesh.primitive_torus_add(major_segments=64, minor_segments=12, major_radius=1.34, minor_radius=0.018, location=(0, 0, 0.49))
    bpy.context.active_object.data.materials.append(mat_amber)

    # Glowing optic lens crystal beneath blades
    bpy.ops.mesh.primitive_uv_sphere_add(segments=36, ring_count=20, radius=0.92, location=(0, 0, 0.08))
    lens = bpy.context.active_object
    lens.scale = (1.0, 1.0, 0.24)
    bpy.ops.object.transform_apply(scale=True)
    lens.data.materials.append(mat_mint)

    # 12 animated mechanical aperture blades
    scene.frame_start = 1
    scene.frame_end = TOTAL_FRAMES
    n_blades = 12
    for i in range(n_blades):
        ang = (i / n_blades) * math.tau
        pivot = bpy.data.objects.new(f"BladePivot_{i}", None)
        bpy.context.collection.objects.link(pivot)
        pivot.location = (math.cos(ang) * 1.18, math.sin(ang) * 1.18, 0.31 + (i % 3) * 0.012)
        pivot.rotation_euler = (0.0, 0.0, ang)

        bpy.ops.mesh.primitive_cube_add(size=1, location=(-0.55, 0.16, 0.0))
        blade = bpy.context.active_object
        blade.scale = (1.18, 0.42, 0.014)
        bpy.ops.object.transform_apply(scale=True)
        blade.data.materials.append(mat_brass if i % 4 == 0 else mat_blade)
        blade.parent = pivot

        # Breathing aperture keyframes: closed -> wide open -> closed
        for frame, offset_rad in [(1, 0.22), (36, 0.92), (73, 0.22)]:
            pivot.rotation_euler = (0.0, 0.0, ang + offset_rad)
            pivot.keyframe_insert("rotation_euler", frame=frame)

    # Studio lighting
    bpy.ops.object.light_add(type="AREA", location=(3.2, -3.0, 4.2))
    key = bpy.context.active_object
    key.data.energy = 420
    key.data.size = 3.0
    key.data.color = (1.0, 0.90, 0.78)
    key.rotation_euler = (0.55, 0.2, 0.72)

    bpy.ops.object.light_add(type="AREA", location=(-3.4, 3.0, 2.8))
    rim = bpy.context.active_object
    rim.data.energy = 260
    rim.data.size = 2.6
    rim.data.color = (0.40, 0.96, 0.84)
    rim.rotation_euler = (-0.65, 0.12, -2.35)

    bpy.ops.object.camera_add(location=(0.0, -2.35, 4.15))
    cam = bpy.context.active_object
    direction = Vector((0.0, 0.0, 0.28)) - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = 46
    scene.camera = cam

    world = bpy.data.worlds.new("IrisWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.025, 0.032, 0.042, 1.0)
    bg.inputs["Strength"].default_value = 0.85

    cfg = configure_blender_render(scene, mode="eevee", width=1280, height=720, eevee_samples=20, shadow_pool_size="1024", shadow_resolution_scale=0.5)
    print("ACCEL_CONFIG:", cfg)

    bpy.ops.export_scene.gltf(filepath=GLB_PATH, export_format="GLB")
    scene.frame_set(22)
    scene.render.filepath = COVER_PATH
    bpy.ops.render.render(write_still=True)

    scene.render.resolution_x = 960
    scene.render.resolution_y = 540
    scene.render.filepath = os.path.join(FRAMES_DIR, "frame_")
    bpy.ops.render.render(animation=True)
    print("ISSUE_11_BLENDER_DONE")


if __name__ == "__main__":
    build_scene()
