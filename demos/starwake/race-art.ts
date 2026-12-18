import { readFileSync, writeFileSync } from "node:fs";
import { Canvas, decodePNG } from "../../tools/monkeyjump/src/gfx/canvas.ts";
import { Raster, ellipse, thickLine } from "../../tools/monkeyjump/src/gfx/raster.ts";
import { skyline } from "./colour.ts";

const { abs, ceil, cos, floor, max, min, PI, round, sin, sqrt } = Math;
const scale = 4;
const directory = import.meta.dir + "/resources/drawables/";
const bitmaps: string[] = [];
const ink = 0x080921;

function mix(a: number, b: number, amount: number) {
  const t = min(1, max(0, amount));
  const channel = (shift: number) => round(((a >> shift) & 255) * (1 - t) + ((b >> shift) & 255) * t);
  return (channel(16) << 16) | (channel(8) << 8) | channel(0);
}

function art(width: number, height: number) {
  const canvas = new Canvas(width * scale, height * scale, true);
  const raster = new Raster(canvas);
  function poly(color: number, ...points: number[]) {
    raster.fill([points.map(n => n * scale)], { color: 0xff000000 | color });
  }
  function rect(color: number, x: number, y: number, w: number, h: number) {
    raster.fillRect(round(x * scale), round(y * scale), round(w * scale), round(h * scale), { color: 0xff000000 | color });
  }
  function line(color: number, x: number, y: number, x2: number, y2: number, w = 1) {
    poly(color, ...thickLine(x, y, x2, y2, w));
  }
  function glow(color: number, x: number, y: number, rx: number, ry: number, power = 1) {
    for (let v = max(0, floor((y - ry) * scale)); v < min(canvas.h, ceil((y + ry) * scale)); v++) {
      for (let u = max(0, floor((x - rx) * scale)); u < min(canvas.w, ceil((x + rx) * scale)); u++) {
        const d = ((u + 0.5) / scale - x) ** 2 / rx ** 2 + ((v + 0.5) / scale - y) ** 2 / ry ** 2;
        if (d < 1) raster.plot(u, v, 0xff000000 | color, power * (1 - sqrt(d)) ** 2);
      }
    }
  }
  function save(name: string) {
    const image = new Canvas(width, height, true);
    for (let i = 0; i < image.px.length; i++) {
      let a = 0, r = 0, g = 0, b = 0;
      for (let y = 0; y < scale; y++) {
        const row = (floor(i / width) * scale + y) * canvas.w + i % width * scale;
        for (let x = 0; x < scale; x++) {
          const c = canvas.px[row + x]!, alpha = c >>> 24;
          a += alpha;
          r += alpha * ((c >> 16) & 255);
          g += alpha * ((c >> 8) & 255);
          b += alpha * (c & 255);
        }
      }
      if (a) image.px[i] = round(a / scale ** 2) << 24 | round(r / a) << 16 | round(g / a) << 8 | round(b / a);
    }
    const result = name === "Metro" ? skyline(image, decodePNG(readFileSync(directory + "Nadir.png"))) : image;
    writeFileSync(directory + name + ".png", result.toPNG());
    bitmaps.push(name);
  }
  return { canvas, poly, rect, line, glow, save };
}

