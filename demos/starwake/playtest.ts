import assert from "node:assert/strict";
import { join } from "node:path";
import { Session } from "../../tools/monkeyjump/src/session.ts";
import { resolvePath } from "../../tools/monkeyjump/src/sim/debug.ts";
import { MClass, MFloat, type Value } from "../../tools/monkeyjump/src/vm/values.ts";
import { toNum } from "../../tools/monkeyjump/src/vm/vm.ts";
import suite from "./perf.json";

export const enum Event {
  Quick, Championship, Survival, DeathRace, Eliminator, Revenge, SuddenDeath, Gauntlet, Daily, Endless, Ghost, League, Coach
}

const FINGER_SLIP_PX = 10;
const STICK_SPAN_PX = 162;

export class RaceTest {
  session = new Session(join(import.meta.dir, suite.prg)).start();
  #steerRate = 0;
  #reach: number[] = [];
  #touching = 0;

  get sim() { return this.session.sim; }
  get vm() { return this.sim.vm; }
  get view() { return resolvePath(this.sim, "view"); }
  get race() { return this.get(this.view, "race"); }

  get(obj: Value, key: string) { return this.vm.getMember(obj, this.vm.idOf(key)); }
  n(obj: Value, key: string) { return toNum(this.get(obj, key)); }
  set(obj: Value, key: string, data: Value) { this.vm.setMember(obj, this.vm.idOf(key), data); }

  call(obj: Value, name: string, ...args: Value[]) {
    const result = this.sim.callback(name, () => this.vm.callValue(this.get(obj, name), args));
    if (this.sim.crash) throw new Error(name + " crashed: " + this.sim.crash.detail + "\n" + this.sim.crash.stack.join("\n"));
    return result;
  }

  create(name: string) {
    const cls = resolvePath(this.sim, name);
    assert.ok(cls instanceof MClass);
    const value = this.sim.callback(name, () => this.vm.newObject(cls));
    assert.ok(value);
    return value;
  }

  hold(r: Value, stick: number) {
    this.set(r, "stick", new MFloat(Math.max(-1, Math.min(1, stick))));
  }

  get steerRate() {
    if (!this.#steerRate) {
      const r = this.create("Race");
      this.set(r, "mode", 2);
      this.hold(r, 1);
      this.call(r, "step", 100);
      this.#steerRate = this.n(r, "target") / .1;
    }
    return this.#steerRate;
  }

  get reach() {
    if (!this.#reach.length) {
      const centre = this.sim.profile.width / 2;
      for (let px = 0; px <= centre; px++) {
        this.call(this.view, "drag", centre + px, 250, 0);
        this.#reach.push(this.n(this.race, "stick"));
        this.call(this.view, "drag", centre + px, 250, 2);
      }
    }
    return this.#reach;
  }

