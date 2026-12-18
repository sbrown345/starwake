import { writeFileSync } from "node:fs";
import { encodePNG } from "../../tools/monkeyjump/src/gfx/canvas.ts";

const { abs, atan2, exp, floor, hypot, max, min, PI, round, sin } = Math;
const dir = import.meta.dir + "/resources/drawables/";

function rgb(r: number, g: number, b: number) {
  const byte = (value: number) => min(255, max(0, round(value)));
  return (byte(r) << 16) | (byte(g) << 8) | byte(b);
}

function ramp(x: number, v: number, metal: number) {
  if (v < 0.038) return 0xffffef;
  if (v < 0.076) return 0xffb500;
  const stripe = v - x * 0.49;
  const d = min(abs(stripe - 0.235), abs(stripe - 0.562));
  const edge = max(d - 0.093, x - 0.694);
  if (edge < -0.052) return 0xfffff6;
  if (edge < 0) return rgb(255, 202 - 960 * edge, 5 - 640 * edge);
  if (edge < 0.018) return 0xff7400;
  if (x > 0.732 && x < 0.76 && (v * 7) % 1 < 0.54) return 0xffc221;
  const light = exp(-edge * 24) + exp((x - 0.82) * 18) + exp((0.076 - v) * 21);
  return rgb(17 + metal + 189 * light, 20 + metal + 68 * light, 41 + metal);
}

function landing(x: number, v: number, metal: number) {
  const rail = abs(x - 0.25);
  if (rail < 0.022) return 0xf2ffff;
  if (x < 0.25) {
    const arrow = (v * 3 + 0.85 - x * 1.52) % 1;
    if (arrow < 0.31 && x < 0.185) return 0xf7ffff;
    const glow = exp(-rail * 17);
    return rgb(6 + 30 * glow, 153 + 172 * glow, 139 + 97 * glow);
  }
  const wing = abs(v - 0.53) - (x - 0.33) * 0.64;
  if (x > 0.33 && x < 0.675 && abs(wing) < 0.061) return rgb(605 - 880 * x, 255, 220);
  if (x > 0.72 && x < 0.758 && (v * 7) % 1 < 0.54) return 0x71fff3;
  const light = exp(-rail * 11) + exp((x - 0.82) * 20) + 0.53 * exp(-abs(wing) * 12);
  return rgb(7 + metal, 40 + metal + 163 * light, 58 + metal + 109 * light);
}

function road(x: number, v: number, launch: boolean) {
  if (x > 0.981 || (x > 0.84 && x < 0.867)) return 0x0e1027;
  if (x > 0.95) return 0xffffff;
  if (x > 0.916 || (x > 0.815 && x < 0.84)) return launch ? 0xffb400 : 0x00ffce;
  if (x > 0.84) {
    if ((v * 6 + x * 6) % 1 > 0.48) return launch ? 0xffed57 : 0xa3fff9;
    return launch ? 0x982112 : 0x006881;
  }
  const metal = 8 + sin(x * 218) * 4 + ((x * 8) % 1 < 0.09 ? -10 : 0);
  return launch ? ramp(x, v, metal) : landing(x, v, metal);
}

function gate(u: number, v: number) {
  const x = 2 * u - 1, y = 2 * v - 1;
  const r = hypot(x, y);
  const turn = (atan2(y, x) * 2 / PI + 2.5) % 1;
  const tick = abs(turn - 0.5);
  if (r > 0.925) {
    if (tick < 0.062 && r < 0.993) return 0xffb711;
    if (r < 0.95) return 0;
    if (turn > 0.11 && turn < 0.395 && r < 0.95 + 0.12 * turn) return 0x5dfbff;
    if (turn > 0.6 && turn < 0.8 && r < 0.978) return 0xffde40;
    return 0;
  }
  if (tick < 0.064 && r > 0.572 + 2.9 * tick) {
    if (r < 0.622 + 2.9 * tick) return 0xfffcee;
    if (r < 0.85) return 0xffb206;
  }
  if (r < 0.69) return 0;
  if (r < 0.718) return 0x00eafe;
  if (r < 0.773) return 0xfaffff;
  if (r < 0.814) return 0x11faff;
  if (tick < 0.091) return r > 0.87 ? 0xffde2b : 0x6d3215;
  if (r > 0.898) return 0x41eaff;
  if ((turn * 24) % 1 < 0.48 && r > 0.849) return 0x9bffff;
  const glow = exp((0.814 - r) * 30);
  return rgb(10, 34 + 166 * glow, 71 + 181 * glow);
}

