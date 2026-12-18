import { existsSync, mkdirSync, readdirSync, readFileSync, writeFileSync } from "node:fs";
import { join, resolve } from "node:path";
import { parseArgs } from "node:util";
import { Session } from "../../tools/monkeyjump/src/session.ts";
import { FrameTrace, type DrawDetails } from "../../tools/monkeyjump/src/sim/frame-trace.ts";
import { generatedCourse, sampleCourse, type CourseData } from "./sample-course.ts";
import suite from "./perf.json";

type Point = [number, number];

type Ring = Record<"center" | "top" | "bottom" | "left" | "right", Point>;

class Projection extends FrameTrace {
  rings: Ring[] = [];
  rivals: { center: Point, range: number }[] = [];
  car?: Point;
  bonnet = false;
  pad?: (position: number) => Point;

  override begin(run: number, start: number) {
    this.car = undefined;
    this.pad = undefined;
    this.bonnet = false;
    this.rings.length = this.rivals.length = 0;
    return super.begin(run, start);
  }

  override draw(name: string, ts: number, end: number, args: DrawDetails) {
    super.draw(name, ts, end, args);
    const { source, transform, destination } = args;
    if (!source || !transform || !destination || args.target !== "screen") return;
    const centre = (u: number, v: number): Point => [
      destination.x + transform[0]! * u + transform[1]! * v + transform[2]!,
      destination.y + transform[3]! * u + transform[4]! * v + transform[5]!,
    ];
    if (source.width === source.height && [88, 96, 160, 256].includes(source.width)) {
      const half = source.width / 2;
      const floor = half === 128 || half === 48;
      const radius = floor ? half : (half === 80 ? 80 : half * 42 / 64) * 0.964;
      const ring = {
        center: centre(half, half),
        left: centre(half - radius, half),
        right: centre(half + radius, half),
        top: centre(half, half - radius),
        bottom: centre(half, half + (floor ? radius * 30 / 48 : radius)),
      };
      if (floor || half === 80) this.rings.push(ring);
      else this.rings.unshift(ring);
    }
    if ((source.width === 64 || source.width === 70) && (source.height === 40 || source.height === 44)) {
      this.rivals.unshift({ center: centre(source.width/2, 16), range: 68 * 1.47 / Math.abs(transform[0]!) });
    }
    if (source.width === 176 && source.height === 64) this.bonnet = true;
    if (source.width === 118 && source.height === 70) this.car = centre(62, 25);
    if ([30, 42, 48, 60, 72, 96].includes(source.width) && source.height === Math.round(source.width*7/12)) {
      this.pad = position => centre(source.width/2, source.height*position);
    }
    if ((source.width === 112 || source.width === 72) && source.width === source.height) {
      this.pad = () => centre(source.width/2, source.height/2);
    }
  }
}

function capture(course: CourseData, target: number, out: string, index: number, line: number, nose: boolean) {
  const offset = course.metres * (course.lap - 1);
  const start = offset + Math.max(0, target - 44);
  const padIndex = Math.max(0, Math.ceil((start - 310) / 400));
  const save = [Math.round(600 + start / 0.262), Math.round(start * 1000), 262000, line, line,
    100, 0, 0, 0, 0, padIndex, Number(course.laps === 1), -1, 0, 0];
  if (course.route) save.push(1, ...course.route);
  const trace = new Projection(1);
  const game = new Session(join(import.meta.dir, suite.prg), { frameTrace: trace });
  game.start();
  game.run(`storage set circuit-v1 ${JSON.stringify(save)}; press down; tap 233 202; expect view.race.mode == 3`);
  if (nose) game.run("tap 233 296; expect view.nose == true");
  game.run("tap 233 110; expect view.race.mode == 2");
  game.run(`until view.race.distance >= ${offset + target} 2s; expect view.race.mode == 2`);
  const read = (key: string) => Number(game.step("inspect view.race." + key));
  const metre = read("distance") - offset;
  const framed = nose ? trace.bonnet && !trace.car : !!trace.car && !trace.bonnet;
  if (!framed || !(metre >= 0 && metre < course.metres)) throw new Error(`No race frame at ${target} m`);
  const section = course.sections.find(s => metre >= s.start && metre < s.end)!;
  const stunt = read("course.stunt");
  const kind = stunt === 4 ? 5 : stunt && read("course.phase") >= 0 ? stunt :
    read("course.section") >= read("course.entry") && read("course.section") < read("course.exit") ? 4 : 0;
  if (kind !== section.kind) throw new Error(`At ${metre} m the game shows kind ${kind}, export has ${section.kind}`);
  const focus = metre + (nose ? 68 : 0);
  const pad = course.pads.find(p => p.metre > metre - (p.repair ? 0 : 35) && p.metre >= (nose ? metre : focus - 34) && p.metre <= metre + 365);
  const tileMetre = pad?.repair ? pad.metre - (pad.metre - metre > (nose ? 68 : 50) ? 84 : 28) : pad?.metre;
  let pickup: Point | undefined;
  if (trace.pad && pad && tileMetre !== undefined) {
    const half = pad.repair ? 28 : 12;
    const depth = tileMetre - focus + 68;
    const back = depth+half;
    const front = nose ? Math.max(depth-half, back/(pad.repair ? 3 : 2)) : depth-half;
    if (depth > 0 && front <= depth) pickup = trace.pad((1/depth - 1/back)/(1/front - 1/back));
  }
  writeFileSync(join(out, `watch-${index}.png`), game.sim.screenshot().toPNG());
  const tube = course.sections.find(s => (s.kind === 5 || s.kind === 4) && s.end > focus);
  const rings = tube ? trace.rings.map((ring, i) => ({
    ...ring, metre: Math.max(tube.start, Math.floor(focus / 32) * 32) + i * 32,
  })).filter(r => r.metre > tube.start && r.metre < tube.end) : [];
  const aheadMetre = course.laps > 1 ? focus % course.metres : focus;
  const ahead = course.sections.find(s => aheadMetre >= s.start && aheadMetre < s.end)?.kind;
  const range = ahead === 1 || ahead === 2 ? 162 : 390;
  const remaining = read("damageMs") - 250;
  const hit = remaining > 0 ? read("hitRival") : -1;
  const kick = hit >= 0 ? read("kick") * remaining / 850 : 0;
  const traffic = Array.from({ length: 5 }, (_, i) => {
    const id = read(`field.order[${i}]`);
    const lane = read(`lines[${id}]`);
    return { id, gap: read(`gaps[${id}]`), lane: id === hit ? Math.max(-0.94, Math.min(0.94, lane - kick)) : lane };
  }).filter(car => car.gap >= (nose ? 6 : -24) && car.gap <= range);
  const rivals = trace.rivals.flatMap(({ center, range }, i) => {
    if (traffic.length === trace.rivals.length) return [{ id: traffic[i]!.id, center }];
    const matches = traffic.filter(car => Math.abs(car.gap + (nose ? 0 : 68) - range) < 0.01);
    return matches.length === 1 ? [{ id: matches[0]!.id, center }] : [];
  });
  return { target, metre, kind, boostMs: read("boostMs"), bank: read("bank"), lane: read("line"),
    rings, traffic, rivals, car: trace.car, pad: pickup, padMetre: pad?.metre, tileMetre };
}

