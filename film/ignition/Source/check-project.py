import json
import sys
from pathlib import Path

import bpy

target = Path(sys.argv[sys.argv.index("--") + 1])
target.mkdir(exist_ok=True, parents=True)
D = bpy.data
report = {
    "objects": len(D.objects),
    "materials": len(D.materials),
    "actions": len(D.actions),
    "images": [],
    "sounds": [],
    "edits": [],
}
for asset in tuple(D.sounds) + tuple(im for im in D.images if im.source == "FILE"):
    assert not asset.library and asset.packed_file and asset.filepath.startswith("//"), asset.name
    report["sounds" if isinstance(asset, bpy.types.Sound) else "images"].append(
        [asset.name, asset.filepath, asset.packed_file.size]
    )
assert len(report["sounds"]) == 4 and len(report["images"]) == 3
assert len(D.libraries) == 0, list(D.libraries)
assert bpy.context.scene.name.startswith("01")
bpy.ops.file.report_missing_files()
for scene in sorted(D.scenes, key=lambda s: s.name):
    bpy.context.window.scene = scene
    if scene.name.startswith("03"):
        assert (
            scene.frame_end == 384
            and scene.camera
            and any(g.name.startswith("SW–07") for g in scene.collection.children)
        )
        report["garage"] = scene.name
        continue
    assert scene.frame_start == 1 and scene.frame_end == 576 and scene.render.fps == 48
    cuts = {m.frame: m.camera for m in scene.timeline_markers if m.camera}
    expected = [1, 73, 433] if "Chase" in scene.name else [1, 73, 163, 217, 289, 379, 433]
    assert sorted(cuts) == expected, cuts
    seq = scene.sequence_editor
    for strip in seq.strips:
        assert strip.type == "SOUND" and strip.content_start == 1 and strip.content_end == 577
        assert not strip.mute and strip.volume == 1.0
    assert len(seq.strips) == 4
    shot = {}
    for f in sorted(cuts):
        scene.frame_set(f)
        assert scene.camera == cuts[f]
        shot[f] = scene.camera.name
    scene.frame_set(1)
    outfile = target / (scene.name[:2] + ".wav")
    status = bpy.ops.sound.mixdown(
        filepath=str(outfile),
        check_existing=False,
        container="WAV",
        codec="PCM",
        format="F32",
        mixrate=48000,
        accuracy=1024,
        channels="STEREO",
    )
    assert status == {"FINISHED"}
    report["edits"].append(
        dict(
            name=scene.name,
            cameras=shot,
            size=[scene.render.resolution_x, scene.render.resolution_y],
            stems=[s.name for s in seq.strips],
        )
    )
print("PACKED", report["images"], report["sounds"])
print("SCENES", [(s.name, len(s.objects)) for s in D.scenes])
(target / "scene.json").write_text(json.dumps(report, indent=2, ensure_ascii=False))
