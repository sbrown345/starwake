# Pursuit production notes

Start in a copy of the studio folder. Run the following commands from the folder containing Pursuit.blend. The delivered renders, source images and sound stems are complete.

## Print a Blender edit

The project was built in Blender 5.3.0. The export helper uses Blender, Python and FFmpeg with libx264, prores_ks and zscale. Set the BLENDER environment variable if Blender is outside the command search path. The scripts select OptiX where available and have a CPU path.

```sh
python Source/publish.py Pursuit.blend Test.mp4 --draft --frames 590 655
python Source/publish.py Pursuit.blend Watch.mp4
python Source/publish.py Pursuit.blend Large.mov --format round
python Source/publish.py Pursuit.blend Cinema.mp4 --format scope
python Source/publish.py Pursuit.blend Open.mov --format open
python Source/publish.py Pursuit-Edit.blend Remix.mp4 --timeline
```

Choose a new output filename. The helper reads the mix from the saved Blender project. It selects frames inclusively and takes the corresponding 1,000 audio samples per frame. A normal watch export uses the 2160-pixel round scene and downsamples in linear light. Add **--square** to keep the picture outside the circle. The production process below uses an even larger common render for both display sizes.

Set **--scratch /path/to/drive** for temporary images. Allow approximately 23 GB for a complete 2160 render or 48 GB for the open master, plus the movie. A draft or short range takes much less space. The files in the project stay unchanged.

## Camera and action

| Change | Source |
| --- | --- |
| Opening, camera positions, field of view and timing | camera.py |
| Tube radius, speed, distance lookup, ramp, jump and suspension | motion.py |
| Lane changes, overtake, body attitude and five rival paths | race.py |
| Twin jet flare, luminous lane inlays and suspended droplets | afterburn.py |
| Paint, cockpit, rotor assemblies, lights and exhaust | markings.py, vehicle.py, body.py, thrust.py |
| Launch hangar, road, cylinder and flush inlays | circuit.py, cylinder.py, ribbon.py, lining.py |
| City, aerial gate, landing deck and finish gallery | city.py, daybreak.py, sunrise.cpp |
| Type, two framings and dissolve | titles.py, optics.py |
| Garage, workspaces, mix and packed files | finish.py |

In camera.py each STATIONS row contains the frame, sideways offset, trailing distance, height, three aim offsets and focal length. Distances use metres and focal lengths use millimetres. filmPose smooths the stations across adjacent frames. The camera follows a point on SW–07 while turning with the cylinder. The horizon lags the bank slightly so the car can lean within the frame.

The six drivers share a longitudinal travel control. The tube path uses a 16,384-step arc-length lookup. The jump solver locates the instant each pilot leaves the ramp between frame samples. It carries the launch velocity through the free arc, then matches height, descent speed and acceleration at the start of the suspension movement. The feel of the touchdown depends on lead, hold and the subsequent rebound in Flight.height.

### Tune the overtake

The charge runs from frame 178 to 214. In motion.py, CRUISE sets the pack speed in metres per second. PUNCH and RUN_IN set the acceleration and return intervals. The solver integrates the thrust, then solves for peak speed to hit the same point at frame 254. Each driver in race.py falls back by a different distance. The gap determines when their acceleration starts. The camera uses the same timing for its lens and shutter.

In the packed scene, search for **Plasma stream** to edit the exhausts on SW–07. Their Y Delta Scale curves set the extra flame length. The **Reheat** node in each SW–07 exhaust material controls brightness. The **pressure glow** lights carry the colour onto the road. The other five craft retain independent materials. Hide **induction lights** or **Drift** from renders to remove the light inlays or the suspended spray.

After measuring a rebuilt edit, run `python Source/overtake.py` for the speed, projected entrance diameter and passes. The check expects the supplied timing. Supply `--before Previous.mp4 --film New.mp4` to rebuild the short comparison. Both inputs should be full-length 466-pixel movies with the same start frame. The earlier take's motion trace is in Proof/Coast and the new trace is in Proof.

