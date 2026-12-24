![Starwake Grand Prix. The SW-07 races out of a tunnel towards the city at sunset.](art/starwake.webp)

# Starwake Grand Prix

A touch-steered hover racer for the Garmin fēnix 9 Pro 51 mm. Pick a racing line, flick into a drift and countersteer to earn boost. Race five rivals from the chase or nose camera, take on a championship, chase your ghost or draw a course on the watch.

<p align="center">
  <a href="media/pursuit-and-race.mp4"><picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="media/pursuit-and-race.png">
    <img src="media/pursuit-and-race-preview.png" width="276" alt="The opening film gives way to a race from the chase camera and then the nose camera.">
  </picture></a>
</p>

**[Watch Pursuit and the race with sound (MP4)](media/pursuit-and-race.mp4)**

The purple badge marks the pre-rendered opening film. At 0:17 the badge turns green as the race starts. At 0:25 the camera switches from behind the racer to the nose. I added the badges to the recording from [monkeyjump](https://github.com/sbrown345/monkeyjump).

**Pursuit** plays once at launch. Tap the screen or press START or BACK to skip to the garage. Audio starts off. Tap **Menu → Sound** to choose **Music** or **FX**. Starwake remembers the choice for the next launch.

- [Game guide](demos/starwake/README.md) covers driving, custom courses, sound and Classic mode.
- [League lab](demos/starwake/evolve.md) describes how 12 courses were selected from 24,576 candidates.
- [Blender garage](demos/starwake/README.md#render-the-racers-in-blender) builds the editable SW-07 model, camera poses and jet mounts.
- [The films](film/README.md) has the Blender projects, scripts and sound for the opening film and the one before it.
- [Starwake Radio](demos/starwake-radio/README.md) exports the soundtrack and builds the optional Garmin music provider.
- [Track Lab](demos/starwake/README.md#generate-and-compare-a-whole-course-in-blender) compares gameplay with a Blender model of the same course.

## Build the game

Install the Garmin Connect IQ SDK, the device files for `fenix9pro51mm` and Java 21. Put the SDK’s `bin` directory on your PATH. Set `CIQ_KEY` to the absolute path of your Connect IQ developer key. Keep the key outside this repository.

From the repository root, run the following commands.

```sh
cd demos/starwake
mkdir -p bin/release
export JAVA_TOOL_OPTIONS="-Xmx18g -XX:ActiveProcessorCount=5"
monkeyc -f release.jungle -d fenix9pro51mm -y "$CIQ_KEY" -r -l 3 -o bin/release/Starwake.prg
```

The release app is `demos/starwake/bin/release/Starwake.prg`. For a separate debug build, use `monkey.jungle`, omit `-r` and write to `bin/Starwake.prg`.

All required Monkey C source, Afterglow effects, textures and audio are included. You can build both watch apps without the simulator.

## Simulation and Track Lab

The replay, asset and Blender tools need [Bun](https://bun.sh) and [monkeyjump](https://github.com/sbrown345/monkeyjump), which they read from `tools/monkeyjump`. Git ignores that folder. Clone monkeyjump into it from the Starwake root.

```sh
git clone https://github.com/sbrown345/monkeyjump.git tools/monkeyjump
(cd tools/monkeyjump && bun install --frozen-lockfile)
```

If you already have a checkout with its packages installed, link to it instead with `mkdir -p tools && ln -s /path/to/monkeyjump tools/monkeyjump`. Use a recent `main`: the checks follow its timing of the watch. Then check the types, build and try two checks.

```sh
tools/monkeyjump/node_modules/.bin/tsc --noEmit -p .
export MJ_WARM=0 JAVA_TOOL_OPTIONS="-Xmx18g -XX:ActiveProcessorCount=5"
bun tools/monkeyjump/src/cli.ts build demos/starwake --release --typecheck 3
bun tools/monkeyjump/src/cli.ts build demos/starwake --release --typecheck 3 --jungle demos/starwake/garage.jungle --out demos/starwake/bin/garage/Starwake.prg
bun demos/starwake/check-intro.ts
bun demos/starwake/check-rings.ts
```

The second build leaves out the film, so the checks start in the garage. The film check plays the release and needs FFmpeg. See [Build and replay](demos/starwake/README.md#build-and-replay) for the other checks and [Race recordings](demos/starwake/README.md#race-recordings) for both cameras. Blender 5.3 is required to render the track references.

## History

Originally developed as a demo inside [monkeyjump](https://github.com/sbrown345/monkeyjump) and split into its own repository. Changes here are developed independently.
