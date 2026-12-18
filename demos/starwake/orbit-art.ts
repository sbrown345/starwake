import { writeFileSync } from "node:fs";
import { Canvas } from "../../tools/monkeyjump/src/gfx/canvas.ts";
import { Raster, ellipse, thickLine } from "../../tools/monkeyjump/src/gfx/raster.ts";
import { ditherTile } from "./colour.ts";

const { abs, cos, exp, floor, hypot, max, min, PI, round, sin, sqrt } = Math;
const directory = import.meta.dir + "/resources/drawables/";
const size = 272, centre = size / 2;
const pink = 0xff3492, aqua = 0x26ebff, gold = 0xffad41, ink = 0x080921;

function mix(a: number, b: number, amount: number) {
  const t = min(1, max(0, amount));
  const channel = (shift: number) => round(((a >> shift) & 255) * (1 - t) + ((b >> shift) & 255) * t);
  return channel(16) << 16 | channel(8) << 8 | channel(0);
}

function scene(seed: number) {
  const image = new Canvas(size, size);
  const raster = new Raster(image);
  function random() {
    seed = (Math.imul(1664525, seed) + 1013904223) >>> 0;
    return seed / 2 ** 32;
  }
  function pixels(shade: (x: number, y: number, color: number) => number) {
    for (let i = 0; i < image.px.length; i++) {
      image.px[i] = 0xff000000 | shade(i % size, floor(i / size), image.px[i]!);
    }
  }
  function dot(x: number, y: number, color: number, opacity = 1) {
    x = round(x);
    y = round(y);
    if (x >= 0 && y >= 0 && x < size && y < size) raster.plot(x, y, 0xff000000 | color, opacity);
  }
  function glow(x: number, y: number, radius: number, color: number, power = 1) {
    for (let v = -radius; v <= radius; v++) {
      for (let u = -radius; u <= radius; u++) {
        const d = hypot(u, v) / radius;
        if (d < 1) dot(x + u, y + v, color, power * (1 - d) ** 2);
      }
    }
  }
  function poly(color: number, ...points: number[]) {
    raster.fill([points], { color: 0xff000000 | color }, true);
  }
  function line(color: number, x: number, y: number, x2: number, y2: number, width = 1) {
    poly(color, ...thickLine(x, y, x2, y2, width));
  }
  return { image, random, pixels, dot, glow, poly, line };
}

