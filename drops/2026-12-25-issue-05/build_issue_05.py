import math
import os
import bpy

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
COVER_PATH = os.path.join(OUT_DIR, "cover.png")
GLB_PATH = os.path.join(OUT_DIR, "grain_glyph.glb")


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_material(name, base_color, metallic=0.0, roughness=0.4, emission=None, emission_strength=0.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*base_color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if emission is not None and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def add_bevel(obj, width=0.03, segments=3):
    mod = obj.modifiers.new(name="Bevel", type="BEVEL")
    mod.width = width
    mod.segments = segments
    mod.limit_method = "ANGLE"


def build_scene():
    clear_scene()
    scene = bpy.context.scene

    mat_slate = make_material("WarmSlate", (0.09, 0.10, 0.12), metallic=0.05, roughness=0.55)
    mat_chassis = make_material("ObsidianAlloy", (0.06, 0.075, 0.09), metallic=0.25, roughness=0.34)
    mat_brass = make_material("BurnishedBrass", (0.86, 0.58, 0.24), metallic=0.92, roughness=0.26)
    mat_mint = make_material("GrainMint", (0.24, 0.94, 0.70), metallic=0.0, roughness=0.18, emission=(0.24, 0.94, 0.70), emission_strength=3.6)
    mat_amber = make_material("GlyphAmber", (0.96, 0.60, 0.20), metallic=0.0, roughness=0.2, emission=(0.96, 0.60, 0.20), emission_strength=3.2)

    # Workbench surface
    bpy.ops.mesh.primitive_plane_add(size=14, location=(0, 0, -0.02))
    bpy.context.active_object.data.materials.append(mat_slate)

    # Granular Synth Body
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.18))
    body = bpy.context.active_object
    body.scale = (2.8, 1.7, 0.36)
    bpy.ops.object.transform_apply(scale=True)
    add_bevel(body, width=0.045, segments=4)
    body.data.materials.append(mat_chassis)

    # Recessed XY Grain Pad frame
    bpy.ops.mesh.primitive_cube_add(size=1, location=(-0.55, 0.0, 0.37))
    pad = bpy.context.active_object
    pad.scale = (1.35, 1.25, 0.04)
    bpy.ops.object.transform_apply(scale=True)
    add_bevel(pad, width=0.015, segments=2)
    pad.data.materials.append(mat_brass)

    # Acoustic grain particle cloud floating over XY pad
    for i in range(18):
        angle = i * 0.62
        rad = 0.12 + (i % 6) * 0.085
        px = -0.55 + math.cos(angle) * rad
        py = math.sin(angle) * rad
        pz = 0.43 + (i % 4) * 0.065
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.036 + (i % 3) * 0.012, location=(px, py, pz))
        grain = bpy.context.active_object
        grain.data.materials.append(mat_mint if i % 2 == 0 else mat_amber)

    # Sculpted Minibrot relief concentric dish on right side
    for r_idx in range(4):
        bpy.ops.mesh.primitive_torus_add(
            major_radius=0.14 + r_idx * 0.12,
            minor_radius=0.022,
            location=(0.78, 0.05, 0.38 + (3 - r_idx) * 0.022),
        )
        ring = bpy.context.active_object
        ring.data.materials.append(mat_mint if r_idx % 2 == 0 else mat_brass)

    # Center brass pivot sphere inside ripple dish
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=0.09, location=(0.78, 0.05, 0.47))
    bpy.context.active_object.data.materials.append(mat_amber)

    # Lighting
    bpy.ops.object.light_add(type="AREA", location=(2.8, -2.5, 3.3))
    key = bpy.context.active_object
    key.data.energy = 320
    key.data.size = 2.6
    key.data.color = (1.0, 0.89, 0.74)
    key.rotation_euler = (0.7, 0.2, 0.75)

    bpy.ops.object.light_add(type="AREA", location=(-2.9, 2.2, 2.2))
    rim = bpy.context.active_object
    rim.data.energy = 190
    rim.data.size = 2.2
    rim.data.color = (0.42, 0.96, 0.82)
    rim.rotation_euler = (-0.75, 0.1, -2.3)

    # Camera
    bpy.ops.object.camera_add(location=(2.4, -2.6, 2.15))
    cam = bpy.context.active_object
    direction = body.location - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = 42
    scene.camera = cam

    world = bpy.data.worlds.new("GrainWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.04, 0.05, 0.06, 1.0)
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

    bpy.ops.render.render(write_still=True)
    bpy.ops.export_scene.gltf(filepath=GLB_PATH, export_format="GLB")
    print("ISSUE_05_DONE")


if __name__ == "__main__":
    build_scene()
