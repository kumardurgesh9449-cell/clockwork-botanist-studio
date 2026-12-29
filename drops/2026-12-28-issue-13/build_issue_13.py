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
GLB_PATH = os.path.join(OUT_DIR, "halation_800t.glb")

TOTAL_FRAMES = 72  # 3.0s @ 24fps


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_pbr_mat(
    name,
    base_color,
    metallic=0.0,
    roughness=0.4,
    noise_scale=18.0,
    bump_strength=0.06,
    emission=None,
    emission_strength=0.0,
):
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


def add_bevel(obj, width=0.025, segments=2):
    mod = obj.modifiers.new("Bevel", "BEVEL")
    mod.width = width
    mod.segments = segments


def build_reel(name, location, parent, mat_brass, mat_dark, mat_film):
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=location)
    pivot = bpy.context.active_object
    pivot.name = name
    pivot.parent = parent

    # Lower and upper flanges
    for fy in (-0.10, 0.10):
        bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.58, depth=0.030, location=(0, fy, 0))
        flange = bpy.context.active_object
        flange.rotation_euler = (math.pi / 2, 0, 0)
        add_bevel(flange, width=0.008, segments=2)
        flange.data.materials.append(mat_brass)
        flange.parent = pivot

    # Inner wound 35mm film pack
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.45, depth=0.17, location=(0, 0, 0))
    pack = bpy.context.active_object
    pack.rotation_euler = (math.pi / 2, 0, 0)
    pack.data.materials.append(mat_film)
    pack.parent = pivot

    # Center hub cap
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.125, depth=0.25, location=(0, 0, 0))
    hub = bpy.context.active_object
    hub.rotation_euler = (math.pi / 2, 0, 0)
    hub.data.materials.append(mat_dark)
    hub.parent = pivot

    # 6 radial spoke rivets on front flange so rotation reads clearly
    for k in range(6):
        ang = (k / 6.0) * math.tau
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=16,
            radius=0.048,
            depth=0.045,
            location=(math.cos(ang) * 0.35, -0.108, math.sin(ang) * 0.35),
        )
        rivet = bpy.context.active_object
        rivet.rotation_euler = (math.pi / 2, 0, 0)
        rivet.data.materials.append(mat_dark)
        rivet.parent = pivot

    return pivot


