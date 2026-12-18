import assert from "node:assert/strict";
import { MFloat } from "../../tools/monkeyjump/src/vm/values.ts";
import { RaceTest } from "./playtest.ts";
import { generatedCourse, sampleCourse } from "./sample-course.ts";

for (const lap of [1, 2, 3]) {
  const { sections, metres, pads } = sampleCourse("circuit", lap);
  assert.equal(metres, 3200);
  assert.equal(sections.find(s => s.kind === 1)?.hand, lap === 2 ? -1 : 1);
  assert.equal(sections.find(s => s.start === 896)?.kind, lap === 1 ? 4 : 5);
  assert.equal(pads[0]?.metre, 310);
}

const run = sampleCourse("long-run", 1);
assert.equal(run.metres, 19200);
assert.equal(run.sections.filter(s => s.kind === 3).length, 7);
assert.equal(run.sections.find(s => s.start === 5760)?.end, 6420);
for (const [i, s] of run.sections.entries()) {
  assert.equal(s.start, run.sections[i - 1]?.end ?? 0);
  assert.ok(s.end > s.start);
}
assert.equal(run.sections.at(-1)?.end, run.metres);

const game = new RaceTest();
for (const [name, lap] of [["circuit", 2], ["circuit", 3], ["long-run", 1]] as const) {
  const course = sampleCourse(name, lap);
  const moving = game.create("Course");
  for (const section of course.sections.filter(s => s.kind === 5)) {
    for (const metres of [section.start-1, section.start, section.start+0.5, section.end-256.5,
      section.end-256, section.end-160, section.end-0.5, section.end, section.end+68]) {
      const cold = game.create("Course");
      const distance = new MFloat((lap-1)*course.metres + metres);
      for (const cursor of [moving, cold]) game.call(cursor,"locate",distance,name === "long-run",lap);
      for (const key of ["stunt","section","tubeEnd","launchGap","sky"]) {
        assert.equal(game.n(moving,key),game.n(cold,key),name+" at "+metres+" m, "+key);
      }
      if (game.n(moving,"stunt") === 4) {
        assert.equal(game.n(moving,"phase"),game.n(cold,"phase"));
        assert.equal(game.n(moving,"jumpSpan"),game.n(cold,"jumpSpan"));
      }
    }
  }
}

const relay = sampleCourse(generatedCourse("league:2"), 1);
assert.ok(relay.sections.some(s => s.kind === 6));
assert.ok(relay.sections.some(s => s.kind === 7));
assert.ok(relay.sections.some(s => s.narrow && s.kind === 3 && s.end - s.start === 896));
const today = generatedCourse("daily:2026-12-12");
assert.equal(today[1], 3);
assert.notDeepEqual(generatedCourse("daily:2026-12-13"), today);
assert.throws(() => generatedCourse("daily:2026-02-30"), /UTC date/);
assert.throws(() => generatedCourse("league:13"), /league:12/);
assert.throws(() => generatedCourse("survival:1:6"), /one-based stage/);
assert.notDeepEqual(generatedCourse("survival:102:1"), generatedCourse("survival:102:5"));
assert.notDeepEqual(generatedCourse("endless:65535:1"), generatedCourse("endless:65535:2"));

const triangle = [1, 3, 20, 20, 4, 160, 20, 0, 340, 350, 1];
const closed = sampleCourse(triangle, 3);
assert.equal(closed.heading.length * 8, closed.metres);
assert.equal(closed.heading[0], Math.PI / 2);
assert.equal(closed.heading.at(-1), Math.atan2(-320, 330));
assert.ok(closed.sections.some(s => s.kind === 4));

const variety = sampleCourse([1, 1, 0, 0, 0, 24, 45, 6, 56, 60, 7, 85, 45, 8, 92, 132, 9], 1);
assert.deepEqual(variety.sections.map(s => [s.kind, s.start, s.end]), [[6, 0, 960], [7, 960, 1856], [0, 1856, 2752]]);
assert.deepEqual(variety.pads.slice(2, 4), [
  { metre: 1110, lane: Math.fround(.53), repair: false },
  { metre: 1510, lane: Math.fround(-.53), repair: false },
]);
assert.equal(variety.pads.at(-1)?.repair, true);
assert.throws(() => sampleCourse([1, 1, 0, 0, 0, 30, 10, 10], 1), /Invalid route/);
const max = [1, 1];
for (let x = 0; x < 48; x++) max.push(x, 0, 0);
assert.equal(sampleCourse(max, 1).metres, 47 * 128);
assert.throws(() => sampleCourse([...max, 48, 0, 0], 1), /48/);
assert.throws(() => sampleCourse([1, 1, 0, 0, 0, 0, 0, 5], 1), /differ/);
assert.throws(() => sampleCourse("long-run", 2), /Lap/);
console.log("Verified circuit, Long Run, league, daily, survival, endless, closing edge and Builder limits.");
