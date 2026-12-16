import math
import os
import bpy

os.makedirs("public/renders", exist_ok=True)

def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 24
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1080
    scene.render.resolution_y = 1920
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    return scene

def make_mat(name, color, roughness=0.45, metallic=0.0, emission=0.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if emission > 0:
        bsdf.inputs["Emission Color"].default_value = (*color, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission
    return mat

def render_cabin_3d():
    scene = reset_scene()

    # Camera
    bpy.ops.object.camera_add(location=(0.0, -4.6, 1.35), rotation=(math.radians(86), 0, 0))
    scene.camera = bpy.context.object

    # Warm sunlight key through window + cool cabin fill light
    bpy.ops.object.light_add(type='AREA', location=(2.6, -1.2, 2.2), rotation=(math.radians(55), 0, math.radians(52)))
    key = bpy.context.object
    key.data.energy = 380
    key.data.color = (1.0, 0.86, 0.65)
    key.data.size = 1.6

    bpy.ops.object.light_add(type='AREA', location=(-2.4, -2.5, 2.4), rotation=(math.radians(60), 0, math.radians(-45)))
    fill = bpy.context.object
    fill.data.energy = 140
    fill.data.color = (0.45, 0.68, 1.0)
    fill.data.size = 2.5

    mat_wall = make_mat("CabinWall", (0.82, 0.86, 0.92), roughness=0.4)
    mat_seat = make_mat("CabinSeat", (0.11, 0.24, 0.48), roughness=0.65)
    mat_floor = make_mat("CabinFloor", (0.09, 0.12, 0.18), roughness=0.75)
    mat_sky = make_mat("SkyGlow", (0.28, 0.68, 0.98), roughness=0.2, emission=1.8)
    mat_bezel = make_mat("WindowBezel", (0.94, 0.96, 0.99), roughness=0.25)

    # Cabin Floor & Curved Fuselage Wall
    bpy.ops.mesh.primitive_plane_add(size=10, location=(0, 0, 0))
    bpy.context.object.data.materials.append(mat_floor)

    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0.8, 2.0))
    wall = bpy.context.object
    wall.scale = (6.5, 0.25, 4.5)
    wall.data.materials.append(mat_wall)

    # Recessed Oval Window + Sky Backdrop
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.58, depth=0.35, location=(0.82, 0.66, 1.62), rotation=(math.radians(90), 0, 0))
    bezel = bpy.context.object
    bezel.scale = (0.82, 1.25, 1.0)
    bezel.data.materials.append(mat_bezel)

    bpy.ops.mesh.primitive_plane_add(size=1.5, location=(0.82, 0.72, 1.62), rotation=(math.radians(90), 0, 0))
    sky = bpy.context.object
    sky.data.materials.append(mat_sky)

    # 3D Passenger Seat on Left
    bpy.ops.mesh.primitive_cube_add(size=1, location=(-0.65, -0.1, 0.55))
    cushion = bpy.context.object
    cushion.scale = (0.95, 0.9, 0.24)
    cushion.data.materials.append(mat_seat)

    bpy.ops.mesh.primitive_cube_add(size=1, location=(-1.02, -0.1, 1.25), rotation=(0, math.radians(-10), 0))
    backrest = bpy.context.object
    backrest.scale = (0.26, 0.88, 1.25)
    backrest.data.materials.append(mat_seat)

    scene.render.filepath = "public/renders/cabin_3d.png"
    bpy.ops.render.render(write_still=True)
    print("Rendered public/renders/cabin_3d.png via Blender Cycles!")

if __name__ == "__main__":
    render_cabin_3d()
