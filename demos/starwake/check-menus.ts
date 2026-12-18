import assert from "node:assert/strict";
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { decodePNG, type Canvas } from "../../tools/monkeyjump/src/gfx/canvas.ts";
import { Session } from "../../tools/monkeyjump/src/session.ts";
import suite from "./perf.json";

const output = Bun.argv[2];
if (output) mkdirSync(output, { recursive: true });
const title = decodePNG(readFileSync(join(import.meta.dir, "resources/drawables/Wordmark.png")));
const game = new Session(join(import.meta.dir, suite.prg)).start();

function filmTitle(screen: Canvas) {
  assert.equal(title.w, 386);
  assert.equal(title.h, 78);
  let solid = 0;
  for (let y = 0; y < title.h; y++) {
    for (let x = 0; x < title.w; x++) {
      const expected = title.get(x, y);
      if (expected >>> 24 !== 255) continue;
      const actual = screen.get(x + 40, y + 98);
      for (const shift of [0, 8, 16]) {
        const error = Math.abs((expected >> shift & 255) - (actual >> shift & 255));
        assert.ok(error < 8, `Film title mismatch at ${x},${y}`);
      }
      solid++;
    }
  }
  assert.ok(solid > 10000);
  return solid;
}

// The pool keeps dropped pictures only until it needs the room, so going back to a
// screen that released its pictures may load some again. `returning` allows that.
function screen(name: string, script: string, view = "RaceView", returning = false) {
  game.run(script + "; wait 85ms");
  const sim = game.sim;
  assert.ok(!sim.crash, JSON.stringify(sim.crash));
  const reloaded = (w: { text: string }) => returning && /was decoded again: the graphics pool/.test(w.text);
  assert.deepEqual(sim.warnings.filter((w) => !reloaded(w)), []);
  sim.warnings.length = 0;
  assert.equal(sim.views.at(-1)?.view.cls.name, view, name);
  assert.ok(sim.graphicsPoolPeak <= sim.profile.graphicsPool);
  const frame = sim.screenshot();
  if (output) writeFileSync(join(output, name + ".png"), frame.toPNG());
  return frame;
}

const solid = filmTitle(screen("garage", "wait 3s"));
screen("menu", "tap 233 44; expect view.sound.mode == 0");
screen("music", "tap 200 250; expect view.sound.mode == 1");
screen("feedback", "tap 348 250; expect view.feedback.row == 0");
screen("effects", "tap 234 180; expect view.sound.mode == 2");
screen("arcade", "tap 233 368; press back; tap 233 338", "Paddock");
screen("tune", "tap 233 126; tap 380 290; expect view.tune == 7", "Paddock");
screen("series", "tap 233 418; tap 348 62", "Paddock");
screen("rival", "tap 233 234", "Paddock");
screen("arena", "tap 233 418; tap 348 62", "Paddock");
screen("controls", "tap 233 288", "Paddock");
screen("stats", "tap 233 418; tap 233 342", "Paddock");
screen("builder", "tap 233 418; tap 233 418; press down; tap 233 434", "CourseBuilder");
screen("sketch", "tap 233 145; tap 89 275; tap 143 145; tap 245 201; tap 338 148; tap 388 251; tap 271 309", "CourseBuilder");
screen("section", "tap 116 210", "CourseBuilder");
screen("assist", "press back; tap 200 56", "CourseBuilder");
screen("preview", "tap 233 115; expect no storage /course-1=/", "CourseBuilder");
screen("courses", "tap 172 415; tap 347 369; press back; expect storage /course-1=/", "CourseBuilder");
filmTitle(screen("classic", "press back; press down; tap 233 298", "StarwakeView"));
screen("classic-menu", "tap 233 45", "StarwakeView");
const handover: Canvas[] = [];
game.sim.onFrame = () => {
  if (game.sim.views.at(-1)?.view.cls.name === "PursuitView") handover.push(game.sim.screenshot());
};
game.run("press back; press back");
game.sim.runUntil(game.sim.clock + 4e6, () => game.sim.views.at(-1)?.view.cls.name === "RaceView");
game.sim.onFrame = undefined;
assert.ok(handover.length > 0);
for (const frame of handover) filmTitle(frame);
assert.equal(game.sim.views.length, 1);
filmTitle(screen("return", "expect view.sound.mode == 2"));
screen("grid", "tap 160 395; wait 300ms; expect view.race.mode == 1");
screen("race", "until view.race.elapsed >= 800 5s; expect view.race.mode == 2");
screen("pause", "tap 233 45; expect view.race.mode == 3");
screen("saved", "tap 222 154; expect storage /circuit-v1=/");
screen("camera", "tap 233 298; expect view.nose == true");
screen("nose", "tap 233 106; wait 300ms; expect view.race.mode == 2");
filmTitle(screen("garage-again", "tap 233 45; tap 233 433; expect view.race.mode == 0", "RaceView", true));
screen("loaded", "tap 233 45; tap 233 202; expect view.race.mode == 3");
screen("chase", "tap 233 298; tap 233 106; expect view.race.mode == 2; expect view.nose == false");
console.log(solid, "opaque title pixels aligned on four visits and", handover.length, "handover frames, peak bitmap bytes", game.sim.graphicsPoolPeak);
