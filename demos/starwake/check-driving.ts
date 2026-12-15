import assert from "node:assert/strict";
import { MFloat, type Value } from "../../tools/monkeyjump/src/vm/values.ts";
import { RaceTest } from "./playtest.ts";

const test = new RaceTest();

function approach(metres: number, line = 0, route?: number[]) {
  const r = test.create("Race");
  const lane = Math.round(line * 10000);
  const next = Math.max(0, Math.ceil((metres - 310) / 400));
  const state = [Math.round(600 + metres / .262), metres * 1000, 262000, lane, lane,
    100, 0, 0, 0, 0, next, route ? 1 : 0, -1, 0, 0];
  if (route) state.push(1, ...route);
  test.sim.storage.set("circuit-v1", state);
  assert.equal(test.call(r, "restore"), true);
  test.set(r, "mode", 2);
  test.call(r, "step", 0);
  test.set(r, "gaps", Array.from({ length: 5 }, (_, i) => new MFloat(i - 1000)));
  return r;
}

function drive(r: Value, steps = 1) {
  for (let i = 0; i < steps; i++) test.call(r, "step", 40);
}

const straight = [1,1,2,229,0,430,229,0];
const launch: number[] = [];
const cruise: number[] = [];
for (const gear of [-7, 0, 7]) {
  const grid = approach(0, 0, straight);
  test.set(grid, "speed", new MFloat(0));
  test.set(grid, "tune", gear);
  drive(grid, 15);
  launch.push(test.n(grid, "speed"));
  test.call(grid, "boost");
  assert.equal(test.n(grid, "energy"), 100);

  const run = approach(1200, 0, straight);
  test.set(run, "tune", gear);
  drive(run, 8);
  cruise.push(test.n(run, "speed"));
  test.call(run, "boost");
  test.call(run, "boost");
  drive(run, 8);
  assert.equal(test.n(run, "boosts"), 1);
  assert.equal(test.n(run, "energy"), 80);
  assert.equal(test.n(run, "speed"), 356);
}
assert.ok(launch[0]! > launch[1]! && launch[1]! > launch[2]!);
assert.deepEqual(cruise, [237.5, 262, 286.5]);
console.log("Acceleration trades against top speed. Normal boost stays at 356 m/s.");

const grip = approach(302);
test.set(grip, "speed", new MFloat(340));
test.call(grip, "steer", new MFloat(-.9));
drive(grip);
assert.equal(test.n(grip, "drift"), -1);
const rail = approach(298, -.9);
test.call(rail, "flick", -1);
test.call(rail, "steer", new MFloat(-1));
drive(rail, 4);
assert.equal(test.get(rail, "rail"), true);
assert.equal(test.n(rail, "energy"), 95);
assert.ok(test.n(rail, "speed") > 280);
const feint = approach(16, 0, straight);
test.call(feint, "flick", 1);
drive(feint, 4);
test.hold(feint, -.1);
drive(feint, 2);
test.hold(feint, 0);
drive(feint, 2);
assert.equal(test.get(feint, "counter"), true);
assert.equal(test.n(feint, "drift"), 0);
assert.equal(test.n(feint, "boostMs"), 0);
console.log("High-speed grip loss, paid rail slides and no free straight-line flicks passed.");

const change = approach(1200, -.55, straight);
test.set(change, "gaps", Array.from({ length: 5 }, (_, i) => new MFloat(i - 1000)));
test.hold(change, 1);
let changeMs = 0;
while (test.n(change, "line") < .55) { drive(change); changeMs += 40; }
test.hold(change, 0);
let peak = 0;
for (let i = 0; i < 25; i++) { drive(change); peak = Math.max(peak, test.n(change, "line")); }
assert.ok(changeMs <= 600, "A full-stick lane change took " + changeMs + " ms");
assert.ok(peak < .85 && test.n(change, "hits") === 0, "Lifting on arrival ran on to " + peak);
console.log("Holding full stick crosses between pad lanes in", changeMs, "ms. Lifting on arrival runs on to", peak.toFixed(2), "without touching the rail.");

const times = [1, 0, -1].map(trim => {
  const jump = approach(1730);
  test.set(jump, "trim", new MFloat(trim));
  let ticks = 0;
  while (test.n(test.get(jump, "course"), "stunt") === 3 && ticks < 100) {
    drive(jump);
    ticks++;
  }
  assert.equal(test.n(jump, "trim"), 0);
  assert.equal(test.n(jump, "landings"), 1);
  assert.equal(test.n(jump, "boostMs"), 900);
  return ticks * 40;
});
assert.ok(times[0]! > times[1]! && times[1]! > times[2]!);
for (const [lane, boost, energy] of [[0, 1400, 100], [.47, 0, 100], [-.71, 0, 90]] as const) {
  const jump = approach(1497, lane, [1,1,36,200,0,144,200,0,205,200,3,355,200,9,412,240,0]);
  assert.equal(test.n(test.get(jump, "course"), "jumpSpan"), 896);
  drive(jump);
  assert.equal(test.n(jump, "boostMs"), boost);
  assert.equal(test.n(jump, "energy"), energy);
  assert.ok(Math.abs(test.n(jump, "line")) <= .56);
}
console.log("Precision touchdown and jump controls passed. Climb, neutral, dive in ms", times);

