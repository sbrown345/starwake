import assert from "node:assert/strict";
import { Event, RaceTest } from "./playtest.ts";

const RACES = 12;
const test = new RaceTest();

function beginner(pick: number, period: number, seed: number) {
  const r = test.start(Event.Quick, pick);
  const random = () => (seed = (seed * 48271) % 2147483647) / 2147483647;
  let lookAt = 700;
  while (test.n(r, "mode") === 2) {
    if (test.n(r, "elapsed") >= lookAt) {
      lookAt += 600 + random() * 700;
      const away = test.n(r, "padLane") - test.n(r, "line");
      if (random() < .2) test.press(random() < .5 ? -1 : 1);
      else if (Math.abs(away) > .27) test.press(Math.sign(away));
    }
    test.call(r, "step", period);
  }
  return test.drive(r, "centre", period);
}

for (const [name, pick] of [["3 laps", 0], ["19.2 km", 1]] as const) {
  const races = Array.from({ length: RACES }, (_, i) => 30 + i);
  const run = (style: "centre" | "boost" | "line" | "finger") => races.map(ms => test.drive(test.start(Event.Quick, pick), style, ms));
  const results = { handsOff: run("centre"), onlyStart: run("boost"), beginner: races.map(ms => beginner(pick, ms, 77 + ms * 991)),
    presses: run("finger"), drifts: run("line") };
  const places = (style: keyof typeof results) => results[style].map(r => r.place);
  for (const style of Object.keys(results) as (keyof typeof results)[]) {
    const mean = results[style].reduce((sum, r) => sum + r.time, 0) / RACES / 1000;
    console.log(name, style, "places", places(style).join(" "), "mean", mean.toFixed(2), "s");
  }
  assert.ok(results.handsOff.every(r => r.mode === 4 && r.place > 1), "hands off finishes but never wins");
  assert.ok(places("handsOff").filter(p => p >= 4).length > RACES / 2, "hands off usually ends in the back half");
  assert.ok(places("onlyStart").every(p => p > 1), "START alone never wins");
  assert.ok(places("beginner").every(p => p <= 4) && places("beginner").filter(p => p <= 3).length > RACES / 2, "rough steering ends mid-pack or better");
  assert.ok(places("presses").every(p => p === 1) && places("drifts").every(p => p === 1), "aimed driving wins");
  assert.ok(results.drifts.every(r => r.slides > 0 && r.boosts > 0));
}

const play = test.session;
const taught = () => test.sim.storage.get("hud-tips");
const showing = () => test.n(test.get(test.view, "<globals/RaceView/<>hud>"), "<globals/RaceHud/<>tipUntil>") > test.n(test.race, "elapsed");
play.run("storage delete hud-tips; relaunch; press enter; until view.race.elapsed >= 900 9s");
assert.equal(showing(), true, "LOCK is explained in the first race");
play.run("until view.race.distance >= 4200 25s");
assert.equal(showing(), true, "360° is explained in the first tube");
play.run("until view.race.mode == 4 40s; wait 6s");
assert.equal(taught(), 1 << 6 | 1 << 9);
play.run("relaunch; press enter; until view.race.elapsed >= 900 9s");
assert.equal(showing(), false, "the second race explains nothing");
console.log("LOCK and 360° are explained once");
