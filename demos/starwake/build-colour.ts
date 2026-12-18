import { copyFileSync, mkdirSync } from "node:fs";
import { join, resolve } from "node:path";

const input = Bun.argv[2];
if (!input) {
  console.error("Usage: bun demos/starwake/build-colour.ts <Watch/Colour>");
  process.exit(1);
}

const app = import.meta.dir;
const output = join(app, "bin/colour");
const sheets = join(output, "sheets");
mkdirSync(join(output, "frames"), { recursive: true });
mkdirSync(sheets, { recursive: true });
copyFileSync(join(input, "frames/PursuitFrames.mc"), join(output, "frames/PursuitFrames.mc"));
copyFileSync(join(input, "sheets/pursuit-frames.xml"), join(sheets, "pursuit-frames.xml"));
for (let i = 1; i <= 792; i++) {
  const name = `Pursuit${String(i).padStart(4, "0")}.png`;
  copyFileSync(join(input, "sheets", name), join(sheets, name));
}
for (const name of ["score.xml", "PursuitMusic.ogg", "PursuitFx.ogg"]) {
  copyFileSync(join(app, "resources/pursuit", name), join(sheets, name));
}

const build = Bun.spawnSync([
  process.execPath, resolve(app, "../../tools/monkeyjump/src/cli.ts"), "build", app,
  "--cold", "--release", "--typecheck", "3", "--jungle", join(app, "colour.jungle"),
  "--out", join(output, "Starwake.prg"),
], {
  stdout: "inherit", stderr: "inherit",
  env: { ...process.env, JAVA_TOOL_OPTIONS: process.env.JAVA_TOOL_OPTIONS ?? "-Xmx18g -XX:ActiveProcessorCount=5" },
});
process.exit(build.exitCode);
