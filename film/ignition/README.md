# Starwake Grand Prix · Ignition

> The finished videos, the ProRes masters, the video timelines, the comparison pages and the files for the watch aren't in this repository. Where this page names one, make it with the commands in [Source](Source/README.md). [What's here](../README.md).

A 12-second opening film for a round display. Six hovercraft leave the grid at dawn, fight for the inside of the tube and jump clear of the city. All seven shots are animated 3D scenes. The sound is an original score with separate mechanical and air effects.

## Play the film

Open Watch to play the film with sound. The controls switch camera and crop on the same frame without interrupting the music. Jump to **Roll** and compare **Full circle** with **Chase cam**. Try **Letterbox the pass** at the overtake. The HTML file works offline.

Click the picture to play or pause. With the picture focused, press Space to play, use the left and right arrows to step by one frame and press 1, 2 or 3 to change view. The **1×** button switches between normal and half speed.

| Movie | Framing |
| --- | --- |
| Film/Ignition-466.mp4 | Native 466 × 466. The lens closes briefly to a wide strip for the overtake and opens into the roll. |
| Film/Ignition-Full-circle.mp4 | Native 466 × 466 with the complete circle visible for all 12 seconds. |
| Film/Ignition-Chase.mp4 | Native 466 × 466. One camera follows SW–07 all the way from the starting lights through the roll to the jump. |
| Film/Ignition-Round.mp4 | 2160 × 2160 circular cut with the brief letterbox effect. |
| Film/Ignition-Full-circle-2160.mp4 | 2160 × 2160 cinematic edit with the full circle visible throughout. |
| Film/Ignition-Chase-2160.mp4 | 2160 × 2160 with the continuous tracking shot. |
| Film/Ignition-4K.mp4 | 3840 × 2160 with its own camera framing for a widescreen display. |

Each movie contains 576 frames at 48 fps with a stereo 48 kHz mix. The display-sized images come from a 2160-pixel Cycles render, filtered once in linear light. The RGB archive preserves every one of those 466 × 466 pixels without JPEG or video compression. It includes the mix, timings and two sets of replacement frames. The full circle uses 95 replacements and the chase uses 360.

The two alternate 2160-pixel cuts were printed from the Blender video timeline. The ProRes 4444 footage in **Masters** carries uncompressed 24-bit stereo with sRGB transfer and BT.709 primaries. The RGB pack, large-screen movies and ProRes media are separate downloads from the studio kit. Read Watch/README.md for the optional standalone Garmin player.

## Change the edit without rendering the 3D scene

Open **Ignition-Edit.blend** in Blender 5.3. Keep it beside Film. This project loads the 466-pixel movies and has all four stereo stems packed. Press Shift + Left to rewind, then Space to play.

- Channel 5 contains the seven original shots. Leave it enabled.
- Enable **Full circle** on channel 6 for the uncropped pass.
- Enable **Chase** on channel 7 to follow SW–07 continuously from the grid to the jump. The highest active video channel takes priority.
- The checkboxes on the left control whole channels. Select a sound strip and press N to adjust its level. Press Home with the pointer over the timeline to fit the whole edit.

