import { writeFileSync } from "node:fs";
import { encodePNG } from "../../tools/monkeyjump/src/gfx/canvas.ts";

const dir = import.meta.dir + "/../starwake/resources/afterglow";
const { abs, atan2, cos, exp, floor, hypot, log, max, min, PI, pow, sin } = Math;
const clamp = (x: number) => max(0, min(1, x));
const tau = 2 * PI;
const bell = (x: number) => exp(-x * x);
const fract = (x: number) => x - floor(x);
const hash = (x: number, y: number) => fract(sin(x * 17.7 + y * 44.1) * 12345.678);
function noise(x: number, y: number) {
  const u = floor(x), v = floor(y), a = x - u, b = y - v;
  return (1 - b) * ((1 - a) * hash(u, v) + a * hash(u + 1, v))
       + b * ((1 - a) * hash(u, v + 1) + a * hash(u + 1, v + 1));
}

function gradient(t: number, colors: number[]) {
  const i = clamp(t) * (colors.length - 1);
  const a = colors[floor(i)]!, b = colors[min(floor(i) + 1, colors.length - 1)]!;
  let c = 0;
  for (const shift of [0, 8, 16]) {
    c |= Math.round(((a >> shift) & 255) * (1 - fract(i)) + ((b >> shift) & 255) * fract(i)) << shift;
  }
  return c;
}

const fire = [0x19061d, 0x741331, 0xf63917, 0xff862b, 0xffdd85, 0xfff2c2, 0xfffff3];
const ice = [0x16072d, 0x282abf, 0x007bfb, 0x15eade, 0x93fffb, 0xd1faff, 0xf6ffff];
function ramp(colors: number[]) {
  const pal: number[] = [];
  for (let p = 0; p < 16; p++) {
    const angle = tau * p / 16;
    for (let j = 0; j < 16; j++) {
      const t = (j - 3 + 1.65 * cos(angle) + 0.55 * sin(2 * angle)) / 12;
      let c = j < 3 ? [0x030411, 0x0a0c1b, 0x28112e][j]! : gradient(t, colors);
      const step = (c & 255) > 127 ? -1 : 1;
      while (pal.includes(c)) { c += step; }
      pal.push(c);
    }
  }
  return pal;
}
const pal = Array.from({length: 256}, (_, i) => ((i & 224) << 16) | ((i & 28) << 11) | ((i & 3) << 6));
const n = 466;
const pixels = new Uint32Array(n * n);
for (let i = 0; i < pixels.length; i++) {
  const u = (i % n + 0.5) / (n / 2) - 1, v = (floor(i / n) + 0.5) / (n / 2) - 1;
  const x = u * 0.94 - v * 0.342, y = u * 0.342 + v * 0.94;
  const r = hypot(x, y), a = atan2(y, x);
  const dust = hash(i, 7);
  const gas = noise(3 * x, 6 * y) + noise(14 * x, 29 * y) * 0.4 + dust * 0.25;
  let idx = min(2, floor(gas * 1.8));
  if (dust > 0.997) { idx = 7 + floor(hash(i, 4) * 8); }
  const hole = 0.342;
  const rim = r - hole;
  const side = y < 0 ? 1 : -1;
  const lens = side > 0 ? 0.512 : 0.387;
  const bend = lens * exp(-pow(x / lens, 2) * 0.64 - pow(x / lens, 4) * 0.19);
  const arc = abs(y) - bend;
  const line = y - 0.057 - 0.07 * exp(-x * x * 5);
  const width = 0.034 + 0.036 * abs(x);
  function stream(d: number, angle: number, power: number) {
    const swirl = 0.4 * noise(6 * x, 15 * d) + 0.6 * noise(17 * x, 30 * d);
    const threads = sin(29 * d + swirl * 2.2 + sin(x * 8)) * 0.45 + sin(87 * d + sin(9 * x)) * 0.3;
    const flux = (0.45 + 0.32 * swirl + 0.19 * threads + 0.1 * dust - 0.35 * x)
      * (0.65 * bell(d) + 0.32 * bell(d * 0.47)) * (1.16 - 0.32 * r);
    const fog = 0.24 * bell(d * 0.26) + 0.08 * gas;
    const phase = angle + 0.84 * d + swirl * 0.32 + 0.03 * sin(d * 27) - log(max(0.02, abs(rim))) * 0.21;
    return {light: power * (flux + fog), phase};
  }
  const near = stream(line / width, x * 1.45, 0.98);
  const far = stream(arc / (side > 0 ? 0.078 : 0.031), a * side * 0.7,
    (side > 0 ? 0.94 : 0.78) * clamp(1.7 - abs(x) * 1.72) * clamp(rim * 80));
  if (rim < 0) { idx = 0; near.light *= bell(line / width * 0.6); }
  let light = max(near.light, far.light) + 0.26 * min(near.light, far.light);
  light += 0.78 * bell(rim * 105) + 0.25 * bell(rim * 30) + 0.2 * bell(rim * 5) * clamp(rim * 50);
  const phase = near.light > far.light ? near.phase : far.phase;
  if (light > 0.17) {
    idx = floor(16 * fract(phase)) * 16 + min(15, 3 + floor((light - 0.17) * 10 + dust));
  }
  pixels[i] = 0xff000000 | pal[idx]!;
}
const hex = (x: number) => x.toString(16).padStart(6, "0");
function indexedBitmap(id: string, file: string, size: number, data: Uint32Array, palette: number[]) {
  writeFileSync(dir + "/" + file + ".png", encodePNG(size, size, data, false));
  writeFileSync(dir + "/" + file + ".xml", [
    "<drawables>",
    '    <bitmap id="' + id + '" filename="' + file + '.png" dithering="none">',
    '        <palette disableTransparency="true">',
    ...palette.map(c => "            <color>" + hex(c) + "</color>"),
    "        </palette>",
    "    </bitmap>",
    "</drawables>",
    "",
  ].join("\n"));
}
function colorTables(file: string, columns: number, tables: Record<string, number[]>) {
  const source = Object.entries(tables).map(([name, colors]) => {
    const rows = [];
    for (let i = 0; i < colors.length; i += columns) {
      rows.push("    " + colors.slice(i, i + columns).map(c => "0x" + hex(c)).join(", "));
    }
    return "const " + name + " = [\n" + rows.join(",\n") + "\n];\n";
  });
  writeFileSync(import.meta.dir + "/source/effects/" + file + ".mc", source.join("\n"));
}
indexedBitmap("Horizon", "horizon", n, pixels, pal);
colorTables("Spectrum", 16, { INDEX_COLORS: pal, FIRE: ramp(fire), ICE: ramp(ice) });

