import math
import os
import bpy

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
COVER_PATH = os.path.join(OUT_DIR, "cover.png")
GLB_PATH = os.path.join(OUT_DIR, "cassette_botanica.glb")


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_material(name, base_color, metallic=0.0, roughness=0.45, emission=None, emission_strength=0.0):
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


def add_bevel(obj, width=0.025, segments=3):
    mod = obj.modifiers.new(name="Bevel", type="BEVEL")
    mod.width = width
    mod.segments = segments
    mod.limit_method = "ANGLE"


def build_scene():
    clear_scene()
    scene = bpy.context.scene

    # Materials
    mat_bakelite = make_material("BakeliteSlate", (0.07, 0.085, 0.10), metallic=0.05, roughness=0.38)
    mat_brass = make_material("BurnishedBrass", (0.82, 0.56, 0.24), metallic=0.92, roughness=0.28)
    mat_mint = make_material("PhosphorMint", (0.22, 0.92, 0.68), metallic=0.0, roughness=0.2, emission=(0.22, 0.92, 0.68), emission_strength=3.5)
    mat_amber = make_material("AmberGlow", (0.95, 0.58, 0.18), metallic=0.0, roughness=0.2, emission=(0.95, 0.58, 0.18), emission_strength=3.0)
    mat_desk = make_material("WarmSlateDesk", (0.14, 0.15, 0.16), metallic=0.0, roughness=0.68)

    # Desk plane
    bpy.ops.mesh.primitive_plane_add(size=14, location=(0, 0, -0.02))
    desk = bpy.context.active_object
    desk.data.materials.append(mat_desk)

    # Main Cassette-Botanica chassis (curved cassette-futurism slab)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.22))
    body = bpy.context.active_object
    body.scale = (2.6, 1.55, 0.42)
    bpy.ops.object.transform_apply(scale=True)
    add_bevel(body, width=0.04, segments=4)
    body.data.materials.append(mat_bakelite)

    # Recessed tape deck window
    bpy.ops.mesh.primitive_cube_add(size=1, location=(-0.35, 0.1, 0.44))
    deck = bpy.context.active_object
    deck.scale = (1.35, 0.78, 0.05)
    bpy.ops.object.transform_apply(scale=True)
    add_bevel(deck, width=0.012, segments=2)
    deck.data.materials.append(mat_brass)

    # Two tape reels
    for rx in (-0.72, 0.02):
        bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.24, depth=0.07, location=(rx, 0.1, 0.49))
        reel = bpy.context.active_object
        reel.data.materials.append(mat_bakelite)

        bpy.ops.mesh.primitive_torus_add(major_radius=0.14, minor_radius=0.022, location=(rx, 0.1, 0.525))
        ring = bpy.context.active_object
        ring.data.materials.append(mat_mint if rx < 0 else mat_amber)

    # Tactile rotary knobs on right
    for ky in (0.35, -0.15):
        bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=0.13, depth=0.16, location=(0.88, ky, 0.51))
        knob = bpy.context.active_object
        add_bevel(knob, width=0.015, segments=2)
        knob.data.materials.append(mat_brass)

    # 8 tactile step keys along front edge
    for i in range(8):
        kx = -0.92 + i * 0.26
        bpy.ops.mesh.primitive_cube_add(size=1, location=(kx, -0.52, 0.45))
        key = bpy.context.active_object
        key.scale = (0.19, 0.24, 0.09)
        bpy.ops.object.transform_apply(scale=True)
        add_bevel(key, width=0.01, segments=2)
        key.data.materials.append(mat_mint if i % 3 == 0 else mat_brass)

    # Botanical copper-wire leaves sprouting from upper-left resonator post
    for idx in range(5):
        angle = -0.45 + idx * 0.24
        bpy.ops.mesh.primitive_cube_add(size=1, location=(-1.05 + math.cos(angle) * 0.22, 0.48 + math.sin(angle) * 0.22, 0.46 + idx * 0.03))
        leaf = bpy.context.active_object
        leaf.scale = (0.28, 0.07, 0.015)
        leaf.rotation_euler = (0.18, -0.12, angle)
        bpy.ops.object.transform_apply(scale=True)
        add_bevel(leaf, width=0.004, segments=2)
        leaf.data.materials.append(mat_brass)

    # Lighting (warm key + cool mint rim + soft fill)
    bpy.ops.object.light_add(type="AREA", location=(2.6, -2.4, 3.2))
    key_light = bpy.context.active_object
    key_light.data.energy = 260
    key_light.data.size = 2.5
    key_light.data.color = (1.0, 0.88, 0.74)
    key_light.rotation_euler = (0.68, 0.2, 0.72)

    bpy.ops.object.light_add(type="AREA", location=(-2.8, 2.2, 2.1))
    rim_light = bpy.context.active_object
    rim_light.data.energy = 160
    rim_light.data.size = 2.0
    rim_light.data.color = (0.45, 0.95, 0.82)
    rim_light.rotation_euler = (-0.75, 0.1, -2.3)

    # Camera
    bpy.ops.object.camera_add(location=(2.35, -2.55, 2.05))
    cam = bpy.context.active_object
    direction = bpy.data.objects[body.name].location - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = 42
    scene.camera = cam

    # World background
    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.04, 0.05, 0.06, 1.0)
    bg.inputs["Strength"].default_value = 0.8

    # Render settings
    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items] else "BLENDER_EEVEE"
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.filepath = COVER_PATH
    scene.render.image_settings.file_format = "PNG"

    bpy.ops.render.render(write_still=True)
    bpy.ops.export_scene.gltf(filepath=GLB_PATH, export_format="GLB")
    print("RENDER_DONE:", COVER_PATH)
    print("GLB_DONE:", GLB_PATH)


if __name__ == "__main__":
    build_scene()
