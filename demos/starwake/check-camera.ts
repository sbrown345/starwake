import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { Session } from "../../tools/monkeyjump/src/session.ts";
import { FrameTrace, type DrawDetails } from "../../tools/monkeyjump/src/sim/frame-trace.ts";
import { resolvePath } from "../../tools/monkeyjump/src/sim/debug.ts";
import { toNum } from "../../tools/monkeyjump/src/vm/vm.ts";
import suite from "./perf.json";
import { reviewHz, reviewProfile } from "./review-profile.ts";

const offline = Bun.argv[2] === "--offline";
const [finishFile, gridFile] = Bun.argv.slice(offline ? 3 : 2);
console.log(offline ? `Offline camera geometry at ${reviewHz} Hz` : "Watch profile with pose coverage targets");

type Pass = { axis: [number, number]; checks: [number, number, number, number][] };
const reference: Pass[] | undefined = finishFile ? JSON.parse(readFileSync(finishFile, "utf8")).shots : undefined;

class VehicleTrace extends FrameTrace {
  draws: DrawDetails[] = [];

  override begin(run: number, start: number) {
    this.draws.length = 0;
    return super.begin(run, start);
  }

  override draw(name: string, ts: number, end: number, args: DrawDetails) {
    super.draw(name, ts, end, args);
    if (args.target === "screen" && args.transform) this.draws.push(args);
  }
}

function project(m: readonly number[], x: number, y: number) {
  return [m[0]!*x + m[1]!*y + m[2]!, m[3]!*x + m[4]!*y + m[5]!] as const;
}

type Point = readonly [number, number];
type Start = { towers: number[][]; skyline: [number, number, number, number][]; player: Point; stalls: Point[]; cars: Point[]; flag: Point[] };
const grid: Start[] | undefined = gridFile ? JSON.parse(readFileSync(gridFile, "utf8")) : undefined;

class GridCheck {
  corners = 0;
  mounts = 0;
  peak = 0;
  stripe = 0;
  skyline = 0;
  approach: Point[] = [];
  settled: Point[] = [];

  camera(draws: DrawDetails[], moving: boolean) {
    const points: Point[] = [];
    const fronts = draws.filter(d => d.source?.width === 32 && d.source.height === 128);
    const deck = draws.filter(d => d.source?.width === 126 && d.source.height === 32);
    if (fronts.length < 2 || deck.length < 3) return;
    for (const side of [0,fronts.length-1]) points.push(project(fronts[side]!.transform!,0,0));
    for (const strip of deck.slice(0,3)) {
      for (const x of [16,110]) points.push(project(strip.transform!,x,0));
    }
    if (moving) this.approach = points;
    else if (!this.settled.length) this.settled = points;
  }

  handoff() {
    assert.equal(this.approach.length,8);
    assert.equal(this.settled.length,8);
    const shifts = this.approach.map(([x,y],i) => {
      const [u,v] = this.settled[i]!;
      return Math.hypot(x-u,y-v);
    });
    const towers = Math.max(...shifts.slice(0,2));
    const rails = Math.max(...shifts.slice(2));
    console.log("Grid to countdown, max tower movement",towers.toFixed(2),"px, rail movement",rails.toFixed(2),"px");
    assert.ok(towers < 6 && rails < 9, "Scenery jumped on entry to countdown");
  }

  compare(a: Point, b: Point) {
    this.peak = Math.max(this.peak, Math.hypot(a[0]-b[0], a[1]-b[1]));
  }

