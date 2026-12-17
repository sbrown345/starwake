import assert from "node:assert/strict";
import { MFloat, type Value } from "../../tools/monkeyjump/src/vm/values.ts";
import { toNum } from "../../tools/monkeyjump/src/vm/vm.ts";
import { Event, RaceTest } from "./playtest.ts";

const b = new RaceTest();

function field(r: Value) { return b.get(r, "field"); }
function path(r: Value) { return b.get(b.get(b.get(r, "course"), "route"), "data"); }
function restored() {
  const r = b.create("Race");
  assert.equal(b.call(r, "restore"), true);
  assert.equal(b.n(r, "mode"), 3);
  return r;
}

function checkpoint(r: Value) {
  assert.equal(b.call(r, "save"), true);
  const resume = restored();
  for (const k of ["elapsed", "tune", "energy", "kind", "nextPad", "lap", "travelled", "drift", "branch", "boostMs", "attackMs"]) {
    assert.equal(b.n(r, k), b.n(resume, k), k);
  }
  for (const k of ["distance", "line", "velocity", "speed", "heading", "trim"]) {
    assert.ok(Math.abs(b.n(r, k) - b.n(resume, k)) < .01, k);
  }
  for (const k of ["health", "live", "seed", "route", "order", "pilots", "kos", "ram", "speed"]) {
    assert.deepEqual(b.get(field(resume), k), b.get(field(r), k), k);
  }
  if (b.get(b.get(r, "course"), "route")) assert.deepEqual(path(resume), path(r));
  if (b.get(r,"ghost")) assert.deepEqual(b.get(b.get(resume,"ghost"),"run"), b.get(b.get(r,"ghost"),"run"));
  b.set(resume, "mode", 2);
  return resume;
}

function series(kind: Event, rounds: number) {
  let r = b.start(kind, kind === Event.Revenge ? 4 : 0, 0, 3737);
  let reserve = 100;
  const roster = [...b.get(field(r), "pilots") as number[]];
  assert.equal(new Set(roster).size, 5);
  for (let stage = 0; stage < rounds; stage++) {
    if (stage) {
      const next = b.create("Tour");
      assert.equal(b.call(next, "resume", kind), true);
      assert.equal(b.n(next, "leg"), stage);
      r = b.go(next);
      assert.deepEqual(b.get(field(r), "pilots"), roster);
    }
    if (kind === Event.Gauntlet) assert.equal(b.n(r, "energy"), reserve);
    if (kind === Event.Revenge) assert.ok(roster.includes(4));
    const finish = b.drive(r, "line");
    assert.equal(finish.mode, 4);
    reserve = finish.energy;
    const tour = b.get(r, "tour");
    b.call(tour, "complete", r);
    assert.equal(b.n(tour, "leg"), stage+1);
    assert.equal(b.get(tour, "qualified"), true);
    if (kind === Event.Revenge) assert.ok(b.n(tour, "wins") <= stage+1);
    if (kind === Event.Championship) assert.equal(b.n(tour, "rank"), 1);
  }
  assert.equal(b.call(b.create("Tour"), "resume", kind), false);
  console.log("Completed series", kind, "through", rounds, "stages, restoring standings between races");
}

series(Event.Championship, 4);
series(Event.Survival, 5);
series(Event.Revenge, 5);
series(Event.Gauntlet, 3);
const disqualified = b.start(Event.Survival, 0, 0, 91);
b.set(disqualified, "place", 6);
b.set(disqualified, "mode", 4);
b.call(b.get(disqualified,"tour"), "complete", disqualified);
assert.equal(b.get(b.get(disqualified,"tour"), "qualified"), false);

let arena = b.start(Event.DeathRace);
for (let i = 0; i < 3000 && b.n(arena,"mode") === 2; i++) {
  const gaps = b.get(arena, "gaps") as Value[];
  if (i === 12 || gaps.some(g => toNum(g) > 0 && toNum(g) < 24)) b.call(arena,"strike",2);
  b.call(arena,"step",40);
  if (i === 24 || i === 215) arena = checkpoint(arena);
}
assert.equal(b.n(arena,"mode"),4);
assert.equal(b.n(field(arena),"count"),0);
assert.ok(b.n(field(arena),"kos") >= 1);
const survival = b.start(Event.Eliminator);
assert.equal(b.drive(survival,"line").mode,4);
assert.equal(b.n(field(survival),"count"),0);
const cutoff = b.start(Event.Eliminator);
b.set(field(cutoff),"cutAt",40);
b.call(cutoff,"step",40);
assert.equal(b.n(cutoff,"mode"),5);
const remote = b.start(Event.Eliminator);
(b.get(remote, "gaps") as Value[])[0] = new MFloat(-500);
b.set(field(remote), "cutAt", 40);
b.set(remote, "event", 0);
b.call(remote, "step", 40);
assert.equal(b.n(field(remote), "count"), 4);
assert.equal(b.n(field(remote), "kos"), 0);
assert.equal(b.n(remote, "event"), 0);
const sudden = b.start(Event.SuddenDeath);
b.set(sudden, "energy", 69);
for (let i = 0; i < 24; i++) assert.equal(b.call(sudden, "repairPad", i), false);
assert.ok(b.drive(sudden,"centre").energy <= 69);
console.log("Death Race, timed cuts, last place elimination and Sudden Death passed");

