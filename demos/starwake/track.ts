import { readFileSync, writeFileSync } from "node:fs";
import { decodePNG, encodePNG } from "../../tools/monkeyjump/src/gfx/canvas.ts";

const { floor, min, max, abs, sin, exp, hypot, atan2 } = Math;
const dir = import.meta.dir + "/resources/drawables/";
const ids: string[] = [];
function art(name: string, w: number, h: number, pixel: (u: number, v: number) => number) {
  const data = new Uint32Array(w * h);
  for (let i = 0; i < data.length; i++) data[i] = pixel(((i % w) + 0.5) / w, (floor(i / w) + 0.5) / h);
  writeFileSync(dir + name + ".png", encodePNG(w, h, data, true));
  ids.push(name);
}
function rgba(r: number, g: number, b: number, a = 1) {
  const byte = (v: number) => min(255, max(0, Math.round(v)));
  return (byte(a * 255) << 24) | (byte(r) << 16) | (byte(g) << 8) | byte(b);
}

function deck(u: number, v: number, bright: boolean) {
  const x = abs(2 * u - 1) / (0.75 + 0.25 * v);
  if (x > 1) return 0;
  if (x > 0.98) return 0xff101232;
  if (x > 0.949) return bright ? 0xfffff5b2 : 0xffff2362;
  if (x > 0.92) return 0xff451843;
  if (x > 0.86) return (v * 8 + x * 9) % 2 < 0.75 ? 0xffb5efff : 0xff175692;
  if (x > 0.835) return 0xff0b102c;
  if (x > 0.818) return 0xff81ffff;
  const light = exp(-abs(x - 0.816) * 18);
  const groove = (x * 7) % 1;
  const panel = groove > 0.93 ? -15 : groove < 0.075 ? 9 : 0;
  const seam = v < 0.05 ? -13 : v < 0.095 ? 9 : 0;
  const shine = 23 * exp(-((x - 0.46) ** 2) * 26) + 8 * sin(x * 344) + 5 * sin(79 * x + v * 2);
  const L = panel + seam + shine + (bright ? 3 : 0);
  if (abs(x - 0.28) < 0.011 && v < 0.65) return 0xff94b0e7;
  if (abs(x - 0.71) < 0.008) return 0xff388bc8;
  return rgba(29 + L, 36 + L + 106 * light, 67 + L + 128 * light);
}
art("Deck", 208, 48, (u, v) => deck(u, v, false));
art("LitDeck", 208, 48, (u, v) => deck(u, v, true));
function pair(u: number, v: number, bright: boolean) {
  if (v < 3/7) return deck((u-0.5)/0.75 + 0.5, v * 7/3, !bright);
  return deck(u, (v * 7 - 3)/4, bright);
}
art("Pair", 126, 32, (u, v) => pair(u, v, false));
art("LitPair", 126, 32, (u, v) => pair(u, v, true));
art("GridRoad", 196, 56, (u, v) => {
  let a = 0, r = 0, g = 0, b = 0;
  for (let i = -1.5; i <= 1.5; i++) for (let j = -1.5; j <= 1.5; j++) {
    const p = 0.5625 ** 3 + (1 - 0.5625 ** 3) * (v + i / (4 * 56));
    const block = p > 0.5625 ? 1 : p > 0.5625 ** 2 ? 0.5625 : 0.5625 ** 2;
    const color = pair(0.5 + (u + j / (4 * 196) - 0.5) / block, (p / block - 0.5625) / 0.4375, false);
    if (!color) continue;
    a++;
    r += color >> 16 & 255;
    g += color >> 8 & 255;
    b += color & 255;
  }
  return a ? rgba(r / a, g / a, b / a, a / 16) : 0;
});
for (let step = 0; step < 4; step++) {
  for (const front of [true, false]) {
    art((front ? "FarTri" : "NearTri") + step, 128, 32, (u, v) => {
      if (front ? u + v > 1.022 : u + v < 0.978) return 0;
      const offset = front ? -0.5625 + 1.125*u - 0.4375*v : 2*u - 1.4375 + 0.4375*v;
      const x = abs(offset) / (0.5625 + 0.4375*v);
      const z = (2 * Math.log(1 + v * 7/9) / Math.log(16/9) + 1 - step / 4) % 1;
      if (x > 0.971) return 0xfffdffff;
      if (x > 0.944) return 0xffff1175;
      if (x > 0.895) return (z + x*7) % 1 < 0.52 ? 0xffffc437 : 0xff611141;
      if (x > 0.856) return 0xff46feff;
      return deck(0.5 + x * (0.75 + 0.25*z) * 0.5, z, false);
    });
  }
}
for (const [i, ratio] of [0.68, 0.76, 0.84, 0.92].entries()) {
  art("Roof" + i, 32, 16, (u, v) => {
    const x = u / (ratio + (1 - ratio) * v);
    if (x > 1) return 0;
    if (v < 0.07 || x < 0.04) return 0xffffc78f;
    if (v > 0.92 || x > 0.95) return 0xff825284;
    if (x > 0.25 && x < 0.78 && v > 0.2 && v < 0.8) return 0xff684977;
    return rgba(213 - 77 * v, 112 - 25 * v, 132 + 9 * v);
  });
}
for (const entering of [true, false]) {
  art(entering ? "BowlIn" : "BowlOut", 160, 64, (u, v) => {
    const x = abs(2*u - 1);
    const width = 0.5625 + 0.4375*v;
    const lift = min(1, x / width) ** 2;
    const t = entering ? (v - 0.34 + 0.34*lift)/(0.66 + 0.34*lift) : v/(1 - 0.32*lift);
    if (t < 0 || t > 1) return 0;
    const span = 0.5625 + 0.4375*t;
    const depth = entering ? 1-t : t;
    const k = x / span;
    if (k > 1) return 0;
    const beam = exp(-abs(k-0.83)*18);
    const fade = 1 - max(0, depth-0.52)*2.06;
    const stripe = (depth*5 + k*0.75) % 1;
    if (k > 0.957) return rgba(255, 56, 96, fade);
    if (k > 0.86 && stripe < 0.48) return rgba(255, 175, 49, fade);
    if (k > 0.805 && k < 0.84) return rgba(132, 255, 255, fade);
    if (abs(k-0.28) < 0.012 && depth < 0.62) return rgba(210, 234, 255, fade);
    if (depth < 0.049 || depth > 0.105 && depth < 0.139) return rgba(255, 188, 58, fade);
    const line = (k*6) % 1 < 0.056 || depth * 4 % 1 < 0.054;
    const metal = line ? 11 : 27 + 18*k + 18*depth;
    return rgba(metal, metal + 10 + 103*beam, metal + 46 + 125*beam, fade);
  });
}
function cylinder(u: number, v: number, open: boolean) {
  const x = u*2-1, y = v*2-1;
  const angle = atan2(x, y)*8/Math.PI;
  const sector = Math.round(angle);
  const edge = abs(angle-sector);
  const d = hypot(x,y) * Math.cos((angle-sector)*Math.PI/8) * (open ? 64/42 : 1);
  if (open ? d < 0.953 : d > 0.981) return 0;
  const cross = abs(d-0.964);
  const shine = exp(-cross*24);
  const seam = exp((edge-0.5)*33);
  const groove = abs(edge-0.37);
  const rail = ((sector & 3) === 0 ? 62 : 16) * exp(-groove*55);
  const pipe = (sector & 1) === 1 ? 6 : 0;
  const bolt = cross < 0.083 && edge < 0.062 ? 64 : 0;
  const l = 16 + pipe + 49*shine + 36*seam + rail + bolt;
  if (cross < (open ? 0.019 : 0.013)) return rgba(255,255,255);
  if (cross < 0.039 && edge < 0.058) return rgba(157,208,255);
  const shade = open ? 1 : min(1, d*d*1.9);
  return rgba(l*shade, (l+6+rail/3)*shade, 30+(l+34+seam*40)*shade);
}
art("Cylinder", 160, 160, (u, v) => cylinder(u, v, false));
const sleeveSize = 88;
art("Sleeve", sleeveSize, sleeveSize, (u, v) => {
  let r = 0, g = 0, b = 0, count = 0;
  for (let i = -3; i <= 3; i += 2) {
    for (let j = -3; j <= 3; j += 2) {
      const p = cylinder(u + i/(8*sleeveSize), v + j/(8*sleeveSize), true);
      if (!p) continue;
      r += (p >> 16) & 255;
      g += (p >> 8) & 255;
      b += p & 255;
      count++;
    }
  }
  return count ? rgba(r/count, g/count, b/count, count/16) : 0;
});
function bore(u: number, v: number) {
  const x = u * 2 - 1, y = v * 2 - 1;
  const r = hypot(x, y);
  const a = Math.atan2(x, -y) * 16 / Math.PI;
  const panel = Math.round(a);
  const s = abs(a - panel);
  const d = r * Math.cos((a - panel) * Math.PI / 16);
  if (r > 1 || r < 0.38) return 0;
  const strut = s > 0.421;
  const key = abs(panel) % 4;
  const flare = exp(-abs(d - 0.955) * 38);
  let metal = (strut ? 14 : 23) + 25 * d + 6 * sin(d * 278);
  if (s > 0.47 || s < 0.023) metal *= 0.33;
  if (s > 0.39 && s < 0.41) metal += 48;
  if (d > 0.9) metal = d < 0.925 ? 20 : 56;
  if (d > 0.976) metal = 7;
  if (d > 0.985 || d > 0.895 && d < 0.906) metal = 134;
  const rim = (d > 0.94 && d < 0.96 && s < 0.43) || (d > 0.965 && d < 0.97);
  const conduit = (key === 1 || key === 3) && s < 0.145 && d < 0.89;
  const slots = key === 2 && s < 0.31 && d < 0.89 && d > 0.59 && (d * 21 + s * 1.45) % 1 < 0.4;
  if (key === 0 && d < 0.875 && s < 0.33) metal *= 0.4;
  if (key === 0 && d > 0.84 && d < 0.865 && s < 0.305) metal += 70;
  const light = (rim || slots || conduit ? 255 : metal) + 84 * flare + (conduit ? 0 : 22 * exp(-s * 9));
  const l = light * min(1, d * 2);
  return min(255, l);
}
function wall(u: number, v: number, size: number) {
  let sum = 0, count = 0;
  for (let i = -1; i <= 1; i++) {
    for (let j = -1; j <= 1; j++) {
      const sample = bore(u + i / (3*size), v + j / (3*size));
      if (sample > 0) { sum += sample; count++; }
    }
  }
  if (!count) return 0;
  const l = max(16, sum / count);
  return rgba(l, l, l + 17, count / 9);
}
art("Bore", 256, 256, (u, v) => wall(u, v, 256));
function portal(x: number, y: number) {
  const face = Math.round(atan2(x, -y) * 6 / Math.PI);
  const angle = face * Math.PI / 6;
  const nx = sin(angle), ny = -Math.cos(angle);
  const depth = x * nx + y * ny;
  const side = abs(y * nx - x * ny);
  const tower = face % 3 === 0;
  const edge = tower ? min(125, 142 - side) : min(118, 140 - side);
  if (depth < 91 || depth > max(111, edge)) return 0;

  const joint = depth * Math.tan(Math.PI / 12) - side;
  const lamp = max(abs(depth - 96) - 2.2, side + abs(depth - 96) - 23);
  if (lamp < 0) return 0xffefffff;
  if (lamp < 1.5) return 0xff31ffff;
  if (depth < 101) {
    const glow = exp(-0.55 * (lamp - 1.5));
    return rgba(7, 43 + 174 * glow, 93 + 174 * glow);
  }
  const bevel = min(edge - depth, joint - 2, depth - 101);
  if (joint < 1.5 && depth < 110) return depth < 106 ? 0xff446b9f : 0xff192748;
  if (bevel < 1.5) return 0xff080d24;
  if (bevel < 3) return depth > 109 ? 0xffbdeaff : 0xff23649d;
  if (tower) {
    const chevron = depth - 0.45 * side;
    if (side < 17 && chevron > 103 && chevron < 118) {
      const stripe = (chevron - 103) % 8;
      if (stripe < 5.5) return rgba(255, 118 + stripe * 24, 19 + stripe * 10);
      return 0xff311933;
    }
    if (side > 19 && side < 22 && depth < 115) return 0xff93ffff;
  } else {
    const vent = side + (depth - 105) * 0.55;
    if (vent < 17 && depth > 105 && depth < 113) {
      if (vent % 5 < 2) return 0xff356496;
      return 0xff090f2b;
    }
    if (side > 18 && side < 22 && depth < 111) return 0xffffad28;
  }
  const steel = 21 - 21 * ny + 34 * exp(-bevel + 3) + (depth > edge - 6 ? 47 : 0);
  return rgba(steel, steel + 18, steel + 52);
}
function portalTexture(name: string, size: number, distant: boolean) {
  const step = 256 / (size * 3);
  art(name, size, size, (u, v) => {
    let r = 0, g = 0, b = 0, count = 0;
    for (let i = -1; i <= 1; i++) {
      for (let j = -1; j <= 1; j++) {
        const x = abs(u * 256 - 128 + i * step), y = v * 256 - 128 + j * step;
        let color = portal(x, y);
        if (distant && !color && hypot(x, y) < 96) {
          const light = bore(0.5 + x / 200, 0.5 + y / 200);
          color = rgba(9 + light * 0.24, 12 + light * 0.55, 39 + light);
        }
        if (!color) continue;
        r += (color >> 16) & 255;
        g += (color >> 8) & 255;
        b += color & 255;
        count++;
      }
    }
    return count ? rgba(r / count, g / count, b / count, count / 9) : 0;
  });
}
portalTexture("Portal", 192, false);
portalTexture("FarPortal", 64, true);
art("FarBore", 96, 96, (u, v) => wall(u, v, 96));
art("EndBore", 64, 64, (u, v) => {
  const r = hypot(u * 2 - 1, v * 2 - 1);
  if (r > 0.87) return wall(u, v, 64);
  const glow = exp(-abs(r - 0.81) * 24);
  const light = 10 + 60 * r * r + glow * 74;
  return rgba(light, light, light + 24);
});
function tunnelDeck(u: number, v: number) {
  const x = abs(2*u-1)/(0.75+0.25*v);
  if (x > 0.83) return deck(u, v, false);
  const groove = (x * 7) % 1;
  const seam = groove > 0.936 || v < 0.045;
  const lit = (abs(x-0.28) < 0.011 && v < 0.65) || abs(x-0.71) < 0.01;
  const gleam = exp(-abs(x-0.81)*11) + 0.38*exp(-abs(x-0.51)*23);
  const ripple = sin(77*v + 21*x) + sin(x*351) + sin(x*216-v*42);
  const reflection = (126 + 17*ripple + 32*sin(v*6.28)) * gleam;
  const shade = lit ? 211 : 46 + reflection + ripple*3 - (seam ? 17 : 0);
  return rgba(shade, shade+6, shade+31);
}
art("TunnelDeck", 208, 48, tunnelDeck);
art("TunnelPair", 126, 32, (u, v) => v < 3/7
  ? tunnelDeck((u-0.5)/0.75 + 0.5, v*7/3)
  : tunnelDeck(u, (v*7-3)/4));
