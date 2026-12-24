import assert from "node:assert/strict";
import { join } from "node:path";
import { Session } from "../../tools/monkeyjump/src/session.ts";
import { FrameTrace, type DrawDetails } from "../../tools/monkeyjump/src/sim/frame-trace.ts";
import { resolvePath } from "../../tools/monkeyjump/src/sim/debug.ts";
import { toNum } from "../../tools/monkeyjump/src/vm/vm.ts";
import { MFloat, type Value } from "../../tools/monkeyjump/src/vm/values.ts";
import suite from "./perf.json";

class SightTrace extends FrameTrace {
  cars: { y: number, x: number, depth: number, low: boolean, mirrored: boolean }[] = [];

  override begin(run: number, start: number) {
    this.cars.length = 0;
    return super.begin(run, start);
  }

  override draw(name: string, ts: number, end: number, d: DrawDetails) {
    super.draw(name, ts, end, d);
    const {source, transform: m} = d;
    if (d.target !== "screen" || !m || !source || (source.width !== 70 && source.width !== 64) || (source.height !== 40 && source.height !== 44)) return;
    this.cars.push({
      x: m[0]!*source.width/2 + m[1]!*16 + m[2]!,
      y: m[3]!*source.width/2 + m[4]!*16 + m[5]!,
      depth: 68*1.47/Math.abs(m[0]!),
      low: source.height === 44,
      mirrored: m[0]! < 0,
    });
  }
}

const trace = new SightTrace(1);
const game = new Session(join(import.meta.dir, suite.prg), {frameTrace:trace}).start();
const read = (path: string) => toNum(resolvePath(game.sim, "view.race."+path));
game.run("press enter; tap 233 68; tap 233 296; tap 233 111; until view.race.elapsed >= 0 4s; expect view.nose == true");
const near = trace.cars.at(-1)!;
const far = trace.cars[0]!;
const eye = 5 + (near.y - far.y) / (466/near.depth - 466/far.depth);
console.log(`Grid eye height ${eye.toFixed(2)} m, ${trace.cars.filter(c=>c.low).length} low views`);
assert.ok(eye > 8 && eye < 9, "Pilot must see the grid from canopy height");
assert.ok(trace.cars.length >= 4 && trace.cars.every(c => c.low));
game.run("tap 233 68; tap 233 296; tap 233 111; frames 1; expect view.nose == false");
assert.ok(trace.cars.length >= 4 && trace.cars.every(c => !c.low));
game.run("tap 233 68; tap 233 296; tap 233 111; frames 1; expect view.nose == true");
assert.ok(trace.cars.length >= 4 && trace.cars.every(c => c.low));
(resolvePath(game.sim, "view.race.gaps") as Value[])[0] = new MFloat(16);
let passes = 0, worst = 0;
game.sim.onFrame = () => {
  const gap = read("gaps[0]");
  if (gap < 11 || gap >= 22) return;
  const x = 233 + (read("lines[0]")-read("line"))*193*68/gap;
  if (x < 5 || x > 461) return;
  passes++;
  worst = Math.max(worst, Math.min(...trace.cars.map(c=>Math.abs(c.depth-gap))));
};
game.run("until view.race.distance >= 320 3s; expect view.race.distance >= 320; expect no warning /graphics pool/");
console.log(`Close pass: ${passes} samples, largest depth error ${worst.toFixed(2)} m`);
assert.ok(passes >= 2 && worst < 0.02);
assert.ok(game.sim.graphicsPoolPeak <= game.sim.profile.graphicsPool);

const road = new SightTrace(1);
const straight = new Session(join(import.meta.dir, suite.prg), {frameTrace:road}).start();
straight.run("storage set circuit-v1 [2270,526000,262000,0,0,100,0,0,0,0,1,1,-1,0,0,1,1,1,42,219,0,421,219,0]; press down; tap 233 202; tap 233 296; expect view.nose == true");
const field = (path: string) => toNum(resolvePath(straight.sim, "view.race."+path));
let samples = 0, peak = 0;
const sides = new Set<boolean>();
straight.sim.onFrame = () => {
  if (field("damageMs") > 0) return;
  const horizon = 214 + 0.6*(16*Math.sin(field("distance")*0.006) - 11*Math.min(1,field("boostMs")/460));
  for (const car of road.cars) {
    if (Math.abs(car.x - 233) > 213) continue;
    const id = [0,1,2,3,4].find(i => Math.abs(field(`gaps[${i}]`)-car.depth) < 0.01);
    assert.notEqual(id, undefined, "Sprite drawn at an unknown depth");
    const x = 233 + (field(`lines[${id}]`)-field("line"))*193*68/car.depth;
    const y = horizon + 35*0.68*68/car.depth;
    const error = Math.hypot(car.x-x, car.y-y);
    peak = Math.max(peak, error);
    if (Math.abs(x-233) > 30) {
      assert.equal(car.mirrored, x > 233);
      sides.add(car.mirrored);
    }
    samples++;
  }
};
straight.run("tap 233 110; expect view.race.mode == 2; wait 2450ms; expect no warning /graphics pool/");
console.log(`Straight road: ${samples} projected rivals, peak error ${peak.toFixed(3)} px`);
assert.ok(samples > 75 && peak < 0.1 && sides.size === 2);
