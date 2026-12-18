import assert from "node:assert/strict";
import { RaceTest } from "./playtest.ts";
import { MFloat } from "../../tools/monkeyjump/src/vm/values.ts";

const game = new RaceTest();
const {session, sim} = game;
session.run("press enter; until view.race.elapsed >= 150 4s");
const r = game.race;
const n = (key: string) => game.n(r,key);
sim.dragPath([[80, 260], [80, 260]], 750);
session.run("press up; wait 140ms");
assert.equal(n("pedal"),1);
assert.ok(n("target") < -.5);
session.run("press back");
assert.equal(n("attack"),2);
assert.equal(n("mode"),2);
session.run("wait 160ms");
const peak = n("speed");
session.run("press down; wait 210ms");
assert.equal(n("pedal"),-1);
assert.ok(n("speed") < peak-65);
session.run("press up; wait 540ms");
assert.equal(n("pedal"),1);
assert.ok(n("speed") > 110);
assert.equal(n("stick"), 0);
const target = n("target");
assert.ok(target < -.5);
console.log("Hold left, accelerate, spin, brake, accelerate and keep the lane after lifting");
session.run("press down; until view.race.speed == 0 2s");
assert.ok(Math.abs(n("target") - target) < .1);
assert.equal(n("hits"), 0);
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
session.run("expect view.race.speed == 0; press enter; until view.race.speed >= 80 1s; expect view.race.energy == 100");
session.run("expect no warning /graphics pool/; expect no warning /hazard/");
console.log("Nose camera selection survives relaunch and releasing the brake costs no energy");

const held = game.race;
const lane = () => Math.round(game.n(held, "target") / .54) + 0;
const settle = () => {
  game.call(held, "steer", new MFloat(0));
  game.set(held, "gaps", Array.from({ length: 5 }, (_, i) => new MFloat(i - 1000)));
  session.run("wait 80ms");
};
const touch = (name: string, x: number, y = 250) => game.sim.callback(name, () => {
  const event = game.vm.newObject(game.vm.nativeClass("Toybox.WatchUi.ClickEvent"));
  event.nat = { coords: [x, y], type: 0 };
  return game.vm.callValue(game.get(game.sim.views.at(-1)!.delegate!, name), [event]);
});
session.run("until view.race.speed >= 200 4s");
settle();
const kept = game.n(held, "target");
game.sim.dragPath([[150, 250], [150, 250], [330, 250]], 160);
session.run("wait 270ms");
assert.ok(game.n(held, "drift") === 1 && Math.abs(game.n(held, "target") - kept) < .02, "a flick kept the line it started from");
session.run("until view.race.drift == 0 3s");
for (const x of [20, 116, 225, 241, 350, 446]) for (const y of [110, 250, 375, 440]) {
  if (Math.hypot(x - 233, y - 233) > 232) continue;
  settle();
  session.run(`tap ${x} ${y}; wait 60ms`);
  assert.equal(lane(), x < 233 ? -1 : 1, `pressed ${x}, ${y}`);
  assert.equal(game.n(held, "attack"), 0);
}
console.log("Any press below the top panel moves the car one lane to its side, wherever it lands");
settle();
touch("onTap", 300);
assert.equal(lane(), 1, "a tap that reached no Selectable");
touch("onHold", 200);
assert.equal(lane(), 0, "a hold that reached no Selectable");
touch("onRelease", 200);
assert.equal(lane(), 0);
settle();
game.sim.dragPath([[100, 250], [100, 250]], 1600);
session.run("wait 60ms");
assert.equal(lane(), -1);
session.run("wait 1300ms");
assert.equal(lane(), -1, "holding stops at the outer lane");
session.run("wait 350ms");
game.sim.dragPath([[350, 250], [350, 250]], 500);
session.run("wait 200ms");
assert.equal(lane(), 0);
session.run("wait 260ms");
assert.equal(lane(), 1, "holding carries on to the next lane");
session.run("wait 100ms");
console.log("A touch that misses the Selectables counts too, holding goes on to the next lane, and a flick still slides");
touch("onHold", 233, 60);
session.run("expect view.race.mode == 2");
touch("onRelease", 233, 60);
session.run("expect view.race.mode == 3");
touch("onRelease", 233, 110);
session.run("expect view.race.mode == 2");
console.log("The panel and the menu answer a press when it lifts, however long it was");

const still = new RaceTest();
const alone = () => {
  const r = still.start(0);
  still.set(r, "gaps", Array.from({ length: 5 }, (_, i) => new MFloat(i - 1000)));
  return r;
};
let lone = alone();
const steps = (ms: number, seen: () => void) => { for (let t = 0; t < ms; t += 40) { still.call(lone, "step", 40); seen(); } };
const where = () => still.n(lone, "line");
for (const side of [0, -1, 1]) {
  lone = alone();
  if (side) still.call(lone, "shift", side);
  steps(800, () => {});
  let off = 0, bends = 0;
  steps(5200, () => {
    off = Math.max(off, Math.abs(where() - side * .54));
    bends = Math.max(bends, Math.abs(still.n(lone, "bend")));
  });
  assert.ok(bends > .9 && off < .05, `lane ${side} strayed ${off} in a bend of ${bends}`);
}
console.log("The car holds its lane through full bends");
for (const from of [-1, 0, 1]) for (const side of [-1, 1]) {
  lone = alone();
  still.set(lone, "elapsed", 2000);
  still.set(lone, "speed", new MFloat(262));
  for (const key of ["line", "target"]) still.set(lone, key, new MFloat(from * .54));
  still.set(still.get(lone, "field"), "inRange", side < 0 ? 1 : 2);
  still.call(lone, "shift", side);
  const to = Math.max(-1, Math.min(1, from + side));
  if (to !== from) assert.equal(still.n(lone, "attack"), side);
  steps(900, () => {});
  assert.ok(Math.abs(where() - to * .54) < .02 && still.n(lone, "hits") === 0, `a slam from lane ${from} ended at ${where()}`);
}
console.log("Steering into a rival slams it and still ends on the lane, off the rail");
lone = alone();
const course = still.get(lone, "course");
while (still.n(course, "stunt") !== 4) steps(40, () => {});
steps(200, () => {});
for (const [side, at] of [[1, .5], [-1, 0], [-1, -.5]] as const) {
  still.call(lone, "shift", side);
  steps(400, () => {});
  assert.ok(Math.abs(where() - at) < .02, `rolled to ${where()}`);
}
console.log("In the tube one press rolls the car a quarter turn");

game.call(game.view, "raceRoute", [1,1,48,218,0,420,218,6,364,148,0], 1);
for (const at of [-300, 30]) {
  session.run(`until view.race.elapsed >= ${at} 5s; expect view.race.course.channel == 6`);
  const world = game.get(game.view, "<globals/RaceView/<>world>");
  assert.equal(game.n(world, "<globals/RaceWorld/<>advance>"), 68);
}
session.run("expect no warning /graphics pool/; expect no warning /hazard/");
console.log("A hand-drawn half-pipe is visible from the nose through the countdown and launch");
