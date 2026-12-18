import assert from "node:assert/strict";
import { RaceTest, Event } from "./playtest.ts";

for (const exit of ["hold", "tap", "back", "hide", "menu", "replay"] as const) {
  const b = new RaceTest();
  const finish = b.drive(b.start(Event.Quick), "line", 40, 70000, true);
  assert.equal(finish.mode, 4);
  assert.equal(b.sim.storage.get("circuit-best"), finish.time);
  assert.ok(!b.sim.storage.has("driving") && !b.sim.storage.has("ghost-gp"));
  const crossing = b.sim.frames.at(-1)!;
  assert.ok(crossing.us < 60000, `Finish took ${crossing.us / 1000} ms`);
  switch (exit) {
    case "hold":
      b.session.run("wait 2200ms");
      assert.ok(!b.sim.storage.has("ghost-gp"));
      b.session.run("wait 600ms");
      break;
    case "tap": b.session.run("tap 233 233; wait 200ms"); break;
    case "back": b.session.run("press back"); break;
    case "hide": b.call(b.view, "onHide"); break;
    case "menu": b.call(b.view, "openMenu"); break;
    case "replay": {
      const next = b.start(Event.Ghost);
      assert.equal(b.n(b.get(next, "ghost"), "previous"), finish.time);
    }
  }
  const record = b.sim.storage.get("ghost-gp");
  const coach = b.sim.storage.get("driving");
  assert.ok(Array.isArray(record) && Array.isArray(coach), exit);
  assert.equal(record[2], finish.time);
  assert.equal(coach[1], 1);
  b.call(b.view, "onHide");
  assert.equal(b.sim.storage.get("ghost-gp"), record);
  assert.equal(b.sim.storage.get("driving"), coach);
  assert.ok(!b.sim.crash);
  console.log(exit, (crossing.us / 1000).toFixed(2), "ms across the line, best, coaching and ghost saved once");
}
