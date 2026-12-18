import bpy

if bpy.data.filepath or not bpy.app.background:
    raise RuntimeError("Use a fresh Blender session with --factory-startup")
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = 12
scene.cycles.use_denoising = False
scene.cycles.max_bounces = 0
scene.render.resolution_x = scene.render.resolution_y = 466
scene.render.resolution_percentage = 100
scene.render.fps = 60
scene.view_settings.view_transform = "Standard"
scene.render.filepath = "//reference/"
scene.world = bpy.data.worlds.new("Violet dusk")
scene.world.node_tree.nodes.get("Background").inputs[0].default_value = (0.026, 0.008, 0.07, 1)
scene.unit_settings.system = "METRIC"
unit = 68 / 466
eye = 219 * unit
pilot_eye = 5 + 35 * 0.68 * unit
road = 248 * unit
mats = {}


def paint(color):
    if color not in mats:
        rgba = tuple((v / 255) ** 2.2 for v in bytes.fromhex(color)) + (1,)
        mat = bpy.data.materials.new(color)
        mat.diffuse_color = rgba
        nodes = mat.node_tree.nodes
        nodes.clear()
        light = nodes.new("ShaderNodeEmission")
        light.inputs[0].default_value = rgba
        mat.node_tree.links.new(light.outputs[0], nodes.new("ShaderNodeOutputMaterial").inputs[0])
        mats[color] = mat
    return mats[color]


class Model:
    def __init__(self):
        self.faces, self.points, self.colors = [], [], []

    def quad(self, color, *corners):
        self.faces.append(range(len(self.points), len(self.points) + 4))
        self.points.extend(corners)
        self.colors.append(color)

    def box(self, x, y, z, w, d, h, front, side=None, roof=None):
        a, b, c = x+w, y+d, z+h
        self.quad(front, (x,y,z), (a,y,z), (a,y,c), (x,y,c))
        self.quad(front, (a,b,z), (x,b,z), (x,b,c), (a,b,c))
        self.quad(side or front, (a,y,z), (a,b,z), (a,b,c), (a,y,c))
        self.quad(side or front, (x,b,z), (x,y,z), (x,y,c), (x,b,c))
        self.quad(roof or front, (x,y,c), (a,y,c), (a,b,c), (x,b,c))
        self.quad(front, (x,b,z), (a,b,z), (a,y,z), (x,y,z))

    def link(self, name, location=(0, 0, 0)):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.points, [], self.faces)
        palette = list(dict.fromkeys(self.colors))
        for color in palette:
            mesh.materials.append(paint(color))
        for face, color in zip(mesh.polygons, self.colors):
            face.material_index = palette.index(color)
        obj = bpy.data.objects.new(name, mesh)
        scene.collection.objects.link(obj)
        obj.location = location
        return obj


def pace_car():
    ship = Model()
    for sign in (-1, 1):
        ship.box(sign*5-1.7, -3, 1, 3.4, 8, 2.8, "7a2144", "ec534a", "ff7656")
        ship.box(sign*5-1, -3.1, 1.6, 2, 0.1, 1.5, "76fafa")
        ship.quad("f34838", (0,-3,3), (sign*8,-3,3), (sign*6,6,3.8), (0,11,4.2))
    ship.box(-2.8, -3, 2, 5.6, 11, 2.3, "babbd7", "fcebdd", "fff6ef")
    ship.box(-2.2, 0, 4.3, 4.4, 5, 1.5, "093451", "12a4d4", "5beef8")
    return ship.link("Pace car")


def save_camera(path):
    bpy.context.preferences.filepaths.save_version = 0
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            area.spaces.active.region_3d.view_perspective = "CAMERA"
            area.spaces.active.shading.color_type = "MATERIAL"
            area.spaces.active.overlay.show_overlays = False
    bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True)
