import { $ } from "bun";
import { mkdirSync } from "node:fs";

const mixes = [
  ["Theme", "Race Theme"],
  ["Draft", "Slipstream"],
  ["Boost", "Boost"],
  ["Lead", "In the Lead"],
  ["Final", "Final Lap"],
] as const;
const seconds = 96;
const album = "Starwake Racing";
const out = `${import.meta.dir}/bin/album`;
const playlist = ["#EXTM3U"];
const files: string[] = [];

const endpoint = process.argv[2];
if (endpoint !== undefined) {
  const url = URL.parse(endpoint);
  if (!url || url.protocol !== "https:" || url.username || url.password || url.search || url.hash ||
      url.href !== endpoint || !endpoint.endsWith("/") || process.argv.length !== 3) {
    throw new Error("Supply one HTTPS directory URL ending in / without credentials, query, or fragment");
  }
}

mkdirSync(out, { recursive: true });
for (const [i, [mix, title]] of mixes.entries()) {
  const source = `${import.meta.dir}/../starwake/resources/audio/Race${mix}.ogg`;
  const file = `${String(i + 1).padStart(2, "0")}-${mix}.mp3`;
  await $`ffmpeg -v error -nostdin -y -i ${source} -map_metadata -1 -t ${seconds}\
    -ar 44100 -ac 2 -c:a libmp3lame -b:a 128k -id3v2_version 3 -fflags +bitexact\
    -metadata title=${title} -metadata artist=Starwake -metadata album=${album}\
    -metadata track=${i + 1} -metadata genre=Soundtrack ${out}/${file}`;
  playlist.push(`#EXTINF:${seconds},Starwake - ${title}`, file);
  files.push(file);
}
await Bun.write(`${out}/Starwake.m3u`, playlist.join("\r\n") + "\r\n");
console.log(`Wrote ${files.length} MP3s and Starwake.m3u to ${out}`);

if (endpoint !== undefined) {
  const config = `${import.meta.dir}/bin/config/Album.mc`;
  await Bun.write(config, `const BASE_URL = ${JSON.stringify(endpoint)};
const TITLES = ${JSON.stringify(mixes.map(([, title]) => title))};
const FILES = ${JSON.stringify(files)};
`);
  console.log(`Wrote provider configuration to ${config}`);
}
