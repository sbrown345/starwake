# Starwake Grand Prix

Race five hovercraft on the 51 mm fēnix 9 Pro. Choose **3 LAPS** for three trips around a 3.2 km circuit or **19.2 KM** for one continuous road with seven tunnels, changing bends and a single finish line. The long run shows the distance remaining in place of the lap counter. Each route has its own best time.

The circuit opens with a corkscrew that reverses direction on lap two. The long road has four vertical loops, three rolls and seven jumps. The controls stay relative to the track when the skyline turns upside down. The climb costs speed and the descent gives it back. The circuit's first tunnel has a road. On laps two and three you can drive around the full inside of the tube. The long road alternates these two tunnel types, starting with a 360 Tube.

Both routes start high above the city. Watch for the tunnel mouth on the skyline, follow the banked road through the coloured rings and aim for the gravity well at Sun Eater. Boosting stretches the exhaust and sends a gold wave through the rings and across the road.

## Driving

From the garage, tap **3 LAPS** or press START for the circuit. Tap **19.2 KM** for the long road. **EVENTS + TUNE** opens the other races. The garage camera dives down from the city and circles the SW-07. At an event start the camera descends over the parked grid. The racers stay in their bays until GO. Press START to skip to the countdown. With Nose selected, the camera moves over the canopy during the last 800 ms. When a custom course starts inside a special section, the countdown opens on the nose so you can see that section immediately.

| Action | Control |
| --- | --- |
| Steer | Press the left half of the screen to move one lane left, the right half to move one lane right. Anywhere below the top panel works. The car answers as the finger lands. Keep holding to carry on to the next lane. |
| Accelerate | Tap UP for full power. Automatic acceleration is active at the start. |
| Brake | Tap DOWN to brake until stopped. Tap UP to drive again. START also releases the brake without spending energy. |
| Drift | Flick sideways into a bend at speed. Hold the other side to countersteer, then lift to release the charge. |
| Boost | Press START. |
| Ram | Steer towards a rival beside you. A gold arrow means one is within reach on that side. |
| Spin | Press BACK while racing. |
| Fly | Drag up in the air for more flight time or down to gain speed. You can steer in the same gesture. |
| Pause | Tap the position panel at the top. Holding UP also opens the menu. |
| Change view | Pause, tap **Camera** to switch between Chase and Nose, then **Resume**. The watch remembers the view. |
| Save and exit | Pause, select **Save**, then **Exit**. BACK in the pause menu returns to the garage. |
| Load | Tap **Menu** on the title, choose **Load**, then **Resume**. Use UP and DOWN to move between rows and START to select. |

A press reaches the app in one of three ways on the watch (firmware 7.22, MJ Touch): a quick touch sends `onTap`, a longer one only `onRelease` when it lifts, and one held longer still `onHold` and then `onRelease`. A finger that hasn't moved sends no drag events. [TouchControls](source/TouchControls.mc) turns all three into one press, on every screen. The exact times between them aren't measured yet. A moving finger sends 60 to 90 drag events a second and the watch spends 5 to 9 ms on each, so sliding costs frames and pressing doesn't.

While you drive, two invisible `Selectable`s cover the left and right halves of the screen. They are the only thing on the watch that reports a finger landing (firmware 7.22, MJ Finger), so the car turns before the finger lifts, and a finger held still costs nothing. A touch that lands on one sends no `onTap`, `onHold` or `onRelease`, so the game takes them away for every menu. A touch exactly on the edge between them reaches neither and arrives as an ordinary press, so those steer too. If the touch turns out to be a flick, the car goes back to the lane it was on.

There are three lanes, because the boost pads lie close to three lines. Earlier versions steered to the spot you touched, by turning the watch, or by how long you held. On the watch, half a second of holding crossed the road, and 21 of 97 presses in one race did something other than steer, because the bottom of the screen attacked and boosted.

A bend never moves the car off the line you picked, except in a drift, which it pushes wide. The outer lanes are 0.54 of the way to the rail. A ram, a slide or a hit can still put the car there.

### Finding a faster line

Flick at least 69 pixels in 145 ms above 160 m/s to break traction. If you lift without countersteering, the slide ends after 0.4 s. The machine keeps its sideways momentum as its nose turns. The charge bar grows through a bend and turns mint when you countersteer. Straighten away from the rail to cash it in. A rail slide buys speed with energy. Flicking on a straight earns no charge.

- **Orange chevrons** give at least 1.2 s of boost. Draft for 0.68 s behind a rival to get a short burst.
- **Manual boost** spends 20 energy for 1.52 s. You need more than 20 remaining. Until it unlocks, on lap two or a third of the way along a one-way course, the panel shows **LOCK**. Your first race explains that and **360°**. Death Race, Eliminator and Endless Road start unlocked.
- **Green pits** recharge up to 35 energy as you follow the 112 m strip. The same bar pays for boost and absorbs damage. At zero the machine breaks up.
- **360 Tube** lets you drive up the wall and across the ceiling in either direction. One press rolls the car a quarter turn. Hold to keep rolling. Chevrons on the wall stay fixed to their lane as you roll past. The tube guides you upright for the exit.
- **Half-pipes** let you climb the bank. **Forks** split into a wider left route and a narrower right shortcut. Commit before the split. Rivals on the other branch cannot hit you.
- **Gold ramps** launch you across 416 m on the circuit and 480 to 608 m on the long road. Green gates with white crosses restore energy. Fly through the gate and aim for the centre of the mint deck. A clean landing earns 0.9 s of boost. The narrow landing earns 1.4 s and punishes a wide miss.
- **Side attacks** kick the machine sideways and recharge in 0.66 s. A spin covers both sides, costs speed and recharges in 1.58 s. Watch for the grey arrows during cooldown. Vehicle hits use short vibrations where available.

The clock stops at the finish line. Tap to skip the trackside pass and close-up. Tap **Standings** after a series race to check your rank. Choose **Retry**, **Next race** or **Events**.

## Events and tuning

Tap **EVENTS + TUNE** or press UP in the garage. Swipe between tabs or tap the top arrows. Pick an event and use the arrows to choose a course, opponent or saved series when offered. Drag the tuning bar from −7 for acceleration to +7 for top speed. Neutral is a good starting point. Tuning changes ordinary cruise speed and acceleration. Paid boost stays at 356 m/s. A charged slide can reach 1,000 km/h, or 1,600 km/h under boost.

