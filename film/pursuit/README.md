![Starwake Grand Prix](../../art/starwake.webp)

# Starwake Grand Prix · Pursuit

> The finished videos, the ProRes masters, the video timelines, the comparison pages and the files for the watch aren't in this repository. Where this page names one, make it with the commands in [Source](Source/README.md). [What's here](../README.md).

**Play the film** · 466 × 466 MP4 · [Blender scene](Pursuit.blend)

One 16½-second chase at 48 fps, from the first turn of the turbines to the lights going out in the finish gallery. SW–07 breaks out of the pack, climbs the cylinder and flies through the air gate.

In the offline player, choose **Boost** to cue the straight. Click the film or press Space to play. Use the arrow keys for individual frames and the speed control for half speed.

For the app, use the Connect IQ media and timing guide. The standalone RGB archive and the prepared resource folders travel separately from the studio ZIP.

## Open the studio kit

Extract the whole ZIP before opening a project. Both Blender files use version 5.3.

| File | Use |
| --- | --- |
| [Pursuit.blend](Pursuit.blend) | Edit the 3D set, camera, flight paths, materials, lighting and titles. The textures and four sound stems are packed in the scene. |
| Pursuit-Edit.blend | Play and trim the rendered watch film or remix the four stems. Keep the Film folder beside the project. |
| [Pursuit.wav](Audio/Pursuit.wav) | Full 24-bit, 48 kHz stereo mix. The four WAVs beside it start on the same frame. |
| [Production notes](Source/README.md) | Render a new cut, adjust the speed curve or rebuild the score. |

## Larger exports

The following files are separate from the portable studio kit. On the production workstation, Masters links to a second SSD. Copy the actual movies into a Masters folder when moving the online edit.

| File | Use |
| --- | --- |
| Film/Pursuit-Round.mp4 | 2160 × 2160 circular viewing copy |
| Film/Pursuit-4K.mp4 | 3840 × 2160 widescreen viewing copy |
| Masters/Pursuit-Round.mov | ProRes 4444 round master with 24-bit PCM |
| Masters/Pursuit-Open.mov | ProRes 4444 at 3840 × 2584 with additional picture outside the circle |
| Pursuit-Online.blend | Video edit for reframing the open master under a circular mask |
| Watch/Pursuit-466-RGB.zip | 792 RGB PNGs, stereo PCM and Clip.json with timing and cue frames |

The film is a standalone asset for the circular fēnix display. The 48 fps rate describes the exported video. Playback on the watch remains untested.

## Reframe the 3D scene

Open **Pursuit.blend** in Blender 5.3. The scene starts at frame 1. Space plays the viewport and Shift + Left rewinds. F12 renders a frame with the full materials, reflections, motion blur and finishing pass. The viewport shows simplified shading.

1. In the Outliner, search for **Trim** in the Camera collection. It sits between the moving dolly and the two cameras.
2. To widen just the opening, key its existing local location of zero at frame 109. Return to frame 1, set local Z to 0.3 m and key location again. Positive local Z moves the camera away from the car.
3. Play through the green lights. The trim eases away by launch. The same adjustment reaches both cameras.
4. Save a copy. Render a short draft with the command below, replacing MyCut.blend with your filename.

```sh
python Source/publish.py MyCut.blend Opening.mp4 --draft --frames 1 109
```

Use **01 Round** for the watch, **02 Scope** for widescreen and **03 Garage** for an eight-second orbit of the shared car model. Both film scenes use the same track and vehicles. The Title collection holds the lettering and its light sweep. The 3D file contains the required textures and sounds. It opens with automatic script execution disabled.

## Reframe a shot without rendering the 3D scene

Open **Pursuit-Online.blend** beside the Masters and Source folders. This timeline uses the full 3840 × 2584 picture under a fixed round mask at 2160 × 2160.

See three example framings. From left to right these use the default framing, a 160 px horizontal shift and an even scale of 0.667.

Select strip 5 and press N. Under Transform, key Position X to move the image within the circle. At the default zoom, there are 524 pixels of spare picture on either side. Reduce both scale values equally for a wider view with black bars. Raising both values zooms in. The default scale is 0.835913. Keep channel 6 locked for a fixed screen edge.

## Adjust the timing or sound

**Pursuit-Edit.blend** uses a single movie strip and four PCM strips. Keep the Film folder next to the project. Select a strip and press N to change its volume. The four stems at unity reproduce the supplied mix exactly. To adjust levels in the 3D scene, open its Animation workspace. Round and Scope maintain individual strip levels.

| Film time | Blender frame | Cue |
| --- | ---: | --- |
| 0.00 s | 1 | Rear quarter and ignition |
| 2.25 s | 109 | Green lights |
| 3.75 s | 181 | Turbines flare |
| 3.98–4.33 s | 192–209 | Pass Amber, Jade and Violet |
| 4.44 s | 214 | Reach 515 km/h |
| 5.92 s | 285 | Enter the cylinder |
| 7.60 s | 366 | Crown of the roll |
| 9.65 s | 464 | Leave the ramp |
| 10.27 s | 494 | Cross the air gate |
| 11.17 s | 537 | Top of the jump |
| 12.96 s | 623 | Lowest ride height on landing |
| 13.50 s | 649 | Enter the gallery |
| 14.25 s | 685 | Resolve the theme |
| 15.38 s | 739 | Begin the fade |

## Compare the cuts

Watch the straight side by side to see the speed change at the same instant in each cut. This comparison plays the new mix and can loop at half speed.

Compare the original camera with Pursuit to see how the wider opening, single take and longer landing change the shot. This comparison is silent. The original ends at 12 seconds.

## Motion and delivery checks

SW–07 holds 223 km/h in the pack and accelerates to 515 km/h over 0.75 seconds. Each rival responds on its own delay. The [motion check](Proof/Afterburn.json) verifies that the tunnel mouth grows across every frame of the surge, even as the lens opens up. The speed and simulated forces are for a fictional hover racer.

The camera tracks SW–07 in a single take. Between the green lights and a point 21 m beyond the gate, the direction of the lens changes by a cumulative 109.6° across the take, down from 297.4° in the earlier chase. The separate 360° bank reaches 4.02° per frame at its fastest. From frame 702 to the end the lens direction changes by 0.14° in total.

The track curls into a cylinder on a continuous mesh. The graphics sit in the surface. The roll follows distance along the curve. The jump uses the velocity at the ramp and 9.81 m/s² downward acceleration until the magnetic suspension catches the craft. Hover thrust, grip in the cylinder and the final cushioning are art-directed.

[Flight checks](Proof/flight.json) use sampled convex hulls for all six craft at half-frame intervals. [Camera measurements](Proof/measure.json) come from the animated Blender camera. [Delivery checks](Proof/delivery.json) cover the encoded movies, frame timing and audio. The decision log records the changes from the first film.
