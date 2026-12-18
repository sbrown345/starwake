import assert from "node:assert/strict";
import { mkdirSync } from "node:fs";
import { join } from "node:path";
import { Session } from "../../tools/monkeyjump/src/session.ts";
import { reviewHz, reviewProfile } from "./review-profile.ts";
import { Recorder } from "../../tools/monkeyjump/src/sim/record.ts";
import suite from "./perf.json";

const [camera, timing] = Bun.argv.slice(2);
if (!["chase", "nose"].includes(camera ?? "") || (timing !== "watch" && timing !== "offline")) {
  throw new Error("Usage: bun demos/starwake/record-race.ts chase|nose watch|offline");
}
if (!Bun.which("ffmpeg")) throw new Error("Race recording requires ffmpeg");

const offline = timing === "offline";
const fps = offline ? reviewHz : 120;
const profile = offline ? reviewProfile() : undefined;
const folder = join(import.meta.dir, "../../out/visuals/cadence");
mkdirSync(folder, { recursive: true });
const game = new Session(join(import.meta.dir, suite.prg), { profile, storage: { sound: "music", "nose-cam": camera === "nose" } });
const movie = new Recorder(game.sim, 3200).attach();
game.start();
game.run("wait 400ms; tap 162 389; until view.race.mode == 4 50s; expect view.race.mode == 4; expect view.race.lap == 3; expect view.race.place == 1; wait 2750ms");
movie.detach();
assert.ok(!game.sim.crash && !movie.capped);
const times = movie.frames.map(f => f.atUs - movie.frames[0]!.atUs);
const gaps = times.slice(1).map((t, i) => t - times[i]!);
const worst = Math.max(...gaps);
if (offline) {
  const start = movie.frames[0]!.atUs;
  for (const [index, frame] of movie.frames.entries()) {
    const target = start + index * 1e6 / fps;
    assert.ok(Math.abs(frame.atUs - target) < 1000, `Offline frame ${index} missed its tick by ${frame.atUs - target} µs`);
    frame.atUs = target;
  }
}
console.log(offline ? "Offline 60 Hz simulation for camera review" : "Unmodified watch timing model sampled at 120 Hz");
const output = join(folder, `${camera}-${timing}.mp4`);
const result = await movie.write(output, { fps });
assert.equal(result.sound?.undecoded, 0);
console.log(output, result.frames, "app frames,", result.watchMs, "ms, longest interval", (worst / 1000).toFixed(2), "ms");
