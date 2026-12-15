import { join } from "node:path";
import { Event, RaceTest } from "./playtest.ts";
import suite from "./perf.json";

const session = new RaceTest();
session.drive(session.start(Event.Quick), "line", 40, 70000, true);
session.session.run("tap 233 233; wait 200ms");
const ghost = JSON.stringify(session.sim.storage.get("ghost-gp"));
if (!ghost) throw new Error("No recorded lap to benchmark");

const bank = "storage set circuit-v1 [300,30000,260000,0,0,100,0,0,0,0,0,1,-1,0,0,1,1,1,48,218,0,420,218,6,364,148,0]; press down; tap 233 202; press enter; drag 386 255 386 255 380;";

const checks: [string, number, string][] = [
  ["Title descent", 22, "wait 3150ms"],
  ["Garage orbit", 22, "wait 4400ms"],
  ["Grid", 22, "press enter; wait 1800ms"],
  ["City", 27, "storage set circuit-v1 [3120,760000,262000,0,0,100,0,0,0,0,2,1,-1,0,0,1,1,1,42,219,0,421,220,0]; relaunch; press down; tap 233 202; expect view.race.mode == 3; press enter; wait 1600ms"],
  ["Corkscrew", 27, "press enter; wait 3700ms; drag 345 300 345 300 340; drag 200 300 200 300 340"],
  ["Loop", 26, "storage set circuit-v1 [8780,2430000,262000,0,0,100,0,0,0,0,6,0,-1,0,0]; relaunch; press down; tap 233 202; press enter; until view.race.distance >= 3080 4s"],
  ["Big jump", 26, "storage set circuit-v1 [5400,1500000,262000,0,0,100,0,0,0,0,3,0,-1,0,0]; relaunch; press down; tap 233 202; press enter; until view.race.distance >= 2130 6s"],
  ["360 Tube", 23, "storage set circuit-v1 [13850,4070000,262000,0,0,100,0,0,0,0,10,0,-1,0,0]; relaunch; press down; tap 233 202; press enter; until view.race.distance >= 4140 2s; drag 373 250 373 250 1820"],
  ["Tunnel", 30, "press enter; until view.race.distance >= 960 9s; wait 1600ms"],
  ["Tunnel with music", 32, "tap 233 45; tap 233 257; wait 500ms; tap 233 102; until view.race.distance >= 960 9s; wait 1600ms"],
  ["Opening combat", 30, "tap 233 335; tap 345 62; tap 345 62; tap 233 126; tap 233 361; press enter; until view.race.elapsed >= 475 4s; drag 235 390 234 247 95; wait 1340ms"],
  ["Ghost challenge", 30, `storage set ghost-gp ${ghost}; tap 233 335; tap 233 234; tap 233 361; press enter; until view.race.distance >= 100 6s; drag 386 248 386 248 260; wait 1140ms`],
  ["Half-pipe", 28, `${bank} wait 1570ms`],
  ["Half-pipe restart", 28, `${bank} wait 710ms`],
  ["Shortcut", 28, "storage set circuit-v1 [300,30000,260000,0,0,100,0,0,0,0,0,1,-1,0,0,1,1,1,48,218,0,420,218,7,364,148,0]; press down; tap 233 202; press enter; drag 386 255 386 255 220; wait 1730ms"],
  ["Grid flyover", 22, "tap 233 335; tap 233 126; tap 233 361; wait 1650ms"],
  ["Arena flyover", 22, "tap 233 335; tap 345 62; tap 345 62; tap 233 126; tap 233 361; wait 2020ms"],
  ["Trackside finish", 25, "storage set circuit-v1 [31820,9540000,315000,0,0,100,0,0,0,0,24,0,-1,0,0]; press down; tap 233 202; press enter; until view.race.mode == 4 2s; wait 2350ms"],
];

const nose = new Set(["City", "Corkscrew", "Loop", "Big jump", "360 Tube", "Tunnel", "Opening combat", "Half-pipe", "Shortcut"]);
for (const [name, limit, input] of checks.slice()) {
  if (nose.has(name)) checks.push(["Nose " + name, limit, "storage set nose-cam true; relaunch; expect view.nose == true; " + input]);
}

checks.push(["Nose countdown", 22, "storage set nose-cam true; relaunch; expect view.nose == true; press enter; until view.race.elapsed >= -19 4s"]);
checks.push(["Nose arena grid", 22, "storage set nose-cam true; relaunch; expect view.nose == true; tap 233 335; tap 345 62; tap 345 62; tap 233 126; tap 233 361; press enter; until view.race.elapsed >= -19 4s"]);

const feedback = new Set(["Grid flyover", "Arena flyover", "Nose countdown", "Nose arena grid", "360 Tube", "Nose 360 Tube", "Opening combat", "Half-pipe restart"]);
for (const [name, limit, input] of checks.slice()) {
  if (feedback.has(name)) {
    checks.push([name + " + feedback", limit, 'storage set sound "music"; storage set flashes true; storage set vibration 2; relaunch; ' + input]);
  }
}

const app = join(import.meta.dir, suite.prg);
const cli = join(import.meta.dir, "../../tools/monkeyjump/src/cli.ts");
const results = await Promise.all(checks.map(async ([name, budget, script]) => {
  const proc = Bun.spawn(["bun", cli, "perf", app, script, "--budget", String(budget)], { stderr: "inherit" });
  const report = await new Response(proc.stdout).text();
  const status = await proc.exited;
  console.log(name, report);
  return status;
}));
if (results.some(code => code !== 0)) process.exitCode = 1;
