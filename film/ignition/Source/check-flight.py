import json
import math
import sys
from itertools import combinations
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

scene = bpy.context.scene
root = Path(sys.argv[sys.argv.index("--") + 1])
pilots = [
    a
    for a in scene.objects
    if a.type == "EMPTY" and a.instance_collection and a.parent and "Velocity" in a.parent.name
]
pilots.sort(key=lambda o: o.name)


def envelope(c):
    allpts = []
    for ob in c.all_objects:
        if ob.type != "MESH" or "Exhaust" in ob.name or ob.parent or ob.hide_render:
            continue
        p = np.empty((len(ob.data.vertices), 3), dtype=np.float32)
        ob.data.vertices.foreach_get("co", p.ravel())
        if not len(p):
            continue
        x = np.array(ob.matrix_basis)
        allpts.append(p @ x[:3, :3].T + x[:3, 3])
    p = np.vstack(allpts)
    dirs = np.array(
        [
            (math.cos(t) * math.sin(a), math.sin(t) * math.sin(a), math.cos(a))
            for a in np.linspace(0, math.pi, 23)
            for t in np.linspace(0, math.tau, 39)
        ]
    )
    sel = np.unique(np.argmax(p @ dirs.T, axis=0))
    bm = bmesh.new()
    for pos in p[sel]:
        bm.verts.new(pos)
    bmesh.ops.convex_hull(bm, input=list(bm.verts))
    bm.verts.index_update()
    hull = np.array([list(b.co) for b in bm.verts])
    faces = [tuple(a.index for a in f.verts) for f in bm.faces]
    bm.free()
    return hull, faces


scene.frame_set(1)
models = {o.name: envelope(o.instance_collection) for o in pilots}
print("HULL", [(k, len(v[0])) for k, v in models.items()], flush=True)
gaps = {}
contacts = []
floors = {}
traffic = []
deck = next(o for o in scene.objects if o.name.startswith("Orbit    /    continuous"))


def staticMesh():
    track = next(c for c in scene.collection.children if c.name.startswith("01    Track"))
    pieces = [
        o
        for c in track.children
        if not c.name.startswith("07   Eos")
        for o in c.all_objects
        if o.type == "MESH" and not o.hide_render
    ]
    tris = []
    vertices = []
    n = 0
    names = []
    indices = []
    for o in pieces:
        mesh = o.data
        xyz = np.empty((len(mesh.vertices), 3), np.float32)
        mesh.vertices.foreach_get("co", xyz.ravel())
        xform = np.array(o.matrix_world)
        xyz = xyz @ xform[:3, :3].T + xform[:3, 3]
        if xyz.shape[0] == 0 or xyz[:, 1].min() > 634:
            continue
        tri = np.empty((len(mesh.loop_triangles), 3), np.int32)
        mesh.loop_triangles.foreach_get("vertices", tri.ravel())
        tris.append(tri + n)
        vertices.append(xyz)
        n += len(xyz)
        names.append(o.name)
        indices.extend([len(names) - 1] * len(tri))
    return BVHTree.FromPolygons(np.vstack(vertices), np.vstack(tris), all_triangles=True), names, indices


fixed, staticNames, indices = staticMesh()
print("STRUCTURES", len(staticNames), len(indices), flush=True)
heading = []
structures = []
cameraSpace = {}
samples = 0
bm = bmesh.new()
bm.from_mesh(deck.data)
vertices = np.array([v.co[:] for v in bm.verts])
span = vertices[(vertices[:, 1] >= 312) & (vertices[:, 1] <= 488)]
radial = np.abs(np.hypot(span[:, 0], 17 - span[:, 2]) - 17)
allVerts = set(bm.verts)
frontier = [allVerts.pop()]
while frontier:
    v = frontier.pop()
    for e in v.link_edges:
        w = e.other_vert(v)
        if w in allVerts:
            allVerts.remove(w)
            frontier.append(w)
lost = len(allVerts)

bmesh.ops.triangulate(bm, faces=list(bm.faces))
ribbons = BVHTree.FromBMesh(bm)
openEdges = sum(1 for edge in bm.edges if len(edge.link_faces) != 2)
badEdges = sum(1 for edge in bm.edges if len(edge.link_faces) > 2)
bm.free()
print("TRACK", openEdges, badEdges)


def height(q):
    if q[1] < 280:
        return q[2] - 0.002
    if q[1] > 523:
        return float("inf")
    p = Vector(q)
    h, n, ix, d = ribbons.find_nearest(p)
    return (p - h).dot(n)


def min_for(key, gap, frame, t):
    if key not in t or t[key][0] > gap:
        t[key] = [round(float(gap), 5), frame]


