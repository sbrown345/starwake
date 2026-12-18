import { join } from "node:path";
import { Session } from "../../tools/monkeyjump/src/session.ts";
import { resolvePath } from "../../tools/monkeyjump/src/sim/debug.ts";
import { MFloat, type Value } from "../../tools/monkeyjump/src/vm/values.ts";
import { toNum } from "../../tools/monkeyjump/src/vm/vm.ts";
import suite from "./perf.json";
import { Event, RaceTest } from "./playtest.ts";

export type CourseData = {
  metres: number;
  lap: number;
  laps: number;
  route: number[] | null;
  sections: { start: number; end: number; kind: number; hand: number; narrow?: boolean }[];
  bend: number[];
  heading: number[];
  pads: { metre: number; lane: number; repair: boolean }[];
};

export function generatedCourse(spec: string): number[] {
  const [name, value = "", round = "1", extra] = spec.split(":");
  if (extra !== undefined) throw new Error("Unexpected event parameters");
  let event: Event;
  let pick = 0;
  let seed = 0;
  const stage = Number(round) - 1;
  if (name === "league") {
    pick = Number(value) - 1;
    if (!Number.isInteger(pick) || pick < 0 || pick >= 12 || stage !== 0) throw new Error("Use league:1 through league:12");
    event = Event.League;
  } else if (name === "daily") {
    const date = new Date(value + "T00:00:00Z");
    seed = date.getTime() / 86400000;
    if (!Number.isInteger(seed) || seed < 0 || seed > 65535 || date.toISOString().slice(0, 10) !== value || stage !== 0) {
      throw new Error("Use a UTC date such as daily:2026-12-12");
    }
    event = Event.Daily;
  } else if (name === "survival" || name === "endless") {
    seed = Number(value);
    if (!value || !Number.isInteger(seed) || seed < 0 || seed > 65535 ||
        !Number.isInteger(stage) || stage < 0 || stage >= (name === "survival" ? 5 : 100000)) {
      throw new Error("Expected a 16-bit seed and a one-based stage");
    }
    event = name === "survival" ? Event.Survival : Event.Endless;
  } else throw new Error("Unknown race series");
  const game = new RaceTest();
  const tour = game.create("Tour");
  game.call(tour, "start", event, pick);
  game.set(tour, "seed", seed);
  const route = game.call(tour, "sketch", stage);
  if (!Array.isArray(route)) throw new Error("Event has no sketch");
  return route.map(toNum);
}

function routeLaps(route: number[]): number {
  const n = route.length;
  if (n < 8 || n > 146 || n % 3 !== 2) throw new Error("Expected a v1 route header and 2 to 48 complete point triples");
  for (const value of route) {
    if (!Number.isInteger(value)) throw new Error("Route values must be integers");
  }
  const laps = route[1];
  if (route[0] !== 1 || (laps !== 1 && laps !== 3)) throw new Error("Expected route version 1 and 1 or 3 laps");
  if (laps === 1 && route[4] !== 0) throw new Error("A one-way route must start with road");
  if (laps === 3 && n < 11) throw new Error("A circuit needs at least three points");
  for (let i = 2; i < n; i += 3) {
    const x = route[i]!, y = route[i + 1]!, kind = route[i + 2]!;
    if (x < 0 || x >= 466 || y < 0 || y >= 466 || kind < 0 || kind > 9) {
      throw new Error(`Invalid route point ${(i - 2) / 3 + 1}`);
    }
    if (i > 2 && x === route[i - 3] && y === route[i - 2]) throw new Error("Consecutive route points must differ");
  }
  return laps;
}

export function sampleCourse(input: "circuit" | "long-run" | number[], lap: number): CourseData {
  if (input !== "circuit" && input !== "long-run" && !Array.isArray(input)) throw new Error("Expected circuit, long-run or a v1 route");
  const route = Array.isArray(input) ? input : null;
  const laps = route ? routeLaps(route) : input === "circuit" ? 3 : 1;
  if (!Number.isInteger(lap) || lap < 1 || lap > laps) throw new Error(`Lap must be an integer from 1 to ${laps}`);

  const { sim } = new Session(join(import.meta.dir, suite.prg)).start();
  const { vm } = sim;
  const get = (obj: Value, name: string) => vm.getMember(obj, vm.idOf(name));
  const call = (obj: Value, name: string, ...args: Value[]) => {
    const result = sim.callback(name, () => vm.callValue(get(obj, name), args));
    if (sim.crash) throw new Error(`Starwake crashed in ${sim.crash.during}: ${sim.crash.detail}`);
    return result;
  };
  const race = resolvePath(sim, "view.race");
  const longRun = laps === 1;
  const save = [0, 0, 0, 0, 0, 100, 0, 0, 0, 0, 0, longRun ? 1 : 0, -1, 0, 0];
  if (route) save.push(1, ...route);
  sim.storage.set("circuit-v1", save);
  if (!call(race, "restore")) throw new Error("Starwake rejected the course save");

  const metres = toNum(get(race, "lapMetres"));
  const offset = (lap - 1) * metres;
  const pads: CourseData["pads"] = [];
  for (let index = 0; ; index++) {
    vm.setMember(race, vm.idOf("nextPad"), index);
    const metre = toNum(call(race, "padDistance")) - offset;
    if (metre >= metres) break;
    if (metre < 0) continue;
    pads.push({ metre, lane: toNum(call(race, "padLine", index)), repair: call(race, "repairPad", index) === true });
  }

  const course = get(race, "course");
  const field = (name: string) => toNum(get(course, name));
  const sections: CourseData["sections"] = [];
  const bend: number[] = [];
  const heading: number[] = [];
  for (let metre = 0; metre < metres; metre += 8) {
    const distance = new MFloat(offset + metre);
    vm.setMember(race, vm.idOf("distance"), distance);
    call(course, "locate", distance, longRun, lap);
    call(race, "step", 0);
    bend.push(toNum(get(race, "bend")));
    if (route) {
      const index = field("edge");
      const point = (index + 1) * 3 + 2;
      const next = point >= route.length ? 2 : point;
      heading.push(Math.atan2(route[next]! - route[point-3]!, route[point-2]! - route[next+1]!));
    }

    const stunt = field("phase") >= 0 ? field("stunt") : 0;
    const section = field("section");
    const tunnel = section >= field("entry") && section < field("exit");
    const kind = stunt === 4 ? 5 : stunt || (tunnel ? 4 : 0);
    const inversion = kind === 1 || kind === 2;
    const hand = inversion ? field("hand") : 1;
    const previous = sections.at(-1);
    if (previous?.kind === kind && previous.hand === hand && !(kind >= 6 && field("phase") === 0)) continue;
    if (previous) previous.end = Math.min(previous.end, metre);
    const start = previous?.end ?? 0;
    const end = inversion ? start + field("span") : metres;
    sections.push(kind === 3 && get(course, "narrow") === true ? { start, end, kind, hand, narrow: true } : { start, end, kind, hand });
  }
  return { metres, lap, laps, route, sections, bend, heading, pads };
}
