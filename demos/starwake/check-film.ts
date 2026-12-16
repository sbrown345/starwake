import assert from "node:assert/strict";
import { resolvePath } from "../../tools/monkeyjump/src/sim/debug.ts";
import { Session } from "../../tools/monkeyjump/src/session.ts";

const COUNT = 379;
const PERIOD_MS = 1000 / 23;
const MAX_EARLY_OR_LATE_MS = 9;

function play(path: string, sound: "music" | "fx" | undefined, skip?: { after: string; input: string }) {
  const s = new Session(path, { storage: sound ? { sound } : {} });
  const { sim } = s;
  const view = () => sim.views.at(-1)?.view.cls.name;
  const shown: { picture: number; ms: number }[] = [];
  sim.onFrame = (_start, end) => {
    if (view() !== "PursuitView") return;
    const picture = resolvePath(sim, "view.shown");
    if (typeof picture === "number" && picture >= 0 && picture !== shown.at(-1)?.picture) shown.push({ picture, ms: end / 1000 });
  };
  s.start();
  assert.equal(view(), "PursuitView");
  if (skip) s.run(`${skip.after}; ${skip.input}`);
  sim.runUntil(sim.clock + (skip ? 1e6 : 25e6), () => view() === "RaceView");
  assert.equal(view(), "RaceView");
  assert.equal(sim.views.length, 1);
  assert.equal(resolvePath(sim, "view.race.mode"), 0);
  assert.ok(!sim.crash);

  const clips = sim.sounds.filter((e) => e.kind === "clip");
  const started = !skip || shown.length > 0;
  assert.equal(clips.length, sound && started ? 1 : 0);
  if (clips[0]) {
    assert.equal(clips[0].sym, resolvePath(sim, "Rez.Audios." + (sound === "fx" ? "PursuitFx" : "PursuitMusic")));
    assert.equal(sim.sounds.at(-1)?.kind, "halt");
  }
  if (!skip) {
    assert.deepEqual(shown.map((x) => x.picture), Array.from({ length: COUNT }, (_, i) => i));
    const gaps = shown.slice(1).map((x, i) => x.ms - shown[i]!.ms);
    const worst = Math.max(...gaps.map((ms) => Math.abs(ms - PERIOD_MS)));
    assert.ok(worst <= MAX_EARLY_OR_LATE_MS, `a picture came ${worst.toFixed(1)} ms off its time`);
    console.log(sound ?? "silent", `${COUNT} pictures, at most ${worst.toFixed(1)} ms off`);
  } else {
    console.log(sound ?? "silent", skip.input, skip.after, "skipped after", shown.length, "pictures");
  }
  s.run("tap 162 389; until view.race.distance >= 120 6s; expect view.race.mode == 2");
  assert.ok(!sim.crash);
}

export function checkFilm(path: string) {
  play(path, "music", { after: "wait 900ms", input: "press enter" });
  play(path, undefined, { after: "until view.shown >= 5 9s", input: "tap 233 233" });
  play(path, "music", { after: "until view.shown >= 40 9s", input: "press enter" });
  play(path, "fx", { after: "until view.shown >= 350 25s", input: "press back" });
  play(path, "music");
  play(path, undefined);
}
