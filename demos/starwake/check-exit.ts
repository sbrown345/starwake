import assert from "node:assert/strict";
import { join } from "node:path";
import { Session } from "../../tools/monkeyjump/src/session.ts";
import { FrameTrace, type DrawDetails } from "../../tools/monkeyjump/src/sim/frame-trace.ts";
import suite from "./perf.json";

class ExitTrace extends FrameTrace {
  rings: (readonly number[])[] = [];
  paint: number[] = [];
  screen?: Uint32Array;
  closed = false;

  constructor(readonly target: "ramp" | "pad") { super(1); }

  override begin(run: number, start: number) {
    this.closed = false;
    this.rings.length = this.paint.length = 0;
    return super.begin(run, start);
  }

  override draw(name: string, ts: number, end: number, draw: DrawDetails) {
    super.draw(name, ts, end, draw);
    const {source, transform: m} = draw;
    if (draw.target !== "screen" || !m || !source || !this.screen) return;
    const {width: w, height: h} = source;
    if (w === 160 && h === 160) this.closed = true;
    if (w === 88 && h === 88) this.rings.push(m);
    const pad = (w === 48 || w === 72 || w === 96) && h*12 === w*7;
    const ramp = (w === 192 && h === 80) || (w === 96 && h === 32) ||
      (w === 80 && h === 24) || (w === 64 && h === 16);
    if (!(this.target === "pad" ? pad : ramp)) return;
    for (let v = 1; v < h-1; v++) {
      const half = w*(0.5 + 0.5*v/h)*0.41;
      for (let u = Math.ceil(w/2-half); u < w/2+half; u++) {
        const x = Math.floor(m[0]!*u + m[1]!*v + m[2]!);
        const y = Math.floor(m[3]!*u + m[4]!*v + m[5]!);
        if (y < 100 || y > 356 || Math.hypot(x-233,y-233) > 230) continue;
        const i = y*466 + x;
        const rgb = this.screen[i]!;
        if (((rgb >> 16) & 255) > 200 && ((rgb >> 8) & 255) > 90 && (rgb & 255) < 110) {
          this.paint.push(i,rgb);
        }
      }
    }
  }
}

const approaches = [
  { target: "ramp", save: [13850,4070000,262000,0,0,100,0,0,0,0,10,0,-1,0,0], steer: 4140, end: 4900 },
  { target: "pad", save: [4520,1130000,262000,0,0,100,0,0,0,0,3,1,-1,0,0,1,1,1,42,210,0,413,210,5], steer: 1200, end: 1550 },
] as const;

let leaks = 0;
for (const {target,save,steer,end} of approaches) for (const nose of [false,true]) {
  const trace = new ExitTrace(target);
  const game = new Session(join(import.meta.dir, suite.prg), {frameTrace:trace}).start();
  const {sim} = game;
  game.run(`storage set circuit-v1 ${JSON.stringify(save)}; press down; tap 233 202`);
  if (nose) game.run("tap 233 296; expect view.nose == true");
  trace.screen = sim.screen.px;
  let closed = 0, clipped = 0, seen = 0, through = 0;
  sim.onFrame = () => {
    if (trace.closed) closed++;
    else if (!trace.rings.length) return;
    let hidden = false, visible = false, leak = false;
    for (let k = 0; k < trace.paint.length; k += 2) {
      const i = trace.paint[k]!;
      const covered = trace.closed || trace.rings.some(m => {
        const x = (i%466 + 0.5 - m[2]!)/m[0]!-44;
        const y = (Math.floor(i/466) + 0.5 - m[5]!)/m[4]!-44;
        return Math.max(Math.abs(x),Math.abs(y)) < 43 && Math.hypot(x,y) > 29.5;
      });
      const gold = sim.screen.px[i] === trace.paint[k+1];
      if (covered) {
        hidden = true;
        if (gold) leak = true;
      } else if (gold) visible = true;
    }
    if (leak) through++;
    if (hidden) clipped++;
    if (visible) seen++;
  };
  game.run(`tap 233 110; expect view.race.mode == 2; until view.race.distance >= ${steer} 2s; drag 373 250 373 250 ${Math.round((end - steer) / .29)}; until view.race.distance >= ${end} 5s; expect view.race.distance >= ${end}; expect no warning /graphics pool/`);
  console.log(`${nose?"Nose":"Chase"} exit ${target}: ${through} frames painted over the wall, ${closed} closed, ${clipped} overlapping, ${seen} visible through the opening`);
  assert.ok(closed > 3 && seen > 3);
  if (target === "ramp") assert.ok(clipped > 0);
  leaks += through;
}
assert.equal(leaks,0,"A distant ramp or pad crossed a nearer tube wall");