| Tab | Event | Goal |
| --- | --- | --- |
| Arcade | League Tracks | Beat the par time on one of [12 evolved courses](evolve.md). |
| Arcade | Daily Circuit | Race three laps of the course for the current UTC day. |
| Arcade | Ghost Challenge | Set a first time or chase the best recorded run on the circuit or long road. |
| Arcade | Endless Road | Survive the energy drain as the next stage is generated. Best distance wins. |
| Arcade | Quick Race | Start either built-in course with the selected tune. A car that never steers won't win. |
| Series | Championship | Lead on points after four rounds. Positions earn 10, 7, 5, 3, 2 or 1 point. |
| Series | Survival | Qualify in the top five, then four, three, two and finally first on five seeded courses. |
| Series | Rival Revenge | Choose an opponent and beat them in at least three of five increasingly fast races. |
| Series | Gauntlet | Carry one energy reserve through three tracks. |
| Series | Coach | Try a challenge based on your recent collisions, lines and results. |
| Arena | Death Race | Eliminate the other five machines on a repeating circuit. A knockout returns 15 energy. |
| Arena | Eliminator | Stay out of last at 10 seconds and every seven seconds after that. |
| Arena | Sudden Death | Finish without pit repairs. |

Arena also contains **How to drive** and **Driver stats**. Five of six pilots race you. Sable favours clean lines, Knox attacks, Vega risks shortcuts, Flux drifts, Kestrel chases the leader and Pip is unpredictable. Rival Revenge uses local encounter history. The coach recommends practice without changing the league courses.

### Saves and replays

**Save** replaces the single in-race checkpoint. A checkpoint keeps steering, throttle, drift and attack state, rivals, series progress and the active ghost run. Builder races embed the drawing so subsequent edits leave the checkpoint intact. The `circuit-v1` slot now starts with format marker −2. Earlier circuit, long road and custom checkpoints remain readable.

Each series saves standings between rounds. Choose **Continue** to resume. Daily, Endless and Survival use a versioned generator, seed and stage to reproduce a route. The director alternates high-load sections with recovery stretches. Ghosts store up to 321 packed positions, every 30 m on the circuit or 60 m on the long road, with time in 8 ms ticks. Playback interpolates those positions. Quick Race can set a ghost too. An older best time without a recording stays on the leaderboard.

The `driving` record keeps aggregate results, boost use, consistency, impact counts by sector and feature, preferred lines and rival history. Courses, ghosts, settings and progress stay in Connect IQ storage on this watch.

## Draw your own course

1. From the title or result, tap the top of the screen and choose **Builder** at the bottom of the menu. Pick one of three slots.
2. Drag across the grid to sketch a road or tap to add individual corners. The blue ring marks the start. The orange chequered marker is the last point. **One way** ends there. **3 laps** joins it back to the start.
3. Tap a line to choose **Road**, **Corkscrew**, **Loop**, **Jump**, **Tunnel**, **360 Tube**, **Half-pipe**, **Fork**, **Boost road** or **Pit road**. The highlighted line in the miniature map shows what you are changing. Use the arrows for crowded sections or the closing stretch of a circuit.
4. Tap **Assist** to preview **Improve flow**, **Make faster**, **Make technical**, **Add stunts**, **Make dangerous** or **Surprise me**. The editor scores changes against the current drawing. Cancel keeps your course unchanged. Apply accepts the preview and one Undo restores the entire previous sketch.
5. **Undo** normally removes one point. **Clear** empties the canvas after confirmation. **Save** updates the slot. **Save & race** stores your edits and starts the countdown. BACK offers to discard unsaved changes.

You can edit the route after saving a race. **Load** resumes the course as it was at the checkpoint. A slot's best time applies only to the drawing and lap mode that earned it.

### Course format

Each of `course-1`, `course-2` and `course-3` holds one flat array of integers in Connect IQ application storage. The first two numbers are the format version and lap count. Each subsequent triple is `x, y, incoming segment`. For example, this one-way road starts at (90, 240), rolls to (180, 140), then climbs a loop on the way to (350, 240).

```text
[1, 1, 90, 240, 0, 180, 140, 1, 350, 240, 2]
```

A one-way course needs two points and uses 0 for the first point's segment. A circuit needs three points and uses the first point's segment for the return leg. Both accept up to 48 points, or 146 integers including the header. The watch stores the editable sketch. The [route compiler](source/Route.mc) calculates bends from changes in heading and rounds each length to the nearest 64 metres at five metres per screen pixel. Short segments stretch to fit the manoeuvre.

| Code | Segment | Minimum length |
| --- | --- | ---: |
| 0 | Road | 128 m |
| 1 | Corkscrew | 768 m |
| 2 | Loop | 896 m |
| 3 | Jump | 576 m |
| 4 | Tunnel | 1,152 m |
| 5 | 360 Tube | 1,536 m |
| 6 | Half-pipe | 960 m |
| 7 | Fork | 896 m |
| 8 | Boost road | 448 m |
| 9 | Pit road | 448 m |

Place **Pit road** immediately after a **Jump** for an 896 m precision jump with a narrow landing. The game extends that segment to at least 1,088 m. Boost roads and forks place boost pads at the regular pickup intervals. Pit roads place recharge strips.

For a longer ordinary jump, place the points farther apart. The game leaves 96 metres at each end for the approach and runout. The flight itself ranges from 384 to 896 metres. A regular tunnel keeps its road. A 360 Tube has no side rails.

The [built-in courses](source/Course.mc) use distance ranges for stunts and tunnel boundaries. Their bends come from functions of distance in [Race.mc](source/Race.mc). Neither format needs a stored road mesh. The race save keeps its original 15 numbers and appends the slot number and route array for a custom race. The game also reads older 11-number saves.

## Sound

Tap **Sound** in the race menu to cycle through **OFF**, **MUSIC** and **FX**. The choice applies to the opening film, races and Classic. The sliders beside **Sound** let you select a single audio mode and set vibration and flashes separately. Tap the active audio option again for silence. Choose **Done** or press BACK to return. A saved **FULL** preference becomes **MUSIC**.

- **OFF** is the default. It silences the film and the game.
- **MUSIC** plays the opening score and drums, the adaptive 160 BPM race score and the finish theme. GO lands on the beat. Drafting adds a pulsing bass line, boosting brings in a rising arpeggio and taking the lead adds a second melody. Attacks, repairs and collisions leave the music playing.
- **FX** plays the opening turbines, air and metal, then the start sequence and driving effects. Start a playlist in the watch music player before launching Starwake to choose your own backing music.

**Vibration** starts on **HITS** for vehicle contact. Choose **ALL** for rail hits, boost, drafting, drift releases and the double pulse of a repair, or **OFF** to disable vibration. **Flashes** start off. When enabled, the edge of the screen briefly glows red for a hit, mint for a repair or blue for a speed gain. Neither option requires audio. Missed attacks and repairs at full energy stay quiet.

The final arrangement adds fast drums on the last lap or final 3.2 km, when two opponents remain in the arena or when energy falls to 25 or less in Endless. Race audio uses one output with at least 500 ms between starts. The game checks the driving situation every eight bars (12 seconds). A new arrangement joins at the same place in the score. A brief boost or pass between checks leaves playback uninterrupted. In FX mode, urgent cues take precedence.

