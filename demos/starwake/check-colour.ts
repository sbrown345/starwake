import assert from "node:assert/strict";
import { mkdirSync } from "node:fs";
import { join } from "node:path";
import { Session } from "../../tools/monkeyjump/src/session.ts";
import { resolvePath } from "../../tools/monkeyjump/src/sim/debug.ts";
import { resourceTables } from "../../tools/monkeyjump/src/sim/resources.ts";

function inspect(path: string) {
  const { sim } = new Session(path).start();
  const { prg } = sim;
  const blocks = resourceTables(prg).get("Drawables")!;
  assert.ok(!blocks.some(({ sym }) => prg.symbols.get(sym) === "PursuitIntro"), "Native film included in JPEG build");
  const offsets = new Map(blocks.map(({ sym, offset }) => [sym, offset + 1]));
  const data = Buffer.from(prg.resources!.buffer, prg.resources!.byteOffset, prg.resources!.byteLength);
  const bank = resolvePath(sim, "PursuitFrames.BANK");
  assert.ok(Array.isArray(bank));
  assert.equal(bank.length, 25);
  const frames: Buffer[] = [];
  for (const [group, row] of bank.entries()) {
    assert.ok(Array.isArray(row));
    assert.equal(row.length, group === 24 ? 24 : 32);
    for (const id of row) {
      assert.ok(typeof id === "number");
      assert.equal(prg.symbols.get(id), "Pursuit" + String(frames.length + 1).padStart(4, "0"));
      const frame = sim.res.bitmap(id);
      assert.ok(frame && sim.res.format.get(frame)?.packing === "jpg");
      assert.deepEqual([frame.w, frame.h, frame.hasAlpha], [466, 466, false]);
      const start = offsets.get(id)!;
      assert.equal(data.readUInt16LE(start + 4), 12);
      const size = data.readUInt32LE(start + 14);
      const bytes = data.subarray(start + 18, start + 18 + size);
      assert.equal(bytes.readUInt16BE(0), 0xffd8);
      assert.equal(bytes.readUInt16BE(size - 2), 0xffd9);
      frames.push(bytes);
    }
  }
  assert.equal(frames.length, 792);
  return frames;
}

function play(path: string, sound: "music" | "fx" | boolean, input?: string) {
  const s = new Session(path, { storage: sound ? { sound } : {} });
  const { sim } = s;
  const seen: number[] = [];
  const read = sim.res.bitmap.bind(sim.res);
  sim.res.bitmap = id => {
    const name = sim.prg.symbols.get(id);
    if (name && /^Pursuit\d{4}$/.test(name)) seen.push(Number(name.slice(7)));
    return read(id);
  };
  s.start();
  const view = () => sim.views.at(-1)?.view.cls.name;
  assert.equal(view(), "PursuitView");
  const start = sim.clock;
  if (input) s.run("wait 600ms; " + input);
  sim.runUntil(start + 21e6, () => view() === "RaceView");
  assert.equal(view(), "RaceView");
  assert.equal(sim.views.length, 1);
  assert.equal(resolvePath(sim, "view.race.mode"), 0);
  assert.equal(seen[0], 1);
  assert.ok(seen.every((x, i) => i === 0 || x > seen[i - 1]!));
  const last = seen.at(-1)!;
  if (input) assert.ok(last < 65);
  else assert.ok(last > 760);
  const clips = sim.sounds.filter(e => e.kind === "clip");
  assert.equal(clips.length, sound ? 1 : 0);
  if (sound) {
    const id = sound === "fx" ? "PursuitFx" : "PursuitMusic";
    assert.equal(clips[0]!.sym, resolvePath(sim, "Rez.Audios." + id));
    assert.equal(sim.sounds.at(-1)?.kind, "halt");
    const ms = (sim.sounds.at(-1)!.atUs - clips[0]!.atUs) / 1000;
    assert.ok(input ? ms < 1000 : ms >= 16490 && ms < 16800);
  }
  assert.ok(!sim.crash);
  assert.deepEqual(sim.warnings, []);
  assert.ok(sim.graphicsPoolPeak <= sim.profile.graphicsPool);
  console.log(sound || "default", input ?? "full playback", seen.length, "JPEG draws through frame", last, "in MJ");
  if (!input) s.run("tap 162 389; until view.race.distance >= 120 6s; expect view.race.mode == 2");
  assert.ok(!sim.crash);
}

function writePreview(input: Buffer, audio: string, output: string) {
  const { exitCode, stderr } = Bun.spawnSync([
    "ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "image2pipe", "-c:v", "mjpeg", "-framerate", "48",
    "-i", "pipe:0", "-i", audio, "-c:v", "libx264", "-crf", "12",
    "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart", output,
  ], { stdin: input });
  assert.equal(exitCode, 0, stderr.toString());
}

export function checkColour(path: string, folder: string, preview?: string) {
  const frames = inspect(path);
  console.log("Pursuit 466×466, 792 JPEGs × 48 fps");
  if (preview) {
    mkdirSync(preview, { recursive: true });
    const input = Buffer.concat(frames);
    for (const stem of ["Music", "Fx"]) {
      writePreview(input, join(folder, "Pursuit" + stem + ".ogg"), join(preview, "Pursuit-JPEG-" + stem + ".mp4"));
    }
  }
  play(path, false, "tap 233 233");
  play(path, true, "press enter");
  play(path, "fx", "press back");
  play(path, "music");
}