function zenith() {
  const { image, random, pixels, dot, glow, poly, line } = scene(1082);
  const clouds = Array.from({ length: 256 * 256 }, random);
  function noise(x: number, y: number) {
    const u = floor(x), v = floor(y), t = x - u;
    const row = (j: number) => clouds[(j * 256 + u) & 65535]! * (1 - t) + clouds[(j * 256 + u + 1) & 65535]! * t;
    return row(v) * (1 - y + v) + row(v + 1) * (y - v);
  }
  pixels((x, y) => {
    const v = y + x * 0.49;
    const dust = noise(x / 37, v / 12) * 0.53 + noise(x / 12, v / 5) * 0.3 + noise(x / 4, v / 2) * 0.17;
    const band = exp(-(((v - 219 + 23 * sin(x / 61)) / 46) ** 2));
    const base = mix(0x050c32, 0x3a1a77, dust * 0.65 + (y / size) ** 2);
    const veil = mix(base, 0x9643de, (dust * 1.5 - 0.26) * band);
    const sky = mix(veil, 0xff7caf, (dust * 3 - 1.57) * band);
    return mix(sky, 0xff537d, (y - 202 + 20 * dust) / 94);
  });

  for (let i = 0; i < 1090; i++) {
    const x = floor(random() * size), y = floor(random() * size);
    dot(x, y, i % 5 ? 0xc3eaff : 0xffcfde, random() ** 3 * 0.91 + 0.08);
  }

  for (const [offset, hue, tilt] of [[51, 0x7846f9, 0.42], [0, 0x00f7ef, 0.65]] as const) {
    pixels((x, y, color) => {
      const u = x + (x - centre) * (201 - y) / 520;
      const hem = 216 + offset - u * 0.35 + 13 * sin(u / 32 + offset) + 6 * sin(u / 15 + offset / 5);
      const h = hem - y;
      const light = 0.58 + 0.26 * sin(u / 17) + 0.16 * sin(u / 6);
      const ray = 0.48 + 0.37 * noise(u / 2, 7) + 0.15 * noise(u, 9);
      const falloff = exp(-abs(h) / (h < 0 ? 4 : 17 + 48 * light));
      const ribbon = mix(hue, 0x3654ff, h / 47);
      const lit = mix(color, ribbon, falloff * ray * (tilt + light));
      return mix(lit, 0xaaffeb, light * exp(-abs(h) / 1.7) * (offset ? 0.12 : 0.92));
    });
  }

  function star(x: number, y: number, radius: number, color: number) {
    glow(x, y, radius * 3, color, 0.75);
    for (let j = 1; j <= radius; j++) {
      for (const k of [-j, j]) {
        dot(x + k, y, 0xffffff, 1 - j / (radius + 1));
        dot(x, y + k, 0xffffff, 1 - j / (radius + 1));
      }
    }
    dot(x, y, 0xffffff);
  }
  for (let i = 0; i < 32; i++) star(round(random() * size), round(random() * size), i % 4 ? 2 : 4, i % 3 ? 0x61cfff : 0xff78ee);
  for (const [x, y, length] of [[161, 97, 62], [192, 96, 33], [203, 84, 44], [32, 157, 27]] as const) {
    line(0xdcbcff, x, y, x + length, y - length * 0.48, 0.7);
    star(x, y, 2, 0xff90dc);
  }

  const cx = 67, cy = 95, radius = 32;
  glow(cx, cy, 71, 0x4565ff);
  glow(cx + 17, cy + 20, 47, 0xff4d86);
  function rings(start: number) {
    for (const [inner, outer, tint] of [[44, 46, 0xff94bd], [48, 55, 0xffdebe], [49, 51, 0xfffdeb], [59, 60, 0xff98e2]] as const) {
      const points: number[] = [];
      for (const r of [inner, outer]) {
        for (let i = 0; i <= 96; i++) {
          const angle = start + PI * (r === inner ? i : 96 - i) / 96;
          const u = r * cos(angle), v = r * sin(angle) / 4.8;
          points.push(cx + 0.94 * u + 0.342 * v, cy + 0.94 * v - 0.342 * u);
        }
      }
      poly(tint, ...points);
    }
  }
  rings(PI);
  pixels((x, y, sky) => {
    const dx = x - cx, dy = y - cy, d = hypot(dx, dy);
    const u = dx * 0.94 - dy * 0.342, v = dy * 0.94 + dx * 0.342;
    if (d > radius) return sky;
    const depth = sqrt(radius ** 2 - d ** 2);
    const sunlight = (dx * 0.59 + dy * 0.81 - depth * 1.3) / radius;
    const latitude = v + depth * 0.26 + noise(u / 10, v / 3) * 2;
    const bands = sin(latitude * 0.64) * 0.07 + sin(latitude * 1.6) * 0.05;
    const shadow = mix(0x161351, 0x9445dc, 0.59 + sunlight * 0.31 + bands);
    const dusk = mix(shadow, 0xff5c92, 0.52 + sunlight + bands);
    const day = mix(dusk, 0xffeda9, sunlight * 1.53 + bands);
    return mix(day, sunlight > 0 ? 0xfffee3 : 0x79caff, (d - radius + 1.9) / 1.75);
  });
  rings(0);
  star(96, 109, 5, 0xffdaa5);
  star(221, 119, 5, 0x65dfff);
  return image;
}

type Point = [x: number, y: number];

