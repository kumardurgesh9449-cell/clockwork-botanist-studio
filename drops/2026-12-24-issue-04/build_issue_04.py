import math
import os
import bpy

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
FRAMES_DIR = os.path.join(OUT_DIR, "frames")
COVER_PATH = os.path.join(OUT_DIR, "cover.png")
GLB_PATH = os.path.join(OUT_DIR, "resonator_bell.glb")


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


def build_scene():
    clear_scene()
    os.makedirs(FRAMES_DIR, exist_ok=True)
    scene = bpy.context.scene

    mat_obsidian = make_material("ObsidianBase", (0.06, 0.07, 0.09), metallic=0.1, roughness=0.35)
    mat_brass = make_material("BurnishedBrass", (0.85, 0.58, 0.24), metallic=0.94, roughness=0.25)
    mat_mint = make_material("PhosphorCore", (0.25, 0.94, 0.70), metallic=0.0, roughness=0.18, emission=(0.25, 0.94, 0.70), emission_strength=4.0)

    # Pedestal
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=1.25, depth=0.18, location=(0, 0, -0.09))
    pedestal = bpy.context.active_object
    pedestal.data.materials.append(mat_obsidian)

    # Central pivot empty for turntable rotation
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0, 0, 0.8))
    rig = bpy.context.active_object

    # Glowing harmonic core
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.32, location=(0, 0, 0.8))
    core = bpy.context.active_object
    core.data.materials.append(mat_mint)
    core.parent = rig

    # Three nested brass gimbal rings
    for idx, (radius, tilt) in enumerate([(0.65, (0.4, 0.2, 0.0)), (0.92, (-0.5, 0.6, 0.3)), (1.15, (0.2, -0.5, 0.7))]):
        bpy.ops.mesh.primitive_torus_add(major_radius=radius, minor_radius=0.045, location=(0, 0, 0.8))
        ring = bpy.context.active_object
        ring.rotation_euler = tilt
        ring.data.materials.append(mat_brass)
        ring.parent = rig

    # 6 copper-brass resonator petals around base
    for i in range(6):
        ang = (i / 6.0) * math.tau
        bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=0.12, radius2=0.02, depth=0.55, location=(math.cos(ang) * 0.85, math.sin(ang) * 0.85, 0.28))
        petal = bpy.context.active_object
        petal.rotation_euler = (math.sin(ang) * 0.25, -math.cos(ang) * 0.25, 0)
        petal.data.materials.append(mat_brass)
        petal.parent = rig

    # Keyframes for 48-frame 360-degree turntable
    scene.frame_start = 1
    scene.frame_end = 48
    rig.rotation_euler = (0, 0, 0)
    rig.keyframe_insert(data_path="rotation_euler", frame=1)
    rig.rotation_euler = (0, 0, math.tau)
    rig.keyframe_insert(data_path="rotation_euler", frame=49)

    # Lighting
    bpy.ops.object.light_add(type="AREA", location=(3.0, -2.5, 3.2))
    key = bpy.context.active_object
    key.data.energy = 320
    key.data.size = 2.5
    key.data.color = (1.0, 0.88, 0.72)
    key.rotation_euler = (0.7, 0.2, 0.75)

    bpy.ops.object.light_add(type="AREA", location=(-2.8, 2.4, 2.2))
    rim = bpy.context.active_object
    rim.data.energy = 180
    rim.data.size = 2.0
    rim.data.color = (0.45, 0.95, 0.82)
    rim.rotation_euler = (-0.75, 0.1, -2.3)

    # Camera
    bpy.ops.object.camera_add(location=(2.8, -2.8, 2.05))
    cam = bpy.context.active_object
    direction = rig.location - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = 45
    scene.camera = cam

    world = bpy.data.worlds.new("BellWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.04, 0.05, 0.06, 1.0)
    bg.inputs["Strength"].default_value = 0.9

    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items] else "BLENDER_EEVEE"
    scene.render.resolution_x = 960
    scene.render.resolution_y = 540
    scene.render.image_settings.file_format = "PNG"

    # Export GLB + hero cover
    bpy.ops.export_scene.gltf(filepath=GLB_PATH, export_format="GLB")
    scene.frame_set(8)
    scene.render.filepath = COVER_PATH
    bpy.ops.render.render(write_still=True)

    # Render 48-frame animation
    scene.render.filepath = os.path.join(FRAMES_DIR, "frame_")
    bpy.ops.render.render(animation=True)
    print("ISSUE_04_BLENDER_DONE")


if __name__ == "__main__":
    build_scene()
