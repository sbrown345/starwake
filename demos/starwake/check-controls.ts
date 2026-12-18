import assert from "node:assert/strict";
import { RaceTest } from "./playtest.ts";

const game = new RaceTest();
const {session, sim} = game;
session.run("press enter; until view.race.elapsed >= 150 4s");
const r = game.race;
const n = (key: string) => game.n(r,key);
sim.drag(135, 260, 340, 252, 1500, 40);
session.run("press up; wait 140ms");
assert.equal(n("pedal"),1);
assert.ok(n("target") < -0.28);
session.run("press back");
assert.equal(n("attack"),2);
assert.equal(n("mode"),2);
assert.ok(n("target") < -0.10);
session.run("wait 160ms");
const peak = n("speed");
session.run("press down; wait 210ms");
assert.equal(n("pedal"),-1);
assert.ok(n("speed") < peak-65);
assert.ok(n("target") > 0);
session.run("press up; wait 540ms");
assert.equal(n("pedal"),1);
assert.ok(n("speed") > 110);
assert.ok(Math.abs(n("target") - (340-233)/162) < 0.001);
console.log("One continuous drag, accelerate, spin, brake, accelerate and finish at the right edge");
const target = n("target");
session.run("press down; until view.race.speed == 0 2s");
assert.equal(n("target"),target);
const stop = n("distance");
session.run("wait 350ms");
assert.equal(n("distance"),stop);
session.run("tap 233 65; expect view.race.mode == 3; tap 233 154; relaunch; press down; tap 233 202");
session.run("expect view.race.pedal == -1; press enter; wait 210ms; expect view.race.speed == 0");
session.run("press up; wait 350ms; expect view.race.speed > 80; hold up 850ms; expect view.race.mode == 3");
session.run("expect no warning /graphics pool/; expect no warning /hazard/");
console.log("Brake to rest, top HUD pause, save, cold start, accelerate and system menu");

session.run("tap 233 296; expect view.nose == true; tap 233 110; expect view.race.mode == 2");
session.run("tap 233 65; tap 233 296; expect view.nose == false; tap 233 296; relaunch; expect view.nose == true");
session.run("press enter; until view.race.elapsed >= 210 4s; press down; wait 400ms");
session.run("expect view.race.speed == 0; tap 233 383; until view.race.speed >= 80 1s; expect view.race.energy == 100");
session.run("expect no warning /graphics pool/; expect no warning /hazard/");
console.log("Nose camera selection survives relaunch and releasing the brake costs no energy");

game.call(game.view, "raceRoute", [1,1,48,218,0,420,218,6,364,148,0], 1);
for (const at of [-300, 30]) {
  session.run(`until view.race.elapsed >= ${at} 5s; expect view.race.course.channel == 6`);
  const world = game.get(game.view, "<globals/RaceView/<>world>");
  assert.equal(game.n(world, "<globals/RaceWorld/<>advance>"), 68);
}
session.run("expect no warning /graphics pool/; expect no warning /hazard/");
console.log("A hand-drawn half-pipe is visible from the nose through the countdown and launch");
