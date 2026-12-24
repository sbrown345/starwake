# The Starwake films

The Blender projects, scripts and sound behind Starwake's opening films. Everything here renders without the finished videos.

| Folder | Film |
| --- | --- |
| [pursuit](pursuit/README.md) | **Pursuit**, 16.5 seconds. The film that opens the game |
| [ignition](ignition/README.md) | **Ignition**, 12 seconds. An earlier film, not used in the game. `Ignition.blend` has the seven-shot edit and `Ignition-Chase.blend` one continuous camera |

Each folder holds the packed Blender scene, the scripts that build it (`Source`), the four sound stems and the mix (`Audio`), and the measurements the scripts read (`Proof`).

## Render a film

You need Blender 5.3, Python 3.11 or newer, and FFmpeg with libx264 and zscale. From this folder:

```sh
cd pursuit
python Source/publish.py Pursuit.blend Test.mp4 --draft --frames 590 655   # a quick look
python Source/publish.py Pursuit.blend Pursuit-4K.mp4 --format scope       # the whole film in 4K
python Source/publish.py Pursuit.blend Pursuit-466.mp4                     # the round watch size
```

A whole film needs tens of gigabytes for temporary pictures. `--scratch FOLDER` puts them on another disk. `ignition` works the same way with `Ignition.blend`.

To turn Pursuit into the pictures and sound inside the game, see [Rebuild Pursuit](../demos/starwake/README.md#rebuild-pursuit).
