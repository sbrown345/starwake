# Film Lab

A separate watch app for choosing how to encode **Pursuit**. It plays the same two seconds of the film (6.5 to 8.5 s, the cylinder warp and light flash) in 26 encodings, one after another. Each run starts with a card naming the encoding and ends with its measured frame rate. The first pass plays the music; a silent pass follows, then a results table.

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

## The encodings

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

Monkey Motion at 466 slows the film rather than dropping frames: every 466 encoding ran at 14–16.5 fps, whatever its frame rate. Music raised every decode by a third or more. The pool held all 48 PNG frames between loops, so it is larger than the 3 MB that Garmin's simulator gives it. The POOL run measures it.

## Log

Each run prints one line, for example:

```text
#F i=9 name=RAW 233 PT sound=0 frames=48 fpsTarget=24 shown=46 fps=22.43 ran=2036 gapMed=45 gap90=45 gapMax=45 decMed=34 decMax=35 miss=0 slots=0 fillMed=0 upd=47
```

`shown` counts distinct pictures, `gap*` are milliseconds between them and `dec*` the load and first draw of each picture during playback. `slots` and `fillMed` give the cache size and its median decode before playback. Monkey Motion lines give `ran`, the time from `play` to the completion event. Pull the log with `mj device logs FILMLAB`.

## Build

The generator reads the Pursuit production folder (`Watch/Pursuit-466-RGB.zip`, and `Film/Pursuit-4K.mp4` for the cinema bands) and writes `bin/gen`, which the jungle reads.

```sh
export JAVA_TOOL_OPTIONS="-Xmx16g -XX:ActiveProcessorCount=5" OMP_NUM_THREADS=1
uv run --with Pillow==13.0.0 --with imagequant==1.1.6 --with numpy python demos/film-lab/build.py \
  "$PURSUIT" --encoder "$CIQ_SDK/bin/monkeym"
bun tools/monkeyjump/src/cli.ts build demos/film-lab --typecheck 3
bun tools/monkeyjump/src/cli.ts device push demos/film-lab/bin/FilmLab.prg
```

Monkeyjump can't play the Monkey Motion or YUV runs. Use UP or DOWN to skip them there.