To listen to the five race arrangements outside the game, use [Starwake Radio or the MP3 export](../starwake-radio/README.md). The standalone album plays in a fixed order. Choose **MUSIC** in the game for live changes that follow your driving.

## Classic

Select **Classic** in the title menu to play the original flight game. It has its own save slot and high score. Press BACK from its title to return to Grand Prix.

Fly through four sectors and seal the rift on a 51 mm fēnix 9 Pro. The ship moves forward on its own. Line it up with the gold stars and dodge the red crosses. The highlighted pad shows which lane counts when a row reaches the ship.

### Flight controls

| Action | Touch | Buttons |
| --- | --- | --- |
| Start or retry | Tap the flight button | START |
| Change lanes | Tap a lane or swipe one step | UP moves left. DOWN moves right. |
| Shield | Tap the bottom of the screen | START |
| Open the menu on the title or results screen | Tap MENU | UP or DOWN |
| Pause and open the menu in flight | Tap the score | BACK |
| Choose a menu item | Tap the row | UP or DOWN, then START |

**Save** writes the paused flight to one slot on the watch. Saving again replaces it. **Load** shows the saved sector and score. It restores the ship, the next row, your streak and any shield time left. Choose **Resume** when ready. The watch keeps the save until you replace it, even after you finish a run.