const sprites: string[] = [];
function sprite(name: string, w: number, h: number, shade: (x: number, y: number) => number) {
  const data = new Uint32Array(w * h);
  for (let i = 0; i < data.length; i++) {
    data[i] = shade(((i % w) + 0.5) / w, (floor(i / w) + 0.5) / h);
  }
  writeFileSync(dir + "/" + name + ".png", encodePNG(w, h, data, true));
  sprites.push('    <bitmap id="' + name + '" filename="' + name + '.png" automaticPalette="false" packingFormat="png"/>');
}
function rgba(r: number, g: number, b: number, alpha = 1) {
  const byte = (v: number) => Math.round(255 * clamp(v));
  return byte(alpha) << 24 | byte(r) << 16 | byte(g) << 8 | byte(b);
}

for (const [name, size] of [["Flare", 96], ["Shock", 192]] as const) {
  sprite(name, size, size, (u, v) => {
    const x = u * 2 - 1, y = v * 2 - 1;
    const r = hypot(x, y);
    const wave = 0.78 * bell((r - 0.86) * 44) + 0.52 * bell((r - 0.85) * 14) + 0.24 * bell((r - 0.79) * 31);
    const flare = 2 * bell(r * 7) + 0.63 * bell(r * 2.5) + 0.88 * bell(y * 46) * bell(x * 2) + 0.45 * bell(x * 45) * bell(y * 4);
    const level = clamp(name === "Flare" ? flare : wave);
    return Math.round(level * 255) << 24 | gradient(level, [0x565aff, 0x43caff, 0xffffff]);
  });
}

