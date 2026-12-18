import assert from "node:assert/strict";
import { RaceTest } from "./playtest.ts";
import { MFloat } from "../../tools/monkeyjump/src/vm/values.ts";

const game = new RaceTest();
const {session, sim} = game;
session.run("press enter; until view.race.elapsed >= 150 4s");
const r = game.race;
const n = (key: string) => game.n(r,key);
const hold: [number, number][] = Array.from({ length: 16 }, (_, i) => i < 12 ? [80, 260] : [386, 252]);
sim.dragPath(hold, 750);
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
assert.equal(n("stick"), 0);
const target = n("target");
assert.ok(target > .3);
console.log("One touch held left then right, accelerate, spin, brake, accelerate and keep the line after lifting");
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
session.run("expect view.race.speed == 0; tap 233 383; until view.race.speed >= 80 1s; expect view.race.energy == 100");
session.run("expect no warning /graphics pool/; expect no warning /hazard/");
console.log("Nose camera selection survives relaunch and releasing the brake costs no energy");

const held = game.race;
const aim = () => game.n(held, "target");
const spot = (x: number) => Math.max(-.86, Math.min(.86, (x - 233) / 162));
const COLUMN_SLIP = 12 / 162 + 1e-6;
const near = (x: number, slack = 1e-6) => assert.ok(Math.abs(aim() - spot(x)) < slack, `aimed at ${aim()}, pressed ${spot(x)}`);
const settle = () => game.call(held, "steer", new MFloat(0));
const touch = (name: string, x: number, y = 250) => game.sim.callback(name, () => {
  const event = game.vm.newObject(game.vm.nativeClass("Toybox.WatchUi.ClickEvent"));
  event.nat = { coords: [x, y], type: 0 };
  return game.vm.callValue(game.get(game.sim.views.at(-1)!.delegate!, name), [event]);
});
session.run("tap 350 250");
near(350, COLUMN_SLIP);
touch("onRelease", 150);
near(150);
touch("onRelease", 20);
near(20, .3);
session.run("wait 200ms");
const landing = (x: number, ms: number) => {
  game.sim.dragPath([[x, 250], [x, 250]], ms);
  session.run("wait 60ms");
};
landing(300, 1500);
near(300, COLUMN_SLIP);
const early = aim();
session.run("wait 1200ms");
assert.ok(aim() === early && game.n(held, "stick") === 0, "a finger that stays down holds the car there");
session.run("wait 400ms");
assert.equal(aim(), early);
settle();
settle();
const kept = aim();
game.sim.dragPath([[150, 250], [150, 250], [330, 250]], 160);
session.run("wait 70ms");
near(150, .25);
session.run("wait 200ms");
assert.ok(game.n(held, "drift") === 1 && Math.abs(aim() - kept) < .02, "a flick kept the line it started from");
session.run("until view.race.drift == 0 3s");
touch("onRelease", 330);
session.run("drag 130 250 330 250 900; wait 200ms");
near(330, .25);
console.log("The car answers a finger as it lands, stays where the finger stays, and follows it when it slides");
settle();
const hits = game.n(held, "hits");
touch("onHold", 450);
let rail = 0;
for (let i = 0; i < 9; i++) {
  session.run("wait 100ms");
  rail = Math.max(rail, game.n(held, "line"));
}
touch("onRelease", 450);
assert.ok(rail > .6 && game.n(held, "hits") === hits, `reached ${rail} with ${game.n(held, "hits") - hits} hits, rival ${game.n(held, "hitRival")}`);
assert.ok(rail <= .88);
console.log("Holding at the far edge for 0.9 s takes the car to", rail.toFixed(2), "of the road, short of the rail");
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
for (const x of [233, 120, 346]) {
  lone = alone();
  still.call(still.view, "tap", x, 250);
  steps(800, () => {});
  let off = 0, bends = 0;
  steps(5200, () => {
    off = Math.max(off, Math.abs(where() - (x - 233) / 162));
    bends = Math.max(bends, Math.abs(still.n(lone, "bend")));
  });
  assert.ok(bends > .9 && off < .05, `tapped ${x}, strayed ${off} in a bend of ${bends}`);
}
console.log("One tap holds its place on the road through full bends");
const course = still.get(lone, "course");
while (still.n(course, "stunt") !== 4) steps(40, () => {});
steps(200, () => {});
for (const x of [395, 152, 314]) {
  const from = where();
  still.call(still.view, "tap", x, 250);
  steps(400, () => {});
  const rolled = where() - from;
  assert.ok(Math.abs(rolled - (x - 233) / 324) < .02, `tapped ${x}, rolled ${rolled}`);
}
console.log("In the tube one tap rolls the car to the side pressed, up to a quarter turn");

game.call(game.view, "raceRoute", [1,1,48,218,0,420,218,6,364,148,0], 1);
for (const at of [-300, 30]) {
  session.run(`until view.race.elapsed >= ${at} 5s; expect view.race.course.channel == 6`);
  const world = game.get(game.view, "<globals/RaceView/<>world>");
  assert.equal(game.n(world, "<globals/RaceWorld/<>advance>"), 68);
}
session.run("expect no warning /graphics pool/; expect no warning /hazard/");
console.log("A hand-drawn half-pipe is visible from the nose through the countdown and launch");

const wheel = new RaceTest();
wheel.session.run("storage set wrist true; relaunch; press enter; until view.race.elapsed >= 300 4s");
const FULL_TURN = 0.175;
const lane = () => wheel.n(wheel.race, "target");
const turnTo = (heading: number) => wheel.session.run(`heading ${heading}; wait 200ms`);
const north = 6.2;
turnTo(north);
const began = lane();
turnTo(north + FULL_TURN / 2 - 2 * Math.PI);
assert.ok(Math.abs(lane() - began - .5) < .02, `half a turn right, past north, moved ${lane() - began}`);
turnTo(north + 3 * FULL_TURN - 2 * Math.PI);
assert.ok(Math.abs(lane() - .86) < .01);
turnTo(north + 2 * FULL_TURN - 2 * Math.PI);
assert.ok(Math.abs(lane()) < .02, `turning back from past the edge left it at ${lane()}`);
wheel.session.run("tap 173 250; wait 300ms");
assert.ok(Math.abs(lane() - (173 - 233) / 162) < .08, "a tap moves the car and becomes the wrist's new centre");
wheel.session.run("expect no warning /graphics pool/; expect no warning /hazard/");
console.log("Turning the watch 5 degrees moves the car half the road, and turning back from past the edge answers at once");
