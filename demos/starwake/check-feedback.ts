import assert from "node:assert/strict";
import { FrameTrace, type DrawDetails } from "../../tools/monkeyjump/src/sim/frame-trace.ts";
import { resolvePath } from "../../tools/monkeyjump/src/sim/debug.ts";
import { RaceTest } from "./playtest.ts";

class FeedbackTrace extends FrameTrace {
  pulses = 0;
  edges = 0;

  override priced(key: string) {
    super.priced(key);
    if (key === "Attention.vibrate") this.pulses++;
  }

  override draw(name: string, ts: number, end: number, args: DrawDetails) {
    super.draw(name, ts, end, args);
    if (args.target === "screen" && args.source?.width === 32 && args.source.height === 32 &&
        args.transform && args.transform[0]! >= 466/32) this.edges++;
  }
}

const game = new RaceTest();
const session = game.session;
const trace = new FeedbackTrace(1);
session.trace(trace);
const arena = "tap 233 335; tap 345 62; tap 345 62; tap 233 126; tap 233 361; press enter; until view.race.elapsed >= 475 4s; drag 235 390 234 247 95; wait 900ms";
const flight = "storage set circuit-v1 [13850,4070000,262000,0,0,68,0,0,0,0,10,0,-1,0,0]; press down; tap 233 202; press enter; until view.race.distance >= 4310 3s; expect view.race.repairMs > 0; expect view.race.energy > 68";

function replay(script: string, vibration: number, flashes: boolean) {
  game.sim.storage.set("sound","music");
  game.sim.storage.set("flashes",flashes);
  game.sim.storage.set("vibration",vibration);
  session.relaunch();
  trace.pulses = trace.edges = 0;
  session.run(script + "; expect no warning /graphics pool/; expect no warning /hazard/");
  const score = ["RaceTheme","RaceLead","RaceBoost","RaceDraft","RaceFinal"].map(k => resolvePath(game.sim, "Rez.Audios."+k));
  const clips = game.sim.sounds.filter(e => e.kind === "clip");
  assert.ok(clips.length > 0 && clips.every(c => score.includes(c.sym)), "Only music should play");
  console.log(script === arena ? "Combat" : "Repair", {vibration,flashes,pulses:trace.pulses,edges:trace.edges,music:clips.length});
  assert.equal(trace.edges > 0, flashes);
  assert.equal(trace.pulses > 0, vibration === 2 || (vibration === 1 && script === arena));
  assert.ok(trace.edges <= 16 && trace.pulses <= 3);
}

replay(arena,0,false);
replay(arena,1,true);
replay(flight,0,true);
replay(flight,1,false);
replay(flight,2,false);