function repairGate(u: number, v: number) {
  const x = abs(u*2-1), y = abs(v*2-1);
  const r = hypot(x, y);
  const dx = min(x,y), dy = abs(max(x,y)-0.76);
  if (max(dx,dy) < 0.17 && min(dx,dy) < 0.066) return 0xffffff;
  if (max(dx,dy) < 0.207) {
    if (max(dx,dy) >= 0.176) return 0x7dffc8;
    return dy < 0.153 ? 0x009a61 : 0x006749;
  }
  if (r < 0.67 || r > 0.951) return 0;
  if (r < 0.696 || r >= 0.932) return 0x89ffbc;
  if (r < 0.75) return 0x09ff81;
  if (r < 0.80) return 0xeefff1;
  if (r < 0.86) return 0x00dd76;
  return (atan2(y,x)*32/PI)%1 < 0.5 ? 0x046444 : 0x00b464;
}

function bitmap(id: string, w: number, h: number, pixel: (u: number, v: number) => number) {
  const data = new Uint32Array(w * h);
  for (let i = 0; i < data.length; i++) {
    const x = i % w, y = floor(i / w);
    if (!pixel((x + 0.5) / w, (y + 0.5) / h)) continue;
    let r = 0, g = 0, b = 0, count = 0;
    for (let dy = 0.125; dy < 1; dy += 0.25) {
      for (let dx = 0.125; dx < 1; dx += 0.25) {
        const color = pixel((x + dx) / w, (y + dy) / h);
        if (!color) continue;
        r += color >> 16;
        g += (color >> 8) & 255;
        b += color & 255;
        count++;
      }
    }
    if (count) data[i] = (round(255 * count / 16) << 24) | rgb(r / count, g / count, b / count);
  }
  writeFileSync(dir + id + ".png", encodePNG(w, h, data, true));
  return `    <bitmap id="${id}" filename="${id}.png" automaticPalette="false" packingFormat="png"/>`;
}

function deck(id: string, launch: boolean, ratio = 0.5, narrow = false) {
  const size = ratio === 0.5 ? 192 : 176 - 128 * ratio;
  const width = narrow ? size * .75 : size;
  const height = ratio === 0.5 ? 80 : (size - 32) / 2;
  return bitmap(id, width, narrow ? height * .75 : height, (u, v) => {
    const along = (1 - v) * ratio / (ratio + (1 - ratio) * v);
    const span = narrow ? .56 + .44 * along : 1;
    const x = abs(2 * u - 1) / ((ratio + (1 - ratio) * v) * span);
    return x > 1 ? 0 : road(x, ratio === 0.5 ? v : (1 - along) / (1 + along), launch);
  });
}

writeFileSync(dir + "jumps.xml", [
  "<drawables>",
  deck("JumpRamp", true),
  deck("JumpLand", false),
  ...[0.625, 0.75, 0.875].flatMap((ratio, i) =>
    [deck("JumpRamp" + i, true, ratio), deck("JumpLand" + i, false, ratio)]),
  ...[0.5, 0.625, 0.75, 0.875].map((ratio, i) => deck("Precision" + i, false, ratio, true)),
  bitmap("AirGate", 112, 112, gate),
  bitmap("RepairGate", 72, 72, repairGate),
  "</drawables>", "",
].join("\n"));