function nadir() {
  const { image, random, pixels, dot, glow, poly, line } = scene(7363);
  const block = 24, east = 0.93, north = 0.367;
  const river = (u: number) => -38 + 35 * sin(u / 45) - 8 * cos(u / 18);
  function project(u: number, v: number, scale = 1): Point {
    return [centre + (u * east + v * north) * scale, centre + (v * east - u * north) * scale];
  }
  function deck(color: number, u: number, v: number, w: number, h: number, scale = 1) {
    poly(color, ...project(u - w, v - h, scale), ...project(u + w, v - h, scale),
      ...project(u + w, v + h, scale), ...project(u - w, v + h, scale));
  }
  pixels((x, y) => {
    const u = (x - centre) * east - (y - centre) * north;
    const v = (y - centre) * east + (x - centre) * north;
    const d = abs(v - river(u));
    if (d < 11) {
      const ripple = random() ** 4 * 0.33;
      return mix(0x0b367e, 0x06eeef, ripple + (d / 11) ** 4 * 0.62);
    }
    if (d < 12) return 0x8affff;
    const street = min(abs(u - round(u / block) * block), abs(v - round(v / block) * block));
    const neon = mix(0xff2592, 0xff8d57, 0.5 + 0.5 * sin(u / 38 + v / 23));
    return mix(0x25165a, neon, exp(-street / 2.9) * (0.55 + random() * 0.38));
  });

  for (let i = -8; i < 8; i++) {
    for (let j = -8; j < 8; j++) {
      const u = (i + 0.5) * block, v = (j + 0.5) * block;
      for (let k = 0; k < 16; k++) {
        const a = u - 9 + k % 4 * 5.8, b = v - 9 + floor(k / 4) * 5.8;
        if (abs(b - river(a)) < 15) continue;
        deck(mix(0x120f3c, 0x483384, random()), a, b, 2.5, 2.5);
        deck(0x0a1039, a, b, 1.7, 1.7);
        dot(...project(a + 2, b), random() < 0.7 ? 0x77b8ff : 0xffc274, random());
      }
    }
  }

  function bridge(u: number, v: number) {
    const a = project(u, v - 21), b = project(u, v + 21);
    line(ink, ...a, ...b, 7);
    line(0x6351bd, ...a, ...b, 5);
    line(ink, ...a, ...b, 3.8);
    for (const side of [-1, 1]) {
      line(side > 0 ? pink : gold, ...project(u + side * 2.6, v - 21), ...project(u + side * 2.6, v + 21), 0.9);
      for (const end of [-13, 13]) {
        const post = project(u + side * 3, v + end);
        glow(...post, 5, 0xff413d);
        dot(...post, 0xffe8af);
      }
    }
  }
  for (let i = -6; i <= 6; i += 3) bridge(i * block, river(i * block));
  for (let i = 0; i < 1200; i++) {
    const avenue = (floor(random() * 15) - 7) * block;
    const d = random() * 360 - 180, lane = random() < 0.5 ? 0.9 : -0.9;
    const u = i % 2 ? avenue + lane : d, v = i % 2 ? d : avenue + lane;
    if (abs(v - river(u)) < 13 && !(i % 2 && avenue % (block * 3) === 0)) continue;
    const color = lane > 0 ? 0xffefaa : 0xff4874;
    const p = project(u, v);
    if (i % 7 === 0) glow(...p, 4, color, 0.7);
    line(color, ...p, ...project(u + (i % 2 ? 0 : 2.5), v + (i % 2 ? 2.5 : 0)), 0.88);
  }

  function tower(u: number, v: number, w: number, h: number, height: number, neon: number, crown?: "mast" | "pad" | "bolt") {
    const z = 1 + height;
    const roof = (a: number, b: number) => project(u + a, v + b, z);
    const a = u < 0 ? w : -w, b = v < 0 ? h : -h;
    function facade(horizontal: boolean) {
      const pane = (s: number, scale: number) => project(u + (horizontal ? a * s : a), v + (horizontal ? b : b * s), scale);
      const start = pane(1, 1), end = pane(-1, 1);
      const top = pane(1, z), far = pane(-1, z);
      poly(horizontal ? 0x391767 : 0x0b123b, ...start, ...end, ...far, ...top);
      const floors = floor(hypot(top[0] - start[0], top[1] - start[1]) / 2.7);
      for (let i = 1; i < floors; i++) {
        const scale = 1 + height * i / floors;
        line(ink, ...pane(-1, scale), ...pane(1, scale), 1.4);
        for (let j = -0.86; j < 0.9; j += 0.36) {
          if (random() < 0.43) continue;
          line(mix(0x533683, random() < 0.8 ? neon : gold, random()), ...pane(j, scale), ...pane(j + 0.21, scale), 0.9);
        }
      }
      line(mix(0x612997, neon, 0.7), ...start, ...top, crown ? 1.35 : 0.85);
      if (crown) line(neon, ...end, ...far, 1.35);
    }
    facade(true);
    facade(false);
    deck(ink, u, v, w, h, z);
    deck(mix(0x332b75, neon, 0.23), u, v, w - 0.8, h - 0.8, z);
    deck(0x161441, u, v, w - 1.7, h - 1.7, z);
    line(neon, ...roof(a, b), ...roof(-a, b));
    line(mix(ink, neon, 0.64), ...roof(a, b), ...roof(a, -b));
    if (crown === "bolt" || crown === "pad") {
      const [x, y] = roof(0, 0);
      const radius = min(w, h) * z * 0.77;
      poly(neon, ...ellipse(x, y, radius, radius));
      poly(ink, ...ellipse(x, y, radius - 1.3, radius - 1.3));
      glow(x, y, 14, neon, 0.42);
      if (crown === "bolt") {
        poly(gold, ...roof(2, -4), ...roof(-3, 0.6), ...roof(0, 0.6),
          ...roof(-2, 4), ...roof(3, -0.6), ...roof(0, -0.6));
      } else {
        for (const side of [-2, 2]) line(0xcffffe, ...roof(side, -2.6), ...roof(side, 2.6), 1.8);
        line(0xcffffe, ...roof(-2, 0), ...roof(2, 0), 1.8);
      }
    } else if (crown === "mast") {
      deck(ink, u, v, w * 0.68, h * 0.68, z + 0.04);
      deck(mix(0x362677, neon, 0.25), u, v, w * 0.58, h * 0.58, z + 0.04);
      deck(ink, u, v, w * 0.44, h * 0.44, z + 0.04);
      const tip = project(u, v, z + 0.16);
      line(ink, ...roof(0, 0), ...tip, 2);
      glow(...tip, 7, 0xff193e);
      dot(...tip, 0xffebc9);
    } else if (w > 6) {
      for (const offset of [-1.4, 1.4]) deck(0x56438a, u + offset, v, 0.81, h * 0.49, z);
    } else {
      deck(mix(0x56438a, neon, 0.32), u, v, w * 0.4, h * 0.5, z + 0.018);
      dot(...roof(a, b), 0xffdd96);
    }
  }
  for (let i = -6; i < 6; i++) {
    for (let j = -6; j < 6; j++) {
      const u = (i + 0.5) * block, v = (j + 0.5) * block;
      if (abs(v - river(u)) < 23 || random() < 0.17) continue;
      tower(u, v, 4 + random() * 4, 4 + random() * 4, 0.05 + random() * 0.18, random() > 0.5 ? pink : aqua);
    }
  }
  for (const u of [-94, -45, -36, 20, 43, 99]) {
    const wake = (x: number) => project(x, river(x) + 4 * sin(u));
    const bow = wake(u);
    line(0x54ccff, ...bow, ...wake(u + 9), 0.65);
    line(0xdfffff, ...bow, ...wake(u + 3), 1.3);
    glow(...bow, 4, aqua);
  }
  for (const [u, v] of [[-96, -24], [24, -96], [-48, 72], [96, 48], [72, -48], [0, 96]] as const) {
    const junction = project(u, v);
    glow(...junction, 26, 0xff4384, 0.7);
    glow(...junction, 8, 0xffb864);
    dot(...junction, 0xffffcf);
  }
  glow(133, 106, 136, 0xff387a, 0.52);
  glow(45, 108, 68, 0x0052ed, 0.42);
  glow(216, 145, 64, 0xff2a69, 0.5);
  for (const [u, v, w, h, height, neon, crown] of [
    [-60, -12, 9, 8, 0.58, aqua, "pad"], [36, -60, 8, 8, 0.53, pink, "mast"],
    [60, 18, 8, 9, 0.65, gold, "bolt"], [-27, -96, 7, 8, 0.32, gold, "mast"],
    [-60, 36, 9, 8, 0.62, pink, "mast"], [36, 60, 9, 8, 0.74, aqua, "mast"],
  ] as const) tower(u, v, w, h, height, neon, crown);
  return image;
}

const views = { Zenith: zenith(), Nadir: nadir() };
for (const [name, image] of Object.entries(views)) {
  ditherTile(image);
  writeFileSync(directory + name + ".png", image.toPNG());
}
writeFileSync(directory + "orbit.xml", ["<drawables>", ...Object.keys(views).map(name =>
  `    <bitmap id="${name}" filename="${name}.png" automaticPalette="false" packingFormat="png"/>`),
"</drawables>", ""].join("\n"));