art("Rush", 126, 32, (u,v) => {
  const scale = 0.5625 + 0.4375*v;
  const x = abs(2*u-1) / scale;
  if (x > 1) return 0;
  if (x > 0.975) return 0xffddebff;
  if (x > 0.89) return 0xfffd6251;
  const phase = v / scale;
  if (x > 0.77) return (phase*9 + x) % 1 < 0.62 ? 0xffffcf45 : 0xff432341;
  const flare = 98*exp(-abs(x-0.76)*16);
  const arrow = ((phase - x*0.31 + 1)*2) % 1;
  if (x < 0.51 && arrow < 0.15) return 0xffffaf50;
  const lane = sin(x*54)*3 + 13*sin(x*19);
  return rgba(57 + lane + flare, 29 + flare*0.72, 64 + lane*0.65);
});
const bankTaper = 0.75 ** 4;
function bank(u: number, v: number) {
  const scale = bankTaper + (1-bankTaper)*v;
  const x = u / scale;
  if (x > 1) return 0;
  const t = v / scale;
  if (x > 0.975) return 0xfffff5cb;
  if (x > 0.93) return 0xffff3873;
  if (x > 0.81) return (t*8 + 4*x) % 1 < 0.47 ? 0xffa6ffff : 0xff1162b4;
  if (x < 0.033 || abs(x-0.77) < 0.016) return 0xff66fff9;
  const panel = (x*6) % 1;
  const l = 72*exp(-x*14) + 45*exp(-abs(x-0.77)*12) + (panel < 0.07 ? 18 : panel*12);
  const seam = t < 0.042 ? 0.7 : 1;
  const dash = (t - abs(x - 0.47)*0.35 + 1)*2 % 1;
  if (x > 0.29 && x < 0.65 && dash < 0.12) return 0xff71deff;
  return rgba(27+l*0.28, (34+l*1.7)*seam, (77+l*2.3)*seam);
}
art("Bank", 96, 42, bank);
art("BankFoot", 96, 42, (u,v) => u < v + 1/96 ? bank(u,v) : 0);
art("BankLip", 96, 42, (u,v) => u > v - 1/96 ? bank(u,v) : 0);
art("PipeFloor", 96, 42, (u,v) => {
  const x = abs(2*u-1) / (bankTaper+(1-bankTaper)*v);
  if (x > 1) return 0;
  const glow = exp(-12*(1-x));
  const seam = (v*4 + x*0.05) % 1;
  return rgba(31+10*x, 38+78*glow+(seam<0.12?16:0), 71+90*glow);
});
art("Stall", 60, 48, (u, v) => {
  const x = abs(2*u-1);
  const z = abs(2*v-1);
  if ((z > 0.9 && x > 0.47 || x > 0.92 && z > 0.43) && x < 0.995 && z < 0.993) return 0xffedf7ff;
  if (x < 0.37 && v > 0.88 && v < 0.97) return 0xffffc457;
  if (x > 0.78 && x < 0.86 && z < 0.36) return 0xff568eac;
  const glow = exp(-((x-0.48)**2*59+(v-0.67)**2*55));
  return rgba(5, 10+46*glow, 24+83*glow, 0.88*exp(-(x*x*1.9+z*z*1.7)));
});
for (const part of [0, 1]) {
  art("Crown"+part, 20, 20, (u, v) => {
    if (part === 0 ? u+v > 1.05 : u+v < 0.95) return 0;
    const d = min(u,v,1-u,1-v);
    if (d < 0.07) return 0xffefab9c;
    if (d < 0.18) return 0xff784875;
    if (v > 0.32 && v < 0.6 && u > 0.31 && u < 0.69) return 0xff543469;
    return rgba(165-49*u, 94-25*u, 143-22*u);
  });
  for (const side of [false,true]) {
    art((side ? "Gable" : "Facade")+part, 16, 48, (u, v) => {
      if (part === 0 ? u+v > 1.035 : u+v < 0.965) return 0;
      const floor = v*48;
      const light = side ? 0xff9b7fcd : 0xff75dcfd;
      if (floor < 1) return light;
      if (floor%4 < 1 && u > 0.21 && u < 0.86 && v < 0.78) {
        return (floor+u*7)%13 < 6 ? (side ? 0xff59498c : 0xff386094) : light;
      }
      const shade = (side ? 40 : 20) + (u < 0.17 || u > 0.89 ? 9 : 0);
      return rgba(shade+floor*0.27, shade+7, shade+43+34*u);
    });
  }
}
function gridLine(id: string, w: number, h: number, ratio: number) {
  art(id, w, h, (u, v) => {
    const scale = ratio + (1 - ratio) * v;
    const x = (u - 0.5) / scale;
    if (abs(x) > 0.5) return 0;
    return (floor((x + 0.5) * 22) + floor(v * 3 / scale)) % 2 === 0 ? 0xfffbffff : 0xff18132b;
  });
}
gridLine("GridLine", 208, 24, 0.87);
gridLine("GridTilt", 154, 15, 0.93);
gridLine("GridOver", 154, 15, 0.98);
for (let step = 1; step <= 8; step++) {
  for (const fix of [false, true]) {
    if (!fix && step > 6) continue;
    const size = fix ? [0, 30, 42, 60][step] : [0, 48, 72][step];
    const w = size ?? 96;
    art((fix ? "Pit" : "Accelerator") + step, w, Math.round(w*7/12), (u, v) => {
      const scale = 1 - (1 - v) * step / 12;
      const x = abs(2 * u - 1) / scale;
      const z = v / scale;
      const edge = min(1 - x, 2 * z, 2 * (1 - z));
      if (edge < 0) return 0;
      if (edge < 0.035) return 0xff17223c;
      if (edge < 0.082) return 0xffedffff;
      if (x > 0.81 && (z * 9) % 1 < 0.52) return 0xff333046;
      const glow = exp(-abs(edge - 0.08) * 12);
      if (fix) {
        const cross = min(max(x - 0.125, abs(z - 0.5) - 0.34), max(x - 0.53, abs(z - 0.5) - 0.082));
        if (cross < 0) return 0xfff5ffff;
        const light = 98 * glow + 106 * exp(-26 * cross);
        return rgba(light, 153 + light, 130 + light);
      }
      const stripe = z - x * 0.22;
      if (x < 0.78 && stripe >= 0.055 && stripe < 0.76) {
        const bar = (stripe - 0.055) % 0.28;
        if (bar < 0.135) return rgba(255, 255 - 320 * bar, 240 - 1390 * bar);
      }
      return rgba(245 + 40 * glow, 51 + 120 * glow + 34 * (1 - x), 9 + 50 * glow);
    });
  }
}
art("Hover", 108, 32, (u, v) => {
  const d = ((u - 0.5) * 2) ** 2 + ((v - 0.5) * 2) ** 2;
  const wash = exp(-((abs(u-0.5)-0.25) ** 2 * 138 + (v-0.7) ** 2 * 11));
  return rgba(6, 5+90*wash, 24+140*wash, min(0.84, (1 - d) * 2));
});
art("Impact", 32, 32, (u, v) => {
  const d = min(1, 4*((u-0.5)**2 + (v-0.5)**2));
  return rgba(255, 255, 255, 0.64*d**5);
});
art("Turbine", 44, 96, (u, v) => {
  const x = (u - 0.5) * 2;
  const tail = exp(-abs(x) * (3 + v * 5)) * (1 - v) ** 1.5;
  const core = exp(-((x * 2.2) ** 2 + ((v - 0.15) * 8) ** 2));
  const f = tail * min(1, v * 7) + core;
  return rgba(160 * f, 160 + f * 120, 255, 1.6 * f);
});
art("Wake", 233, 233, (u, v) => {
  const x = u - 0.5, y = v - 0.39;
  const r = hypot(x, y), a = atan2(y, x);
  const id = floor(51 * a);
  const k = 0.5 + 0.5 * sin(id * 436.62);
  const beam = max(0, 1 - abs(a * 51 - id - 0.5) * 18);
  const color = rgba(130, 244, 244, max(0, r - 0.21 - 0.16 * k) * (0.79 + 4.8 * beam) * k);
  return (color >>> 24) < 10 || hypot(x, v - 0.5) > 0.524 ? 0 : color;
});
art("Sparks", 112, 96, (u, v) => {
  const x = 2 * u - 1;
  const id = floor(16 * x / v);
  const k = 0.5 + 0.5 * sin(id * 71.31);
  const ray = abs(x * 16 - (id + 0.5) * v);
  return rgba(255, 85 + k * 172, 48, (ray < 0.14 && abs(v - k) < 0.095 ? 1 : 0) + exp(-4 * abs(x) - v * 5));
});
function bankedCity() {
  const skyline = decodePNG(readFileSync(dir + "Metro.png"));
  const ground = decodePNG(readFileSync(dir + "Nadir.png"));
  const size = 160;
  const scale = 576 / size;
  for (const direction of [-1, 1]) {
    const sine = direction * Math.sqrt(3) / 2;
    const pixels = new Uint32Array(size * size);
    for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) {
      let r = 0, g = 0, b = 0;
      for (let j = 0; j < 4; j++) for (let i = 0; i < 4; i++) {
        const u = (x + (i + 0.5)/4 - size/2) * scale;
        const v = (y + (j + 0.5)/4 - size/2) * scale;
        const col = floor(skyline.w/2 + u/2 + sine*v);
        const row = floor(283 - sine*u + v/2);
        const color = col < 0 || col >= skyline.w || row < 0 || row >= 566 ? 0x080823 :
          row < skyline.h ? skyline.get(col, row) : ground.get(floor(col*ground.w/skyline.w), floor((row-180)*ground.h/386));
        r += color >> 16 & 255;
        g += color >> 8 & 255;
        b += color & 255;
      }
      pixels[y*size+x] = rgba(r/16, g/16, b/16);
    }
    art(direction > 0 ? "BankRight" : "BankLeft", size, size, (u, v) => {
      const x = floor(u*size), y = floor(v*size);
      const index = y*size + x;
      if (!x || !y || x === size-1 || y === size-1) return pixels[index]!;
      const detail = (shift: number) => {
        const sample = (offset: number) => pixels[index + offset]! >> shift & 255;
        const mean = (sample(-size) + sample(size) + sample(-1) + sample(1))/4;
        return sample(0) + 0.67*(sample(0) - mean);
      };
      return rgba(detail(16), detail(8), detail(0));
    });
  }
}
bankedCity();
writeFileSync(dir + "track.xml", ["<drawables>", ...ids.map(id =>
  '    <bitmap id="' + id + '" filename="' + id + '.png" automaticPalette="false" packingFormat="png"/>'),
"</drawables>", ""].join("\n"));
