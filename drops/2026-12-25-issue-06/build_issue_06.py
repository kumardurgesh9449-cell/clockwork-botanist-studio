import math
import os
import sys
import bpy

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
FRAMES_DIR = os.path.join(OUT_DIR, "frames")
COVER_PATH = os.path.join(OUT_DIR, "cover.png")
GLB_PATH = os.path.join(OUT_DIR, "aether_loom.glb")

STILL_ONLY = "--still-only" in sys.argv
ANIM_ONLY = "--anim-only" in sys.argv
TOTAL_FRAMES = 120  # 5.0 seconds at 24 fps


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_pbr_material(name, base_color, metallic=0.0, roughness=0.4, noise_scale=18.0, bump_strength=0.08, emission=None, emission_strength=0.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*base_color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic

    # Procedural surface imperfection (micro-roughness + subtle bump)
    tex_coord = nodes.new(type="ShaderNodeTexCoord")
    noise = nodes.new(type="ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = noise_scale
    noise.inputs["Detail"].default_value = 6.0
    noise.inputs["Roughness"].default_value = 0.55

    ramp = nodes.new(type="ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (max(0.08, roughness - 0.12), max(0.08, roughness - 0.12), max(0.08, roughness - 0.12), 1.0)
    ramp.color_ramp.elements[1].position = 0.8
    ramp.color_ramp.elements[1].color = (min(0.95, roughness + 0.12), min(0.95, roughness + 0.12), min(0.95, roughness + 0.12), 1.0)

    bump = nodes.new(type="ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = 0.02

    links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
    links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], bsdf.inputs["Roughness"])
    links.new(noise.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    if emission is not None and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def add_bevel(obj, width=0.02, segments=3):
    mod = obj.modifiers.new(name="Bevel", type="BEVEL")
    mod.width = width
    mod.segments = segments
    mod.limit_method = "ANGLE"


def smooth_shade(obj):
    if obj.type == "MESH":
        for poly in obj.data.polygons:
            poly.use_smooth = True


def build_scene():
    clear_scene()
    os.makedirs(FRAMES_DIR, exist_ok=True)
    scene = bpy.context.scene

    mat_desk = make_pbr_material("SlateWorkbench", (0.09, 0.10, 0.115), metallic=0.04, roughness=0.62, noise_scale=6.0, bump_strength=0.14)
    mat_obsidian = make_pbr_material("ObsidianAlloy", (0.055, 0.068, 0.082), metallic=0.28, roughness=0.34, noise_scale=16.0, bump_strength=0.07)
    mat_brass = make_pbr_material("BrushedBrass", (0.86, 0.59, 0.25), metallic=0.94, roughness=0.28, noise_scale=28.0, bump_strength=0.06)
    mat_copper = make_pbr_material("AgedCopper", (0.76, 0.39, 0.22), metallic=0.88, roughness=0.36, noise_scale=22.0, bump_strength=0.09)
    mat_mint = make_pbr_material("PhosphorMint", (0.24, 0.94, 0.70), metallic=0.0, roughness=0.2, noise_scale=10.0, bump_strength=0.01, emission=(0.24, 0.94, 0.70), emission_strength=4.2)
    mat_amber = make_pbr_material("WarmAmber", (0.98, 0.62, 0.20), metallic=0.0, roughness=0.2, noise_scale=10.0, bump_strength=0.01, emission=(0.98, 0.62, 0.20), emission_strength=3.8)

    # Large studio workbench floor (no harsh horizon corner)
    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, 0))
    desk = bpy.context.active_object
    desk.data.materials.append(mat_desk)

    # Tiered beveled plinth base
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=1.55, depth=0.18, location=(0, 0, 0.09))
    base_low = bpy.context.active_object
    add_bevel(base_low, width=0.025, segments=3)
    smooth_shade(base_low)
    base_low.data.materials.append(mat_obsidian)

    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=1.22, depth=0.14, location=(0, 0, 0.24))
    base_mid = bpy.context.active_object
    add_bevel(base_mid, width=0.02, segments=3)
    smooth_shade(base_mid)
    base_mid.data.materials.append(mat_brass)

    # 12 chromatic/hour brass pegs around outer plinth
    for i in range(12):
        ang = (i / 12.0) * math.tau
        px = math.cos(ang) * 1.40
        py = math.sin(ang) * 1.40
        bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.042, depth=0.12 if i % 3 == 0 else 0.08, location=(px, py, 0.22))
        peg = bpy.context.active_object
        add_bevel(peg, width=0.008, segments=2)
        smooth_shade(peg)
        peg.data.materials.append(mat_mint if i % 3 == 0 else mat_brass)

    # Central brass spindle rising from plinth to hold the orrery
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.065, depth=0.55, location=(0, 0, 0.56))
    spindle = bpy.context.active_object
    smooth_shade(spindle)
    spindle.data.materials.append(mat_copper)

    # Outer static brass meridian cradle rings framing the orrery cleanly
    for rot_z in (0.0, math.pi / 2.0):
        bpy.ops.mesh.primitive_torus_add(
            major_segments=64, minor_segments=20,
            major_radius=1.28, minor_radius=0.028,
            location=(0, 0, 1.48),
            rotation=(math.pi / 2.0, 0.0, rot_z),
        )
        arch = bpy.context.active_object
        smooth_shade(arch)
        arch.data.materials.append(mat_copper)

    # Turntable pivot rig centered at z=1.48
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0, 0, 1.48))
    rig = bpy.context.active_object

    # Inner rotating counter-gimbal ring 1
    bpy.ops.mesh.primitive_torus_add(major_segments=64, minor_segments=20, major_radius=0.92, minor_radius=0.042, location=(0, 0, 0.0), rotation=(0.45, 0.25, 0.0))
    g1 = bpy.context.active_object
    smooth_shade(g1)
    g1.data.materials.append(mat_brass)
    g1.parent = rig

    # Inner emissive mint fiber ring
    bpy.ops.mesh.primitive_torus_add(major_segments=64, minor_segments=16, major_radius=0.72, minor_radius=0.02, location=(0, 0, 0.0), rotation=(-0.55, 0.42, 0.3))
    g2 = bpy.context.active_object
    smooth_shade(g2)
    g2.data.materials.append(mat_mint)
    g2.parent = rig

    # Outer amber counter-orbit ring
    bpy.ops.mesh.primitive_torus_add(major_segments=64, minor_segments=16, major_radius=0.56, minor_radius=0.018, location=(0, 0, 0.0), rotation=(0.75, -0.35, 0.8))
    g3 = bpy.context.active_object
    smooth_shade(g3)
    g3.data.materials.append(mat_amber)
    g3.parent = rig

    # Central faceted resonator crystal core
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.28, location=(0, 0, 0.0))
    core = bpy.context.active_object
    core.scale = (0.95, 0.95, 1.25)
    bpy.ops.object.transform_apply(scale=True)
    core.data.materials.append(mat_mint)
    core.parent = rig

    # 8 orbiting harmonic bead nodes along g1's exact local ring
    for i in range(8):
        ang = (i / 8.0) * math.tau
        bpy.ops.mesh.primitive_uv_sphere_add(
            segments=20, ring_count=12, radius=0.058,
            location=(math.cos(ang) * 0.92, math.sin(ang) * 0.92, 0.0),
        )
        bead = bpy.context.active_object
        smooth_shade(bead)
        bead.data.materials.append(mat_amber if i % 2 == 0 else mat_brass)
        bead.parent = g1

    # Animation keyframes (120 frames = 5s @ 24fps)
    scene.frame_start = 1
    scene.frame_end = TOTAL_FRAMES
    rig.rotation_euler = (0.0, 0.0, 0.0)
    rig.keyframe_insert(data_path="rotation_euler", frame=1)
    rig.rotation_euler = (0.0, 0.0, math.tau)
    rig.keyframe_insert(data_path="rotation_euler", frame=TOTAL_FRAMES + 1)

    g2.rotation_euler = (-0.55, 0.42, 0.3)
    g2.keyframe_insert(data_path="rotation_euler", frame=1)
    g2.rotation_euler = (-0.55, 0.42 + math.tau, 0.3)
    g2.keyframe_insert(data_path="rotation_euler", frame=TOTAL_FRAMES + 1)

    g3.rotation_euler = (0.75, -0.35, 0.8)
    g3.keyframe_insert(data_path="rotation_euler", frame=1)
    g3.rotation_euler = (0.75 + math.tau, -0.35, 0.8)
    g3.keyframe_insert(data_path="rotation_euler", frame=TOTAL_FRAMES + 1)

    # Studio 3-point lighting
    bpy.ops.object.light_add(type="AREA", location=(4.2, -3.6, 3.8))
    key = bpy.context.active_object
    key.data.energy = 420
    key.data.size = 3.0
    key.data.color = (1.0, 0.89, 0.74)
    key.rotation_euler = (0.72, 0.16, 0.82)

    bpy.ops.object.light_add(type="AREA", location=(-4.0, 3.4, 2.8))
    rim = bpy.context.active_object
    rim.data.energy = 260
    rim.data.size = 2.6
    rim.data.color = (0.38, 0.96, 0.82)
    rim.rotation_euler = (-0.75, 0.12, -2.35)

    bpy.ops.object.light_add(type="AREA", location=(0.0, -4.8, 1.4))
    fill = bpy.context.active_object
    fill.data.energy = 90
    fill.data.size = 3.5
    fill.data.color = (0.78, 0.85, 1.0)
    fill.rotation_euler = (1.3, 0.0, 0.0)

    # Well-framed camera showing entire sculpture with generous margin
    bpy.ops.object.camera_add(location=(5.4, -5.6, 3.05))
    cam = bpy.context.active_object
    target = (0.0, 0.0, 1.38)
    from mathutils import Vector
    direction = Vector(target) - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = 42
    scene.camera = cam

    world = bpy.data.worlds.new("LoomWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.032, 0.042, 0.052, 1.0)
    bg.inputs["Strength"].default_value = 0.85

    scene.render.engine = (
        "BLENDER_EEVEE_NEXT"
        if "BLENDER_EEVEE_NEXT" in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
        else "BLENDER_EEVEE"
    )
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.image_settings.file_format = "PNG"

    if not ANIM_ONLY:
        # Export GLB + high-res 1280x720 hero cover
        bpy.ops.export_scene.gltf(filepath=GLB_PATH, export_format="GLB")
        scene.frame_set(18)
        scene.render.filepath = COVER_PATH
        bpy.ops.render.render(write_still=True)

    if not STILL_ONLY:
        scene.render.resolution_x = 960
        scene.render.resolution_y = 540
        scene.render.filepath = os.path.join(FRAMES_DIR, "frame_")
        bpy.ops.render.render(animation=True)
        print("ISSUE_06_ANIM_DONE")
    else:
        print("ISSUE_06_STILL_DONE")


if __name__ == "__main__":
    build_scene()
