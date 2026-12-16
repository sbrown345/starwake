import assert from "node:assert/strict";
import { resolvePath } from "../../tools/monkeyjump/src/sim/debug.ts";
import { Event, RaceTest } from "./playtest.ts";

const enum Cue { Coast, Ignition, Turbo, Impact, Repair, Draft, Breakaway, Regrip, Strike, Knockout }

const b = new RaceTest();
const sim = b.sim;
const sound = b.get(b.view, "sound");
const r = b.start(Event.Quick);
const clips = () => sim.sounds.filter(e => e.kind === "clip");

function played(name: string, offset = 0) {
  const e = clips().at(-1);
  assert.ok(e, name);
  assert.equal(e.sym, resolvePath(sim, "Rez.Audios." + name), name);
  assert.equal(e.fromMs, offset, name + " phase");
}

function tick(ms: number, event: Cue, wait: number, name?: string, offset = 0) {
  const n = clips().length;
  sim.clock += wait * 1000;
  b.set(r, "elapsed", ms);
  b.set(r, "event", event);
  b.call(sound, "race", r);
  assert.equal(clips().length, n + (name ? 1 : 0), ms + " ms");
  if (name) played(name, offset);
}

b.call(sound, "begin", r);
tick(0, Cue.Ignition, 550);
tick(800, Cue.Knockout, 800);
assert.equal(clips().length, 0);
b.call(sound, "intro", 0);
assert.equal(clips().length, 0);
b.call(sound, "cycle");
assert.equal(String(sim.storage.get("sound")), "music");
b.call(sound, "cycle");
assert.equal(String(sim.storage.get("sound")), "fx");
played("Enable");
b.set(r, "mode", 1);
b.set(r, "elapsed", -2400);
b.call(sound, "begin", r);
tick(-2280, Cue.Coast, 120);
tick(-1800, Cue.Coast, 480, "RaceGrid", 2640);
b.set(r, "mode", 2);
tick(650, Cue.Ignition, 2450);
b.set(r, "drift", 1);
tick(1200, Cue.Breakaway, 550, "RaceStrain");
b.set(r, "drift", 0);
tick(1410, Cue.Regrip, 210);
tick(1800, Cue.Coast, 390, "RaceRelease");
tick(2400, Cue.Coast, 600);
tick(3000, Cue.Strike, 600, "RaceStrike");
tick(3090, Cue.Knockout, 90);
tick(3250, Cue.Impact, 160);
tick(3600, Cue.Coast, 350, "RaceDetonation");
tick(3700, Cue.Coast, 100);
b.set(r, "mode", 4);
tick(3800, Cue.Knockout, 100);
const count = clips().length;
sim.runFor(1550);
assert.deepEqual(clips().slice(count).map(e => e.sym),
  ["RaceDetonation", "RaceThrust"].map(k => resolvePath(sim, "Rez.Audios." + k)));
console.log("Silent default, late grid, grip, knockout priority and FX finish passed");

b.set(r, "mode", 2);
b.call(sound, "begin", r);
tick(97800, Cue.Turbo, 900, "RaceThrust");
tick(98500, Cue.Coast, 700);
tick(99100, Cue.Impact, 600, "RaceCrash");
tick(99650, Cue.Repair, 550);
tick(99750, Cue.Coast, 100, "Repair");
tick(99800, Cue.Strike, 50);
tick(100360, Cue.Coast, 560);
const effects = ["Enable", "RaceGrid", "RaceStrain", "RaceRelease", "RaceStrike", "RaceDetonation", "RaceThrust", "RaceCrash", "Repair"]
  .map(name => resolvePath(sim, "Rez.Audios." + name));
assert.ok(clips().every(c => effects.includes(c.sym)));
b.call(sound, "cycle");
assert.equal(sim.storage.get("sound"), false);
b.call(sound, "cycle");
assert.equal(String(sim.storage.get("sound")), "music");
b.set(r, "elapsed", -2400);
b.set(r, "mode", 1);
b.set(r, "place", 6);
b.set(r, "lap", 1);
b.set(r, "boostMs", 0);
sim.clock += 600_000;
b.call(sound, "begin", r);
played("RaceTheme",600);
tick(-2400, Cue.Coast, 600);
b.set(r, "mode", 2);
tick(0, Cue.Ignition, 2400);
tick(600, Cue.Strike, 600);
tick(1300, Cue.Repair, 700);
tick(2000, Cue.Impact, 700);
tick(2600, Cue.Knockout, 600);
tick(3350, Cue.Breakaway, 750);
tick(4050, Cue.Regrip, 700);
b.set(r, "draftMs", 440);
tick(4750, Cue.Draft, 700);
b.set(r, "draftMs", 0);
tick(5600, Cue.Turbo, 850);
b.set(r, "draftMs", 300);
tick(8999, Cue.Draft, 3399);
tick(9000, Cue.Draft, 1, "RaceDraft12");
assert.notEqual(sim.sounds.at(-2)?.kind, "halt");
b.set(r, "place", 1);
b.set(r, "draftMs", 0);
tick(10000, Cue.Turbo, 1000);
tick(21024, Cue.Turbo, 11024, "RaceLead24");
b.set(r, "place", 2);
b.set(r, "boostMs", 960);
tick(33000, Cue.Turbo, 11976, "RaceBoost36");
b.set(r, "lap", 3);
tick(45000, Cue.Impact, 12000, "RaceFinal48");
tick(57000, Cue.Coast, 12000);
tick(69000, Cue.Coast, 12000, "RaceFinal72");
tick(81000, Cue.Coast, 12000);
tick(93000, Cue.Coast, 12000, "RaceFinal", 0);
assert.equal(sim.profNative.get("Audio.play.switchOpus")?.calls ?? 0, 0);
function resume(time: number) {
  b.call(sound, "quiet");
  sim.clock += 900_000;
  b.set(r, "elapsed", time);
  b.call(sound, "begin", r);
}