sprite("Deep", 236, 236, (x, y) => {
  const ray = (x - 0.68) / (y + 0.6);
  const light = exp(-y * 3) * (0.14 + 0.7 * bell(ray * 2)) * (0.64 + 0.5 * noise(ray * 22, 0) + 0.1 * cos(ray * 199));
  const plankton = pow(hash(x, y), 340) * 0.65;
  return rgba(0.013 + plankton * 0.5, 0.025 + 0.62 * light + plankton, 0.13 + light * 0.72 + plankton);
});

sprite("Bell", 256, 192, (u, v) => {
  const x = (u - 0.5) * 2.3, y = (v - 0.73) * 1.55;
  const r = hypot(x, y);
  const a = atan2(x, -y) + x * 0.25;
  const scallop = cos(18 * a) * 0.014;
  const rim = y - 0.17 * Math.sqrt(max(0, 1 - x * x)) + 0.047 * sin(x * 23) + 0.016 * sin(x * 47);
  const shell = max(r - 1 - scallop, rim);
  const edge = bell(shell * 76) + 0.5 * bell(shell * 20);
  const rib = pow(0.5 + 0.5 * cos(18 * a + 0.4 * sin(r * 10)), 12) * r;
  const core = bell(x * 2.8) * bell((y + 0.15) * 3);
  const stars = pow(hash(u, v), 70);
  const glow = 0.33 * bell(max(0, shell) * 9);
  const inside = clamp(0.6 - shell * 180);
  const shine = (rib * 0.58 + 0.5 * bell((r - 0.93) * 28) + stars * 1.1) * inside + edge;
  const veins = 0.5 + 0.5 * sin(15 * a + 5 * sin(r * 5));
  return rgba(shine + 0.95 * core + 0.42 * veins, 0.24 + shine + core * 0.23 + 0.62 * r * r, 1,
    glow + inside * (0.18 + core * 0.38 + 0.24 * veins) + shine);
});

sprite("Silk", 192, 240, (u, v) => {
  const x = 2 * u - 1;
  let light = 0, pink = 0;
  for (let i = 0; i < 29; i++) {
    const length = 0.45 + 0.55 * hash(i, 13);
    const root = 1.55 * (i / 28 - 0.5);
    const tip = root * (1 - 0.49 * v) + (0.03 + 0.13 * v) * sin(12 * v + i * 1.4) + 0.024 * sin(31 * v + i);
    const d = abs(x - tip);
    const power = clamp(8 * (length - v)) * (0.61 + 0.39 * cos(14 * v + i)) * (1 - 0.5 * v);
    light += power * (bell(d * 118) + 0.22 * bell(d * 31));
    if (i % 5 == 2) {
      pink += power * bell(d * (12 + 8 * cos(37 * v + i) + 30 * v)) * (0.5 + 0.45 * cos(95 * v + 17 * x));
    }
  }
  return rgba(0.3 + pink * 2 + light * 0.25, 0.45 + 0.38 * light, 1, 0.84 * light + pink);
});
sprite("LauncherIcon", 64, 64, (x, y) => {
  const d = hypot(x - 0.5, y - 0.5);
  const line = y - 0.52 + (x - 0.5) * 0.38;
  const t = 0.8 * bell((d - 0.24) * 27) + bell(line * 33) + 0.45 * bell((d - 0.24) * 9);
  return rgba(t * 1.7, t * t * 0.87, 0.095 + 0.34 * t, clamp((0.5 - d) * 64));
});

sprite("Studio", 233, 233, (x, y) => {
  const r = hypot(x - 0.5, y - 0.5);
  const rings = 0.1 * bell((r - 0.405) * 240) + 0.28 * bell((r - 0.43) * 360);
  const light = bell((x - 0.27) * 3) * bell((y - 0.25) * 3);
  const haze = 0.3 * bell((r - 0.4) * 7) + rings;
  return rgba(0.06 + haze + 0.29 * light, 0.01 + 0.2 * haze + 0.05 * light, 0.09 + haze * 0.65 + light * 0.46);
});

