import assert from "node:assert/strict";
import { join } from "node:path";
import { isReleaseBuild } from "../../tools/monkeyjump/src/prg/reader.ts";
import { Session } from "../../tools/monkeyjump/src/session.ts";
import { resolvePath } from "../../tools/monkeyjump/src/sim/debug.ts";
import { toNum } from "../../tools/monkeyjump/src/vm/vm.ts";
import suite from "./perf.json";

const session = new Session(Bun.argv[2] ?? join(import.meta.dir, suite.prg)).start();
const { sim } = session;
assert.ok(isReleaseBuild(sim.prg), "Use the release build for frame timing");
const read = (path: string) => toNum(resolvePath(sim, "view." + path));
const frameMs = () => sim.frames.at(-1)!.startUs / 1000;
const race = "race.elapsed";
const classic = "game.clock";
const intervals = [50, 100, 101, 120, 150, 250];

function checkClock(path: string, ms: number) {
  sim.profile.costs.frameMin!.us = ms * 1000;
  session.run("frames 1");
  const start = frameMs();
  const before = read(path);
  session.run("frames 4");
  const elapsed = read(path) - before;
  const actual = frameMs() - start;
  assert.ok(Math.abs(actual - 4 * ms) < 1, `Expected four ${ms} ms frames, got ${actual} ms`);
  assert.ok(Math.abs(elapsed - actual) <= 1, `${path} advanced ${elapsed} ms over ${actual} ms at ${ms} ms/frame`);
  console.log(path, ms, "ms/frame,", elapsed, "ms advanced");
}

function checkPause(path: string, pause: string, resume: string) {
  const paused = read(path);
  session.run(pause);
  session.run("wait 4s");
  assert.equal(read(path), paused);
  session.run(resume);
  assert.ok(Math.abs(read(path) - paused) <= 1, `${path} included paused time`);
  sim.profile.costs.frameMin!.us = 5_000_000;
  session.run("frames 1");
  const beforeHang = read(path);
  sim.profile.costs.frameMin!.us = 150_000;
  session.run("frames 1");
  assert.ok(Math.abs(read(path) - beforeHang) <= 300, `${path} counted a five-second stall`);
  checkClock(path, 150);
}

sim.profile.costs.frameMin!.us = 150_000;
sim.tap(165, 395);
session.run("frames 1; expect view.race.mode == 1");
const start = frameMs();
assert.ok(Math.abs(read(race) + 2400) <= 1);
checkClock(race, 101);
session.run("until view.race.mode == 2 2s; expect view.race.mode == 2");
assert.ok(Math.abs(frameMs() - start - read(race) - 2400) <= 1);
session.run("drag 386 240 386 240 300; expect view.race.target > 0.4");
for (const ms of intervals) checkClock(race, ms);
session.run("expect view.race.distance > 600; press down; expect view.race.pedal == -1");
checkPause(race, "tap 233 65; expect view.race.mode == 3", "tap 233 110; expect view.race.mode == 2");

sim.profile.costs.frameMin!.us = 250_000;
session.run("storage set circuit-v1 [31820,9590000,262000,0,0,100,0,0,0,0,24,0,-1,0,0]");
session.run("tap 233 65; tap 233 202; tap 233 110; until view.race.mode == 4 1s; expect view.race.mode == 4");
const finish = read(race);
assert.ok(finish > 31820 && finish <= 31900, `Race ran past the line to ${finish} ms`);
session.run("wait 3s");
assert.equal(read(race), finish);
assert.equal(sim.storage.get("circuit-best"), finish);

session.run("storage set circuit-v1 [3000,615000,262000,-5500,-5500,1,0,0,0,0,1,0,-1,0,0]");
session.run("press back; press down; tap 233 202; tap 233 110; until view.race.mode == 5 1s; expect view.race.mode == 5");
const wreck = read(race);
assert.ok(wreck > 3000 && wreck <= 3080, `Race continued after wreck to ${wreck} ms`);
session.run("frames 2");
assert.equal(read(race), wreck);

session.run("press back; press down; tap 233 308; tap 233 240; expect view.game.mode == 1");
for (const ms of intervals) checkClock(classic, ms);
session.run("expect view.game.score == 100; press down; expect view.game.lane == 2");
checkPause(classic, "suspend 5s; expect view.game.mode == 2", "tap 233 122; expect view.game.mode == 1");
assert.ok(!sim.crash, JSON.stringify(sim.crash));
assert.deepEqual(sim.warnings, []);
console.log("Countdown, controls, pause, resume, finish, wreck and Classic checked");
