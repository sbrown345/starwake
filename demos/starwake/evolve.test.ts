import { expect, test } from "bun:test";
import { course, evolve, race, render } from "./evolve.ts";

test("v1 route distances, turns, and pad overrides match the course rules", () => {
  const track = course([[50,115,0], [250,115,0], [250,260,7], [416,260,8], [416,116,9], [60,116,0]]);
  expect(track.edges.map(e => e.length)).toEqual([1024, 896, 832, 704, 1792]);
  expect(track.edges[0]!.exit).toBe(1);
  expect(track.edges[1]!.exit).toBe(-1);
  expect(track.pads.slice(0, 3)).toEqual([
    { at: 310, lane: -.55, repair: false },
    { at: 710, lane: .54, repair: false },
    { at: 1110, lane: .53, repair: false },
  ]);
  expect(track.pads[6]).toMatchObject({ at: 2710, repair: false });
  expect(track.pads[7]).toMatchObject({ at: 3110, repair: true });
  expect(track.pads[10]).toMatchObject({ at: 4310, repair: true });
});

test("the jump into pit road has an 896 m gap and a precision landing", () => {
  const jumps = course([[51,114,0], [82,180,3], [120,242,9], [286,310,3]]);
  expect(jumps.edges[0]).toMatchObject({ length: 1088, narrow: true, air: 896 });
  expect(jumps.edges[2]!.narrow).toBe(false);
});

test("a clean right branch saves distance and a wreck only counts the metres driven", () => {
  const track = course([[50,115,0], [250,115,0], [250,260,7], [399,260,8], [399,116,9], [60,116,0]]);
  const left = race(track, "ace", 910, 0, "safe");
  const right = race(track, "ace", 910);
  expect(left.wreck || right.wreck).toBe(false);
  expect(left.metres).toBeCloseTo(5056);
  expect(right.cuts).toBe(1);
  expect(Math.abs(left.metres - right.metres - .18 * (896 - 256))).toBeLessThan(15);
  expect(right.ms).toBeLessThan(left.ms);
  expect(right.paid).toBeGreaterThan(0);
  expect(right.pickups).toBeGreaterThan(0);
  const wall = race(track, "ace", 910, 0, "wall");
  expect(wall.wreck).toBe(true);
  expect(wall.metres).toBeLessThan(track.metres);
  expect(wall.energy).toBeLessThanOrEqual(0);
});

test("a seed reproduces races, decisions, and watch constants", () => {
  const run = evolve(42, true);
  expect(run).toEqual(evolve(42, true));
  expect(render(run)).not.toEqual(render(evolve(43, true)));
  expect(run.candidates).toBe(192);
  expect(run.km).toBeGreaterThan(50000);
  expect(run.winners.some(w => w.evolved > w.initial)).toBe(true);
  expect(run.winners.every(w => w.evolved >= w.initial)).toBe(true);
  expect(run.winners.map(w => w.difficulty)).toEqual(run.winners.map(w => w.difficulty).sort((a, b) => a - b));
});

test("the checked-in league has twelve distinct one-way courses and covers all ten pieces", async () => {
  const source = await Bun.file(import.meta.dir + "/source/LeagueData.mc").text();
  const read = (name: string) => JSON.parse(source.match(new RegExp("const LAB_" + name + " = ([^;]+);"))![1]!);
  const routes: number[][] = [...source.matchAll(/case (\d+): return (\[[^;]+\]);/g)].map((match, index) => {
    expect(Number(match[1])).toBe(index);
    return JSON.parse(match[2]!);
  });
  const times: number[] = read("PAR_MS");
  expect(read("VERSION")).toBe(1);
  expect(new Set(read("NAMES")).size).toBe(12);
  expect(times).toHaveLength(12);
  expect(times.every(t => Number.isInteger(t) && t > 0)).toBe(true);
  expect(routes).toHaveLength(12);
  const sequences = new Set<string>();
  const kinds = new Set<number>();
  for (const route of routes) {
    expect(route.slice(0, 2)).toEqual([1, 1]);
    expect(route.every(Number.isInteger)).toBe(true);
    const count = (route.length - 2) / 3;
    expect(Number.isInteger(count) && count >= 9 && count <= 15).toBe(true);
    const sequence = [];
    for (let i = 2; i < route.length; i += 3) {
      const x = route[i]!, y = route[i+1]!, kind = route[i+2]!;
      expect(x >= 50 && x <= 416 && y >= 115 && y <= 335).toBe(true);
      if (i > 2) expect(x !== route[i-3] || y !== route[i-2]).toBe(true);
      sequence.push(kind);
      kinds.add(kind);
    }
    expect(sequence.slice(0, 2)).toEqual([0, 0]);
    expect(sequence.at(-1)).toBe(0);
    expect(sequence.includes(6) || sequence.includes(7)).toBe(true);
    sequences.add(sequence.join(""));
  }
  expect(sequences.size).toBe(12);
  expect([...kinds].sort()).toEqual([0,1,2,3,4,5,6,7,8,9]);
});
