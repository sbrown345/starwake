# Rebuilding Ignition

Open the packed Blender file to edit a shot. Use the generator to change the track profile, flight paths, machinery or orchestration. Commands below run from the folder above Source. Rebuilding creates **Ignition-rebuilt.blend**. It leaves the original alone. The distributed project has a hand-arranged viewport and timeline zoom.

## Generate the set

Blender 5.3 loads the included base model, texture maps, EXR and four WAV stems. It builds the meshes, materials, animation, lights and separate edits with native Blender data. No add-on is needed.

```sh
blender -b --factory-startup --python-exit-code 1 -P Source/studio.py
```

The entry point loads the files in order. Each part uses the same Blender data and helper functions.

| Part | Adjust here |
| --- | --- |
| Vehicle | vehicle.py, body.py, thrust.py, markings.py |
| Track | circuit.py, cylinder.py, ribbon.py, lining.py |
| City and gate | city.py, daybreak.py, sunrise.cpp |
| Timing and six racing lines | motion.py, race.py |
| Camera paths and focus | edit.py, podium.py |
| Title, circular camera shifts and shutter | titles.py, round.py |
| Audio strips, garage and workspaces | finish.py |

The travel curve uses a 16,384-interval arc length table. Changing the roll radius, duration or ramp also changes the camera and the six launch calculations. The Blender file contains baked transforms. After changing the mathematical path, rebuild and run the flight checks. The assertions assume the supplied track dimensions and shot boundaries.

## Chase camera

Use an existing Blender edit of the circular film as a starting point. The generator builds another packed project with a new camera in scene 01. Choose a fresh name for the new file. The input file stays unchanged.

```sh
blender -b "Ignition.blend" --python-exit-code 1 -P Source/chase.py -- Follow.blend
blender -b Follow.blend --python-exit-code 1 -P Source/check-chase.py -- Checks/Chase
python Source/publish.py Follow.blend Chase.mov --frames 73 432
```

The camera follows a measured distance behind the craft. A separate boom moves it back along the centre axis of the cylinder so the mouth stays in shot. The camera’s roll follows the bank with a slight delay. In chase.py each TRAVEL row gives frame, lateral offset, following distance and lift in metres. Each FRAMING row gives frame, lens in millimetres, three target offsets in metres and camera roll in degrees. Edit the camera child for small trim changes or adjust these tables and regenerate from the original project for a new route.

The check compares the six recorded racing lines with Proof/flight.json, tests the line of sight at half-frame intervals and measures how close the projected chassis comes to the circular edge. It checks the exit rim during the top of the roll. If you change the six paths, update the flight reference from the new seven-shot project before comparing them.

## Video timelines

These projects combine rendered pictures with the four original sound strips. The compact edit uses the three native MP4s. The full-resolution edit takes three square ProRes files in Masters. The moving matte is already in the base film.

```sh
blender -b --factory-startup --app-template Video_Editing --python-exit-code 1 -P Source/cutroom.py -- Edit.blend
blender -b --factory-startup --app-template Video_Editing --python-exit-code 1 -P Source/cutroom.py -- Online.blend --masters
blender -b Edit.blend --python-exit-code 1 -P Source/check-cutroom.py -- Checks/Edit
blender -b Online.blend --python-exit-code 1 -P Source/check-cutroom.py -- Checks/Online
```

To print the larger chase movie, open the online project, enable channel 7 and save a copy as ChaseCut.blend beside Masters. For the open pass, enable 6, disable 7 and save another copy as CircleCut.blend. The following commands produce the two 2160-pixel MP4 files in a fresh output folder.

```sh
python Source/publish.py ChaseCut.blend Film/Ignition-Chase-2160.mp4 --timeline --format round
python Source/publish.py CircleCut.blend Film/Ignition-Full-circle-2160.mp4 --timeline --format round
```

Keep the video folders with the projects. The checks exercise both sides of every cut, the two alternative picture layers and the unmodified stereo mix. Each timeline contains links to the movies. Blending and trimming use Blender’s sequencer, so the 3D scenes remain separate from editorial changes.

## Optional Python dependencies

Opening the project and exporting an edit with publish.py work without external Python packages. The optional tools for generating media and running checks were tested with NumPy 2.5.5, SciPy 1.18.1, Pillow 13.0.0, SoundFile 0.14.0 and OpenEXR 3.5.5. Install the packages you need in a separate Python environment. The Blender scripts use Blender’s own Python.

## Optional generated inputs

These commands replace the corresponding source files. Work in a copy if you want to keep local edits. The original sunrise is already included as a 6144 × 3072 linear EXR.

```sh
python Source/lining.py
python Source/score.py
g++ -std=c++17 -O3 -ffast-math -march=native -fopenmp Source/sunrise.cpp -o sunrise
./sunrise 6144 | python Source/sunrise.py 6144
```

The lining generator requires rsvg-convert. The score and audio checks use NumPy, SciPy and SoundFile. The sunrise writer uses NumPy and OpenEXR. The four stereo stems are processed through the same gain envelope before 24-bit quantisation. Summing them at unity reproduces Audio/Ignition.wav exactly. Regenerate the Blender project after changing an input, or replace the corresponding packed sound or texture in both scenes.

## Render frames and encode

Use publish.py from the [studio guide](../README.md) to print a saved Blender edit with its updated mix. To keep the source frames for a longer session, render to an empty folder. All frame numbers are inclusive. Work on a copy. The low-level encode and archive commands replace files of the same name. A basic watch archive has the main edit only. The optional inserts are covered below. The publish command requires a new filename, so move Film/Ignition-Full-circle.mp4 aside before reprinting it.

