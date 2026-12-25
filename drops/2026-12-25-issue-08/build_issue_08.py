import math
import os
import bpy
from mathutils import Vector

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
COVER_PATH = os.path.join(OUT_DIR, "cover.png")
GLB_PATH = os.path.join(OUT_DIR, "patchboard.glb")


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


def add_cable(p0, p1, sag, mat, radius=0.028):
    curve_data = bpy.data.curves.new(name="PatchCable", type="CURVE")
    curve_data.dimensions = "3D"
    curve_data.bevel_depth = radius
    curve_data.bevel_resolution = 6
    spline = curve_data.splines.new("BEZIER")
    spline.bezier_points.add(1)
    b0, b1 = spline.bezier_points[0], spline.bezier_points[1]
    b0.co = p0
    b1.co = p1
    b0.handle_left_type = b0.handle_right_type = "FREE"
    b1.handle_left_type = b1.handle_right_type = "FREE"
    mid_z = max(p0[2], p1[2]) + sag
    b0.handle_right = (p0[0] + (p1[0] - p0[0]) * 0.25, p0[1] + (p1[1] - p0[1]) * 0.25, mid_z)
    b0.handle_left = p0
    b1.handle_left = (p1[0] - (p1[0] - p0[0]) * 0.25, p1[1] - (p1[1] - p0[1]) * 0.25, mid_z)
    b1.handle_right = p1
    obj = bpy.data.objects.new("PatchCableObj", curve_data)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    return obj


def build_scene():
    clear_scene()
    scene = bpy.context.scene

    mat_floor = make_pbr_material("SlateFloor", (0.075, 0.085, 0.10), metallic=0.04, roughness=0.66, noise_scale=5.0, bump_strength=0.14)
    mat_panel = make_pbr_material("ObsidianPanel", (0.055, 0.068, 0.082), metallic=0.35, roughness=0.36, noise_scale=18.0, bump_strength=0.06)
    mat_brass = make_pbr_material("BrushedBrass", (0.86, 0.59, 0.24), metallic=0.94, roughness=0.25, noise_scale=28.0, bump_strength=0.05)
    mat_mint = make_pbr_material("MintCable", (0.24, 0.94, 0.70), metallic=0.05, roughness=0.28, noise_scale=16.0, bump_strength=0.02, emission=(0.24, 0.94, 0.70), emission_strength=2.2)
    mat_amber = make_pbr_material("AmberCable", (0.98, 0.62, 0.20), metallic=0.05, roughness=0.28, noise_scale=16.0, bump_strength=0.02, emission=(0.98, 0.62, 0.20), emission_strength=2.0)

    # Studio floor
    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, 0))
    bpy.context.active_object.data.materials.append(mat_floor)

    # Eurorack skiff chassis
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.22))
    body = bpy.context.active_object
    body.scale = (3.6, 2.0, 0.40)
    bpy.ops.object.transform_apply(scale=True)
    add_bevel(body, width=0.045, segments=4)
    smooth_shade(body)
    body.data.materials.append(mat_panel)

    # Brass side cheeks
    for sx in (-1.84, 1.84):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(sx, 0, 0.24))
        cheek = bpy.context.active_object
        cheek.scale = (0.12, 2.08, 0.48)
        bpy.ops.object.transform_apply(scale=True)
        add_bevel(cheek, width=0.02, segments=3)
        smooth_shade(cheek)
        cheek.data.materials.append(mat_brass)

    # 3x6 grid of brass patch jacks + top row of rotary attenuators
    jacks = []
    for r in range(2):
        for c in range(6):
            jx = -1.25 + c * 0.50
            jy = -0.55 + r * 0.52
            bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.09, depth=0.08, location=(jx, jy, 0.43))
            jack = bpy.context.active_object
            smooth_shade(jack)
            jack.data.materials.append(mat_brass)
            jacks.append((jx, jy, 0.47))

    for c in range(6):
        kx = -1.25 + c * 0.50
        bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=0.14, depth=0.18, location=(kx, 0.55, 0.49))
        knob = bpy.context.active_object
        add_bevel(knob, width=0.015, segments=2)
        smooth_shade(knob)
        knob.data.materials.append(mat_brass if c % 2 == 0 else mat_panel)

    # Glowing braided patch cables arcing cleanly between jacks
    add_cable(jacks[0], jacks[8], 0.55, mat_mint)
    add_cable(jacks[2], jacks[10], 0.72, mat_amber)
    add_cable(jacks[1], jacks[5], 0.48, mat_amber)
    add_cable(jacks[6], jacks[11], 0.85, mat_mint)

    # Studio 3-point lighting
    bpy.ops.object.light_add(type="AREA", location=(4.0, -3.6, 3.8))
    key = bpy.context.active_object
    key.data.energy = 440
    key.data.size = 3.0
    key.data.color = (1.0, 0.89, 0.74)
    key.rotation_euler = (0.72, 0.18, 0.78)

    bpy.ops.object.light_add(type="AREA", location=(-4.0, 3.4, 2.6))
    rim = bpy.context.active_object
    rim.data.energy = 260
    rim.data.size = 2.6
    rim.data.color = (0.40, 0.96, 0.82)
    rim.rotation_euler = (-0.75, 0.12, -2.35)

    bpy.ops.object.camera_add(location=(3.2, -3.9, 2.85))
    cam = bpy.context.active_object
    direction = Vector((0.0, 0.0, 0.42)) - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = 42
    scene.camera = cam

    world = bpy.data.worlds.new("PatchWorld")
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
    print("ISSUE_08_DONE")


if __name__ == "__main__":
    build_scene()