**Sound** shares the [race audio setting](#sound). Choose **FX** for pickups, repairs, blocks and damage, **MUSIC** for the flight theme or **OFF** for silence.

**Exit** closes Starwake without saving. BACK from pause returns to the title and discards unsaved progress. BACK closes the menu on the title or results screen.

### The run

- **Slipstream** introduces the three lanes. The gates change colour as you fly through the aurora. Each star boosts the ship and sends a gold wave down the tunnel.
- **Medusa** adds a sideways current. A jellyfish with a green plus restores one hull point, up to three.
- **Quicksilver** squeezes the lanes together and then spreads them apart. Only one lane is safe in each row. Catching a star reshapes the chrome knot.
- **Sun Eater** accelerates each row toward you. Catch three stars in six rows to seal the rift. The counter at the top right tracks the hits.

A red cross costs one hull point. The shield absorbs crosses for 0.85 seconds. It starts full and recharges after three pickups. A blocked cross scores 50 points and keeps your streak.

Consecutive pickups score 100, 200, 300, 400, then 500 points each. A hit or an empty lane breaks the streak. Each remaining hull point adds 500 when you win. The game saves your best completed score on the watch.

## Opening film

**Pursuit** runs for 16.5 seconds after about three seconds of loading, behind a cover picture with an orange progress arc. With sound off, the cover shows a muted speaker. Tap it or press UP for music. The speaker disappears and the choice is saved as the [sound setting](#sound). The same tap or UP mutes it again, also during the film, which shows the speaker only once it has been used. UP turns the music on at any point. Tap anywhere else or press START or BACK to go straight to the garage. Skipping stops the soundtrack and consumes the input. Starting a sound holds up the watch, so the film pauses for that moment and stays in time with the music.

The release plays 379 pictures at 23 fps. The first 17 are 466 × 466. The rest are 233 × 233 drawn at double size, with a full-size strip of the title over them at the end. Each has 256 colours and a fine blue-noise grain in place of bands. The pictures take about 26 MB and the whole game 40.1 MB. Sideloaded apps share space on the watch.

A 233 × 233 picture takes about 23 ms to load and first draw on the 51 mm watch, and one at full size about 64, so only half size keeps up with the film. [The player](intro/pictures/PursuitFilm.mc) updates once a picture, loads later ones in the time left, then draws on the deadline. [Film Lab](../film-lab/README.md) is the watch app these choices came from. In its eighth run, with music, the 23 fps film showed 378, 379, 379 and 379 of its 379 pictures.

### JPEG build

The higher-colour version needs the original Pursuit production directory, which is too big to include here. Point `PURSUIT` at it. Its `Watch/Colour` folder contains 792 source images, the resource XML and the frame index. The SDK compresses each image as a 466 × 466 JPEG. This produces a separate 41.7 MB game at `demos/starwake/bin/colour/Starwake.prg`.

```sh
bun demos/starwake/build-colour.ts "$PURSUIT/Watch/Colour"
bun demos/starwake/check-intro.ts --colour out/visuals/cadence
```

The check decodes every frame from the compiled game, exercises all three skips and starts a race. The optional output directory gets two 48 fps reference movies with the game's music and effects respectively. Each contains all 792 frames. During play the game selects the frame for the current time and reuses the current bitmap until that index changes. A slow device skips pictures to keep the film in time with its audio.

On firmware 7.22, 16 fresh JPEG frames with audio off took 3,336 ms on the 51 mm watch, or 4.8 fps. The first draws alone took 3,190 ms. Monkeyjump uses this measurement to [estimate JPEG decoding](https://github.com/sbrown345/monkeyjump/blob/main/WATCH-PERF.md#bitmap-presentation-and-music).

### Rebuild Pursuit

The game already includes the finished resources. To render the pictures again, use the [Pursuit film project](../../film/README.md), which has `Pursuit.blend` and the four WAV stems in `Audio/`. Install Blender 5.3 and FFmpeg with libopus. Run these from the repository root.

```sh
PURSUIT=film/pursuit
blender -b "$PURSUIT/Pursuit.blend" --python-exit-code 1 -P demos/starwake/shutter.py -- out/slices
uv run --with Pillow==13.0.0 --with imagequant==1.1.6 --with numpy python demos/starwake/film.py out/slices
uv run python demos/starwake/pursuit.py "$PURSUIT" demos/starwake/resources/pursuit
blender -b "$PURSUIT/Pursuit.blend" --python-exit-code 1 -P demos/starwake/cover.py -- out/cover.png
uv run --with Pillow==13.0.0 --with imagequant==1.1.6 --with numpy python demos/starwake/film.py --cover out/cover.png
```

[The render](shutter.py) makes 1,980 slices of 1/120 s with no gap between them, so any frame rate gets continuous motion blur. It takes about 35 minutes on an RTX 4090 and 9 GB with the cache, and resumes if interrupted. [The picture build](film.py) averages the slices, reduces the colours with [the grain](grain.py), and writes `resources/pursuit/film/` and `intro/pictures/PursuitPictures.mc`. [The cover](cover.py) is the same scene seen from in front of the racer, and `film.py --cover` adds the title. [The sound mix](pursuit.py) puts the score and drums in one mono Opus track and the turbines, air and metal in the other. Each contains 792,000 samples at 48 kHz.

[The film check](check-intro.ts) plays the film in Monkeyjump with each sound setting. It checks that every picture appears on time, turns the sound on and off during loading and the film, skips while loading, early, midway and during the title, then starts a race. It also decodes the packaged audio.

### Race recordings

Build the [garage version](#build-and-replay) first. With FFmpeg on your path, run either camera with either timing option. Each MP4 in `out/visuals/cadence/` covers the grid, three laps and the finish with music.

```sh
bun demos/starwake/record-race.ts chase watch
bun demos/starwake/record-race.ts nose offline
```

Use `watch` to review pacing. It samples Monkeyjump's unmodified watch timing model at 120 Hz, repeating a picture until the game draws another. Use `offline` to inspect camera movement at 60 fps. In this mode only the frame interval advances the simulated clock, so loading the camera sprites cannot delay the first grid frame. The recorder checks every update against the 60 Hz clock to within 1 ms. All performance budgets use the standard watch model.

The [camera check](check-camera.ts) has the same distinction. `--offline` advances the clock at 60 Hz to test geometry across all baked views. Without the flag it uses the watch timing profile. A shot lasts a fixed time, so frames longer than a view's share skip some views. The check asks that the camera moves on every frame and never skips more than one view, or two in the finish shot, whose views are only 20 ms apart. Both accept the Blender finish and grid JSON files as positional arguments.

## Build and replay

Follow the [simulator setup](../../README.md#simulation-and-track-lab) first. Run these commands from the Starwake repository root. Both modes use Afterglow's [shared effects](../afterglow/source/effects) and [textures](../afterglow/resources/drawables).

```sh
export MJ_WARM=0 JAVA_TOOL_OPTIONS="-Xmx18g -XX:ActiveProcessorCount=5"
bun tools/monkeyjump/src/cli.ts build demos/starwake --typecheck 3
bun tools/monkeyjump/src/cli.ts build demos/starwake --release --typecheck 3
app=demos/starwake/bin/garage/Starwake.prg
bun tools/monkeyjump/src/cli.ts build demos/starwake --release --typecheck 3 --jungle demos/starwake/garage.jungle --out "$app"
bun demos/starwake/check-intro.ts
bun demos/starwake/check-menus.ts out/visuals/menus
bun demos/starwake/check-camera.ts --offline
bun demos/starwake/check-camera.ts
bun demos/starwake/check-finish.ts
bun demos/starwake/check-controls.ts
bun demos/starwake/check-clock.ts
bun demos/starwake/check-driving.ts
bun demos/starwake/check-race.ts
bun demos/starwake/check-events.ts
bun demos/starwake/check-sound.ts
bun demos/starwake/check-feedback.ts
bun demos/starwake/check-nose.ts
bun demos/starwake/check-surface.ts
bun demos/starwake/check-exit.ts
bun demos/starwake/check-tracks.ts
bun demos/starwake/playtest.ts
bun demos/starwake/budget.ts
bun demos/starwake/evolve.ts --check
bun test ./demos/starwake/evolve.test.ts
for example in drift series arena assist feedback
do
    bun tools/monkeyjump/src/cli.ts run "$app" "$(paste -sd ';' "demos/starwake/$example.mj")"
done
bun demos/starwake/check-roll.ts
bun demos/starwake/check-rings.ts
bun tools/monkeyjump/src/cli.ts record "$app" out/visuals/starwake/Starwake-Grand-Prix.mp4 "$(paste -sd ';' demos/starwake/circuit.mj)" --frames 2200
bun tools/monkeyjump/src/cli.ts run "$app" "$(paste -sd ';' demos/starwake/long-run.mj)"
bun tools/monkeyjump/src/cli.ts run "$app" "$(paste -sd ';' demos/starwake/builder.mj)"
bun tools/monkeyjump/src/cli.ts record "$app" out/visuals/starwake/City-depth.mp4 "$(paste -sd ';' demos/starwake/city.mj)" --from 5s --frames 650
bun tools/monkeyjump/src/cli.ts record "$app" out/visuals/starwake/Big-Air.mp4 "$(paste -sd ';' demos/starwake/skyline.mj)" --frames 1350
bun tools/monkeyjump/src/cli.ts record "$app" out/visuals/starwake/Cylinder.mp4 "$(paste -sd ';' demos/starwake/cylinder.mj)" --from 1700ms --frames 760
bun tools/monkeyjump/src/cli.ts record "$app" out/visuals/starwake/Portals.mp4 "$(paste -sd ';' demos/starwake/portals.mj)" --from 4s --frames 850
bun tools/monkeyjump/src/cli.ts run "$app" "$(paste -sd ';' demos/starwake/contact.mj)"
bun tools/monkeyjump/src/cli.ts run "$app" "$(paste -sd ';' demos/starwake/pit-stop.mj)"
bun tools/monkeyjump/src/cli.ts run "$app" "$(paste -sd ';' demos/starwake/effects.mj)"
bun tools/monkeyjump/src/cli.ts run "$app" "$(paste -sd ';' demos/starwake/win.mj)"
bun tools/monkeyjump/src/cli.ts run "$app" "$(paste -sd ';' demos/starwake/recovery.mj)"
bun tools/monkeyjump/src/cli.ts run "$app" "$(paste -sd ';' demos/starwake/retry.mj)"
bun tools/monkeyjump/src/cli.ts run "$app" "$(paste -sd ';' demos/starwake/menu.mj)"
```

To see how the game works while you play, run `bun tools/monkeyjump/src/cli.ts web demos/starwake out/starwake.html --build --debug`, open the page and press DevTools. [Its first three tabs](devtools.js) show the whole course with all six racers and what lies ahead, what each rival is trying to do, and what sets your speed, energy and boost.

The garage build is the same game without the film, so the replays and checks start in the garage. Only the film check uses the release.

`budget.ts` still fails: its frame limits date from before Monkeyjump charged the watch's measured drawing and loading costs.

The circuit replay turns sound on, steers through three laps and checks for first place and a recorded time. The long run saves, reloads and checks the finish without a lap change. The builder replay draws, edits and saves two routes, then resumes a race after replacing its original course. The city replay draws a long straight and a bend, checks the saved route and steers past the towers on both sides. The skyline replay draws a 360 Tube and jump, crosses the ceiling in both directions and checks the landing boost. The cylinder replay starts on lap two and checks the road, the 360 Tube, the enclosed runout, the jump and the loop. The portals replay draws a road into a 360 Tube. It checks the entrance location before the car reaches the tube, steers over the ceiling and lands the next jump. The contact replay checks the speed and energy penalties for two different approaches to the first rival. The pit stop checks both drag directions, a manual boost, saving, relaunching, loading, toggling sound, resuming and exiting. The four Classic replays cover a perfect score, recovery from damage, retrying after a loss and loading a saved flight mid-shield.

The repository includes the generated resources. The music generator needs FFmpeg with libopus. It encodes five synchronized versions of a 64-bar score at 24 kbps in mono. Each file contains 96 seconds of music and a one-second overlap. Together they occupy 1,493,390 bytes. The short effects use PCM WAV.

The watch sometimes stalled for over 100 ms when the game changed tracks partway through a song. The generator also exports 35 shorter clips, one per arrangement at each eight-bar boundary from 12 to 84 seconds. These clips add 2,006,702 bytes. During a race the player can switch arrangements by starting the matching clip at zero. On resume it can still seek within a full-length track. [The sound check](check-sound.ts) exercises both paths and the loop boundary.

The city and orbital skies use a fixed blue-noise pattern from [the threshold tile](../../art/blue-noise.png). [The scenery bake](colour.ts) composites the skyline over the night sky and ground before reducing it to the cache precision. Rebuild the orbital images before the skyline so the lower edge uses the same ground as the game. The animation runs without a per-frame dithering pass.

The sky visible through the tunnel exit comes from Afterglow. These commands regenerate scenery and audio. To preserve the existing music while updating short race effects, add `--cues` to the `race-sounds.ts` command.

```sh
bun demos/afterglow/bake.ts
bun demos/starwake/orbit-art.ts
bun demos/starwake/race-art.ts
bun demos/starwake/track.ts
bun demos/starwake/jump-art.ts
bun demos/starwake/race-sounds.ts
bun demos/starwake/combat-sounds.ts
bun demos/starwake/sprites.ts
bun demos/starwake/sounds.ts
```

Use `bun tools/monkeyjump/src/cli.ts perf-suite demos/starwake/perf.json --write` to save the release baseline in `demos/starwake/out/perf/`. Run the same command without `--write` to check a subsequent build.

The two tunnel profiles start at the same saved position. They measure a second of racing in traffic in each view. Starting from the grid can change the timing of a collision and leave more rivals on screen. The [frame budget tests](budget.ts) still cover the drive into the tunnel from the grid.

## Rebuild the title and menus

The film handover, garage and Classic title all place the **Pursuit** lettering at the same screen coordinates. The [watch launcher icon](menu/Crest.svg) uses the film’s slanted S. [The title render](title.py) isolates the original lettering at frame 736 with the film camera and lights. The game includes the finished image. Only a fresh render needs `Pursuit.blend`, in the [film project](../../film/README.md).

Set `PURSUIT=film/pursuit`. Use Blender and ImageMagick for the title, then librsvg and Liberation Sans for the [menu artwork](menu).

```sh
mkdir -p out/title
blender -b --factory-startup --disable-autoexec "$PURSUIT/Pursuit.blend" -t 6 --python-exit-code 1 -P demos/starwake/title.py -- out/title/Wordmark.png
magick out/title/Wordmark.png -strip PNG32:demos/starwake/resources/drawables/Wordmark.png
for svg in demos/starwake/menu/*.svg; do
    rsvg-convert -o "demos/starwake/resources/drawables/$(basename "$svg" .svg).png" "$svg"
done
```

After building the [garage version](#build-and-replay), run `bun demos/starwake/check-menus.ts out/visuals/menus` to capture the menus, check title alignment and test a return from Classic followed by a race, save, camera switch and reload. The garage releases its title artwork before loading racing poses. Returning from Classic releases the flight scenes before the racing world loads again.

## Render the racers in Blender

[The Blender garage](garage.py) builds the original SW-07 from meshes, lights and named materials. Open `out/garage/Starwake-SW07.blend` and press Space to orbit the machine. To generate the scene without a long render, omit `--sprites` from the first command.

```sh
blender --background --factory-startup --python-exit-code 1 -P demos/starwake/garage.py -- out/garage --sprites
bun demos/starwake/machines.ts out/garage
```

Use `--device OPTIX` after the output path on a compatible GPU. The default renderer is Cycles on CPU. Optional `--proof` writes six inspection angles and `--turntable` renders a 180-frame orbit. For repeat exports from an edited model, save a copy with the named lights, materials and exhaust sockets intact and use it as the input.

```sh
blender --background out/garage/Edited.blend --python-exit-code 1 -P demos/starwake/garage.py -- out/edited --sprites
bun demos/starwake/machines.ts out/edited
```

The 540 source images include 36 frames tracking from the tail over the canopy and a view from the nose. The watch mirrors one side of each symmetric approach frame. This halves the number of pixels it needs to decode. The vehicle and finish pictures are stored uncompressed (`automaticPalette="false"`), because the watch decodes a small detailed PNG more slowly: in Monkeyjump the finish shot fell from about 59 to 40 ms a frame, and the game got slightly smaller. That gain hasn't been timed on the watch. The [sprite packer](machines.ts) trims and downsamples poses, creates ghost and debris art, and writes the resources and [mounting tables](source/Machines.mc). Repacking identical inputs is deterministic. Independent Cycles renders can differ slightly in pixel values.

The chase camera mirrors 19 steering angles at 2° intervals for 37 directions. Each rival design has 13 steering directions and three elevated views in Chase. Spin attacks cover 84 directions. The two descents use 101 views each, the idle orbit has 32 additional angles and the finish uses 124. The game selects one cinematic frame from elapsed time. No video decoder runs on the watch. The renderer maps exhaust plumes to the projected 3D nozzles in each shot. The 542 packed images include the generated ghost and debris.

In Nose, each rival has 24 more renders. The game selects a 2°, 7° or 14° elevation as the gap closes. It uses the direction of the road and the sightline to the rival to choose a heading, then mirrors the sprite for the opposite side. This gives each design 45 views across the three elevations. Switching to Nose trades the player’s steering and spin frames for low-angle rival views. The regular rival angles stay loaded for the grid and the garage.

The packer checks the outer three columns on each side of a 70-pixel rival image. If both margins are transparent, it trims the width to 64 pixels. In the [Garmin desktop simulator](https://github.com/sbrown345/monkeyjump/blob/main/WATCH-PERF.md#graphics-memory), this reduces each row from 192 bytes to 128. Across 89 cropped poses that saves 245,760 bytes. The 72 low views now use 420,928 bytes including overhead. The watch’s allocation overhead still needs a device measurement.

[The Nose check](check-nose.ts) measures eye height on the starting grid, switches cameras twice and follows a close pass. On a straight it checks each rival’s position against its lane and distance, including the direction it faces on either side of the driver.

[The camera check](check-camera.ts) measures frame coverage, skipped angles, nozzle alignment and graphics memory in the compiled app. [The controls check](check-controls.ts) exercises a continuing drag across pedal and spin inputs and tests the camera preference after relaunch.

### Rebuild the start and finish cameras

The title camera descends for four seconds before orbiting the parked grid. At an event start the grid stays parked for 4.44 seconds. The countdown overlaps the flyover, leaving the last 900 ms to move into the Nose view if selected. START skips the rest of the flyover. Once the countdown is visible, skipping preserves its remaining time. Quick Race goes straight to the countdown.

The flyover and the trackside pass have separate animated Blender scenes. Run the following after changing the garage model or its camera curves. Use fresh output directories.

```sh
blender -b --factory-startup --python-exit-code 1 -P demos/starwake/grid.py -- out/grid
blender -b --factory-startup --python-exit-code 1 -P demos/starwake/finish.py -- out/finish
cp out/grid/GridCity.mc demos/starwake/source/GridCity.mc
bun demos/starwake/finish.ts out/finish
bun tools/monkeyjump/src/cli.ts build demos/starwake --release --typecheck 3 --jungle demos/starwake/garage.jungle --out demos/starwake/bin/garage/Starwake.prg
bun demos/starwake/check-camera.ts out/finish/finish.json out/grid/grid.json
```

Open `out/grid/Grid.blend` and scrub from frame 1 to 101. The camera moves over five parked rivals on Low Tide. Each bay, the chequered stripe and three nearby towers share the road coordinates. The two more distant towers use the seed for the 6,080 m course. On the watch, the [grid generator](grid.py) supplies the camera poses, visible tower triangles and road strips. Race setup projects the distant facades once for the selected course. They leave memory at the countdown. Custom courses still use their own starting distances.

Open `out/finish/Finish.blend` for the side pass and orbit. The same camera angles drive the body poses and the [projected road textures](finish.ts). The reference includes the painted finish line. The comparison reads the release game's draw calls, checks the car heading and engine sockets, samples alternating squares in the rendered image and checks the whole sprite against the round display.

## Generate and compare a whole course in Blender

[Track Lab](track-lab.ts) reads the [garage version](#build-and-replay). Run it from the repository root with Bun and Blender 5.3 on your path. Give each run its own empty output directory.

```sh
bun demos/starwake/track-lab.ts circuit out/track/circuit --lap 2 --at 206,790,1006,1806,2206,2606
bun demos/starwake/track-lab.ts circuit out/track/nose --nose --lap 2 --at 206,790,1006,1806,2206,2606
bun demos/starwake/track-lab.ts long-run out/track/run
bun demos/starwake/track-lab.ts league:2 out/track/relay --lane 0.63 --at 350,640,1380,1804,2362,3601,4181
bun demos/starwake/track-lab.ts daily:2026-12-12 out/track/day
bun demos/starwake/track-lab.ts survival:3737:2 out/track/second
bun demos/starwake/track-lab.ts endless:3737:4 out/track/fourth
bun demos/starwake/track-lab.ts '[1,1,62,219,0,190,219,0,392,230,5,340,135,3,203,131,0]' out/track/sketch
bun demos/starwake/track-lab.ts my-course.json out/track/model --model-only
```

Chase is the default. Add `--nose` to run the app and Blender with the front camera. Nose places the eye 8.47 metres above a flat road, measured from the SW-07 canopy at racing scale. It aims along the track 68 metres ahead and rolls with the driver in a tube. The report omits the player marker when you look over the bonnet. Use `--lane` for an off-centre comparison. Run `bun demos/starwake/check-tracks.ts` after rebuilding the game to check lap changes, the Long Run boundaries, closing edges and Builder limits.

For a Builder course, paste the array from a `course-1`, `course-2` or `course-3` slot or save just that array in a JSON file. The simulator's `storage` command prints the slots. The tool reads local input and leaves watch storage alone. Pick a lap with `--lap` (default 1). Each export covers one lap or the entire one-way course. The circuit changes the corkscrew direction and tube between laps.

* Open **Compare.html** in a browser. Pick a checkpoint and toggle the markers. In a tunnel or 360 Tube, select a rib by its distance from the start of the lap. Green marks pair rivals by race ID. When the watch skips a car outside the frame, the tool uses sprite scale to match cars at distinct depths. Pink markers show its centre, top, bottom and sides in both images. The selection follows that rib between checkpoints while it remains in view. **Split view** lets you drag the divider across the same stretch of road. The report includes its own images and works offline.
* Open **Track.blend** in Blender. Press Space to ride with the selected camera. Scrub between named timeline markers or select Course survey for the entire layout. Frame 1 is the start. The animation advances 8 metres per frame at 30 fps. It follows the centre line at constant speed. The comparison stills use the simulated driver's actual distance and lane, plus the rivals from that checkpoint. The comparison uses the three rival bodies from the garage and follows the driver's lean after contact. The animation omits stationary checkpoint traffic.
* Use **course.json** for the exported bends, sketch headings, sections, pickups and sampled race states. **comparison.json** records the two sets of screen coordinates and their separation in pixels. For each visible rival, `referenceTraffic` also gives the Blender viewing angles in degrees, measured from behind the vehicle. The pickup marker follows the projected centre of the tapered artwork. **overview.png** shows the layout without scenery.

By default the tool picks a checkpoint for each type of section at least 64 metres long. Use `--at` for a comma-separated list of whole metres from the start of this lap. Leave at least nine metres before the finish. Each checkpoint resumes a separate race save and captures the first available driving frame at or beyond the target. The readout gives the distance actually reached. Use `--model-only` to skip the race captures and report.

The compiled game supplies distances, bends, stunt boundaries and pickup locations. It stores no global 3D path. Blender reconstructs one by integrating headings, smoothing joins and closing circuits. Loops move sideways to separate the entrance and exit. Tight sketches can still overlap. The city and materials use simple shapes and colours to make perspective easier to check. The offsets measure projected centres in 466 × 466 images, including centres hidden by geometry or outside the image. A missing pair has no offset. Large differences show where to inspect the projection. For a one-pixel check on a known straight, use the tower comparison below.

### Rebuild the circuit camera table

The circuit export for lap one also writes **CircuitView.mc**. The table samples the projected centre line 160 m beyond each 32 m boundary. The game interpolates two entries per frame. For a gap of `g` metres, the scale is `p = 68 / (68 + g)`. On a bend the lateral displacement grows roughly with the square of distance and shrinks with perspective, giving `bend × (1 − p)² / p`. The renderer limits the distant bend, constrains the corkscrew to keep the road facing the camera and uses a separate projection inside the 360 Tube. Steering physics, Long Run and saved courses do not use the table.

After changing the built-in circuit, first rebuild the garage version. Run the following from the root. Inspect the generated diff before updating [CircuitView.mc](source/CircuitView.mc) and rebuilding again.

```sh
bun demos/starwake/track-lab.ts circuit out/track/bake --model-only
diff -u demos/starwake/source/CircuitView.mc out/track/bake/CircuitView.mc
```

The Blender scene includes the close towers, portals, finish stripe and 68 m launch and landing decks. The watch picks one of four texture tapers per deck. The distant variants use fewer pixels. Run `bun demos/starwake/jump-art.ts` to regenerate them.

## Compare tower motion with Blender

The [city scene](city-reference.py) models a straight road and two roadside towers. The [Chase replay](city-camera.mj) follows the centre lane at cruising speed. The [Nose replay](city-nose.mj) changes cameras in the pause menu and boosts at 900 metres.

Build the [garage version](#build-and-replay) first. Run these commands from the repository root with Blender 5.3 and Python 3.10 or later. Use a fresh output directory to preserve any edits to earlier scenes.

```sh
app=demos/starwake/bin/garage/Starwake.prg
for view in camera nose
do
	r=out/starwake/city-$view
	mkdir -p "$r"
	bun tools/monkeyjump/src/cli.ts run "$app" "$(paste -sd ';' demos/starwake/city-$view.mj)" --trace "$r/camera.json" --trace-frames 170 > "$r/camera.log"
	blender -b --factory-startup --python-exit-code 1 -P demos/starwake/city-reference.py -- "$r" --replay
	python demos/starwake/check-projection.py "$r"
done
```

Open `Starwake.blend` to scrub the recorded motion. With `--replay`, Blender reads distance, boost time and camera choice. It projects the roof corners independently of the game. Without that flag, the script makes a 151-frame Chase animation at 262 m/s.

The [projection check](check-projection.py) tracks both ends of each tower's inner roof edge between 330 and 45 metres ahead of the camera's focus point. It requires 30 or more frames per tower, no missing faces and less than one pixel of error. This checks the two towers on a straight. Use Track Lab for curved sections.

## Racing frame budget

Request a frame as soon as the previous one finishes. Protect steering, physics and pickup placement before spending time on scenery. The [watch profile](https://github.com/sbrown345/monkeyjump/blob/main/profiles/fenix9pro51mm.json) measured 21.7 ms between near-empty updates, about 46 fps. The profile budgets 6.5 ms for display transfer plus an estimate for presenting buffered layers. At the fastest cadence those layers share 15.2 ms with the game code. There is no timer or software frame cap.

Both racing and Classic advance by the time between frames. During a long frame the game splits up to 300 ms into physics steps of at most 50 ms and draws once. This keeps collision tests close together without fast-forwarding through a long interruption. Pausing and resuming resets the time reference. The [clock check](check-clock.ts) forces steady intervals from 50 to 250 ms, including 100 and 101 ms either side of the old speed change. It also checks controls, a five-second stall, finishing and wrecking.

### Measured on the watch

Starwake Debug drove the same 144 frames on firmware 7.22 with the race clock fixed at 70 ms per update. Each pass covered the same distance with the same steering. The two builds used the original renderer and the first revision with fewer background draws, cheaper filtering and less frequent music changes. These results are from the benchmark app, which includes timing instrumentation and skips the opening film.

| Pass | Original | Revised |
| --- | ---: | ---: |
| Music | 19.52 fps | 23.29 fps |
| Music, p95 frame time | 103.55 ms | 57.70 ms |
| Music, intervals over 100 ms | 9 | 2 |
| Silent | 23.93 fps | 25.91 fps |

A separate live run with music reached 3,291 m with 11.42 seconds on the race clock. The watch recorded 13.87 seconds including the 2.40-second countdown and final frame. The last 288 intervals averaged 25.05 fps. The watch still slowed down on the twisting skyline and in tunnels.

### Latest release in the simulator

The same 144-frame race with music took 5,895 ms in the simulator for the version tested on the watch and 5,463 ms for the new one. The long music changes are the main uncertainty. Starting a cue at zero costs less than seeking in the current profile. The next watch test measures both methods and a third that stops playback before seeking.

A separate three-lap run lets the game advance with each simulated frame. These results include music and automatic acceleration. They exclude loading, the countdown and the finish sequence.

| View | Average fps | p95 frame | Longest frame |
| --- | ---: | ---: | ---: |
| Chase | 29.57 | 43.56 ms | 68.99 ms |
| Nose | 29.13 | 44.09 ms | 59.98 ms |

### Simulator targets

Run `bun demos/starwake/budget.ts` after building the [garage version](#build-and-replay). The command fails if a scene exceeds its 95th-percentile limit. The table uses the simulator's final 60 frames per test, or all frames on a shorter run. For short scenes this can include the setup. Rows marked **+ feedback** use music, vibration on **ALL** and rim flashes. Frames and simulated watch time cover the whole run.

The [updated profile](https://github.com/sbrown345/monkeyjump/blob/main/WATCH-PERF.md#bitmap-presentation-and-music) estimates the cost of drawing large buffered layers and switching music. It was fitted to the first build. In the second music pass the watch took 6,182 ms. Monkeyjump estimated 5,895 ms, up from 3,836 ms with the old profile. The target limits have stayed the same. **In the table, the trackside finish meets its target and the other 36 scenes exceed theirs.** The table comes from the timing model for firmware 7.22. Monkeyjump has since been measured again on firmware 8.26, and there all 37 scenes exceed their targets: the trackside finish now has a p95 of 40.31 ms. The next build still needs a watch run.

| Scene | FPS | Median ms | p95 ms | Limit ms | Frames | Watch time in s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Title descent | 22.34 | 44.79 | 52.34 | 22 | 69 | 5.267 |
| Garage orbit | 27.42 | 36.89 | 40.62 | 22 | 104 | 6.508 |
| Grid flyover | 15.94 | 47.96 | 48.95 | 22 | 38 | 4.457 |
| Grid flyover + feedback | 16.24 | 50.58 | 52.27 | 22 | 56 | 5.522 |
| Arena flyover | 17.83 | 46.95 | 49.13 | 22 | 50 | 4.878 |
| Arena flyover + feedback | 17.39 | 49.93 | 52.13 | 22 | 67 | 5.917 |
| Grid | 38.84 | 25.75 | 25.75 | 22 | 70 | 4.344 |
| Nose countdown | 38.18 | 26.10 | 27.12 | 22 | 112 | 6.168 |
| Nose countdown + feedback | 35.58 | 28.04 | 29.20 | 22 | 106 | 6.216 |
| Nose arena grid | 37.12 | 26.52 | 28.42 | 22 | 114 | 6.447 |
| Nose arena grid + feedback | 34.60 | 28.43 | 30.53 | 22 | 107 | 6.476 |
| Trackside finish | 43.15 | 23.10 | 23.76 | 25 | 112 | 5.332 |
| City | 24.44 | 29.76 | 52.00 | 27 | 75 | 5.343 |
| Nose City | 22.56 | 29.91 | 52.00 | 27 | 75 | 5.545 |
| Corkscrew | 28.68 | 33.06 | 42.82 | 27 | 153 | 7.037 |
| Nose Corkscrew | 27.90 | 35.61 | 42.57 | 27 | 168 | 8.214 |
| Loop | 33.87 | 29.66 | 31.57 | 26 | 107 | 6.334 |
| Nose Loop | 32.99 | 30.22 | 32.09 | 26 | 106 | 6.509 |
| Big jump | 40.17 | 24.07 | 29.06 | 26 | 108 | 6.185 |
| Nose Big jump | 37.15 | 25.51 | 31.63 | 26 | 105 | 6.378 |
| 360 Tube | 32.42 | 30.85 | 32.58 | 23 | 91 | 5.936 |
| 360 Tube + feedback | 30.34 | 33.05 | 34.91 | 23 | 87 | 5.980 |
| Nose 360 Tube | 29.61 | 33.78 | 36.22 | 23 | 86 | 6.118 |
| Nose 360 Tube + feedback | 27.65 | 35.72 | 39.20 | 23 | 83 | 6.186 |
| Tunnel | 28.22 | 35.36 | 37.69 | 30 | 241 | 10.149 |
| Nose Tunnel | 25.47 | 39.29 | 43.33 | 30 | 254 | 11.474 |
| Tunnel with music | 25.45 | 38.97 | 43.00 | 32 | 226 | 10.842 |
| Half-pipe | 29.05 | 34.21 | 37.07 | 28 | 62 | 4.780 |
| Nose Half-pipe | 22.01 | 35.02 | 37.44 | 28 | 80 | 5.993 |
| Half-pipe restart | 20.60 | 34.06 | 36.39 | 28 | 38 | 3.950 |
| Half-pipe restart + feedback | 18.54 | 37.59 | 52.26 | 28 | 54 | 4.987 |
| Shortcut | 34.76 | 28.39 | 30.93 | 28 | 73 | 4.787 |
| Nose Shortcut | 32.64 | 30.37 | 33.00 | 28 | 88 | 5.992 |
| Opening combat | 28.29 | 35.27 | 41.33 | 30 | 154 | 7.311 |
| Opening combat + feedback | 26.44 | 37.48 | 47.51 | 30 | 160 | 8.333 |
| Nose Opening combat | 28.31 | 35.36 | 39.70 | 30 | 171 | 8.489 |
| Ghost challenge | 26.82 | 38.00 | 43.88 | 30 | 166 | 7.774 |

The game releases the garage artwork before loading camera sprites. Race timing starts after loading. The input report separates the initial load from steering during the race.

Towers use the same camera distance as rivals and pads. The renderer divides 68 by the distance from the camera to each edge of the 32-metre footprint. This lets the visible side widen gradually on approach. Four tapers keep the side windows and roof close to the projected outline. A seeded sequence keeps the buildings in place across laps and reloads.

Two extra views of the skyline baked at ±60° reduce the rotation required during a corkscrew. The renderer clips scenery hidden behind the track, limits the sky at a tunnel exit to the opening and adds a backing ring where steering can reveal the edge of the tunnel.

The renderer considers up to three towers spaced 192 metres apart. On open roads it projects and draws each pair of sections in one pass. Near a tunnel it caches the road edges separately from the wall rings.

Loops use three pairs of textured triangles. Corkscrews use four so the rails can turn more gradually. The distant road curves and banks together as the camera rolls through 360°. When a tunnel comes into view, its size sets the depth of the far edge. Rivals and pads follow the same projection.

[The corkscrew check](check-roll.ts) replays both directions in the release build. It checks that every road triangle faces the camera. The angle between the nearest and farthest edges must pass 45° in Chase and 22.5° in Nose. The lower eye leaves less vertical room for banking. A jump of 45° in a single frame fails the check in either view.

The route compiler records the next tunnel on each segment. This lets the renderer show the entrance up to 544 metres ahead, even when the driver is still on a different segment. Saved courses keep the same format.

A regular tunnel first appears as a 64 × 64 image. As the car approaches, the shell and rings separate. A 360 Tube uses a faceted wall with a solid backing around bends and a hollow sleeve at the exit. The floor and rails curl into the wall at the entrance and flatten out at the other end. The camera shifts over 192 metres. Both ends use the same 68-metre camera offset as the road. On the built-in courses the exit leads to a launch ramp. Builder tubes return to the road. Drivers can steer around the cylinder in either direction. Races still follow the course from start to finish.

In Blender the transition occupies 80 metres inside each end of the tube. To compare both ends in [Track Lab](track-lab.ts), use `circuit` with `--lap 2 --at 790,875,901,1440,1580,1612`. The watch uses two projected textures for the curved floor. The lining has a 48 m radius. The raised ribs in Blender extend one metre into the tube. The watch projects each rib separately at 32 m intervals. Chase follows the car from 68 m behind. Nose keeps the nearest rib in view until the driver is within 4 m of it. It uses the exit lining to fill the foreground behind that rib. Both views draw up to nine ribs, narrowing distant arcs where the nearer wall hides them. At the exit the game draws the distant road, ramp, pads and traffic first. The last seven sections of wall cover these where the tube bends. It then draws the pads and rivals still inside the tube. The [exit check](check-exit.ts) follows the gold jump ramp on the circuit and an orange accelerator 38 m past the exit of a custom tube. It samples the paint in both cameras to catch pixels appearing through the wall and verifies that each object comes into view through the opening. Chase keeps the player on a smaller screen circle to stay visible on the ceiling. Nose follows the wall. The [surface check](check-surface.ts) steers through all four quadrants and measures each boost tile’s width, centre and alignment with the cylinder in both views.

The [ring test](check-rings.ts) compares the horizontal and vertical radii of four consecutive ribs against the pinhole camera to within one pixel. It covers both types of tunnel in Chase and the near wall of the 360 Tube in Nose. Track Lab exports the watch and Blender projections as `rings` and `referenceRings` in `comparison.json`. Each rib has a lap distance and five screen points. Pair ribs by distance. Far ribs can be occluded, and the curved course uses an approximate bend on the watch.

In an ordinary tunnel each ring has its own distance, radius and position along the road. The renderer clips the far rings to the nearer walls and shortens the visible road on tight enclosed bends. Hollow rings reveal the moving sky through the exit. The skyline rises over the last 480 metres of the approach to the city. Drawing adjacent road sections in pairs reduces the number of separate transforms.

Each accelerator spans 24 metres. Its near and far ends follow the road camera independently. Precomputed tapers match the projected shape with one bitmap draw. A pit strip uses two adjacent 56 m tiles and accumulates repair time while the vehicle remains on it. As the vehicle crosses a tile in Nose, the renderer clips its near edge to the steepest available taper. This keeps the chevrons on the surface until they pass under the bonnet.

Half-pipes use a floor and two banked sections per side. Each tile samples the bank at both ends, splitting into two triangles as the slope changes. The same elevations place pads, other drivers and the camera. The Nose camera samples the route 68 m ahead using its own course cursor. Crossing a corner, a lap line or a stunt boundary in that view leaves the simulation on the driver's actual segment.
