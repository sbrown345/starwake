import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { join } from "node:path";

const colour = Bun.argv[2] === "--colour";
const folder = (!colour && Bun.argv[3]) || join(import.meta.dir, "resources/pursuit");
const path = colour ? join(import.meta.dir, "bin/colour/Starwake.prg") : Bun.argv[2] ?? join(import.meta.dir, "bin/release/Starwake.prg");
const app = readFileSync(path);

function packaged(name: string) {
  const data = readFileSync(join(folder, name));
  const start = app.indexOf(data);
  assert.ok(start >= 0, name + " missing or changed by packaging");
  assert.equal(app.indexOf(data, start + 1), -1, name + " duplicated");
  return data;
}

if (colour) {
  const { checkColour } = await import("./check-colour.ts");
  checkColour(path, folder, Bun.argv[3]);
} else {
  const { checkFilm } = await import("./check-film.ts");
  checkFilm(path);
}

function stem(name: string) {
  const ogg = packaged(name);
  const header = ogg.indexOf("OpusHead");
  assert.ok(header >= 0);
  assert.equal(ogg[header + 9], 1);
  const { stdout, stderr, exitCode } = Bun.spawnSync([
    "ffmpeg", "-nostdin", "-v", "error", "-i", "pipe:0", "-ar", "48000", "-f", "f32le", "pipe:1",
  ], { stdin: ogg });
  assert.equal(exitCode, 0, stderr.toString());
  const samples = new Float32Array(stdout.buffer, stdout.byteOffset, stdout.byteLength / 4);
  assert.equal(samples.length, 16500 * 48);
  let peak = 0;
  for (const sample of samples) peak = Math.max(peak, Math.abs(sample));
  assert.ok(peak > 0.05 && peak < 1, name + " peak " + peak);
  console.log(name, samples.length, "samples, peak", (20 * Math.log10(peak)).toFixed(2), "dBFS");
  return ogg;
}

assert.ok(!stem("PursuitFx.ogg").equals(stem("PursuitMusic.ogg")));
console.log(`App ${app.length} bytes`);