  touch(stick: number, slip: number) {
    const side = Math.sign(stick);
    if (this.#touching && side !== this.#touching) {
      this.call(this.view, "drag", this.sim.profile.width / 2, 250, 2);
      this.#touching = 0;
    }
    if (Math.abs(stick) < .02) return;
    const px = this.reach.findIndex(s => s >= Math.min(1, Math.abs(stick)));
    this.call(this.view, "drag", Math.round(this.sim.profile.width / 2 + side * px + slip), 250, this.#touching ? 1 : 0);
    this.#touching = side;
  }

  start(kind: Event, pick = 0, tune = 0, seed?: number) {
    const series = this.create("Tour");
    this.call(series, "start", kind, pick);
    if (seed !== undefined) this.set(series, "seed", seed);
    return this.go(series, tune);
  }

  go(series: Value, tune = 0) {
    this.call(this.view, "play", series, tune, null);
    const r = this.race;
    this.set(r, "elapsed", 0);
    this.call(r, "step", 0);
    assert.equal(this.n(r, "mode"), 2);
    return r;
  }

  drive(r: Value, strategy: "centre" | "boost" | "line" | "finger", period = 40, duration = 125000, finishOnScreen = false, every = strategy === "finger" ? 7 : 4) {
    const course = this.get(r, "course");
    const start = this.n(r,"elapsed");
    const finish = this.n(r,"finishMetres");
    const step = this.get(r, "step");
    const end = start + duration;
    const holdSeconds = every * period / 1000;
    let tick = 0, seed = 1;
    const slip = () => {
      seed = (seed * 48271) % 2147483647;
      const a = seed / 2147483647;
      seed = (seed * 48271) % 2147483647;
      return FINGER_SLIP_PX * Math.sqrt(-2 * Math.log(a)) * Math.cos(2 * Math.PI * seed / 2147483647);
    };
    while (this.n(r, "mode") === 2 && this.n(r, "elapsed") < end) {
      if (finishOnScreen && finish - this.n(r, "distance") < 39) {
        this.session.run("until view.race.mode >= 4 3s");
        break;
      }
      if (strategy === "boost") this.call(r, "boost");
      if ((strategy === "line" || strategy === "finger") && tick % every === 0) {
        const gap = toNum(this.call(r, "padDistance"));
        const bend = this.n(r, "bend"), line = this.n(r,"line");
        const stunt = this.n(course, "stunt");
        const drift = this.n(r, "drift");
        let aim = gap < 188 ? this.n(r, "padLane") : 0;
        const channel = this.n(course, "channel");
        const fork = channel === 7 && this.n(course, "channelGap") > -this.n(course, "channelMetres");
        if (fork) aim = .5;
        if (stunt === 3 && this.n(course, "phase") > .72) aim = 0;
        const target = aim + (stunt === 3 ? .13 : .45) * bend;
        let stick = (target - this.n(r, "target")) / (this.steerRate * holdSeconds);
        if (stunt === 4) {
          let delta = aim - line;
          if (delta > 1) delta -= 2;
          if (delta < -1) delta += 2;
          stick = delta / (2.8 * holdSeconds);
        } else if (drift) {
          stick = this.n(r,"slideMs") >= 290 ? 0 : -.3 * drift;
        } else if (!fork && Math.abs(bend) > .44 && gap > 178 && Math.abs(line) < .5) {
          this.call(r, "flick", Math.sign(bend));
        }
        if (strategy === "finger" && stunt !== 4 && !drift) {
          this.touch(0, 0);
          const centre = this.sim.profile.width / 2;
          this.call(this.view, "tap", Math.round(centre + STICK_SPAN_PX * Math.max(-1, Math.min(1, target)) + slip()), 250);
        } else if (strategy === "finger") this.touch(stick, slip());
        else this.hold(r, stick);
        if (gap > 154 || this.get(r,"pit") === true) this.call(r, "boost");
      }
      this.sim.callback("step", () => this.vm.callValue(step, [period]));
      if (this.sim.crash) throw new Error(this.sim.crash.detail + " " + this.sim.crash.stack.join("\n"));
      tick++;
    }
    if (this.#touching) this.touch(0, 0);
    const field = this.get(r, "field");
    const gaps = this.get(r, "gaps");
    assert.ok(Array.isArray(gaps));
    const order = this.get(field, "order");
    assert.ok(Array.isArray(order));
    assert.deepEqual([...order].sort(), [0,1,2,3,4]);
    return {
      mode: this.n(r, "mode"), time: this.n(r, "elapsed"), metres: this.n(r,"distance"), place: this.n(r,"place"),
      lead: -Math.round(Math.max(...gaps.map(toNum))), energy: this.n(r, "energy"), slides: this.n(r,"slides"),
      boosts: this.n(r,"boosts"), hits: this.n(r,"hits"), shortcuts: this.n(r,"cuts"),
    };
  }
}

if (import.meta.main) {
  const test = new RaceTest();
  const rows = [];
  for (let i = 0; i < 12; i++) {
    const results = [];
    for (const style of ["centre", "boost", "line", "gas", "finger"] as const) {
      const r = test.start(Event.League, i);
      if (style === "gas") test.call(r, "throttle", true);
      const state = test.drive(r, style === "gas" ? "boost" : style);
      assert.equal(state.mode, 4, "Course " + i + " with " + style + " ended at " + JSON.stringify(state));
      results.push(state);
    }
    const centre = results[0]!, boost = results[1]!, line = results[2]!, gas = results[3]!, finger = results[4]!;
    rows.push({ course: i+1, centre: centre.time, spam: boost.time, line: line.time, spamRank: boost.place,
      lineRank: line.place, gas: gas.time, gasRank: gas.place, lead: line.lead, hits: line.hits, slides: line.slides, cuts: line.shortcuts,
      finger: finger.time, fingerRank: finger.place, fingerHits: finger.hits });
    console.log(JSON.stringify(rows.at(-1)));
  }
  const wins = rows.filter(r => r.lineRank === 1).length;
  const spamWins = rows.filter(r => r.spamRank === 1).length;
  const gasWins = rows.filter(r => r.gasRank === 1).length;
  const fingerWins = rows.filter(r => r.fingerRank === 1).length;
  console.log("Compiled league, 40 ms steps. Racing line wins", wins, "centred boost wins", spamWins, "full throttle and boost wins", gasWins,
    "finger presses every 280 ms win", fingerWins);
  assert.ok(rows.every(r => r.line < r.centre && r.line < r.spam));
  assert.ok(wins >= 9 && fingerWins >= 9 && spamWins <= 2 && gasWins <= 2);
}