const chrome = [0x110c45, 0x185aff, 0x17dbfa, 0xf8feff, 0xdb53cf, 0x671349, 0x12042b, 0xff622f, 0xffdd66, 0xff29ba, 0x371067];
sprite("Pearl", 64, 64, (u, v) => {
  const x = u * 2 - 1, y = v * 2 - 1, r = hypot(x, y);
  const z = Math.sqrt(max(0, 1 - r * r));
  const reflection = 0.5 + 0.39 * (2 * y * z - 0.32 * x + 0.1 * sin(9 * x + y));
  const env = gradient(reflection, chrome);
  const gloss = 1.5 * bell((x + 0.42) * 4) * bell((y + 0.52) * 9) + 0.72 * bell((r - 0.955) * 31);
  const c = (s: number) => ((env >> s) & 255) / 255 * (0.35 + 0.65 * z) + gloss;
  return rgba(c(16), c(8), c(0), clamp((1 - r) * 32));
});

const beadCount = 44;
const beads = Array.from({length: beadCount}, (_, i) => tau * i / beadCount).sort((a, b) => sin(3 * a) - sin(3 * b));
function curve(f: (a: number) => [number, number]) {
  return beads.map(a => {
    const [x, y] = f(a);
    const perspective = 1 + sin(3 * a) * 0.21;
    return (Math.round(x * perspective) << 16) | (Math.round(y * perspective) & 65535);
  });
}
const shapes = [
  curve(a => [(115 + 46 * cos(3 * a)) * cos(2 * a), (115 + 46 * cos(3 * a)) * sin(2 * a)]),
  curve(a => [145 * pow(sin(a), 3), 6 - 9.4 * (13 * cos(a) - 5 * cos(2 * a) - 2 * cos(3 * a) - cos(4 * a))]),
  curve(a => [162 * sin(a), 98 * sin(2 * a)]),
  curve(a => [(117 + 48 * cos(5 * a)) * cos(a), (117 + 48 * cos(5 * a)) * sin(a)]),
];
writeFileSync(import.meta.dir + "/source/effects/Curves.mc", "const CURVES = [\n" +
  shapes.map(row => "    [" + row.join(", ") + "]").join(",\n") + "\n];\nconst RADII = [" +
  beads.map(a => Math.round(26 + 8 * sin(3 * a))).join(", ") + "];\n");

const skyIndex = Array.from({ length: 64 }, (_, i) => ((i & 48) << 18) | ((i & 12) << 12) | ((i & 3) << 6));
const wheel = [0x36ffec, 0x32bcff, 0x526aff, 0xbc75ff, 0xff3da8, 0xff7439, 0xffdc4a, 0x65ff99, 0x36ffec];
const gateRamp = Array.from({ length: 32 }, (_, i) => gradient(i / 32, wheel));
const skyRamp = wheel.slice(0, 8).flatMap(hue => [
  ...[0.018, 0.07, 0.16, 0.32, 0.57, 0.9].map(t => gradient(t, [0x020419, hue])),
  gradient(0.47, [hue, 0xffffff]), gradient(0.92, [hue, 0xffffff]),
]);
colorTables("Aurora", 8, { SKY_INDEX: skyIndex, SKY_RAMP: skyRamp, GATE_RAMP: gateRamp });

const skySize = 233;
const sky = new Uint32Array(skySize * skySize);
for (let i = 0; i < sky.length; i++) {
  const u = (i % skySize + 0.5) / skySize - 0.5, v = (floor(i / skySize) + 0.5) / skySize - 0.5;
  const x = u - v * 0.35, y = v + u * 0.35;
  const fold = 0.094 * sin(9 * x + sin(13 * x)) + 0.026 * sin(29 * x + 2 * sin(8 * x));
  const d = y - fold + 0.12;
  const wisps = noise(x * 65, y * 3) + 0.56 * noise(x * 174, y * 9);
  const curtain = (0.36 + wisps) * (2.8 * bell(d * (d > 0 ? 46 : 9)) + 1.3 * bell(d * 81));
  const gas = noise(x * 8, y * 12) + 0.42 * noise(x * 32, y * 42);
  const cloud = gas * bell((y + fold * 0.7 - 0.19 + 0.08 * gas) * 11);
  const light = curtain + 3.6 * cloud + 0.5 * gas;
  const star = hash(i, 14);
  const level = star > 0.993 ? 3 + floor(5 * hash(i, 17)) : min(6, floor(light + hash(i, 12)));
  const phase = 0.91 * x + 1.8 * y + 0.22 * fold + 0.13 * gas + 0.08 * hash(i, 11);
  sky[i] = 0xff000000 | skyIndex[8 * floor(8 * fract(phase)) + level]!;
}
indexedBitmap("VoidSky", "VoidSky", skySize, sky, skyIndex);