function metro() {
  const { canvas, rect, poly, line, glow, save } = art(604, 280);
  let seed = 1082;
  function random() {
    seed = (Math.imul(1664525, seed) + 1013904223) >>> 0;
    return seed / 2 ** 32;
  }
  const sky = [
    [0, 0x090d36], [31, 0x221457], [57, 0x63319b], [82, 0xd44694], [107, 0xff675f],
    [136, 0xffae56], [152, 0xffed9b], [178, 0xff5584], [222, 0x541a85], [280, 0x190c4b],
  ] as const;
  for (let i = 1; i < sky.length; i++) {
    const [top, a] = sky[i - 1]!, [bottom, b] = sky[i]!;
    for (let y = top; y < bottom; y++) rect(mix(a, b, (y - top) / (bottom - top)), 0, y, 604, 1);
  }
  for (let i = 0; i < 220; i++) {
    const x = floor(random()*604), y = floor(random()*84);
    const color = mix(0x7a73cc, 0xffffed, random());
    rect(color, x, y, random()+0.5, 1);
    if (i % 13 === 0) {
      glow(0x80cfff, x, y, 7, 7, 0.6);
      rect(0xffffff, x-2, y, 5, 0.75);
      rect(0xffffff, x, y-2, 0.75, 5);
    }
  }
  for (const [x, y] of [[162, 43], [375, 59], [388, 47], [520, 26]] as const) {
    poly(0xd6bbfa, x,y, x+43,y-16, x+2,y);
    rect(0xffffff, x, y, 2, 1);
    glow(0xffbbff, x, y, 5, 5);
  }
  glow(0x507aff, 214, 60, 48, 48, 0.45);
  poly(0xffd2c7, ...ellipse(214, 60, 18, 18));
  poly(0x7985df, ...ellipse(213.5, 59.5, 17.6, 17.6));
  poly(0x573298, ...ellipse(212, 58, 16, 16));
  glow(0xba5cc8, 224, 72, 25, 19, 0.7);
  for (const r of [30, 34]) {
    for (let i = -4; i < 36; i++) {
      const angle = i * PI / 32, next = angle + PI / 32;
      const x = r*cos(angle), end = r*cos(next);
      line(0xffb6d5, 214+x, 60+4*sin(angle)-x*0.32, 214+end, 60+4*sin(next)-end*0.32, r === 30 ? 1.5 : 0.5);
    }
  }
  glow(0xffcb64, 326, 122, 198, 99);
  glow(0xff9f61, 326, 113, 90, 76, 0.5);
  for (let y = -49; y < 49; y += 1/scale) {
    const w = sqrt(49 ** 2 - y ** 2);
    const color = y < 0 ? mix(0xffffeb, 0xffea55, (y+29)/29) : mix(0xffea55, 0xff6548, y/40);
    const gap = y > -21 && (y+21) % 8 < 1 + (y+21) / 13;
    rect(gap ? mix(0xff8b57, 0xf94155, (y+21)/48) : color, 326-w, 114+y, 2*w, 1/scale);
  }
  for (let i = 0; i < 53; i++) {
    const x = random() * 620 - 30, y = 72 + random() * 61;
    if (abs(x - 326) < 62 || y < 81 && abs(x - 214) < 34) continue;
    const w = 14 + random() * 63, h = random() * 2.5;
    const color = mix(0xeb559d, 0xffca64, (y-76)/53);
    poly(color, x-w,y, x-w*0.3,y-1, x,y-h, x+w,y+1, x,y+1);
    rect(mix(color, 0xffefbc, 0.33), x-w*0.6, y+2, w*0.65, 0.5);
  }

  for (let y = 0; y < 120 * scale; y++) {
    const t = y / (120 * scale);
    const atmosphere = t * t * (3 - 2 * t);
    for (let x = 0; x < canvas.w; x++) {
      const i = y * canvas.w + x;
      const c = canvas.px[i]!;
      const alpha = max(atmosphere, ((c >> 16) & 255) / 255, ((c >> 8) & 255) / 255);
      canvas.px[i] = (round(255 * alpha) << 24) | (c & 0xffffff);
    }
  }

  for (let layer = 0; layer < 3; layer++) {
    const tint = [0xe25b76, 0x992e7e, 0x4e2075][layer]!;
    for (let x = -4; x < 604;) {
      const w = 3 + floor(random() * (5 + 4*layer));
      const depth = min(1, abs(x-303) / 148);
      const y = floor(146 + layer*13 - (10 + depth*43) * random());
      const color = mix(tint, 0xff9648, max(0, 1 - abs(320-x) / 164) * 0.68);
      rect(color, x, y, w, 280-y);
      rect(color, x+w/4, y-4, w/2, 5);
      if (random() > 0.5) rect(color, x+w/2, y-random()*20, 0.75, 22);
      rect(mix(color, 0xffba63, 0.25), x < 310 ? x+w-1 : x, y, 1, 280-y);
      for (let j = y+2; j < 185; j += 4) {
        if (random() < 0.4) rect(0xffb77e, x+1, j, 1+random()*(w-2), 0.75);
      }
      x += w - 1;
    }
  }
  glow(0xffad58, 319, 143, 90, 29, 0.8);
  glow(0xd23792, 303, 192, 127, 56);
  glow(0x251456, 304, 255, 156, 85);
  for (const side of [-1, 1]) {
    const x = (d: number) => 302 + side * d;
    for (let layer = 0; layer < 3; layer++) {
      const shade = [0x602066, 0x391c59, 0x201944][layer]!;
      const face = [0xae467e, 0x713a7a, 0x49336e][layer]!;
      const roof = [0xf5838a, 0xb26290, 0x6762a1][layer]!;
      for (let d = 15 + layer*21; d < 310;) {
        const w = 7 + random() * 15 + layer*6;
        const y = 164 + layer*26 - random() * (20 + min(d, 160)*0.42);
        const corner = d + w * 0.4;
        const farScale = d / corner;
        const high = 158 + (y - 158) * farScale;
        poly(shade, x(corner),y, x(d+w),y, x(d+w),280, x(corner),280);
        poly(face, x(d),high, x(corner),y, x(corner),280, x(d),280);
        if (y > 158) poly(roof, x(d),high, x((d+w)*farScale),high, x(d+w),y, x(corner),y);
        line(0xffad88, x(d),high, x(corner),y, 0.9);
        if (random() > 0.62) {
          line(shade, x(corner+3), y, x(corner+3), y-10, 1);
          rect(0xff5968, x(corner+3)-1, y-11, 2, 2);
        }
        for (let v = y+4; v < 280; v += 5) {
          if (random() < 0.26) {
            const light = random() > 0.4 ? 0x7194d1 : 0xd8808e;
            line(light, x(corner+1), v, x(d+w-2), v, 1);
          }
        }
        d += w - 1;
      }
    }
    for (const y of [206, 238]) {
      const end = y + (y-158)*1.25;
      poly(ink, x(28),y, x(308),end, x(308),end+20, x(28),y+4);
      line(0x6696f8, x(28),y, x(308),end, 1.5);
      line(0xff7094, x(28),y+3, x(308),end+11, 1.0);
    }
  }
  for (let y = 218 * scale; y < canvas.h; y++) {
    const depth = (canvas.h - y) / (62 * scale);
    const alpha = round(255 * depth * depth * (3 - 2 * depth)) << 24;
    for (let i = y * canvas.w; i < (y + 1) * canvas.w; i++) {
      canvas.px[i] = alpha | (canvas.px[i]! & 0xffffff);
    }
  }
  save("Metro");
}