## Rebuild the set

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P Source/studio.py
blender -b Pursuit-rebuilt.blend --python-exit-code 1 -P Source/check-project.py -- Checks/Scene
blender -b Pursuit-rebuilt.blend --python-exit-code 1 -P Source/compare.py -- Checks/Camera Proof/Original/measure.json
blender -b Pursuit-rebuilt.blend --python-exit-code 1 -P Source/check-flight.py -- Checks/Flight
```

The generator saves **Pursuit-rebuilt.blend**. Set PURSUIT_OUT to a fresh path to keep several versions. studio.py loads the construction scripts into one Blender namespace in order. The original racer mesh in SW07.blend comes from Starwake. Its [MIT notice](Starwake-LICENSE) is included.

check-flight.py measures hull clearances, centre visibility, track continuity and the gravity fit at whole frames. The collision and visibility passes also sample between frames. The camera check evaluates both aim and roll from the camera transform. With the original measurements supplied it checks the improvement over that chase. Adjust those artistic expectations when deliberately designing a different shot.

## Change the music

The score runs for eleven bars at 160 BPM. The four stereo stems in Audio start together. The turbine pitch follows the measured straight-line velocity during the surge. The synth uses the rival positions, camera bank and propagation delay for the pass-by effects. The short sound events and chord changes are timed directly in score.py.

To rebuild the score after a change of line, update Proof with the new measurements and then rebuild the set to pack the new sounds. Do this in a copy since the following commands replace the exported measurements and WAVs.

```sh
blender -b Pursuit-rebuilt.blend --python-exit-code 1 -P Source/check-flight.py -- Proof
blender -b Pursuit-rebuilt.blend --python-exit-code 1 -P Source/compare.py -- Proof
python Source/score.py
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P Source/studio.py
```

The external Python environment for audio and delivery tests used NumPy 2.5.5, SciPy 1.18.1 and SoundFile 0.14.0. The original score is deterministic in that environment. For a manual remix, edit the packed strips and use publish.py.

## Rebuild the optional art

The README banner is separate cover art generated with ImageGen from the film’s title, garage, roll and boost frames. [Original PNG](Header.png) · [Art brief and references](Header-prompt.txt) · [WebP](../../../art/starwake.webp). The 2172 × 724 WebP was exported at quality 96 with no cropping.

The two PNG inlays and the 6144 × 3072 sunrise are already present. Regenerating the inlays uses rsvg-convert. The sunrise generator uses C++17 with OpenMP and the Python writer uses NumPy and OpenEXR.

```sh
python Source/lining.py
g++ -std=c++17 -O3 -ffast-math -march=native -fopenmp Source/sunrise.cpp -o sunrise
./sunrise 6144 | python Source/sunrise.py 6144
```

## Print both framings in one pass

The 53.5 mm wide sensor and 36 mm round sensor share the same camera position, focus and lens curves. A 3840 × 2584 open image covers both fields of view. The 4K frame takes the central 2160 rows. The watch uses the middle 2584 square, a circular matte and one linear-light reduction to 466. The large round print uses a separate 2160 reduction from the same source.

The following commands use the stereo mix in Audio/Pursuit.wav. The full frame sequence can require 48 GB of scratch space before compression. RESUME=1 skips complete frames of the requested size. Choose a different scratch folder after changing the camera, scene or sampling settings.

```sh
RESUME=1 blender -b Pursuit.blend --python-exit-code 1 -P Source/render.py -- Open 3840x2584 112 1:792
python Source/press.py Open Intermediate watch round scope master open
```

For less temporary space, print in groups. Repeat these two commands for the remaining ranges 133–264, 265–396, 397–528, 529–660 and 661–792. Use a matching range in both commands. Once a group is verified, the intermediate movies and watch PNGs in Intermediate are sufficient for assembly. Preserve that folder.

```sh
RESUME=1 blender -b Pursuit.blend --python-exit-code 1 -P Source/render.py -- Open 3840x2584 112 1:132
python Source/press.py Open Intermediate watch round scope master open --frames 1 132
```

After all groups have been printed, assemble the movies and add a continuous mix.

```sh
python Source/press.py Open Intermediate watch round scope master open --assemble
python Source/check-film.py --raw Intermediate/pixels
python Source/screening.py Film/Pursuit-466.mp4 Intermediate/pixels/0001.png Film/Watch.html
python Source/check-screening.py --poster Intermediate/pixels/0001.png
```

## Prepare a watch build

Use the watch guide for the SDK animation, full-colour frame bank and mono mix. The animation encoder keeps a fixed 8 × 8 ordered dither in smooth areas. It eases off near edges and near black to keep the lettering and final fade clean. The uncompressed images and the viewing films are independent of this palette treatment.

## Rebuild a video timeline

Run either command with the corresponding movie in Film or Masters. Keep the resulting .blend beside those folders. The 466 timeline reads only the watch film. The online timeline uses the 3840 × 2584 master behind Source/Bezel.png. To change the mask, edit Bezel.svg and regenerate the PNG with rsvg-convert.

```sh
blender -b --factory-startup --app-template Video_Editing --python-exit-code 1 -P Source/cutroom.py -- Edit.blend
blender -b --factory-startup --app-template Video_Editing --python-exit-code 1 -P Source/cutroom.py -- Online.blend --masters
blender -b Edit.blend --python-exit-code 1 -P Source/check-cutroom.py -- Checks/Edit
```

The timeline check compares the image at every cue to the source video inside the intended crop and the entire stereo mix to Pursuit.wav. To remake the optional silent camera comparison, pass the original chase MP4, the new watch movie and the desired HTML path to comparison.py.
