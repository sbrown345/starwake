import json
import math
import sys
from math import cos, sin
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).parent))
from garage import CENTRE, SCALE, grid_path, group, mesh, paint, studio

BLOCKS = [(-434, 32, -155, 24, 83), (457, 32, 115, 28, 165), (-345, 0, -132, 22, 124)]
STALLS = [(-0.56, 33), (0.49, 61), (-0.08, 87), (0.61, 119), (-0.57, 151)]
LOW_TIDE_METRES = 6080
BASE = -468
UNIT = 68/412
RIM = [(cos(i*math.tau/24), sin(i*math.tau/24)) for i in range(24)]


def point(x, y, height):
    return Vector((x/0.68, y/(UNIT*0.68), 8+(height-35)/0.68))


def district():
    seeds = []
    seed = 151
    for i in range(128):
        seed = (seed*25173 + 13849) & 65535
        if i and seed >> 14 == seeds[-1] >> 14:
            seed ^= 16384
        seeds.append(seed)
    pitch = grid_path(1, False)[2]
    for i in (2, 1):
        seed = seeds[(i+LOW_TIDE_METRES//64) & 127]
        side = 1 if i == 1 else -1
        height = 71+((seed >> 6) & 255)
        bottom = (height-576)*cos(pitch)
        depth = i*192/cos(pitch) + height*UNIT*sin(pitch)
        yield (side*(316+(seed & 63)), depth, side*(104+((seed >> 2) & 63)), 32/cos(pitch), height*cos(pitch), bottom)


def grid_scene():
    scene = studio()
    cam = scene.camera
    scene.name = "Starwake   /   Standing start"
    cam.animation_data_clear()
    cam.name = "Grid camera"
    cam.data.lens = 412*cam.data.sensor_width/466
    cam.data.clip_end = 500
    scene.timeline_markers.clear()
    scene.timeline_markers.new("Overhead", frame=1)
    scene.timeline_markers.new("Chase", frame=101)
    scene.render.resolution_x = scene.render.resolution_y = 466
    scene.render.fps = 50
    scene.frame_end = 101
    body = [o for o in scene.objects if o.type == "MESH"]
    teams = [paint("Amber", "ff9806", emission=0.42), paint("Jade", "09ec9c", emission=0.42),
             paint("Violet", "b255ff", emission=0.42)]
    grid = group("09   Grid")
    white = paint("Chalk", "f2f9ff", emission=2)
    ink = paint("Graphite", "1c2241", emission=0.55)
    stripe = paint("Rail", "ff3462", emission=3.1)
    blue = paint("Guide", "54eaff", emission=2.2)

    def patches(name, mat, rects, height):
        pts, faces = [], []
        for l, r, n, f in rects:
            i = len(pts)
            pts.extend(point(x, y, height) for x, y in [(l,n), (r,n), (r,f), (l,f)])
            faces.append((i, i+1, i+2, i+3))
        mesh(grid, name, mat, pts, faces)

    patches("Deck", ink, [(-248, 248, -160, 1500)], 0)
    for edge, w, mat in [(239, 4, stripe), (205, 2, blue)]:
        patches("Rail", mat, [(side*edge-w, side*edge+w, -160, 1500) for side in (-1,1)], 0.05)
    patches("Dividers", white, [(x-1.6, x+1.6, y, y+22) for x in (-69,69)
                               for y in range(-160, 1500, 36)], 0.05)
    for i, mat in enumerate([white, ink]):
        patches("Flag", mat, [(x*204.5/11, (x+1)*204.5/11, (z-1.5)*10/3, (z-0.5)*10/3)
                              for x in range(-11,11) for z in range(3) if (x+z)%2 == i], 0.1)

    for i, (lane, gap) in enumerate(STALLS):
        x = lane*193
        bay = []
        for side in (-1,1):
            for end in (-1,1):
                bay.extend([(x+side*72, x+side*36, gap+end*14, gap+end*12.4),
                            (x+side*72, x+side*66, gap+end*14, gap+end*6)])
        patches("Stall", white, bay, 0.11)
        hull = group("Pilot " + str(i+1))
        for part in body:
            copy = part.copy()
            copy.scale *= 0.49/0.68
            copy.location = SCALE*point(x, gap, 34.2647) + (part.location-CENTRE)*(0.49/0.68)
            mat = copy.active_material
            if mat and mat.name.startswith(("Porcelain","Signal","Merlot")):
                copy.material_slots[0].link = "OBJECT"
                copy.material_slots[0].material = teams[i%3]
            hull.objects.link(copy)

    city = group("10   District")
    side = paint("Tower face", "292e59", emission=0.85)
    roof = paint("Copper roof", "c47581", emission=0.9)
    edge = paint("Indigo", "151933", emission=0.7)
    buildings = []
    for x, y, w, length, high, low in [(*b, BASE) for b in BLOCKS] + list(district()):
        vertices = [point(x+dx, y+dy, z) for z in (high, low) for dy in (0, length) for dx in (0, w)]
        tower = mesh(city, "Tower", side, vertices, [(0,1,3,2), (1,0,4,5), (0,2,6,4),
                                                   (2,3,7,6), (3,1,5,7), (4,6,7,5)])
        tower.data.materials.append(roof)
        tower.data.materials.append(edge)
        tower.data.polygons[0].material_index = 1
        tower.data.polygons[2].material_index = 2
        buildings.append(tower)
    return scene, buildings


def clipped(poly, f):
    output = []
    a = poly[-1]
    u = f(*a)
    for b in poly:
        v = f(*b)
        if (u < 0) != (v < 0):
            t = u / (u-v)
            output.append((a[0] + (b[0]-a[0])*t, a[1] + (b[1]-a[1])*t))
        if v >= 0:
            output.append(b)
        u,a = v,b
    return output


def area(poly):
    return abs(sum(x*poly[i-1][1]-y*poly[i-1][0] for i,(x,y) in enumerate(poly)))/2


def planes_visible(poly, edge):
    poly = clipped(poly, edge)
    for u,v in RIM:
        if not poly:
            return False
        poly = clipped(poly, lambda x,y: 235 - x*u - y*v)
    return area(poly) > 8


def planes(scene, buildings, t, title):
    high, behind, pitch, shift, lean = grid_path(t, title)
    cam = scene.camera
    eye = point(-shift, -behind, high/UNIT)*SCALE
    rotation = Matrix.Rotation(math.pi/2-pitch, 4, "X") @ Matrix.Rotation(lean, 4, "Z")
    cam.matrix_world = Matrix.Translation(eye) @ rotation
    panels = []
    corners = []

    def project(v):
        x, y, depth = world_to_camera_view(scene, cam, v)
        assert depth > 0
        return (x-0.5)*466, (0.5-y)*466

    def edge(x, y):
        p = ((-sin(lean)*x + cos(lean)*y)*cos(pitch) + 412*sin(pitch))/(high/UNIT)
        return direction*(cos(lean)*x + sin(lean)*y - shift*p) - 243*p

    def tri(index, w, h, a, b, d):
        if not planes_visible([a,b,d], edge):
            return
        ux, uy = (b[0]-a[0])/w, (b[1]-a[1])/w
        vx, vy = (d[0]-a[0])/h, (d[1]-a[1])/h
        x, y = a
        if index%2:
            ux, uy, vx, vy = -ux, -uy, -vx, -vy
            x, y = b[0]+d[0]-x, b[1]+d[1]-y
        panels.append((index, [ux, vx, 233+x, uy, vy, 233+y]))
        corners.append([index, *[round(q+233, 4) for vertex in (a,b,d) for q in vertex]])

    def face(i, a, b, d, e):
        w, h = (20,20) if i == 0 else (16,48)
        tri(i, w, h, a, b, d)
        tri(i+1, w, h, e, d, b)

    for tower in buildings[:len(BLOCKS)]:
        vertices = [v.co for v in tower.data.vertices]
        direction = 1 if vertices[0].x > 0 else -1
        a, b, f, k, u, v, j, _ = map(project, vertices)
        if eye.z > vertices[0].z:
            face(0, a, b, f, k)
        face(4, a, f, u, j)
        if eye.y < vertices[0].y:
            face(2, a, b, u, v)

    def at(x, y, z):
        return [round(v+233, 4) for v in project(point(x, y, z)*SCALE)]

    stalls = [at(lane*193, gap, 0) for lane,gap in STALLS]
    rivals = [at(lane*193, gap, 34.2647) for lane,gap in STALLS]
    flag = [at(x, y, 0) for y in (5, -5) for x in (-204.5, 204.5)]
    skyline = [[round(q+233, 4) for v in tower.data.vertices[:2] for q in project(v.co)]
               for tower in buildings[len(BLOCKS):]]
    return panels, {"player": at(0, 0, 30 if title else 35), "towers": corners, "skyline": skyline, "stalls": stalls,
                    "cars": rivals, "flag": flag}


def deck(t, curved):
    high, behind, pitch, shift, lean = grid_path(t, False)
    co, si = cos(pitch), sin(pitch)
    c, s = cos(lean), sin(lean)
    lens = behind*co + high*si
    rise = high/(UNIT*co)
    centre = -412*si/co
    bend = 57.42*t*t*(3-2*t) if curved else 0
    tiles = []

    def ribbon(index, near, far, half, cols, rows, pad, x, x_end):
        top = centre+rise*far
        dx, dy = (x-x_end)/rows, (rise*(near-far)+pad)/rows
        sx = half*2/cols
        left = x_end-half
        tiles.append((index, [sx*c, dx*c-dy*s, 233+c*left-s*top, sx*s, dx*s+dy*c, 233+s*left+c*top]))

    p = 1.84*68/lens
    x = shift*p
    for i in range(6):
        if not curved and i == 3:
            q = p*0.5625**3
            ribbon(4,p,q,248*p,196,56,1.4,x,shift*q)
            break
        q = p*0.5625
        x_end = shift*q + bend*max(0,1-q)**2/max(q,0.105)
        ribbon(0,p,q,248*p,126,32,1.4,x,x_end)
        if centre+rise*q < -240 or x_end-248*p > 235:
            break
        p, x = q, x_end

    near, far = 68/(lens-5*co), 68/(lens+5*co)
    ratio = far/near
    index, taper = (1,0.98) if ratio > 0.955 else (2,0.93) if ratio > 0.90 else (3,0.87)
    half = 204.5*(near+far)/(1+taper)
    cols, rows = (208,24) if index == 3 else (154,15)
    ribbon(index,near,far,half,cols,rows,0,shift*near,shift*far)
    return tiles


def lenses(rows):
    rows.extend(["function gridLenses() as Array<Array<Float>> {", "    return ["])
    for title in (False, True):
        for i in range(101):
            t = i/100
            high, behind, pitch, shift, lean = grid_path(t, title)
            co, si = cos(pitch), sin(pitch)
            data = [t*t*(3-2*t), high, behind, co, si, shift, cos(lean), sin(lean),
                    233-412*si/co, high/(UNIT*co), behind*co+high*si]
            end = '' if title and i == 100 else ','
            rows.append("        ["+', '.join(f"{v:.7f}" for v in data)+"]"+end)
    rows.extend(["    ];", "}", ""])


def export_code(rows, name, frames):
    chunk = 12
    params = 'i as Number, dc as Graphics.Dc, xf as Graphics.AffineTransform, src as Array<Graphics.BufferedBitmap>, opt as {:transform as Graphics.AffineTransform, :filterMode as Graphics.FilterMode}'
    rows += [f'function draw{name}({params}) as Void {{', '    switch (i / '+str(chunk)+') {']
    for idx in range(0, len(frames), chunk):
        if not any(frames[idx:idx+chunk]):
            continue
        rows.append(f'        case {idx//chunk}: grid{name}{idx}(i, dc, xf, src, opt); break;')
    rows += ['    }', '}']
    for idx in range(0, len(frames), chunk):
        if not any(frames[idx:idx+chunk]):
            continue
        rows.extend(['', f'function grid{name}{idx}({params}) as Void {{','    switch (i) {'])
        for i,frame in enumerate(frames[idx:idx+chunk],idx):
            if not frame:
                continue
            rows.append(f'        case {i}:')
            for index,values in frame:
                row = ', '.join(f'{n:.4f}' for n in values)
                rows.append(f'            xf.setMatrix([{row}]); dc.drawBitmap2(0, 0, src[{index}], opt);')
            rows.append('            break;')
        rows += ['    }','}']
    rows.append('')


def build(out):
    out.mkdir(parents=True, exist_ok=True)
    if not bpy.app.background:
        raise RuntimeError("Use Blender in background mode")
    scene, buildings = grid_scene()
    frames, shots = [], []
    for title in (False, True):
        for i in range(101):
            panels, shot = planes(scene, buildings, i/100, title)
            frames.append(panels)
            if not title:
                for field in ("location", "rotation_euler"):
                    scene.camera.keyframe_insert(data_path=field, frame=i+1)
                shots.append(shot)
    rows = ['import Toybox.Graphics;', 'import Toybox.Lang;', '']
    lenses(rows)
    export_code(rows, "Towers", frames)
    export_code(rows, "GridRoad", [deck(i/100, curved) for curved in (False,True) for i in range(101)])
    (out / 'GridCity.mc').write_text('\n'.join(rows))
    print(sum(map(len,frames)), "visible triangles over", len(frames), "views")
    (out/"grid.json").write_text(json.dumps(shots, separators=(",",":"))+"\n")
    scene.frame_set(1)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out/"Grid.blend"), compress=True)


if __name__ == "__main__":
    build(Path(sys.argv[sys.argv.index("--")+1]).resolve())