const pit = approach(1020, 0, [1,1,28,220,0,408,220,9]);
test.set(pit, "energy", 60);
drive(pit, 4);
const partial = test.n(pit, "energy");
assert.ok(partial > 60 && partial < 80);
drive(pit, 7);
assert.ok(test.n(pit, "energy") > partial && test.n(pit, "energy") <= 95);

for (const lane of [-.5, .5]) {
  const fork = approach(960, lane, [1,1,30,199,0,413,199,7,443,211,0]);
  drive(fork, 7);
  const distance = test.n(fork, "distance") - 960;
  assert.equal(test.n(fork, "cuts"), Number(lane > 0));
  const normal = test.n(fork, "speed") * .28;
  assert.ok(Math.abs(distance * (lane > 0 ? .82 : 1) - normal) < 1);
  test.hold(fork, -Math.sign(lane));
  drive(fork, 7);
  assert.equal(test.n(fork, "branch"), Math.sign(lane));
  assert.equal(Math.sign(test.n(fork, "line")), Math.sign(lane));
  if (lane > 0) assert.ok(test.n(fork, "energy") < 100);
}
console.log("Pit dwell, shortcut distance, branch lock and rail penalty passed.");

const pack = approach(1100);
const field = test.get(pack, "field");
test.set(field, "decideAt", test.n(pack, "elapsed") + 120);
test.set(field, "speed", [410, 390, 370, 350, 330]);
test.set(pack, "gaps", [-507, -506, -505, -504, -503].map(v => new MFloat(v)));
test.call(pack, "step", 100);
assert.deepEqual(test.get(field, "order"), [4, 3, 2, 1, 0]);
assert.equal(test.n(field, "leader"), 0);

const crossing = approach(1632);
test.set(crossing, "speed", new MFloat(505));
const cars = test.get(crossing, "field");
test.set(cars, "decideAt", test.n(crossing, "elapsed") + 120);
test.set(cars, "speed", [140, 260, 260, 260, 260]);
test.set(crossing, "gaps", [11, 120, 150, 180, 240].map(v => new MFloat(v)));
test.set(crossing, "lines", Array.from({ length: 5 }, () => new MFloat(0)));
test.call(crossing, "step", 100);
assert.equal(test.n(crossing, "hits"), 1);
assert.equal(test.n(crossing, "hitRival"), 0);
console.log("Five-way pass and swept contact at 100 ms frame time passed.");

const world = test.get(test.view, "<globals/RaceView/<>world>");
const camera = test.get(world, "<globals/RaceWorld/<>bonnet>");
const preview = approach(940, -.2, [1,1,0,0,0,190,0,0,211,139,6]);
const course = test.get(preview, "course");
const bend = test.n(course, "bend");
const ahead = test.call(camera, "sample", preview);
assert.equal(test.n(ahead, "edge"), 1);
assert.equal(test.n(course, "edge"), 0);
assert.equal(test.n(course, "bend"), bend);
const entry = approach(4070, .4);
assert.equal(test.n(test.call(camera, "sample", entry), "stunt"), 4);
assert.equal(test.n(test.get(entry, "course"), "stunt"), 0);
const seam = approach(3170);
assert.equal(test.n(test.call(camera, "sample", seam), "section"), 1);
assert.equal(test.n(seam, "lap"), 1);
assert.equal(test.n(test.get(seam, "course"), "section"), 99);
console.log("Nose camera crosses a custom edge, a tube entrance and a lap boundary independently of the driver.");

{
  const emptyLane = approach(300);
  test.set(emptyLane, "event", 0);
  test.call(emptyLane, "strike", 2);
  drive(emptyLane);
  assert.equal(test.n(emptyLane, "attack"), 2);
  assert.equal(test.n(emptyLane, "event"), 0, "A missed spin should have no impact cue");
  const full = approach(1000);
  test.set(full, "event", 0);
  drive(full);
  assert.equal(test.n(full, "event"), 0, "Full energy should not produce a repair cue");
  assert.equal(test.n(full, "repairMs"), 0);
  test.set(full, "energy", 84);
  drive(full);
  assert.ok(test.n(full, "energy") > 84);
  assert.equal(test.n(full, "event"), 4);
  assert.ok(test.n(full, "repairMs") > 0);
  test.set(full, "event", 0);
  drive(full, 4);
  assert.equal(test.n(full, "event"), 0, "Repair plays once per charge");
  console.log("Impacts require contact and repairs require energy gain");
}
