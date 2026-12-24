import assert from "node:assert/strict";
import { join } from "node:path";
import { Session } from "../../tools/monkeyjump/src/session.ts";
import { FrameTrace, type DrawDetails } from "../../tools/monkeyjump/src/sim/frame-trace.ts";
import { resolvePath } from "../../tools/monkeyjump/src/sim/debug.ts";
import { toNum } from "../../tools/monkeyjump/src/vm/vm.ts";
import suite from "./perf.json";

class SurfaceTrace extends FrameTrace {
  draws: DrawDetails[] = [];

  override begin(run: number, start: number) {
    this.draws.length = 0;
    return super.begin(run, start);
  }

  override draw(name: string, ts: number, end: number, args: DrawDetails) {
    super.draw(name, ts, end, args);
    if (args.target === "screen" && args.transform && args.source) this.draws.push(args);
  }
}

function point(m: readonly number[], x: number, y: number) {
  return [m[0]!*x + m[1]!*y + m[2]!, m[3]!*x + m[4]!*y + m[5]!] as const;
}

for (const nose of [true, false]) for (const steer of [false, true]) {
  const trace = new SurfaceTrace(1);
  const game = new Session(join(import.meta.dir, suite.prg), { frameTrace: trace }).start();
  const read = (name: string) => toNum(resolvePath(game.sim, "view.race." + name));
  const offset = nose && !steer ? 5400 : 0;
  const start = `storage set circuit-v1 [1950,415000,262000,${offset},0,100,0,0,0,0,1,1,-1,0,0,1,1,1,42,210,0,421,210,5]; press down; tap 233 202`;
  game.run(start + (nose ? "; tap 233 296" : "") + "; tap 233 108; expect view.race.mode == 2");
  let visible = 0, close = 0, misses = 0, worst = 0, stretch = 0;
  const a = Math.PI * read("padLane");
  const sectors = new Set<number>();
  game.sim.onFrame = () => {
    const focus = read("distance") + (nose ? 68 : 0);
    const depth = 710 + 68 - focus;
    if (depth < (nose ? 13 : 36) || depth > 288) return;
    const h = 207 + 12 * Math.sin(focus * 0.3 / 32);
    const angle = read("line")*Math.PI;
    sectors.add(Math.floor(2*angle/Math.PI));
    const eye = nose ? 5 + 35*0.68*68/466 : 5 + (338-h)*68/466;
    const orbit = nose ? 48 - eye : 43 - 105*68/466;
    const x = 233 + 466*(47*Math.sin(a) - orbit*Math.sin(angle))/depth;
    const y = h + 466*(eye-48 + 47*Math.cos(a) + orbit*(1-Math.cos(angle))) / depth;
    const pad = trace.draws.find(d => [48,72,96].includes(d.source!.width) && d.source!.height*12 === d.source!.width*7);
    if (!pad) {
      if (Math.hypot(x-233,y-233) < 220) misses++;
      return;
    }
    const {width, height} = pad.source!;
    const m = pad.transform!;
    const [farX,farY] = point(m,width/2,0);
    const [nearX,nearY] = point(m,width/2,height);
    const front = Math.max(depth-12, (depth+12)/2);
    const u = (1/depth - 1/(depth+12))/(1/front - 1/(depth+12));
    if (depth < 34 && Math.hypot(x-233,y-233) < 220) close++;
    const error = Math.hypot(farX+(nearX-farX)*u-x,farY+(nearY-farY)*u-y);
    assert.ok(Math.abs(m[0]!*Math.sin(a)+m[3]!*Math.cos(a)) < 0.001);
    const across = Math.hypot(m[0]!,m[3]!) * width;
    const expected = 2*193*0.36*68/front;
    stretch = Math.max(stretch, Math.abs(across/expected-1));
    worst = Math.max(worst, error);
    visible++;
  };
  if (steer) game.run("tap 411 225; wait 70ms; ".repeat(5).slice(0, -2));
  game.run("until view.race.distance >= 746 3s; expect view.race.distance >= 746; expect no warning /graphics pool/");
  if (steer) assert.equal(sectors.size, 4);
  console.log(`${steer ? "360° " : ""}${nose ? "Nose" : "Chase"} wall boost: ${visible} frames, ${close} close, ${misses} missing, peak centre error ${worst.toFixed(2)} px, width error ${(100*stretch).toFixed(2)}%`);
  if (nose && !steer) assert.ok(close >= 1, "The pad vanished before reaching the cockpit");
  assert.ok(visible > 12 && !misses && worst < 1 && stretch < 0.01);
}
