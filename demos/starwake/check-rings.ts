import assert from "node:assert/strict";
import { join } from "node:path";
import { Session } from "../../tools/monkeyjump/src/session.ts";
import { FrameTrace, type DrawDetails } from "../../tools/monkeyjump/src/sim/frame-trace.ts";
import { resolvePath } from "../../tools/monkeyjump/src/sim/debug.ts";
import { toNum } from "../../tools/monkeyjump/src/vm/vm.ts";
import suite from "./perf.json";

class RingTrace extends FrameTrace {
  radii: number[] = [];
  widths: number[] = [];

  constructor(readonly tube: boolean) {
    super(1);
  }

  override begin(run: number, start: number) {
    this.radii.length = this.widths.length = 0;
    return super.begin(run, start);
  }

  override draw(name: string, ts: number, end: number, args: DrawDetails) {
    super.draw(name, ts, end, args);
    const { source, transform } = args;
    if (args.target !== "screen" || !source || source.width !== source.height || !transform) return;
    if (this.tube ? source.width === 160 : source.width === 256 || source.width === 96) {
      this.radii.push(transform[4]! * source.width / 2);
      this.widths.push(transform[0]! * source.width / 2);
    }
  }
}

for (const [tube,nose] of [[true,false],[false,false],[true,true]] as const) {
  const trace = new RingTrace(tube);
  const game = new Session(join(import.meta.dir, suite.prg), { frameTrace: trace }).start();
  const { sim } = game;
  let frames = 0, failures = 0;
  sim.onFrame = () => {
    if (toNum(resolvePath(sim, "view.race.mode")) !== 2) return;
    const distance = toNum(resolvePath(sim, "view.race.distance"));
    if (distance < 544 || distance > 720) return;
    frames++;
    const closest = nose ? (Math.floor((distance + 68) / 32) - 1) * 32 : Math.ceil(distance / 32) * 32;
    for (let rib = closest; rib < closest + 128; rib += 32) {
      const radius = 466 * 48 / (rib - distance + (nose ? 0 : 68));
      if (!trace.radii.some((r,i) => Math.abs(r - radius) < 1 && Math.abs(trace.widths[i]! - radius) < 1)) {
        failures++;
        break;
      }
    }
  };
  game.run(`storage set circuit-v1 [2000,530000,262000,0,0,100,0,0,0,0,1,1,-1,0,0,1,1,1,42,210,0,421,210,${tube ? 5 : 4}]; press down; tap 233 202; ${nose ? "tap 233 296; expect view.nose == true; tap 233 110" : "press enter"}; expect view.race.mode == 2; until view.race.distance >= 740 3s; expect view.race.distance >= 740; expect no warning /graphics pool/`);
  console.log(`${nose ? "Nose" : "Chase"} straight ${tube ? "tube" : "tunnel"}: ${failures} of ${frames} frames missed the projected rings`);
  assert.ok(frames > 0);
  assert.equal(failures, 0);
}
