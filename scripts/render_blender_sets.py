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
    bpy.ops.object.camera_add(location=(0.0, -4.6, 1.35), rotation=(math.radians(86), 0, 0))
    scene.camera = bpy.context.object

    # Warm sunlight key through window + cool blue cabin rim light
    bpy.ops.object.light_add(type='AREA', location=(2.4, -1.0, 2.2), rotation=(math.radians(55), 0, math.radians(50)))
    key = bpy.context.object
    key.data.energy = 420
    key.data.color = (1.0, 0.86, 0.65)
    key.data.size = 1.6

    bpy.ops.object.light_add(type='AREA', location=(-2.4, -2.5, 2.4), rotation=(math.radians(60), 0, math.radians(-45)))
    fill = bpy.context.object
    fill.data.energy = 160
    fill.data.color = (0.40, 0.66, 1.0)
    fill.data.size = 2.5

    mat_wall = make_mat("CabinWall", (0.78, 0.83, 0.90), roughness=0.38)
    mat_panel = make_mat("CabinRib", (0.64, 0.70, 0.79), roughness=0.42)
    mat_seat = make_mat("CabinSeat", (0.10, 0.24, 0.52), roughness=0.60)
    mat_floor = make_mat("CabinFloor", (0.07, 0.10, 0.16), roughness=0.75)
    mat_stripe = make_mat("AccentStripe", (0.15, 0.45, 0.95), roughness=0.35)

    # Cabin Floor & Curved Fuselage Wall + Structural Ribs
    bpy.ops.mesh.primitive_plane_add(size=10, location=(0, 0, 0))
    bpy.context.object.data.materials.append(mat_floor)

    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0.85, 2.0))
    wall = bpy.context.object
    wall.scale = (6.5, 0.25, 4.5)
    wall.data.materials.append(mat_wall)

    for rx in (-1.65, -0.15, 1.75):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(rx, 0.72, 2.0))
        rib = bpy.context.object
        rib.scale = (0.18, 0.12, 4.5)
        rib.data.materials.append(mat_panel)

    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0.71, 1.02))
    stripe = bpy.context.object
    stripe.scale = (6.5, 0.08, 0.10)
    stripe.data.materials.append(mat_stripe)

    # 3D Passenger Seat on Left
    bpy.ops.mesh.primitive_cube_add(size=1, location=(-0.62, -0.1, 0.55))
    cushion = bpy.context.object
    cushion.scale = (0.95, 0.9, 0.24)
    cushion.data.materials.append(mat_seat)

    bpy.ops.mesh.primitive_cube_add(size=1, location=(-1.00, -0.1, 1.25), rotation=(0, math.radians(-10), 0))
    backrest = bpy.context.object
    backrest.scale = (0.26, 0.88, 1.25)
    backrest.data.materials.append(mat_seat)

    scene.render.filepath = "public/renders/cabin_3d.png"
    bpy.ops.render.render(write_still=True)

def render_airliner_3d():
    scene = reset_scene()
    scene.render.film_transparent = True
    bpy.ops.object.camera_add(location=(0.0, -5.2, 0.85), rotation=(math.radians(82), 0, 0))
    scene.camera = bpy.context.object

    bpy.ops.object.light_add(type='SUN', location=(3.0, -3.0, 5.0), rotation=(math.radians(42), math.radians(20), math.radians(35)))
    sun = bpy.context.object
    sun.data.energy = 3.2
    sun.data.color = (1.0, 0.94, 0.85)

    bpy.ops.object.light_add(type='AREA', location=(-2.0, -2.0, -2.5), rotation=(math.radians(135), 0, 0))
    rim = bpy.context.object
    rim.data.energy = 260
    rim.data.color = (0.35, 0.72, 1.0)
    rim.data.size = 3.0

    mat_fuse = make_mat("FuseWhite", (0.96, 0.97, 0.99), roughness=0.22, metallic=0.1)
    mat_blue = make_mat("AirlineBlue", (0.12, 0.38, 0.88), roughness=0.28)
    mat_red = make_mat("TailRed", (0.88, 0.18, 0.18), roughness=0.30)
    mat_wing = make_mat("WingSilver", (0.76, 0.80, 0.86), roughness=0.32, metallic=0.35)
    mat_glass = make_mat("CockpitDark", (0.05, 0.09, 0.16), roughness=0.10, metallic=0.5)

    bpy.ops.object.empty_add(location=(0.55, 0.0, 0.25), rotation=(math.radians(12), math.radians(-18), math.radians(-26)))
    root = bpy.context.object

    # Smooth Subdivision Fuselage
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=1.0, location=(0, 0, 0))
    fuse = bpy.context.object
    fuse.scale = (2.15, 0.42, 0.42)
    fuse.parent = root
    fuse.data.materials.append(mat_fuse)

    # Blue Belly Stripe
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.425, depth=2.6, location=(-0.05, 0, -0.02), rotation=(0, math.radians(90), 0))
    belt = bpy.context.object
    belt.scale = (1.0, 1.0, 0.35)
    belt.parent = root
    belt.data.materials.append(mat_blue)

    # Cockpit Windshield
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=0.34, location=(1.48, 0, 0.16))
    cockpit = bpy.context.object
    cockpit.scale = (1.15, 0.88, 0.55)
    cockpit.parent = root
    cockpit.data.materials.append(mat_glass)

    # Swept Wings
    for side in (-1, 1):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(-0.05, side * 1.15, -0.06), rotation=(0, math.radians(4), side * math.radians(-26)))
        wing = bpy.context.object
        wing.scale = (0.72, 1.85, 0.05)
        wing.parent = root
        wing.data.materials.append(mat_wing)

        bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.14, depth=0.58, location=(0.22, side * 0.78, -0.18), rotation=(0, math.radians(90), 0))
        eng = bpy.context.object
        eng.parent = root
        eng.data.materials.append(mat_wing)

    # Vertical Tail Fin
    bpy.ops.mesh.primitive_cube_add(size=1, location=(-1.62, 0, 0.52), rotation=(0, math.radians(-28), 0))
    tail = bpy.context.object
    tail.scale = (0.62, 0.06, 0.88)
    tail.parent = root
    tail.data.materials.append(mat_red)

    scene.render.filepath = "public/renders/airliner_3d.png"
    bpy.ops.render.render(write_still=True)

if __name__ == "__main__":
    render_cabin_3d()
    render_airliner_3d()
    print("Blender 3D cabin & airliner passes rendered successfully!")
