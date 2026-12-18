import { writeFileSync } from "node:fs";
import { encodePNG } from "../../tools/monkeyjump/src/gfx/canvas.ts";

const { abs, atan2, cos, exp, floor, hypot, max, min, PI, round, sin } = Math;
const ink = 0xff100924;

function sprite(name: string, shade: (x: number, y: number) => number) {
  const pixels = new Uint32Array(64 * 64);
  for (let i = 0; i < pixels.length; i++) {
    let a = 0, r = 0, g = 0, b = 0;
    for (let j = 0; j < 16; j++) {
      const x = i % 64 - 32 + (j % 4 + 0.5) / 4;
      const y = floor(i / 64) - 32 + (floor(j / 4) + 0.5) / 4;
      const pixel = shade(x, y), alpha = pixel >>> 24;
      a += alpha;
      r += alpha * ((pixel >> 16) & 255);
      g += alpha * ((pixel >> 8) & 255);
      b += alpha * (pixel & 255);
    }
    if (a) pixels[i] = round(a / 16) << 24 | round(r / a) << 16 | round(g / a) << 8 | round(b / a);
  }
  writeFileSync(import.meta.dir + "/resources/drawables/" + name + ".png", encodePNG(64, 64, pixels, true));
}

function tipDistance(u: number, v: number, slope: number) {
  if (u > 25 + v / slope) return hypot(u - 25, v);
  return (u + slope * v - 25) / hypot(1, slope);
}

function outline(distance: number, color: number) {
  if (distance < 3) return ink;
  return round(235 * exp(-0.16 * (distance - 3) ** 2)) << 24 | color;
}

sprite("Nova", (x, y) => {
  const u = max(abs(x), abs(y)), v = min(abs(x), abs(y));
  const edge = tipDistance(u, v, 2);
  if (edge > 0) return outline(edge, 0xffc717);
  if (edge > -1.3) return x + y < 0 ? 0xffffffe2 : 0xffffae0a;
  if (u + 3 * v < 10 || hypot(x - 5, y + 5) < 1.8) return 0xffffffff;
  if (abs(x) > abs(y)) return y < 0 ? 0xfffff67b : 0xffff9a04;
  if (y < 0) return x < 0 ? 0xffffffcd : 0xffffcf06;
  return x < 0 ? 0xffffdf11 : 0xfffa6500;
});

sprite("Thorn", (x, y) => {
  const r = hypot(x, y);
  const sector = PI / 4, angle = atan2(y, x);
  const a = angle - round(angle / sector) * sector;
  const u = r * cos(a), v = abs(r * sin(a));
  const edge = min(r - 18, tipDistance(u, v, 1.6));
  if (edge > 0) return outline(edge, 0xff1265);
  if (r > 15) {
    if (edge > -1 && x + y < 0) return 0xffffa5aa;
    return a < 0 ? 0xffff3148 : 0xffd40557;
  }
  const cross = max(abs(abs(x) - abs(y)) - 4, abs(x) + abs(y) - 14);
  if (cross < 0) return 0xffffffff;
  if (cross < 2.5) return 0xffff1238;
  return 0xff11051a;
});
