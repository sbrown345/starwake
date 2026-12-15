# Film Lab

A separate watch app for choosing how to encode **Pursuit**. It plays the same two seconds of the film (6.5 to 8.5 s, the cylinder warp and light flash) in 17 encodings, one after another. Each run starts with a card naming the encoding and ends with its measured frame rate. After a silent pass it repeats every encoding with the music, then shows a results table.

Film Lab has its own app ID, so it installs beside Starwake. It needs about 53 MB, so free that much sideload space on the watch first.

## Controls

| Action | Buttons | Touch |
| --- | --- | --- |
| Previous or next encoding | UP or DOWN | Tap the top or bottom third |
| Repeat the current encoding | START toggles LOOP | Tap the middle |
| Turn music on or off for the next runs | Hold UP (MENU) | |
| Results table | BACK | |
| Run everything again | START on the results | |
| Exit | BACK on the results | |

## The encodings

Monkey Motion runs are a native `AnimationLayer`. The app can't see which frames the layer drew, so their card reports how long the clip took against its nominal length. Judge their smoothness by eye.

Every other run draws one bitmap resource per frame. It picks the frame for the elapsed time, so a slow decode skips frames rather than slowing the film. The overlay at the top shows the frame rate over the last eight frames.

| Name | Encoding |
| --- | --- |
| MM 20 | Monkey Motion 466, 80 colours, 20 fps: the shipping film |
| MM 24 | The same at 24 fps, two master frames per picture |
| MM 24 HQ | 160 colours with error diffusion |
| MM 48 | Every master frame |
| MM 24 P1 | Encoder compression 1 instead of 7 |
| MM 24 233 | Encoded at 233 × 233 |
| JPEG 466 | The colour build's full-size JPEGs |
| JPEG 233 16 | Half-size JPEGs scaled ×2 with bilinear filtering, 16 fps |
| JPEG 233 C | The same at 24 fps with a 12-frame cache |
| RAW 233 PT | Half-size default packing, point-sampled ×2 |
| RAW 233 | The same with bilinear filtering |
| PNG 233 | Half-size PNG packing |
| YUV 233 | Half-size YUV packing |
| SHEET 2x2 | Four half-size frames per bitmap |
| RAW 233 C | Default packing with a 12-frame cache filled behind the title card |
| BLEND 20 C | 20 fps, each picture blended from the master frames it spans, with the cache |
| FMV 156 | 156 px, 3-3-2 colour with an ordered dither, point-sampled ×3 |

Cached runs decode the first 12 frames into buffers while the card shows a progress bar. During playback they decode the next frame only between frames, and fall back to a direct decode on a miss.

## Log

Each run prints one line, for example:

```text
#F i=9 name=RAW 233 PT sound=0 frames=48 fpsTarget=24 shown=46 fps=22.43 ran=2036 gapMed=45 gap90=45 gapMax=45 decMed=34 decMax=35 miss=0 upd=47
```

`shown` counts distinct pictures, `gap*` are milliseconds between them and `dec*` the load and first draw of each picture. Monkey Motion lines give `ran`, the time from `play` to the completion event. Pull the log with `mj device logs FILMLAB`.

## Build

The generator reads the Pursuit production folder (`Watch/Pursuit-466-RGB.zip`) and writes `bin/gen`, which the jungle reads.

```sh
export JAVA_TOOL_OPTIONS="-Xmx16g -XX:ActiveProcessorCount=5" OMP_NUM_THREADS=1
uv run --with Pillow==13.0.0 --with imagequant==1.1.6 --with numpy python demos/film-lab/build.py \
  "$PURSUIT" --encoder "$CIQ_SDK/bin/monkeym"
bun tools/monkeyjump/src/cli.ts build demos/film-lab --typecheck 3
bun tools/monkeyjump/src/cli.ts device push demos/film-lab/bin/FilmLab.prg
```

Monkeyjump can't play the Monkey Motion or YUV runs. Use UP or DOWN to skip them there.
