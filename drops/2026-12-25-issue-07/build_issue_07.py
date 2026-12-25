import math
import os
import bpy
from mathutils import Vector

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
COVER_PATH = os.path.join(OUT_DIR, "cover.png")
GLB_PATH = os.path.join(OUT_DIR, "karplus_zither.glb")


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

    tex_coord = nodes.new(type="ShaderNodeTexCoord")
    noise = nodes.new(type="ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = noise_scale
    noise.inputs["Detail"].default_value = 6.0
    noise.inputs["Roughness"].default_value = 0.55

    ramp = nodes.new(type="ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    lo = max(0.08, roughness - 0.12)
    hi = min(0.95, roughness + 0.12)
    ramp.color_ramp.elements[0].color = (lo, lo, lo, 1.0)
    ramp.color_ramp.elements[1].position = 0.8
    ramp.color_ramp.elements[1].color = (hi, hi, hi, 1.0)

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


def add_bevel(obj, width=0.03, segments=3):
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
    scene = bpy.context.scene

    mat_desk = make_pbr_material("SlateFloor", (0.08, 0.09, 0.105), metallic=0.04, roughness=0.65, noise_scale=5.0, bump_strength=0.14)
    mat_walnut = make_pbr_material("DarkWalnut", (0.14, 0.085, 0.055), metallic=0.02, roughness=0.42, noise_scale=12.0, bump_strength=0.10)
    mat_brass = make_pbr_material("BrushedBrass", (0.86, 0.59, 0.24), metallic=0.94, roughness=0.26, noise_scale=28.0, bump_strength=0.05)
    mat_mint = make_pbr_material("PhosphorMint", (0.24, 0.94, 0.70), metallic=0.0, roughness=0.2, noise_scale=10.0, bump_strength=0.01, emission=(0.24, 0.94, 0.70), emission_strength=3.8)
    mat_amber = make_pbr_material("AmberGlow", (0.98, 0.62, 0.20), metallic=0.0, roughness=0.2, noise_scale=10.0, bump_strength=0.01, emission=(0.98, 0.62, 0.20), emission_strength=3.4)

    # Large studio floor
    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, 0))
    bpy.context.active_object.data.materials.append(mat_desk)

    # Soundboard body (walnut)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.16))
    body = bpy.context.active_object
    body.scale = (3.4, 1.8, 0.30)
    bpy.ops.object.transform_apply(scale=True)
    add_bevel(body, width=0.045, segments=4)
    smooth_shade(body)
    body.data.materials.append(mat_walnut)

    # Soundhole brass rim & glowing cavity
    bpy.ops.mesh.primitive_torus_add(major_segments=48, minor_segments=16, major_radius=0.38, minor_radius=0.032, location=(-0.15, 0.0, 0.315))
    hole_rim = bpy.context.active_object
    smooth_shade(hole_rim)
    hole_rim.data.materials.append(mat_brass)

    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.36, depth=0.02, location=(-0.15, 0.0, 0.305))
    hole_glow = bpy.context.active_object
    hole_glow.data.materials.append(mat_mint)

    # Left & Right brass bridge rails
    for bx in (-1.35, 1.35):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(bx, 0.0, 0.34))
        rail = bpy.context.active_object
        rail.scale = (0.14, 1.52, 0.09)
        bpy.ops.object.transform_apply(scale=True)
        add_bevel(rail, width=0.015, segments=2)
        smooth_shade(rail)
        rail.data.materials.append(mat_brass)

    # 8 glowing / brass zither strings with tuning pegs
    for i in range(8):
        y = -0.63 + i * 0.18
        string_r = 0.016 - i * 0.0009
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=16, radius=string_r, depth=2.72,
            location=(0.0, y, 0.40),
            rotation=(0.0, math.pi / 2.0, 0.0),
        )
        st = bpy.context.active_object
        smooth_shade(st)
        st.data.materials.append(mat_mint if i in (0, 3, 7) else (mat_amber if i % 2 == 0 else mat_brass))

        for px in (-1.35, 1.35):
            bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.032, depth=0.14, location=(px, y, 0.41))
            peg = bpy.context.active_object
            smooth_shade(peg)
            peg.data.materials.append(mat_brass)

    # Studio 3-point lighting
    bpy.ops.object.light_add(type="AREA", location=(3.8, -3.5, 3.6))
    key = bpy.context.active_object
    key.data.energy = 420
    key.data.size = 3.0
    key.data.color = (1.0, 0.89, 0.74)
    key.rotation_euler = (0.72, 0.18, 0.78)

    bpy.ops.object.light_add(type="AREA", location=(-3.8, 3.2, 2.5))
    rim = bpy.context.active_object
    rim.data.energy = 240
    rim.data.size = 2.6
    rim.data.color = (0.40, 0.96, 0.82)
    rim.rotation_euler = (-0.75, 0.12, -2.35)

    # Camera framed cleanly around entire zither
    bpy.ops.object.camera_add(location=(2.85, -3.65, 2.75))
    cam = bpy.context.active_object
    direction = Vector((0.0, 0.0, 0.28)) - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = 42
    scene.camera = cam

    world = bpy.data.worlds.new("ZitherWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.03, 0.04, 0.05, 1.0)
    bg.inputs["Strength"].default_value = 0.85

    scene.render.engine = (
        "BLENDER_EEVEE_NEXT"
        if "BLENDER_EEVEE_NEXT" in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
        else "BLENDER_EEVEE"
    )
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = COVER_PATH

    bpy.ops.export_scene.gltf(filepath=GLB_PATH, export_format="GLB")
    bpy.ops.render.render(write_still=True)
    print("ISSUE_07_DONE")


if __name__ == "__main__":
    build_scene()
