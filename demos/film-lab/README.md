# Film Lab

A separate watch app for choosing how to encode **Pursuit**. Each run starts with a card naming the encoding and ends with its measured frame rate. It plays every run once with the music, then shows a results table. MENU turns the music off.

The current build (v8) compares two ways to hide the 256-colour banding at 23 fps; see [v8](#v8-grain-against-banding). The Git history has the players and run lists of version 7 at `3c8eaa6`, version 6 at `9e0cceb`, version 5 at `9ed754e` and version 4 at `ded0426`. Versions 1 to 3 played the same two seconds (6.5 to 8.5 s, the cylinder warp and light flash) in up to 26 encodings; their runs are kept in `build.py` as `VARIANTS_V3` and their results below.

Film Lab has its own app ID, so it installs beside Starwake. Check its size in `bin/FilmLab.prg` and free that much sideload space on the watch first.

## Controls

It runs unattended and keeps the screen lit. The touchscreen is ignored and there is no loop mode: in the first two watch runs one encoding replayed 13 and 19 times, most likely from a stray touch toggling the old LOOP. `#F hidden` in the log marks the app leaving the screen, which restarts the current run.

| Action | Buttons |
| --- | --- |
| Previous or next encoding | UP or DOWN |
| Turn music on or off for the next runs | Hold UP (MENU) |
| Results table | BACK |
| Run everything again | START on the results |
| Exit | BACK on the results |

The 23 fps film with the still grain is now [Starwake's opening film](../starwake/README.md#opening-film), with slightly stronger grain.

## v8: grain against banding

With 256 colours a picture and no dithering, the road, the sky and the glows showed bands on the watch. Starwake's `grain.py` picks, for each pixel, the two palette colours that mix closest to it, and chooses one of them with a blue-noise pattern. It measures against the colours the 16-bit screen shows, and prefers two close colours, so the grain stays faint. Averaged over 4 × 4 pixels, the colour error of three test pictures fell from 1.7–2.0 levels to 1.1–1.2.

GRAIN STILL uses the same pattern for every picture. GRAIN MOVING shifts it each time, like film grain. Both play at 23 fps with the sharp start and title.

## v7: 24 against 23 fps

FULL 24 and FULL 23, each twice, so one stray stall doesn't decide it. Both have the sharp start and title.

In v6 a picture was loaded ahead only if the load would finish before the next deadline. A picture has time for one load, so a skipped one was never made up, and at 24 fps the queue ran dry. Now a load may run up to 8 ms past the deadline while 24 or fewer pictures are waiting. The waiting title strips are also redrawn when the player is late, which v6 skipped just when they needed it. 23 fps adds 1.8 ms to each picture.

`drained=` is the last picture at which nothing was loaded ahead (-1 for never), and `stall=frame:gap:push` marks each gap over 100 ms, with how long the watch took to call `onUpdate` again.

## v6: real motion blur and a sharp title

The delivered film is 48 fps with the shutter open for 42% of each frame (up to 85% in the boost). Averaging those frames down to 20 or 24 fps left gaps in the smear, which show as faint double images, and at 20 fps the mix changed from picture to picture. Starwake's `shutter.py` renders the film again as 1,980 slices of 1/120 s with no gap between them, so 4, 5 or 6 slices average into one picture at 30, 24 or 20 fps with an exact 360° shutter.

| Name | What it plays |
| --- | --- |
| FULL 20 | Full-screen PAL8 233 ×2. The first 17 pictures and the title are sharp, at 1:1 |
| FULL 24 | The same at 24 fps |
| FULL 30 | Full-screen PAL8 at 30 fps, first 9.6 s, nothing sharp |
| BAND 30 | The letterbox at 30 fps, first 9.6 s |
| FULL 24 SOFT | FULL 24 with nothing sharp, to show what the sharp parts cost |

The sharp title is an opaque 396 × 80 strip cut from the full-size picture for each frame and drawn over the soft one. Its edges blend into the enlarged soft picture when it is built, so it needs no alpha.

The strips are loaded before the film starts and used 13.5 s later. The graphics pool evicts the bitmaps drawn least recently, whether or not the app holds them, so pictures that were just shown outlive preloaded ones still waiting. The player therefore loads nothing new during the sharp start, redraws the waiting pictures in that time, and then redraws one title strip a frame underneath the film. `title=` counts the strips drawn and their mean and longest draw; a longest draw over about 5 ms means a strip had been evicted. `titleLate=` counts late pictures while the title shows.

When v6 was made, mj predicted 20.00 and 24.00 fps with no late picture for FULL 20, FULL 24 and FULL 24 SOFT, 30.00 for BAND 30, and 29.7 for FULL 30, which runs out of loaded pictures.

## v5: steady timing

Version 4 held its average frame rate but spaced the pictures unevenly: it updated the screen about twice a picture, and each update took as long as it took. Version 5 updates once a picture. It loads later pictures while there is time, waits for the picture's deadline, then draws. The watch pushes the screen when `onUpdate` returns, so the push follows the deadline by about the same time each time.

| Name | What it plays |
| --- | --- |
| STORY OLD | Sharp 1:1 PAL8 intro (0.7 s, full screen) and ending (1 s, band), both preloaded; PAL8 band ×2 between, 24 fps with version 4's free-running updates |
| STORY PAL | The same pictures with the new timing, 12 pictures loaded ahead |
| STORY YUV | The same with a YUV band, bilinear ×2: no 256-colour limit |
| BAND 30 | The PAL8 band for the whole film at 30 fps, 150 pictures preloaded |
| FULL 20 | Full-screen PAL8 233 ×2 at 20 fps, 60 pictures preloaded |

In the log, `late4=` counts pictures drawn more than 4 ms after their deadline, `push=` is the median/90th time from returning to the next update, `lowAhead=` the fewest pictures that were loaded ahead, and `miss=` the pictures that had to load on their own deadline.

## v4: the whole film

Every v4 film is rendered at 23 fps: each picture is the linear-light average of the 48 fps master frames it spans, like a 360° shutter. The watch starts chained updates no sooner than 21.7 ms apart, so 23 fps was meant to show each picture for exactly two updates. On the watch it didn't: see [the fourth run](#fourth-watch-run). Locked runs (`lock=1`) round the clock to 21.7 ms ticks and change picture every second tick; `BAND P 24` paces the same pictures by the clock at 24 fps to show the difference. `short=` and `long=` count gaps under 75% and over 125% of the frame period.

The bands come from the 4K widescreen film cropped to 2:1. PAL8 sets are quantised to 256 colours per frame with no dithering (except `PAL8 D`) and packed with the compiler's automatic palette. A paletted bitmap can't be drawn with `drawBitmap2` on this watch, so PAL8 scales by point sampling.

| Name | What it plays |
| --- | --- |
| POOL | The 233 × 233 buffer probe. It runs first in each pass, so the films start with an empty pool |
| BAND P | Whole film, 2:1 band 233 × 117 PAL8, ×2 |
| BAND P 24 | The same pictures paced at 24 fps by the clock |
| BAND B | First 8 s, band 233 × 117 16-bit, bilinear ×2 |
| PAL8 233 | Whole film, full screen 233 PAL8, ×2 |
| ROLL PAL8 | PAL8 233 with 120 frames (5 s) preloaded behind the card, then loading ahead in spare update time |
| STORY H | 0.7 s full-screen 1:1 PAL8 intro and 1 s 1:1 band ending, both preloaded, BAND P between |
| STORY S | The intro preloaded; the ending streamed during BAND P as 12 strips a frame, one strip in each spare update |
| MIX P | BAND P with the warp (2 s) at 1:1 PAL8, preloaded |
| MIX B | BAND B with the same 1:1 warp |
| PAL8 D | The warp in PAL8 233 with full dithering, to compare the look |
| CAP PAL8, CAP BAND1, CAP 233, CAP YUV | Load and hold frames of one packing, then redraw them newest first. The first slow redraw marks where the pool started evicting held frames: `resident=` frames stayed loaded |

A spare update is the second update of a picture. It has about 11 ms before the next one is due (a 21.7 ms update less 10 ms kept for drawing and the push). A whole 233 PAL8 frame doesn't load in that, so ROLL mostly shows a 5 s preload followed by live decoding. A 466 × 20 strip does.

## The encodings (v1 to v3)

Monkey Motion runs are a native `AnimationLayer`. The app can't see which frames the layer drew, so their card reports how long the clip took against its nominal length. Judge their smoothness by eye.

Every other run draws one bitmap resource per frame. It picks the frame for the elapsed time, so a slow decode skips frames rather than slowing the film. The number at the top is the frame rate over the last eight frames.

| Name | Encoding |
| --- | --- |
| MM 20 | Monkey Motion 466, 80 colours, 20 fps: the shipping film |
| MM 24 | The same at 24 fps, two master frames per picture |
| MM 24 HQ | 160 colours with error diffusion |
| MM 48 | Every master frame |
| MM TRUE | Encoded from true-colour Y4M instead of per-frame palettes, compression 1 |
| MM TRUE 2X | The same from 233 pixels doubled to 466, which compresses into smaller frames |
| JPEG 466 | The colour build's full-size JPEGs |
| JPEG 233 16 | Half-size JPEGs scaled ×2 with bilinear filtering, 16 fps |
| RAW 233 PT | Half-size default packing, point-sampled ×2 |
| RAW 233 | The same with bilinear filtering |
| RAW 233 Z | The same with the compiler's `compress` option |
| PAL8 233 | The compiler's 256-colour palette, point-sampled ×2 |
| PNG 233 | Half-size PNG packing |
| YUV 233 | Half-size YUV packing |
| RAW 184 | 184 px, each picture blended from two master frames |
| RAW 233 C | A 20-frame cache filled behind the title card and refilled after each frame |
| BURST 233 | The first 20 frames preloaded, the rest decoded live |
| PRELOAD 160 | All 48 frames at 160 px preloaded |
| BLEND 20 C | 20 fps, each picture blended from the master frames it spans, with the cache |
| HOLD 233 | All 48 frames loaded, drawn once and held as resources before playing |
| FMV 156 | 156 px, 3-3-2 colour with an ordered dither, point-sampled ×3 |
| CINE 466 | A 2:1 band cut from the 4K widescreen film, 466 × 233 at 1:1, black bars above and below |
| CINE 311 | The band at 311 × 156, bilinear ×1.5 |
| CINE 233 | The band at 233 × 117, bilinear ×2 |
| HOLD CINE 466 | The 1:1 band with all 48 frames held (about 10 MB at 16 bits a pixel) |
| HOLD CINE 311 | The ×1.5 band with all 48 frames held |
| POOL | Not a film: allocates 233 × 233 16-bit buffers until the graphics pool refuses, up to 400 |

Cached runs decode into 16-bit buffers while the card shows a progress bar. If the graphics pool runs out, the run carries on with the buffers it got and logs `pool full at N`. A refilled cache decodes one frame after each new picture. A miss decodes directly. The last frames of a 2-second clip need no refill, so a refilled cache looks better here than it would across the whole film.

## First watch run

Film Lab's first build on the 51 mm fēnix 9 Pro, firmware 7.22. The log kept the music pass and the second half of the silent pass. The PNG and YUV rows with a later loop are omitted. Their decode time fell from 190 ms to 8 ms as the frames stayed decoded in the graphics pool.

| Run | Silent fps | Music fps | Decode, music |
| --- | ---: | ---: | ---: |
| MM 20 | | 15.3 (2,617 ms for 2,000) | |
| MM 24 | | 15.4 (3,122 ms) | |
| MM 24 HQ | | 14.4 (3,334 ms) | |
| MM 48 | | 16.5 (5,826 ms) | |
| MM 24 P1 | | 15.9 (3,017 ms) | |
| MM 24 233 | | 21.5 (2,232 ms) | |
| JPEG 466 | | 3.6 | 273 ms |
| JPEG 233 16 | | 10.8 | 78 ms |
| RAW 233 PT | | 14.7 | 51 ms |
| RAW 233 | | 22.4 | 17 ms, partly warm |
| PNG 233 | 6.8 | 4.8 | 194 ms |
| YUV 233 | 17.5 | 16.9 | 41 ms |
| SHEET 2x2 | 11.5 | 5.7 | 161 ms |
| RAW 233 C | 18.5 | 11.0 | 58 ms |
| BLEND 20 C | 17.3 | 12.9 | 58 ms |
| FMV 156 | 23.5 | 20.6 | 34 ms |

Monkey Motion at 466 slows the film rather than dropping frames: every 466 encoding ran at 14–16.5 fps, whatever its frame rate. Music raised every decode by a third or more, but this pass ran after the silent one, so some of that may be the fuller pool (see the third run). The pool held all 48 PNG frames between loops, so it is larger than the 3 MB that Garmin's simulator gives it. The POOL run measures it.

## Third watch run

Film Lab v3, unattended, music pass first, 2026-12-15. `dec` is the median load and first draw of a new picture during playback; `fill` the median per frame while preloading behind the card. Sets shared between runs (`RAW 233` after `RAW 233 PT`, `BURST 233`) start partly warm, so their `dec` is low.

| Run | Music fps | dec | fill | Silent fps | dec |
| --- | ---: | ---: | ---: | ---: | ---: |
| MM 20 (shipping) | 15.2 | | | 18.5 | |
| MM TRUE 2X | 16.6 | | | 19.0 | |
| JPEG 466 | 3.9 | 252 | | 4.9 | 197 |
| RAW 233 PT | 15.4 | 49 | | 19.8 | 39 |
| RAW 233 Z | 2.7 | 358 | | 3.5 | 280 |
| PAL8 233 | 21.7 | 32 | | 24.0 | 29 |
| PNG 233 | 5.0 | 190 | | 6.6 | 140 |
| YUV 233 | 16.8 | 47 | | 16.2 | 51 |
| RAW 184 | 21.3 | 36 | | 21.5 | 35 |
| RAW 233 C | 15.4 | 55 | 47 | 20.2 | 47 |
| PRELOAD 160 | 23.8 | 0 | 39 | 24.0 | 0 |
| HOLD 233 | 23.9 | 2 | 38 | 24.1 | 2 |
| BLEND 20 C | 17.1 | 57 | 56 | 17.3 | 58 |
| FMV 156 | 24.0 | 18 | | 24.0 | 30 |
| CINE 466 | 8.8 | 104 | | 10.1 | 90 |
| CINE 311 | 17.4 | 45 | | 14.6 | 58 |
| CINE 233 | 21.5 | 34 | | 16.7 | 50 |
| HOLD CINE 466 | 18.4 | 2 | 87 | 18.3 | 2 |
| HOLD CINE 311 | 23.9 | 2 | 55 | 24.0 | 2 |

The graphics pool refused at 70 buffers of 233 × 233 16-bit, about 7.6 MB, the same as v2. Held frames lock 24 fps with music as long as the set fits the pool: HOLD CINE 466 (about 10 MB) stuttered (90th-percentile gap 115 ms) although each picture drew in 2 ms. New sets decoded slower in the silent pass, which ran second with the pool full of the music pass's frames (CINE 233: 34 ms with music, 50 silent), which looked like the cost of a full pool. MJ Film's controlled test (2026-12-16) found no such cost: 53.3 ms on average with the pool empty and 53.8 full, against 56.3 full with music. JPEG and PNG were slower with music. The 81 MB build installed beside everything else on the watch.

## Fourth watch run

Film Lab v4, 2026-12-15, both passes complete. `uneven` is the share of gaps under 75% or over 125% of the frame period.

| Run | Music fps | shown | uneven | Silent fps | shown | uneven |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| BAND P | 23.0 | 378 / 379 | 45% | 23.0 | 379 | 55% |
| BAND P 24 | 24.0 | 378 / 379 | 44% | 24.0 | 379 | 37% |
| BAND B | 22.7 | 181 / 184 | 21% | 23.0 | 184 | 12% |
| PAL8 233 | 22.6 | 372 / 379 | 16% | 20.2 | 333 | 10% |
| ROLL PAL8 | 22.9 | 376 / 379 | 13% | 21.1 | 347 | 6% |
| STORY H | 22.9 | 377 / 379 | 38% | 22.7 | 374 | 60% |
| STORY S | 21.9 | 360 / 379 | 49% | 22.1 | 359 | 63% |
| MIX P | 22.4 | 368 / 379 | 51% | 22.4 | 368 | 71% |
| MIX B | 21.3 | 170 / 184 | 24% | 22.1 | 176 | 25% |
| PAL8 D | 18.6 | 36 / 46 | 31% | 19.3 | 39 | 21% |

- **Locking to 21.7 ms ticks doesn't even out the gaps.** The frame update itself runs past one tick (about 20 ms of decode plus the draw and the push), so the updates leave the grid and BAND P at 23 fps is no steadier than at 24.
- **PAL8 takes one byte a pixel in the pool.** 137 PAL8 233 frames stayed loaded against 70 in 16 bits, and 69 of the 1:1 466 × 233 PAL8 bands: about 7.5 MB each time. YUV held 70, the same as 16-bit. The music pass's CAP PAL8 count (7) is a false stop: one redraw took 9 ms against the 8 ms limit.
- **The pool evicts held frames.** Loading past its size raised no error; the oldest frames dropped out and reloaded when drawn.
- **STORY H works:** the intro and the ending stayed loaded and no frame was missed. STORY S streamed 1 strip of 276: the first took 25 ms, which raised the estimate past the spare time for good.

## Fifth watch run

Film Lab v5, 2026-12-16, with music. `uneven` is the number of gaps under 75% or over 125% of the frame period.

| Run | fps | shown | uneven | Load | Fewest loaded ahead |
| --- | ---: | ---: | ---: | ---: | ---: |
| STORY OLD | 23.86 | 395 / 396 | 119 | 17 ms | |
| STORY PAL | 23.88 | 394 / 396 | 1 | 16 ms | 5 of 12 |
| STORY YUV | 23.88 | 394 / 396 | 8 | 23 ms | 0 of 12 |
| BAND 30 | 30.05 | 495 / 495 | 14 | 16 ms | 66 of 150 |
| FULL 20 | 20.00 | 330 / 330 | 2 | 23 ms | 50 of 60 |

- **One update a picture, drawn on its deadline, makes the timing even:** 119 uneven gaps fell to 1 with the same pictures.
- **YUV at 24 fps has no time to spare.** Its queue ran dry and 325 pictures loaded on their own deadline.
- **The preloaded ending was probably evicted before it was shown.** STORY PAL drew 21 pictures late; mj, which evicts by last draw, predicts 19, all from the ending loading again.
- **The STORY runs had a bug, also in v4:** after the sharp intro the middle played 17 pictures (0.7 s) behind. Their timing results stand.

## Sixth watch run

Film Lab v6, 2026-12-16, with music.

| Run | fps | shown | uneven | Longest gap | Fewest loaded ahead | Title strip, mean / longest |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| FULL 20 | 20.00 | 330 / 330 | 2 | 81 ms | 25 | 1.7 / 6 ms |
| FULL 24 | 22.85 | 377 / 396 | 51 | 324 ms | 0 | 13.3 / 26 ms |
| FULL 30 | 27.38 | 264 / 288 | 45 | 64 ms | 0 | |
| BAND 30 | 30.01 | 288 / 288 | 11 | 45 ms | 0 | |
| FULL 24 SOFT | 23.94 | 395 / 396 | 8 | 98 ms | 0 | |

- **Full screen at 20 fps holds with the sharp start and title.** The strips stayed in the pool for 13.5 s because they were redrawn. In FULL 24 the player was late, skipped those redraws, and the strips loaded again at 13 ms each. That fits a pool that evicts by last draw.
- **FULL 24 stalled once for 324 ms.** No load took over 40 ms and no draw over 26, so the time went outside them. The cause is unknown.
- **Full screen at 30 fps is out of reach:** a load, the draw and the push take about 35 ms of a 33 ms picture.

## Seventh watch run

Film Lab v7, 2026-12-16, with music.

| Run | fps | shown | uneven | Longest gap | Fewest loaded ahead |
| --- | ---: | ---: | ---: | ---: | ---: |
| FULL 24 | 24.00 | 396 / 396 | 18 | 56 ms | 0, from picture 258 |
| FULL 23 | 23.00 | 379 / 379 | 16 | 72 ms | 7 |
| FULL 24 B | 23.94 | 395 / 396 | 23 | 95 ms | 0, from picture 190 |
| FULL 23 B | 23.01 | 379 / 379 | 10 | 59 ms | 16 |

**23 fps is the rate for full screen:** it showed every picture both times and always had some loaded ahead. 24 fps ran out both times, and 110 and 158 of its pictures were over 4 ms late, against 44 and 36. The 324 ms stall of v6 didn't come back.

## Eighth watch run

Film Lab v8, 2026-12-16, with music, run twice. GRAIN STILL showed 378 and 379 of 379 pictures, GRAIN MOVING 379 both times. The fewest pictures loaded ahead were 2, 7, 11 and 13. The one lost picture fell in the run that got down to 2. Both looks hid most of the banding but not all of it.

START on the results didn't replay the runs: `onSelect` returned true, which kept the press from `onKey`. Fixed after this run.

## Log

Each run prints one line, for example:

```text
#F i=9 name=RAW 233 PT sound=0 frames=48 fpsTarget=24 shown=46 fps=22.43 ran=2036 gapMed=45 gap90=45 gapMax=45 decMed=34 decMax=35 miss=0 slots=0 fillMed=0 upd=47
```

`shown` counts distinct pictures, `gap*` are milliseconds between them and `dec*` the load and first draw of each picture during playback. `slots` and `fillMed` give the cache size and its median decode before playback. Monkey Motion lines give `ran`, the time from `play` to the completion event. Pull the log with `mj device logs FILMLAB`.

## Build

You need Blender 5.3, FFmpeg, [uv](https://docs.astral.sh/uv/) and [monkeyjump](../../README.md#simulation-and-track-lab). First render the slices into `bin/slices` with Starwake's [shutter.py](../starwake/README.md#rebuild-pursuit).

```sh
blender -b "$PURSUIT/Pursuit.blend" --python-exit-code 1 -P demos/starwake/shutter.py -- demos/film-lab/bin/slices
```

Set `PURSUIT` to the original Pursuit production folder, which is too big to include here, and `CIQ_SDK` to the Connect IQ SDK folder. Without the Pursuit folder you can't build Film Lab.

The generator reads that folder (`Watch/Pursuit-466-RGB.zip`, and `Film/Pursuit-4K.mp4` for the cinema bands) and writes `bin/gen`, which the jungle reads.

```sh
export JAVA_TOOL_OPTIONS="-Xmx16g -XX:ActiveProcessorCount=5" OMP_NUM_THREADS=1
uv run --with Pillow==13.0.0 --with imagequant==1.1.6 --with numpy python demos/film-lab/build.py \
  "$PURSUIT" --encoder "$CIQ_SDK/bin/monkeym"
bun tools/monkeyjump/src/cli.ts build demos/film-lab --typecheck 3
bun tools/monkeyjump/src/cli.ts device push demos/film-lab/bin/FilmLab.prg
```

Monkeyjump can't play the Monkey Motion runs. Use UP or DOWN to skip them there.