metro();
for (const [name, face, panel, light, bay, windows] of [
  ["TowerA", 0x101638, 0x243567, 0x78eaff,  6, [8, 12, 32, 56, 60, 88, 108]],
  ["TowerB", 0x20143e, 0x48235d, 0xff829f, 10, [8, 24, 28, 52, 76, 96, 100]],
  ["TowerC", 0x181637, 0x373064, 0xffb387,  4, [12, 36, 40, 60, 84, 88, 112]],
  ["TowerD", 0x101c42, 0x224171, 0x6ed5ff,  8, [8, 12, 36, 56, 80, 104, 108]],
] as const) {
  const { rect, save } = art(32, 128);
  rect(face, 0, 0, 32, 128);
  rect(panel, 0, 0, bay, 128);
  rect(panel, 26, 0, 2, 128);
  rect(light, 0, 0, 26, 1);
  for (const [i, y] of windows.entries()) {
    rect(mix(face, light, i % 3 === 0 ? 0.85 : 0.35), bay+1, y, 16-bay, 1);
    rect(mix(face, light, i % 3 === 1 ? 0.7 : 0.2), 18, y, 7, 1);
  }
  save(name);
}
for (const [i, ratio] of [0.68, 0.76, 0.84, 0.92].entries()) {
  const { poly, save } = art(32, 128);
  const bottom = (x: number) => 128 * (1 - (1 - ratio) * x / 32);
  function panel(color: number, left: number, right: number) {
    poly(color, left, 0, right, 0, right, bottom(right), left, bottom(left));
  }
  panel(0x302c64, 0, 32);
  for (const x of [6, 14, 22]) panel(0x1b2050, x, x+2);
  panel(0x424783, 24, 32);
  for (const row of [8, 12, 24, 44, 48, 72, 92, 96, 108]) {
    const top = row - 0.5, base = row + 0.5;
    poly(row % 8 ? 0x555a99 : 0x968ed2, 0, top, 32, top * ratio, 32, base * ratio, 0, base);
  }
  poly(0xd5a6da, 0, 0, 32, 0, 32, ratio, 0, 1);
  save("TowerSide" + i);
}
writeFileSync(directory + "race.xml", ["<drawables>", ...bitmaps.map(name =>
  `    <bitmap id="${name}" filename="${name}.png" automaticPalette="false" packingFormat="png"/>`),
"</drawables>", ""].join("\n"));