```sh
blender -b Ignition-rebuilt.blend --python-exit-code 1 -P Source/render.py -- Round 2160x2160 80 1:576
blender -b Ignition-rebuilt.blend --python-exit-code 1 -P Source/render.py -- Scope 3840x2160 80 1:576
python Source/reel.py native Round Pixels
python Source/reel.py encode Pixels watch
python Source/reel.py archive Pixels
python Source/reel.py encode Round round
python Source/reel.py encode Round round --mov
python Source/reel.py encode Scope scope
python Source/reel.py encode Scope scope --mov
python Source/publish.py Ignition-rebuilt.blend Film/Ignition-Full-circle.mp4 --open
python Source/screening.py Film/Ignition-Full-circle.mp4 Pixels/0510.png Film/Watch.html
```

reel.py uses the supplied **Audio/Ignition.wav**. It writes to Film, Masters and Watch. render.py chooses the scene from the aspect ratio. It renders with OptiX when available and falls back to CPU. Use `466x466 8 1 124 331 407 510` instead of the size, sample count and range for a quick camera check.

Set `OPEN_GATE=1` to keep the circle fully open. Set `FULL_FRAME=1` to bypass the entire bezel. Set `RESUME=1` to skip existing frames only when the render settings and scene match. The renderer checks the dimensions, bit depth and PNG end marker before accepting a frame. It renames each image into place after Blender finishes writing it. If the drive runs out of space, free room and resume the same sequence with RESUME=1.

### Make the alternative views

The source kit includes both alternate movies. For new edits, re-render just the changed ranges. Take the other frames from the full RGB sequence. Each directory here contains native frames 0001.png through 0576.png. Open and Pursuit start as independent copies of Pixels, with the inserts written directly over them.

```sh
cp -R Pixels Open
cp -R Pixels Pursuit
OPEN_GATE=1 blender -b Ignition-rebuilt.blend --python-exit-code 1 -P Source/render.py -- Pass 2160x2160 80 201:295
blender -b Follow.blend --python-exit-code 1 -P Source/render.py -- Chase 2160x2160 80 73:432
python Source/reel.py insert Pass full-circle
python Source/reel.py insert Chase chase
python Source/reel.py native Pass Open --first 201 --last 295
python Source/reel.py native Chase Pursuit --first 73 --last 432
python Source/reel.py encode Open watch --view full-circle
python Source/reel.py encode Pursuit watch --view chase
python Source/reel.py archive Pixels --full-circle Open --chase Pursuit
python Source/screening.py Open Pixels/0510.png Film/Watch.html --chase Pursuit
python Source/check-screening.py
```

The HTML player keeps the two 466-pixel images next to one another in a single 932 × 466 stream. It shows one half at a time and uses one audio clock. The moving aperture comes from Blender’s mask values in shutter.json. If you change the shutter, run `blender -b MyEdit.blend --python-exit-code 1 -P Source/shutter.py` first. For a direct rebuild from the two full-circle movies, run `python Source/screening.py Film/Ignition-Full-circle.mp4 Watch/Player/resources/drawables/Poster.png Film/Watch.html --chase Film/Ignition-Chase.mp4`. The first movie supplies the mix.

Run `python Source/flightboard.py` to build the interactive flight study from Proof/flight.json and the two-camera Film/Watch.html. Use `--single` to build it with just Film/Ignition-Full-circle.mp4. The graph estimates velocity by differencing Blender positions at 48 fps. The final frame uses a backward difference.

The watch image uses a linear-light Spline36 reduction followed by error-diffusion dithering to sRGB. Archive frames use RGB8. The MP4s use AVC High and stereo AAC. The 4444 editing files start from RGB16 frames with a 10-bit 4:4:4 conversion and PCM audio. FFmpeg 9.1 was used for the supplied films.

## Verify

```sh
blender -b Ignition-rebuilt.blend --python-exit-code 1 -P Source/check-project.py -- Checks
blender -b Ignition-rebuilt.blend --python-exit-code 1 -P Source/check-flight.py -- Checks
python Source/check-film.py --frames Pixels --output Checks/film.json
```

The project check reopens both edits, finds the packed data, verifies camera cuts and produces two audio mixdowns. The flight check tests the joined deck, checks convex vehicle envelopes against static structures and one another, and fits a parabola to every airborne vehicle. The default film check requires the three main MP4 files, two ProRes files and the RGB archive under Watch. Put the separate downloads in the matching folders. It decodes every frame, checks timestamps, audio alignment and stem recombination, and verifies every entry in the watch ZIP. Use `--cuts watch` to check only the native movie and the RGB archive. Add `--full-circle Open --chase Pursuit --inserts full-circle chase` to verify the two replacement ranges, alternate movies and ProRes inserts. Add `--round-views` to check the two 2160-pixel alternates. This compares every frame after area reduction to the matching native edit. The screening check decodes both panels of the HTML player, compares every frame against its MP4 and verifies that all three versions have the same decoded audio.

The desktop playback check takes an isolated, lossless 466 × 466 recording of the Garmin simulator with the poster before and after the film. It matches the inner disk of each changed image to the nearest original frame after a 56 × 56 area reduction. Repeated display refreshes are excluded. The result measures the recorded desktop window. Only a real watch can establish hardware speed.

```sh
python Source/check-capture.py Capture.mkv Pixels Checks/desktop.json
```