function gate(u: number, v: number) {
  const x = (u - 0.5) * 248, y = (v - 0.5) * 248;
  const a = atan2(y, x);
  const sector = fract(a * 12 / tau + 0.5) - 0.5;
  const r = hypot(x, y) * cos(sector * tau / 12);
  const along = sector * 52, edge = 26 - abs(along);
  const joint = clamp((8 - edge) / 4);
  const inner = 86 - 6 * joint;
  const outer = 111 + 3 * joint;
  const aperture = r - inner, rim = outer - r;
  const rail = (d: number) => 1.5 * bell(d * 0.74) + 0.67 * bell(d * (d > 0 ? 0.55 : 0.24)) + 0.18 * bell(d * 0.11);
  const glow = rail(aperture) + rail(rim) * (0.85 - 0.48 * joint);
  if (min(aperture, rim) < 0) {
    return rgba(0.55 + glow, 0.72 + glow, 1, glow);
  }
  const sheen = 0.49 + 0.32 * cos(3 * a - 0.5) + 0.12 * sin(11 * a) + 0.08 * hash(u, v);
  const bevel = bell((aperture - 5) * 1.1) + bell((rim - 4) * 1.1);
  const plate = clamp((edge - 5) / 2) * clamp((abs(r - 99) - 5) / 2);
  const metal = sheen * (bevel + 0.35 * plate + 0.09);
  const arrow = along + 0.82 * abs(r - 99);
  const chevrons = (bell((arrow + 5) * 0.72) + bell((arrow - 2) * 0.72) + bell((arrow - 9) * 0.72))
    * clamp(6 - abs(r - 99));
  const seam = 0.78 * bell((edge - 4.5) * 1.3) + bell((edge - 11) * 1.2) * bell((r - 99) * 0.16);
  const lamp = bell(edge * 0.56) * (bell((r - 99) * 0.14) + bell((aperture - 6) * 0.42));
  const shine = glow + metal + 1.14 * chevrons + 0.68 * seam + 1.45 * lamp;
  return rgba(0.018 + shine, 0.045 + shine * 1.04, 0.14 + shine * 1.15);
}
sprite("Gate", 248, 248, gate);
sprite("FarGate", 62, 62, (u, v) => {
  let r = 0, g = 0, b = 0, alpha = 0;
  for (let y = 0; y < 4; y++) {
    for (let x = 0; x < 4; x++) {
      const c = gate(u + (x - 1.5) / 248, v + (y - 1.5) / 248);
      const a = c >>> 24;
      alpha += a;
      r += ((c >> 16) & 255) * a;
      g += ((c >> 8) & 255) * a;
      b += (c & 255) * a;
    }
  }
  if (!alpha) return 0;
  return rgba(r / (255 * alpha), g / (255 * alpha), b / (255 * alpha), alpha / (255 * 16));
});

sprite("Skimmer", 144, 96, (u, v) => {
  const x = abs(u * 2 - 1);
  const wing = v > 0.16 + x * 0.59 && v < 0.78 + 0.1 * x && x < 0.97;
  const body = x < min(0.26, v * 0.55) && v < 0.8;
  const pod = abs(x - 0.36) < 0.091 && v > 0.29 && v < 0.89;
  if (pod) {
    if (v > 0.78) { return rgba(0.47, 1, 1); }
    return x < 0.35 ? rgba(0.64, 0.7, 0.79) : rgba(0.36, 0.39, 0.59);
  }
  if (body) {
    if (v > 0.24 && v < 0.65 && x < (v - 0.2) * 0.39) { return rgba(0.05, 0.35 + x * 4, 0.69 + x * 3); }
    return x < 0.04 ? rgba(1, 0.38, 0.07) : rgba(1 - x * 2, 0.96 - x * 2, 0.95 - x * 0.8);
  }
  if (!wing) { return 0; }
  if (x > 0.76 || v < 0.23 + x * 0.59) { return rgba(1, 0.34, 0.08); }
  return v < 0.68 + x * 0.12 ? rgba(0.84, 0.89, 1) : rgba(0.18, 0.14, 0.38);
});
writeFileSync(dir + "/drawables.xml", ["<drawables>", ...sprites, "</drawables>", ""].join("\n"));