const dates = new Set<string>();
for (let day = 20700; day < 21066; day++) {
  const sketch = path(b.start(Event.Daily, 0, 0, day));
  assert.ok(Array.isArray(sketch));
  assert.equal(sketch[1], 3);
  dates.add(JSON.stringify(sketch));
  if (day % 25 === 0) assert.deepEqual(path(b.start(Event.Daily,0,0,day)), sketch);
}
assert.equal(dates.size,366);
const endless = b.start(Event.Endless,0,1,3737);
const initial = path(endless);
const leg = b.drive(endless,"finger",40,115000);
assert.equal(leg.mode,2);
assert.ok(b.n(endless,"travelled") > 25000);
assert.notDeepEqual(path(endless), initial);
const road = checkpoint(endless);
assert.equal(b.drive(road,"line",40,25000).mode,2);
assert.ok(b.n(road,"travelled") > b.n(endless,"travelled"));
console.log("366 different daily seeds and a continuous road", b.n(road,"travelled") + Math.floor(b.n(road,"distance")), "m");

const run = b.start(Event.Quick);
const time = b.drive(run,"line",40,70000,true).time;
assert.equal(b.sim.storage.get("circuit-best"), time);
const ghost = b.start(Event.Ghost);
const record = b.get(ghost,"ghost");
assert.equal(b.n(record,"previous"),time);
assert.ok(b.n(b.get(b.view,"coach"),"runs") > 0);
b.drive(ghost,"centre",33,4400);
assert.ok(b.n(record,"metres") > 500);
assert.ok(b.n(record,"lead") < 0);
const resumed = checkpoint(ghost);
assert.ok(Math.abs(b.n(b.get(resumed,"ghost"),"metres")-b.n(record,"metres")) < 1);
assert.equal(b.n(b.get(resumed, "ghost"), "lead"), b.n(record, "lead"));
assert.equal(b.call(b.get(resumed,"ghost"),"commit",9000),false);
assert.equal(b.n(b.get(b.start(Event.Ghost,1),"ghost"),"previous"),0);
console.log("PB, playback with a different frame step, split, checkpoint and course separation passed");

const r = b.start(Event.Quick,0,-4);
b.drive(r,"centre",40,1400);
assert.ok(b.n(r,"speed") > 160);
b.call(r,"flick",1);
b.call(r,"steer",new MFloat(.49));
b.call(r,"step",40);
assert.equal(b.n(r,"drift"),1);
checkpoint(r);
const state = b.sim.storage.get("circuit-v1");
assert.ok(Array.isArray(state));
for (const [part, index, value] of [
  [1, 1, 55], [3, 17, 8], [4, 13, 900], [5, 11, 9], [5, 8, 12], [7, 0, 0],
  [4, 0, -2147483648], [6, 5, 1000000000], [7, 1, 6144],
] as const) {
  const corrupt: Value[] = structuredClone(state);
  const chunk: Value | undefined = corrupt[part];
  assert.ok(Array.isArray(chunk));
  chunk[index] = value;
  b.sim.storage.set("circuit-v1", corrupt);
  assert.equal(b.call(b.create("Race"), "restore"), false);
}
for (const corrupt of [null, [], [-2,0,0,0,0,0,0,0], [1,1,"x",0,0,100,0,0,0,0,1]]) {
  b.sim.storage.set("circuit-v1", corrupt);
  assert.equal(b.call(b.create("Race"), "restore"), false);
}
const legacy = [2000,500000,242000,0,0,86,0,0,0,0,1];
for (const save of [legacy, [...legacy,0,-1,0,0], [...legacy,1,-1,0,0,1,1,1,80,190,0,312,240,5]]) {
  b.sim.storage.set("circuit-v1", save);
  const old = restored();
  assert.equal(b.n(old,"energy"),86);
  assert.equal(b.n(old,"distance"),500);
}
console.log("Drift persistence, malformed data and all three legacy checkpoint shapes passed");