The full-resolution timeline and its ProRes files are separate from the studio kit. Place **Ignition-Online.blend** in the project root, beside the **Masters** folder. Put the following three movies inside Masters. You can also [generate the online project from the media](Source/README.md#video-timelines).

| ProRes file | First frame | Last frame | Source timecode |
| --- | --- | --- | --- |
| Ignition-Round.mov | 1 | 576 | 01:00:00:00 |
| Ignition-Pass.mov | 201 | 295 | 01:00:04:08 |
| Ignition-Run.mov | 73 | 432 | 01:00:01:24 |

The 3840 × 2160 widescreen master, Ignition-4K.mov, has its own framing and runs from 01:00:00:00. Use it directly in a widescreen edit.

## Edit the 3D scene in Blender

Open **Ignition.blend** in Blender 5.3 for the seven-shot edit. **Ignition-Chase.blend** is a separate copy for working on the continuous camera. The textures and four sounds are packed. The file works on its own with scripting disabled. Save a copy before editing.

- **Layout** opens on the launch at frame 124. Shift + Left jumps to the beginning. Space previews the animation with sound. F12 renders the active camera with the lens treatment, reflections, motion blur and matte.
- Choose **01 Round**, **02 Scope** or **03 Garage** in the scene selector. The two film scenes share the world, vehicle animations and camera movements. The garage has the editable SW–07 model under studio lights and an eight-second orbit. Changes to that master assembly flow into the film.
- **Animation** shows the audio strips. Pick the intended scene in the sequencer, select a strip, press N and adjust its volume. Press H to mute the selected strip or Alt + H to restore it. The four stems align at frame 1. Each picture frame corresponds to 1,000 audio samples per channel.
- **Scripting** contains the embedded Start here guide. Camera markers select all seven shots. The circular scene has its own lens and shift curves in Reframes. Adjust the Shutter mask in the compositor to change the overtake crop.

| Frames | Action | Where to look |
| --- | --- | --- |
| 1–72 | Ignition | The drive vanes spin up and the two chambers ignite. |
| 73–162 | Release | Lights change at frame 109. The camera pulls back from the grid. |
| 163–216 | Cloudway | Six racers cross the elevated span. |
| 217–288 | Slipstream | Low pass alongside Jade. The matte is narrowest at frames 239–267. |
| 289–378 | Inversion | The camera follows the bank of SW–07 through one complete revolution. |
| 379–432 | Daybreak | Liftoff falls between frames 391 and 392. The camera moves behind the craft. |
| 433–576 | Starwake | Headlight detail gives way to the rotating podium and the title. |

### Chase camera

In **Ignition-Chase.blend** the round scene uses three shots. The opening turbine and final title are identical to the seven-shot edit. From frames 73 through 432 the camera follows the six original paths without a cut. Open **09 Chase** in the Outliner. Select **Dolly** to work on the path, or offset its camera child to change the composition. The full circle stays open. The widescreen scene keeps the original seven shots.

The two Blender files are independent. To transfer a change such as a paint adjustment or a revised banking line from the main project to the follow camera, [generate a new chase copy](Source/README.md#chase-camera) from your edit.

## Render your edit

Ctrl + F12 in either timeline makes a quick copy under Renders. For an exact cut with 1,000 samples per frame, use the export helper. Blender’s standard movie export pads some audio to block boundaries. The helper trims the mix to the picture and writes 24-bit audio to MOV.

The optional export helper needs Python 3.11+, Blender 5.3 and FFmpeg with zscale, libx264 and prores_ks. It mixes the strips in the saved Blender file. It refuses to overwrite an existing movie. Run from this folder with your copy named MyEdit.blend.

```sh
python Source/publish.py Ignition-Edit.blend MyCut.mp4 --timeline
python Source/publish.py Ignition-Online.blend MyCut.mov --timeline --format round
python Source/publish.py MyEdit.blend Takeoff.mp4 --draft --frames 379 432
python Source/publish.py MyEdit.blend Watch.mp4
python Source/publish.py MyEdit.blend Full-circle.mp4 --open
python Source/publish.py MyEdit.blend Round.mov --format round
python Source/publish.py MyEdit.blend Desktop.mp4 --format scope
```

Choose MP4 for playback or MOV for ProRes. The draft uses eight samples. Final rendering uses up to 80 adaptive samples with denoising. A watch export of the 3D scene renders at 2160 square before reduction. A timeline export uses the size of its sources. Use `--scratch /path/to/disk` if the default temporary folder lacks space. Allow about 17 GB for a complete square pass or 30 GB for widescreen, plus the output file. The scratch sequence is removed on exit. The helper expects frames 1–576 at 48 fps. Use the direct Blender workflow if you change the duration or frame rate.

## Motion and track

Open the flight study to compare the rendered film with six sampled racing lines. Choose **Full run** to follow all 360 race frames in one pass, or loop one part. Select **Roll** and drag across the graph to see how speed around the wall contributes to the total. The solid line shows the speed along the 3D path. The dashed line shows its component along the tunnel axis. **Jump** shows the arc through the gate. The camera buttons change the view at the current frame. This review tool starts at half speed with the sound muted.

In Flight / Grid, the Velocity parent carries the pack along +Y in metres. The six child transforms carry lane, bank and pitch. The helix uses distance along its actual three-dimensional path to set speed. The camera follows with a smaller secondary roll. The racing surface is a single joined mesh. Light strips and lane markings are textures under the clearcoat.

Every racer leaves the end of the ramp with its own horizontal velocity and the vertical component set by the launch grade. In free flight each follows a parabola under 9.81 m/s². The film cuts away before landing. The hover drive, start acceleration and wall adhesion are science fiction.

[Flight checks](Proof/flight.json) contain sampled positions from Blender, estimated hull clearances and the fitted airborne trajectories. The checks use convex envelopes of the chassis and track meshes. They exclude exhaust plumes. The [chase camera check](Proof/Chase/tracking.json) tests the sightline from the camera to SW–07, the clearance to the circular edge and the visibility of the exit during inversion. [Scene inventory](Proof/scene.json) lists the packed assets and camera cuts. [Source notes](Source/README.md) cover rebuilding the scene and running the checks.

The SW–07 base mesh is from Simon's Starwake project. Its MIT notice is in [Source/Starwake-LICENSE](Source/Starwake-LICENSE). The city, stage, course, lighting, shot animation, title treatment and score were made for this intro. No game project changes are required.