b.set(r, "lap", 2);
resume(40692);
played("RaceBoost", 43692);
tick(45008, Cue.Coast, 4316);
b.set(r, "place", 1);
tick(57011, Cue.Coast, 12003, "RaceLead60");
tick(69017, Cue.Coast, 12006);
tick(81023, Cue.Coast, 12006, "RaceLead84");
resume(92880);
played("RaceLead", 0);
tick(93005, Cue.Coast, 125);
tick(93550, Cue.Coast, 545);
b.set(r, "lap", 3);
tick(104900, Cue.Coast, 11350, "RaceFinal12");
b.set(r, "mode", 4);
tick(105800, Cue.Knockout, 900, "RaceFinish");
b.call(sound, "cycle");
b.call(sound, "cycle");
assert.equal(sim.storage.get("sound"), false);
tick(106850, Cue.Strike, 1050);
const triggers = clips();
for (let i = 1; i < triggers.length; i++) {
  const prev = triggers[i-1]!;
  const gap = prev.sym === resolvePath(sim, "Rez.Audios.RaceDetonation") ? 740 : 500;
  assert.ok(triggers[i]!.atUs - prev.atUs >= (gap - 1) * 1000);
}
assert.deepEqual(sim.warnings, []);
assert.equal(sim.crash, null);
console.log("Expired impact, FX only, adaptive music only, OFF and minimum cue spacing passed");

const arena = new RaceTest();
arena.session.run("tap 233 335; tap 345 62; tap 345 62; tap 233 126; tap 233 361; press enter; until view.race.elapsed >= 475 4s; drag 235 390 234 247 95; wait 510ms");
const pulses = arena.sim.hotspots(1000).nativeApis.find(k => k.api === "Attention.vibrate");
assert.ok(pulses && pulses.calls > 0);
assert.equal(arena.sim.sounds.length, 0);
console.log("Silent combat still vibrates on contact");

for (const choice of [true, "music", "fx"]) {
  const grid = new RaceTest();
  const fx = choice === "fx";
  grid.sim.storage.set("sound", choice);
  grid.session.relaunch();
  const audio = grid.get(grid.view, "sound");
  grid.call(audio, "intro", 0);
  const intro = grid.sim.sounds.filter(e => e.kind === "clip");
  assert.equal(intro.length, 1);
  assert.equal(intro[0]!.sym, resolvePath(grid.sim, fx ? "Rez.Audios.PursuitFx" : "Rez.Audios.PursuitMusic"));
  grid.call(audio, "quiet");
  grid.sim.clock += 600000;
  grid.session.run("tap 233 335; tap 233 126; tap 233 361; until view.race.elapsed >= -3400 3s");
  const starts = () => grid.sim.sounds.filter(e => e.kind === "clip").slice(intro.length);
  const first = starts()[0];
  assert.ok(first, "Flyover should have audio");
  assert.equal(first.sym, resolvePath(grid.sim, fx ? "Rez.Audios.RaceGrid" : "Rez.Audios.RaceTheme"));
  assert.equal(first.fromMs, fx ? 0 : 60);
  if (choice !== true) {
    grid.session.run("until view.race.elapsed >= -1650 3s; expect view.flyover == true; expect view.race.distance == 0");
    const beforeSkip = grid.n(grid.race, "elapsed");
    grid.session.run("press enter; frames 1; expect view.flyover == false; expect view.race.distance == 0");
    const afterSkip = grid.n(grid.race, "elapsed");
    assert.ok(afterSkip >= beforeSkip && afterSkip < -900, "Skipping the remaining camera move must preserve the countdown");
  }
  grid.session.run("until view.race.elapsed >= 250 5s; expect no warning /audio/");
  assert.equal(starts().length, 1, "Keep one cue running across the countdown and launch");
  grid.session.run("until view.race.elapsed >= 475 1s");
  assert.ok(grid.n(grid.race, "draftMs") > 0);
  if (fx) {
    const fxOnly = [resolvePath(grid.sim, "Rez.Audios.RaceGrid"), resolvePath(grid.sim, "Rez.Audios.RaceThrust")];
    assert.ok(starts().every(c => fxOnly.includes(c.sym)));
  } else {
    assert.equal(starts().length, 1, "A brief draft should not restart the score");
  }
}
console.log("Pursuit, flyover, countdown, GO and drafting preserve each mode, including legacy saves");

const classic = new RaceTest();
for (const setting of [false, "music", "fx"]) {
  classic.sim.storage.set("sound", setting);
  classic.session.relaunch();
  classic.session.run("press down; tap 233 308; press enter; until view.game.row == 1 4s; expect view.game.score == 100");
  const soundtrack = () => classic.sim.sounds.filter(e => e.kind === "clip");
  const expected = setting === "music" ? ["RaceTheme"] : setting === "fx" ? ["Pickup"] : [];
  assert.deepEqual(soundtrack().map(c => c.sym), expected.map(id => resolvePath(classic.sim, "Rez.Audios." + id)));
  classic.session.run("tap 233 70; wait 550ms; press enter; wait 300ms; expect no warning /audio/");
  if (setting === "music") {
    assert.equal(soundtrack().length, 2);
    assert.ok(soundtrack()[1]!.fromMs >= 3100);
  } else {
    assert.equal(soundtrack().length, expected.length);
  }
}
console.log("Classic pickup and pause preserve OFF, MUSIC and FX");
