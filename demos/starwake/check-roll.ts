import assert from "node:assert/strict";
import { join } from "node:path";
import { Session } from "../../tools/monkeyjump/src/session.ts";
import { FrameTrace, type DrawDetails } from "../../tools/monkeyjump/src/sim/frame-trace.ts";
import suite from "./perf.json";

class RoadTrace extends FrameTrace {
  banks: number[] = [];
  folded = false;

  override begin(run: number, start: number) {
    this.banks.length = 0;
    this.folded = false;
    return super.begin(run, start);
  }

  override draw(name: string, ts: number, end: number, args: DrawDetails) {
    super.draw(name, ts, end, args);
    const { source, transform: m } = args;
    if (args.target !== "screen" || source?.width !== 128 || source.height !== 32 || !m) return;
    const area = m[0]! * m[4]! - m[1]! * m[3]!;
    if (!(area > 0)) this.folded = true;
    this.banks.push(Math.atan2(m[3]!, m[0]!));
  }
}

function checkRoll(lap: number, script: string, nose: boolean) {
  const trace = new RoadTrace(1);
  const game = new Session(join(import.meta.dir, suite.prg), { frameTrace: trace }).start();
  let frames = 0, folds = 0, bank = 0, previous = 0, jump = 0;
  if (nose) game.run("storage set nose-cam true; relaunch; expect view.nose == true");
  game.sim.onFrame = () => {
    const angles = trace.banks;
    if (angles.length === 0) return;
    frames++;
    if (trace.folded) folds++;
    const twist = angles[0]! - angles.at(-1)!;
    jump = Math.max(jump, Math.abs(twist - previous));
    previous = twist;
    if (Math.abs(twist) > Math.abs(bank)) bank = twist;
  };
  game.run(script + "; expect view.race.lap == " + lap + "; expect no warning /graphics pool/");
  console.log(`${nose?"Nose":"Chase"} lap ${lap}: ${folds} folded frames out of ${frames}, peak road twist ${Math.round(bank * 180 / Math.PI)}°`);
  assert.ok(frames > 0, "No textured road triangles captured");
  return { folds, bank, jump };
}

for (const nose of [false, true]) {
  const right = checkRoll(1, "press enter; until view.race.distance >= 690 8s", nose);
  const left = checkRoll(2, "storage set circuit-v1 [12800,3200000,262000,0,0,100,0,0,0,0,8,0,-1,0,0]; press down; tap 233 202; press enter; until view.race.distance >= 3890 5s", nose);
  assert.equal(right.folds + left.folds, 0, "Road triangles must face the camera through both rolls");
  const minBank = nose ? Math.PI / 8 : Math.PI / 4;
  assert.ok(right.bank > minBank && left.bank < -minBank, "The road must bank visibly in both directions");
  assert.ok(Math.max(right.jump, left.jump) < Math.PI / 4, "The bank must not snap across the tunnel approach");
}