for k in range(2, 866):
    f = k / 2
    if k % 2 and f < 136:
        continue
    scene.frame_set(int(f), subframe=f % 1)
    samples += 1
    pts = {}
    for a in pilots:
        name = a.name
        mat = np.array(a.matrix_world)
        p = models[name][0] @ mat[:3, :3].T + mat[:3, 3]
        pts[name] = p
        hull = BVHTree.FromPolygons(p, models[name][1])
        touch = hull.overlap(fixed)
        if touch:
            structures.append([name, f, sorted({staticNames[indices[t[1]]] for t in touch})])
        if name.startswith("07") and not k % 2:
            heading.append(mat[:3, 1] / np.linalg.norm(mat[:3, 1]))
        if f > 162:
            _, _, _, dist = hull.find_nearest(scene.camera.matrix_world.translation)
            min_for(name, dist, f, cameraSpace)
        x, y, z = p.T
        if y.min() <= 523 and y.max() >= 280:
            gap = min(map(height, p))
            if math.isfinite(gap):
                min_for(name + " bore", gap, f, floors)
        elif y.max() < 280:
            min_for(name + " road", z.min() - 0.002, f, floors)
    cam = scene.camera
    if f > 162 and f <= 432:
        min_for("Camera", height(cam.matrix_world.translation), f, floors)
        _, _, ti, dist = fixed.find_nearest(cam.matrix_world.translation)
        min_for("Course", dist, f, cameraSpace)
    for a, b in combinations(pts.keys(), 2):
        ap = pts[a]
        bp = pts[b]
        d = np.maximum(ap.min(axis=0) - bp.max(axis=0), bp.min(axis=0) - ap.max(axis=0))
        distance = np.linalg.norm(np.maximum(d, 0))
        min_for(a + " × " + b, distance, f, gaps)
        if d.max() > 0.003:
            continue
        at = BVHTree.FromPolygons(ap, models[a][1])
        bt = BVHTree.FromPolygons(bp, models[b][1])
        if at.overlap(bt):
            contacts.append((a, b, f))
    if k % 2 == 0:
        cam = scene.camera
        traffic.append(
            [
                int(f),
                cam.name,
                [round(float(v), 4) for v in cam.matrix_world.translation],
                [[round(float(v), 4) for v in a.matrix_world.translation] for a in pilots],
            ]
        )
positions = np.array([row[3] for row in traffic])


def parabola(xyz):
    first = int(np.argmax(xyz[:, 1] >= 523))
    assert first > 0 and len(xyz) - first > 12
    t = np.arange(len(xyz) - first) / 48.0
    fit = np.array([np.polyfit(t, col, 2) for col in xyz[first:].T])
    residual = xyz[first:] - np.array([np.polyval(row, t) for row in fit]).T
    accel = 2 * fit[:, 0]
    assert np.max(np.abs(accel - [0, 0, -9.81])) < 0.004, accel
    assert np.max(np.abs(residual)) < 0.00015
    return dict(
        firstFrame=first + 1,
        velocityMS=fit[:, 1].round(5).tolist(),
        accelerationMS2=accel.round(5).tolist(),
        maxFitErrorMM=round(float(abs(residual).max() * 1000), 4),
    )


ballistics = {a.name: parabola(positions[:, i]) for i, a in enumerate(pilots)}
hero = positions[:, next(i for i, a in enumerate(pilots) if a.name.startswith("07"))]
v = hero[2:] - hero[:-2]
speed = np.linalg.norm(v, axis=1) * 24
forward = np.array(heading)[1:-1]
alignment = np.sum(forward * v, axis=1) / np.maximum(1.0e-6, speed / 24)
errors = np.degrees(np.arccos(np.clip(alignment, -1, 1)))[152:]
actual = speed[302:353]
print("ATTITUDE", round(float(max(errors)), 3), "deg   ROLL", float(min(actual)), float(max(actual)))
print("OBSTACLES", len(structures), structures[:5], flush=True)
print("DOLLY", cameraSpace, flush=True)
stats = dict(
    structureMeshes=len(staticNames),
    staticTriangles=len(indices),
    surfaceTriangles=len(deck.data.polygons) * 2,
    deckUnconnectedVertices=lost,
    radiusErrorMM=round(float(radial.max()) * 1000, 6),
    rollSpeedMS=[round(float(min(actual)), 4), round(float(max(actual)), 4)],
    maximumNoseErrorDeg=round(float(max(errors)), 3),
    samples=samples,
    ballistics=ballistics,
    camera=cameraSpace,
    structureContacts=structures,
)
data = dict(
    boundaryEdges=openEdges,
    nonManifoldInterior=badEdges,
    craft=[a.name for a in pilots],
    contacts=contacts,
    clearance=floors,
    separation=gaps,
    motion=traffic,
    checks=stats,
)
root.mkdir(exist_ok=True, parents=True)
(root / "flight.json").write_text(json.dumps(data, indent=1))
print("CONTACTS", len(contacts), contacts[:5], flush=True)
print("CLEARANCES", floors, flush=True)
assert len(pilots) == 6 and not contacts and not structures
assert not badEdges and not lost and radial.max() < 0.00001
assert min(v[0] for v in floors.values()) > 0
assert max(errors) < 5 and max(actual) - min(actual) < 2
