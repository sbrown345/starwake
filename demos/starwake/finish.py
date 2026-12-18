import json
import sys
from math import pi, sin
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).parent))
from garage import CENTRE, RADIUS, SCALE, finish_angles, group, mesh, paint, studio, view


def framing(ms):
    if ms < 800:
        t = ms/800
        u = 0.32*t/(1.32-t)
        return 109+158*u, 187+38*u, 0.56+0.76*u
    if ms < 1550:
        t = (ms-800)/750
        u = t*(2-t)
        return 267-30*u+8*sin(t*pi), 225-38*u, 1.32-0.25*u
    t = min(1, (ms-1550)/900)
    u = t*t*(3-2*t)
    return 237-2*u, 187, 1.07+0.25*u


def build(out):
    scene = studio()
    scene.render.resolution_x = scene.render.resolution_y = 466
    scene.render.fps = 50
    scene.frame_end = 124
    scene.camera.animation_data_clear()
    cam = scene.camera
    cam.name = "Finish orbit"
    lens = cam.data
    lens.clip_end = 500
    level = 8-35/0.68
    half_width = 248/0.68
    stripe = 204.5/0.68
    cell = stripe/11
    surface = group("09   Finish straight")
    ink = paint("Fibre", "1e294a", 0.2, 0.53, emission=0.5)
    white = paint("Ice", "e9faff", emission=2.8)
    black = paint("Carbon", "10112b", emission=0.2)
    cyan = paint("Rail", "45efff", emission=2.1)
    pink = paint("Kerb", "ff386a", emission=2)
    line = paint("Divider", "6a93cd", emission=1.25)
    grid = bpy.data.objects.new("Stripe", None)
    surface.objects.link(grid)

    def strips(name, mat, rectangles, altitude, parent=None):
        points, faces = [], []
        for l, r, n, f in rectangles:
            j = len(points)
            points.extend((x, y, level+altitude) for x, y in [(l,n), (r,n), (r,f), (l,f)])
            faces.append((j, j+1, j+2, j+3))
        mesh(surface, name, mat, points, faces).parent = parent

    strips("Raceway", ink, [(-half_width,half_width,-4600,4600)], 0)
    for suffix, centre, width, mat in [("Edge",0.964,0.032,pink), ("Lamps",0.828,0.019,cyan)]:
        x = half_width*centre
        w = half_width*width/2
        strips(suffix, mat, [(s*x-w,s*x+w,-4600,4600) for s in (-1,1)], 0.04)
    strips("Lanes", line, [(s*0.28*half_width-3, s*0.28*half_width+3, y, y+100)
                           for s in (-1,1) for y in range(-4480, 7360, 160)], 0.05, grid)
    for i, mat in enumerate((white,black)):
        strips("Flag", mat, [(x*cell, (x+1)*cell, (y-1.5)*cell, (y-0.5)*cell)
                             for x in range(-11,11) for y in range(3) if (x+11+y)%2 == i], 0.11, grid)

    shots = []
    for i in range(scene.frame_end):
        ms = min(2450, i*20)
        yaw, pitch = finish_angles(ms)
        x, y, zoom = framing(ms)
        view(cam, yaw, pitch)
        lens.lens = zoom*RADIUS*lens.sensor_width/466
        lens.shift_x = 0.5-x/466
        lens.shift_y = y/466-0.5
        grid.location.y = SCALE * (450-ms)*0.96
        for ob, keys in ((cam, ["location", "rotation_euler"]), (lens, ["lens","shift_x","shift_y"]), (grid, ["location"])):
            for key in keys:
                ob.keyframe_insert(data_path=key, frame=i+1)
        bpy.context.view_layer.update()
        eye = cam.matrix_world.inverted()

        def project(pt):
            u, v, depth = world_to_camera_view(scene, cam, pt)
            return [466*u, 466*(1-v), depth/SCALE]

        def screen(px, py, w):
            p = eye @ Vector((px*SCALE, py*SCALE, w*level*SCALE, w))
            return Vector((p.x*RADIUS*zoom-x*p.z, -p.y*RADIUS*zoom-y*p.z, -p.z))/SCALE

        matrix = Matrix([screen(1,0,0), screen(0,1,0), screen(0,0,1)]).transposed()
        inverse = matrix.inverted()
        cx, cy, _ = project(CENTRE)
        if abs(cx-x) > 0.01 or abs(cy-y) > 0.01:
            raise ValueError("Camera centre moved")
        checks = []
        for row in range(3):
            for col in range(-11, 11, 2):
                y0 = grid.location.y/SCALE+(row-1)*cell
                pair = [project(Vector(((col+k)*cell,y0,level))*SCALE) for k in (0.5,1.5)]
                if row%2 == 1:
                    pair.reverse()
                if all(0 < z and (u-233)**2+(v-233)**2 < 222**2 and
                       ((u-x)/zoom)**2+((v-y)/zoom*2)**2 > 106**2 for u, v, z in pair):
                    if abs(pair[0][0]-pair[1][0])+abs(pair[0][1]-pair[1][1]) > 12:
                        checks.append([n for pt in pair for n in pt[:2]])
        axis = project(CENTRE+Vector((0,-24*SCALE,0)))
        shots.append(dict(x=x, y=y, zoom=zoom, pan=(134-yaw)/110, pitch=pitch, flag=grid.location.y/SCALE,
                          axis=axis[:2], checks=checks, lens=[f for row in inverse for f in row]))
    out.mkdir(exist_ok=True, parents=True)
    (out / "finish.json").write_text(json.dumps(dict(halfWidth=half_width, stripe=stripe, shots=shots)))
    scene.frame_set(1)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "Finish.blend"), compress=True)


if __name__ == "__main__":
    build(Path(sys.argv[sys.argv.index("--")+1]).resolve())