function samples(course: CourseData) {
  const chosen = new Map<number, number>();
  for (const s of course.sections.toSorted((a, b) => (b.end - b.start) - (a.end - a.start))) {
    if (chosen.has(s.kind) || s.end - s.start < 64) continue;
    const pad = course.pads.find(p => p.metre > s.start + 136 && p.metre < s.end - 16);
    chosen.set(s.kind, pad ? pad.metre - 104 : (s.start + s.end) / 2);
  }
  return [...chosen.values()].sort((a, b) => a - b);
}

const { positionals: [input, folder, extra], values } = parseArgs({
  args: Bun.argv.slice(2), allowPositionals: true,
  options: { nose: { type: "boolean", default: false }, lane: { type: "string", default: "0" }, lap: { type: "string", default: "1" }, at: { type: "string" }, "model-only": { type: "boolean" } },
});
if (!input || !folder || extra || (values.at && values["model-only"])) {
  throw new Error("Usage: bun demos/starwake/track-lab.ts circuit|long-run|league:1|daily:YYYY-MM-DD|survival:seed:round|endless:seed:stage|course.json output-dir [--nose] [--lap 2] [--lane 0.55] [--at 210,825 | --model-only]");
}
const lane = Number(values.lane);
if (!Number.isFinite(lane) || Math.abs(lane) > 1) throw new Error("Lane must be between -1 and 1");
const source = input === "circuit" || input === "long-run" ? input : /^(league|daily|survival|endless):/.test(input) ? generatedCourse(input) :
  JSON.parse(input.startsWith("[") ? input : readFileSync(input, "utf8")) as unknown;
if (source !== "circuit" && source !== "long-run" && !Array.isArray(source)) throw new Error("Expected a builder array");
const course = sampleCourse(source, Number(values.lap));
const targets = values["model-only"] ? [] : values.at === undefined ? samples(course) :
  values.at.split(",").map(s => s.trim() ? Number(s) : NaN);
if (targets.some(m => !Number.isInteger(m) || m < 0 || m >= course.metres - 8)) {
  throw new Error(`Use whole metres between 0 and ${course.metres - 9} on this lap`);
}
const out = resolve(folder);
if (existsSync(out) && readdirSync(out).length) throw new Error("Use an empty output directory to preserve existing files");
mkdirSync(out, { recursive: true });
const shots = targets.map((metre, index) => capture(course, metre, out, index, Math.round(lane * 10000), values.nose));
writeFileSync(join(out, "course.json"), JSON.stringify({ ...course, nose: values.nose, shots }));
const log = join(out, "blender.log");
const result = Bun.spawnSync(["blender", "-b", "--factory-startup", "--python-exit-code", "1",
  "-P", join(import.meta.dir, "track-reference.py"), "--", out], { stdout: "pipe", stderr: "pipe" });
writeFileSync(log, Buffer.concat([result.stdout, result.stderr]));
if (result.exitCode !== 0) throw new Error(`Blender failed. See ${log}`);
if (shots.length) {
  const template = readFileSync(join(import.meta.dir, "track-report.html"), "utf8");
  const frames: unknown = JSON.parse(readFileSync(join(out, "comparison.json"), "utf8"));
  const image = (name: string) => "data:image/png;base64," + readFileSync(join(out, name + ".png"), "base64");
  const images = shots.map((_, i) => [image("watch-" + i), image("reference-" + i)]);
  const data = JSON.stringify({ metres: course.metres, lap: course.lap, laps: course.laps, nose: values.nose, frames, images });
  writeFileSync(join(out, "Compare.html"), template.replace("__OVERVIEW__", image("overview")).replace("__TRACK_DATA__", data));
}
console.log(`${course.metres} m, lap ${course.lap}/${course.laps}, ${shots.length} comparisons. ${join(out, "Track.blend")}`);