  frame(draws: DrawDetails[], player: Point, shot: Start) {
    this.compare(player, shot.player);
    const facades = draws.filter(d => d.source?.width === 32 && d.source.height === 128);
    assert.equal(shot.skyline.length, 2);
    assert.ok(facades.length >= 2, "Missing background tower on approach");
    for (const [index, [x, y, u, v]] of shot.skyline.entries()) {
      const face = facades[index === 0 ? 0 : facades.length-1]!;
      this.compare(project(face.transform!, 0, 0), [x,y]);
      this.compare(project(face.transform!, 32, 0), [u,v]);
      this.skyline += 2;
    }
    let flags = 0;
    let triangle = 0;
    let bay = 4;
    for (let i = 0; i < draws.length; i++) {
      const {source, transform} = draws[i]!;
      if (!source || !transform) continue;
      const {width:w, height:h} = source;
      if ((w === 20 && h === 20) || (w === 16 && h === 48)) {
        const face = shot.towers[triangle++]!;
        const u = face[0]! % 2 ? w : 0, v = face[0]! % 2 ? h : 0;
        this.compare(project(transform,u,v), [face[1]!,face[2]!]);
        this.compare(project(transform,w-u,v), [face[3]!,face[4]!]);
        this.compare(project(transform,u,h-v), [face[5]!,face[6]!]);
        this.corners += 3;
      }
      if ((w === 208 && h === 24) || (w === 154 && h === 15)) {
        const ratio = Math.hypot(shot.flag[1]![0]-shot.flag[0]![0], shot.flag[1]![1]-shot.flag[0]![1]) /
          Math.hypot(shot.flag[3]![0]-shot.flag[2]![0], shot.flag[3]![1]-shot.flag[2]![1]);
        const taper = w === 208 ? 0.87 : ratio > 0.955 ? 0.98 : 0.93;
        for (const q of [taper,1]) for (const side of [-1,1]) {
          const [x,y] = project(transform,w*(1+side*q)/2,q === 1 ? h : 0);
          const [bx,by] = shot.flag[flags++]!;
          this.stripe = Math.max(this.stripe,Math.hypot(x-bx,y-by));
        }
      }
      if (w === 60 && h === 48) {
        const centre = project(transform,30,24);
        while (bay >= 0 && Math.abs(shot.stalls[bay]![1]-centre[1]) > 0.1) bay--;
        assert.ok(bay >= 0, "Stall has no projected counterpart");
        const car = draws[i+1]!;
        assert.ok(car.source && car.transform);
        this.compare(centre, shot.stalls[bay]!);
        const anchor = project(car.transform, car.source.width/2, car.source.width === 40 ? 19 : 16);
        this.compare(anchor, shot.cars[bay]!);
        this.mounts++;
        bay--;
      }
    }
    assert.equal(flags,4);
    assert.equal(triangle, shot.towers.length);
    assert.equal(bay, -1);
  }
}