def build_scene():
    clear_scene()
    os.makedirs(FRAMES_DIR, exist_ok=True)
    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = TOTAL_FRAMES

    # Rich CineStill 800T darkroom palette
    mat_floor = make_pbr_mat("DarkroomSlate", (0.032, 0.038, 0.048), metallic=0.06, roughness=0.68, noise_scale=4.5, bump_strength=0.12)
    mat_chassis = make_pbr_mat("AnodizedIron", (0.038, 0.042, 0.052), metallic=0.58, roughness=0.36, noise_scale=22.0, bump_strength=0.06)
    mat_brass = make_pbr_mat("AgedBrass", (0.86, 0.61, 0.25), metallic=0.95, roughness=0.24, noise_scale=28.0, bump_strength=0.04)
    mat_film = make_pbr_mat("AcetateFilm", (0.09, 0.05, 0.04), metallic=0.15, roughness=0.20, noise_scale=30.0, bump_strength=0.02)
    mat_halation = make_pbr_mat(
        "HalationRed",
        (0.95, 0.08, 0.02),
        metallic=0.0,
        roughness=0.14,
        emission=(0.98, 0.07, 0.015),
        emission_strength=4.6,
    )
    mat_tungsten = make_pbr_mat(
        "TungstenCore",
        (1.0, 0.62, 0.20),
        metallic=0.0,
        roughness=0.10,
        emission=(1.0, 0.58, 0.16),
        emission_strength=3.0,
    )
    mat_cyan = make_pbr_mat(
        "DaylightEdge",
        (0.26, 0.88, 0.96),
        metallic=0.0,
        roughness=0.15,
        emission=(0.24, 0.86, 0.98),
        emission_strength=3.4,
    )

    bpy.ops.mesh.primitive_plane_add(size=140, location=(0, 0, 0))
    bpy.context.active_object.data.materials.append(mat_floor)

    # Turntable root
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0, 0, 0))
    rig = bpy.context.active_object
    rig.name = "HalationRig"

    # Base plinth
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.14))
    base = bpy.context.active_object
    base.scale = (3.1, 1.55, 0.26)
    bpy.ops.object.transform_apply(scale=True)
    add_bevel(base, width=0.035, segments=3)
    base.data.materials.append(mat_chassis)
    base.parent = rig

    # Brass trim rail along front edge
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -0.78, 0.14))
    rail = bpy.context.active_object
    rail.scale = (3.02, 0.05, 0.08)
    bpy.ops.object.transform_apply(scale=True)
    add_bevel(rail, width=0.01, segments=2)
    rail.data.materials.append(mat_brass)
    rail.parent = rig

    # Upright cinema tower supporting twin brass film reels
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0.18, 0.92))
    tower = bpy.context.active_object
    tower.scale = (2.15, 0.34, 1.32)
    bpy.ops.object.transform_apply(scale=True)
    add_bevel(tower, width=0.04, segments=3)
    tower.data.materials.append(mat_chassis)
    tower.parent = rig

    # Twin animated brass film reels mounted high & wide
    reel_l = build_reel("ReelLeft", (-0.82, -0.06, 1.54), rig, mat_brass, mat_chassis, mat_film)
    reel_r = build_reel("ReelRight", (0.82, -0.06, 1.54), rig, mat_brass, mat_chassis, mat_film)

    for f in (1, 37, 73):
        t = (f - 1) / 72.0
        reel_l.rotation_euler = (0, t * math.tau, 0)
        reel_l.keyframe_insert("rotation_euler", frame=f)
        reel_r.rotation_euler = (0, t * math.tau * 1.0, 0)
        reel_r.keyframe_insert("rotation_euler", frame=f)

    # Central remjet-free film gate housing (dark bezel -> crimson halation halo -> warm tungsten core)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -0.05, 0.86))
    bezel = bpy.context.active_object
    bezel.scale = (0.96, 0.16, 0.62)
    bpy.ops.object.transform_apply(scale=True)
    add_bevel(bezel, width=0.025, segments=2)
    bezel.data.materials.append(mat_brass)
    bezel.parent = rig

    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -0.115, 0.86))
    halo_frame = bpy.context.active_object
    halo_frame.scale = (0.80, 0.06, 0.46)
    bpy.ops.object.transform_apply(scale=True)
    halo_frame.data.materials.append(mat_halation)
    halo_frame.parent = rig

    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -0.135, 0.86))
    core_frame = bpy.context.active_object
    core_frame.scale = (0.62, 0.04, 0.30)
    bpy.ops.object.transform_apply(scale=True)
    core_frame.data.materials.append(mat_tungsten)
    core_frame.parent = rig

    # Film strip threading left -> gate -> right
    for sx, sz, ry in [(-0.78, 1.02, -0.25), (0.78, 1.02, 0.25)]:
        bpy.ops.mesh.primitive_cube_add(size=1, location=(sx, -0.08, sz))
        strip = bpy.context.active_object
        strip.scale = (0.72, 0.15, 0.02)
        strip.rotation_euler = (0, ry, 0)
        bpy.ops.object.transform_apply(scale=True)
        strip.data.materials.append(mat_film)
        strip.parent = rig

    # Two brass sprocket rollers flanking the gate
    for rx in (-0.64, 0.64):
        bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.10, depth=0.22, location=(rx, -0.10, 0.62))
        roller = bpy.context.active_object
        roller.rotation_euler = (math.pi / 2, 0, 0)
        add_bevel(roller, width=0.01, segments=2)
        roller.data.materials.append(mat_brass)
        roller.parent = rig

    # Optical sound-strip sensor bar & cyan reference LED on deck front
    bpy.ops.mesh.primitive_cube_add(size=1, location=(-0.95, -0.45, 0.285))
    led_bar = bpy.context.active_object
    led_bar.scale = (0.58, 0.06, 0.03)
    bpy.ops.object.transform_apply(scale=True)
    led_bar.data.materials.append(mat_cyan)
    led_bar.parent = rig

    # Rotary tungsten temperature & halation brass knobs
    for kx in (0.68, 1.08):
        bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.15, depth=0.13, location=(kx, -0.42, 0.33))
        knob = bpy.context.active_object
        add_bevel(knob, width=0.015, segments=2)
        knob.data.materials.append(mat_brass)
        knob.parent = rig

    # Subtle turntable sway so both front glow and twin brass reels stay hero-framed
    for f, rz in [(1, -0.26), (37, 0.26), (73, -0.26)]:
        rig.rotation_euler = (0, 0, rz)
        rig.keyframe_insert("rotation_euler", frame=f)

    # Tungsten/halation key light + cool teal moonlight rim (classic CineStill 800T night contrast!)
    bpy.ops.object.light_add(type="AREA", location=(2.9, -3.5, 2.7))
    key = bpy.context.active_object
    key.data.energy = 380
    key.data.size = 2.8
    key.data.color = (1.0, 0.72, 0.44)
    key.rotation_euler = (0.95, 0.14, 0.68)

    bpy.ops.object.light_add(type="AREA", location=(-3.6, 2.8, 2.4))
    rim = bpy.context.active_object
    rim.data.energy = 320
    rim.data.size = 2.8
    rim.data.color = (0.28, 0.86, 1.0)
    rim.rotation_euler = (-0.82, 0.10, -2.25)

    bpy.ops.object.light_add(type="POINT", location=(0.0, -0.55, 0.86))
    glow = bpy.context.active_object
    glow.data.energy = 42
    glow.data.color = (1.0, 0.14, 0.04)

    # Hero camera pulled back slightly so twin brass reels & base breathe cleanly
    bpy.ops.object.camera_add(location=(2.85, -5.65, 2.25))
    cam = bpy.context.active_object
    direction = Vector((0.0, 0.0, 0.98)) - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = 42
    scene.camera = cam

    world = bpy.data.worlds.new("HalationWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.012, 0.016, 0.024, 1.0)
    bg.inputs["Strength"].default_value = 0.55

    cfg = configure_blender_render(
        scene,
        mode="eevee",
        width=1280,
        height=720,
        eevee_samples=20,
        shadow_pool_size="1024",
        shadow_resolution_scale=0.5,
    )
    print("ACCEL_CONFIG:", cfg)

    resume_from = int(os.environ.get("RESUME_FROM", "1"))
    if resume_from <= 1:
        bpy.ops.export_scene.gltf(filepath=GLB_PATH, export_format="GLB")
        scene.frame_set(16)
        scene.render.filepath = COVER_PATH
        bpy.ops.render.render(write_still=True)

    scene.render.resolution_x = 960
    scene.render.resolution_y = 540
    scene.frame_start = resume_from
    scene.frame_end = TOTAL_FRAMES
    scene.render.filepath = os.path.join(FRAMES_DIR, "frame_")
    bpy.ops.render.render(animation=True)
    print("ISSUE_13_BLENDER_DONE")


if __name__ == "__main__":
    build_scene()