function checkCamera(script: string, paths: string[]) {
  const trace = new VehicleTrace(1);
  const start = new GridCheck();
  const game = new Session(join(import.meta.dir, suite.prg), { frameTrace: trace, profile: offline ? reviewProfile() : undefined }).start();
  const {sim} = game;
  const {vm} = sim;
  const view = resolvePath(sim,"view");
  const world = vm.getMember(view,vm.idOf("<globals/RaceView/<>world>"));
  const film = vm.getMember(world,vm.idOf("film"));
  let widest = 0, outside = 0, samples = 0, matches = 0, offset = 0;
  let error = 0, count = 0, mirrored = 0;
  const models = vm.getMember(world, vm.idOf("models"));
  const poses = paths.map(name => {
    const views = vm.getMember(models, vm.idOf(name.toLowerCase()+"Views"));
    const mounts = vm.getMember(models, vm.idOf(name.toLowerCase()+"Mounts"));
    assert.ok(Array.isArray(views) && Array.isArray(mounts));
    assert.equal(views.length, mounts.length);
    return {name,views,mounts,seen:new Set<number>(),previous:-1,step:0,frames:0};
  });

  game.sim.onFrame = () => {
    const shown = vm.getMember(film, vm.idOf("<globals/FinishShot/<>shown>"));
    const path = poses.find(p => p.views.includes(shown));
    if (!path) return;
    if (path.name === "START") {
      assert.equal(toNum(resolvePath(sim,"view.race.distance")),0);
      assert.equal(toNum(resolvePath(sim,"view.race.speed")),0);
      start.camera(trace.draws,resolvePath(sim,"view.flyover") === true);
    }
    const i = path.views.indexOf(shown);
    const anchors = path.mounts[i];
    assert.ok(Array.isArray(anchors));
    const pose = anchors.map(toNum);
    const front = pose[8]! < 0.14;
    const jets = trace.draws.filter(d => d.source?.width === 44 && d.source.height === 96).slice(-2);
    const parked = path.name !== "PASS";
    if (!parked && !jets.length) return;
    const first = trace.draws.indexOf(jets[0]!);
    const body = parked ? trace.draws.findLast(d => d.source?.kind === "resource") : trace.draws[first + (front ? 2 : -1)];
    if (body?.source?.kind !== "resource") return;
    const m = body.transform!;
    if (path.name === "PASS") {
      const { width, height } = body.source;
      if (reference) {
        const shot = reference[i]!;
        const [x,y] = project(m, (pose[1]!+24*pose[7]!)/pose[0]!, (pose[2]!+24*pose[8]!)/pose[0]!);
        offset = Math.max(offset, Math.hypot(x-shot.axis[0], y-shot.axis[1]));
        const image = sim.screenshot();
        const green = (x: number, y: number) => image.px[Math.floor(y)*image.w+Math.floor(x)]!>>8 & 255;
        for (const [wx,wy,bx,by] of shot.checks) {
          samples++;
          if (green(wx,wy) > green(bx,by)) matches++;
        }
      }
      widest = Math.max(widest, width * Math.hypot(m[0]!, m[3]!));
      for (const u of [0, width]) for (const v of [0, height]) {
        const [x, y] = project(m, u, v);
        outside = Math.max(outside, Math.hypot(x-233, y-233)-233);
      }
    }
    if (path.name === "BOARD") {
      const left = trace.draws[trace.draws.indexOf(body)-1]?.transform;
      assert.ok(left && left[0] === -m[0]! && left[2] === m[2] && left[5] === m[5]);
    }
    if (m[0]! < 0) mirrored++;
    path.seen.add(i);
    if (path.previous >= 0) {
      if (path.name !== "IDLE") assert.ok(i >= path.previous, "Reversed camera progression in " + path.name);
      path.step = Math.max(path.step, Math.abs(i-path.previous));
    }
    path.previous = i;
    path.frames++;
    count++;
    if (parked) {
      assert.equal(jets.length,0, "Thrust before launch");
      const centre = project(m, pose[1]! / pose[0]!, pose[2]! / pose[0]!);
      if (path.name === "START" && grid) start.frame(trace.draws, centre, grid[i]!);
      if (path.name === "BOARD") assert.ok(Math.abs(centre[0] - 233) < .01 && Math.abs(centre[1] - 220.5) <= 2.01);
      return;
    }
    assert.equal(jets.length,2);
    for (let j = 0; j < 2; j++) {
      const x = (pose[1]! + pose[3+j*2]!) / pose[0]!;
      const y = (pose[2]! + pose[4+j*2]!) / pose[0]!;
      const socket = project(m,x,y);
      const flame = project(jets[j]!.transform!,22,14);
      error = Math.max(error,Math.hypot(socket[0]-flame[0],socket[1]-flame[1]));
    }
  };
  game.run(script + "; expect no warning /graphics pool/");
  console.log(count,"frames,",mirrored,"mirrored, peak nozzle offset",error.toFixed(4),"px, graphics",sim.graphicsPoolPeak,"of",sim.profile.graphicsPool);
  assert.ok(sim.graphicsPoolPeak <= sim.profile.graphicsPool);
  assert.ok(error < 0.1, "Engine trail detached from Blender projection");
  for (const {name,views,seen,step,frames} of poses) {
    console.log(name,seen.size,"of",views.length,"baked views in",frames,"frames, largest frame step",step);
    // A shot lasts a fixed time, so a watch frame longer than a view skips some. The camera still has to move on every frame.
    assert.ok(seen.size > 0.85*(offline ? views.length : Math.min(views.length,frames)));
    // PASS views are 20 ms apart, closer than the other shots, and its frames take about 41 ms.
    assert.ok(step <= (name === "PASS" ? 3 : 2), "Skipped poses in " + name);
  }
  if (paths.includes("PASS")) {
    console.log("Finish framing, maximum width", widest.toFixed(1), "px, crop", outside.toFixed(1), "px");
    assert.ok(widest >= 192 && widest <= 255);
    assert.equal(outside, 0);
    if (reference) {
      console.log("Blender heading error",offset.toFixed(4),"px, chequer pairs",matches,"of",samples);
      assert.ok(offset < 0.01);
      assert.ok(samples > 120 && matches > 0.95*samples);
    }
  }
  if (paths.includes("START")) start.handoff();
  if (paths.includes("START") && grid) {
    console.log("Blender grid",start.corners,"close tower corners,",start.skyline,"distant corners,",start.mounts,"stalls and pilots, peak error",start.peak.toFixed(4),"px");
    console.log("Start stripe worst corner error",start.stripe.toFixed(2),"px");
    assert.ok(start.stripe < 3.6);
    assert.ok(start.corners > 2200 && start.skyline > 340 && start.mounts > 360 && start.peak < 0.05);
  }
  if (paths.includes("IDLE")) assert.ok(mirrored > 32);
}

checkCamera("press enter; tap 233 68; tap 233 296; tap 233 111; until view.race.elapsed >= 80 4s", ["BOARD"]);
checkCamera("wait 8200ms", ["DIVE","IDLE"]);
checkCamera("tap 233 335; tap 233 126; tap 233 361; until view.race.elapsed >= -750 5s", ["START"]);
checkCamera("storage set circuit-v1 [31820,9540000,315000,0,0,100,0,0,0,0,24,0,-1,0,0]; press down; tap 233 202; press enter; until view.race.mode == 4 2s; wait 2650ms", ["PASS"]);
