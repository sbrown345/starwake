import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { decodePNG, encodePNG, type Canvas } from "../../tools/monkeyjump/src/gfx/canvas.ts";

type Anchors = [number, number, number, number, number, number];
type Crop = { w: number; h: number; x: number; y: number };
type Frame = Crop & { pixels: Uint32Array; scale: number; anchor: Anchors; id: string };
const { min, max, abs, hypot, exp, round, floor, ceil } = Math;
const byte = (x: number) => min(255, max(0, round(x)));
const argb = (a: number, r: number, g: number, b: number) =>
  (byte(a) << 24) | (byte(r) << 16) | (byte(g) << 8) | byte(b);
const source = process.argv[2] ?? "";
if (!source) throw new Error("Pass a Blender bake directory containing mounts.json and poses/");
const mounts: unknown = JSON.parse(readFileSync(join(source, "mounts.json"), "utf8"));
const dir = join(import.meta.dir, "resources/drawables");
mkdirSync(join(dir, "machines"), { recursive: true });

function sockets(name: string): Anchors {
  if (!mounts || typeof mounts !== "object" || !Object.hasOwn(mounts, name)) throw new Error("Missing pose " + name);
  const a: unknown = Reflect.get(mounts, name);
  if (!Array.isArray(a) || a.length !== 6 || !a.every(Number.isFinite)) throw new Error("Invalid camera data " + name);
  return a as Anchors;
}

function bounds(image: Canvas, scale: number, cockpit = false): Crop {
  const { w, h, px } = image;
  let left = w, right = 0, top = h, bottom = 0;
  for (let i = 0; i < px.length; i++) {
    if (!(px[i]! >>> 24)) continue;
    left = min(left, i%w);
    right = max(right, i%w+1);
    top = min(top, floor(i/w));
    bottom = max(bottom, floor(i/w)+1);
  }
  if (cockpit) {
    const margin = floor((w - 480 * w / 545.6) / 2);
    left = max(margin, left);
    right = min(w - margin, right);
    bottom = min(h - 20, bottom);
  }
  if (left <= 0 || right >= w || top <= 0 || bottom >= h || left >= right || top >= bottom) throw new Error("Clipped or empty pose");
  const x = 1 + ceil((w/2 - left)*scale/3), y = 1 + ceil((h/2 - top)*scale/3);
  return { x, y, w: x+1+ceil((right-w/2)*scale/3), h: y+1+ceil((bottom-h/2)*scale/3) };
}

function resample(image: Canvas, scale: number, crop: Crop, anchor: Anchors): Uint32Array {
  const {w, h, x, y} = crop;
  const pixels = new Uint32Array(w*h);
  const size = 3 / scale;
  const tint = max(0, min(1, anchor[5]*6));
  for (let j = 0; j < h; j++) {
    const sy = (j-y)*size + image.h/2;
    const v = (j-y+0.5)/scale;
    for (let i = 0; i < w; i++) {
      const sx = (i-x)*size + image.w/2;
      const u = (i-x+0.5)/scale;
      let sum = 0, red = 0, green = 0, blue = 0;
      for (let q = floor(sy); q < sy+size; q++) {
        const weight = min(q+1,sy+size) - max(q,sy);
        for (let p = floor(sx); p < sx+size; p++) {
          const color = image.px[q*image.w+p]!;
          const a = (color >>> 24) * weight * (min(p+1,sx+size)-max(p,sx));
          red += a * ((color >> 16) & 255);
          green += a * ((color >> 8) & 255);
          blue += a * (color & 255);
          sum += a;
        }
      }
      const alpha = sum / (size*size);
      if (alpha < 1) continue;
      const d = min(hypot(u-anchor[0],v-anchor[1]), hypot(u-anchor[2],v-anchor[3]));
      const glow = tint * 74 * exp(-d*d/292);
      pixels[j*w+i] = argb(alpha,red/sum,green/sum+glow,blue/sum+1.4*glow);
    }
  }
  return pixels;
}

function sample(name: string, scale: number, fixed?: Crop): Frame {
  const anchor = sockets(name);
  const image = decodePNG(readFileSync(join(source, "poses", name + ".png")));
  if (image.w !== 720 || image.h !== 720) throw new Error("Wrong camera gate " + name);
  const box = bounds(image, scale);
  if (fixed && (box.x > fixed.x || box.w - box.x > fixed.w - fixed.x ||
      box.y > fixed.y || box.h - box.y > fixed.h - fixed.y)) {
    throw new Error("Pose " + name + " needs " + JSON.stringify(box));
  }
  const crop = fixed ?? box;
  const pixels = resample(image,scale,crop,anchor);
  return {...crop, id: name, pixels, anchor, scale};
}

const xml = ["<drawables>"];
const tables = ["import Toybox.Lang;", "", "class MachineViews {"];
let peakStreamedPixelBytes = 0, bufferedPixelBytes = 0;

function save(f: Pick<Frame, "pixels" | "w" | "h" | "id">, buffered = true) {
  const file = "machines/" + f.id + ".png";
  if (buffered) bufferedPixelBytes += f.w*f.h*2;
  else peakStreamedPixelBytes = max(peakStreamedPixelBytes, f.w*f.h*2);
  writeFileSync(join(dir,file), encodePNG(f.w, f.h, f.pixels, true));
  xml.push('    <bitmap id="' + f.id + '" filename="' + file + '" automaticPalette="false" packingFormat="png"/>');
}

function ids(name: string, group: Frame[]) {
  tables.push("    var " + name + " as Array<ResourceId> = [" + group.map(frame => "Rez.Drawables." + frame.id).join(", ") + "];");
}

function exportViews(name: string, group: Frame[], buffered: boolean) {
  const parked = !buffered && name !== "PASS";
  const list = group.map(f => {
    save(f,buffered);
    return [1/f.scale, f.x/f.scale, f.y/f.scale, ...(parked ? [] : f.anchor)].map(x => x.toFixed(4)).join(", ");
  });
  ids(name.toLowerCase() + "Views", group);
  tables.push("    var " + name.toLowerCase() + "Mounts as Array<Array<Float>> = [\n        [" + list.join("],\n        [") + "]\n    ];");
}

function boarding(i: number): Frame {
  const id = "Board" + i;
  const image = decodePNG(readFileSync(join(source, "poses", id + ".png")));
  if (image.w !== 720 || image.h !== 720 || !mounts || typeof mounts !== "object") throw new Error("Invalid pose " + id);
  const pair: unknown = Reflect.get(mounts, id);
  if (!Array.isArray(pair) || (pair.length !== 4 && pair.length !== 0) || !pair.every(Number.isFinite)) {
    throw new Error("Invalid engines in " + id);
  }
  const engines = pair as [] | [number, number, number, number];
  const anchor: Anchors = engines.length === 0 ? [0,0,0,0,0,0] : [...engines, 0, abs(engines[0])/104];
  const units = 545.6 / 240;
  const tint: Anchors = [anchor[0]/units, anchor[1]/units, anchor[2]/units, anchor[3]/units, 0, anchor[5]];
  const shape = bounds(image, units, true);
  const scale = min(0.98, Math.sqrt(5600 / (shape.w * shape.h)));
  const crop = bounds(image, scale * units, true);
  crop.w -= crop.x;
  crop.x = 0;
  if (crop.w * crop.h > 5400) throw new Error("Camera frame too large " + id);
  const pixels = resample(image, scale * units, crop, tint);
  return {...crop, id, pixels, scale, anchor};
}

function debris() {
  const f = sample("Drive66",104/192);
  const atlas = new Uint32Array(108 * 70);
  for (let i = 0; i < f.pixels.length; i++) {
    if (!f.pixels[i]) continue;
    const x = i%f.w - f.x + 52, y = floor(i/f.w) - f.y + 37;
    const col = x < 39+round(2*Math.sin(y*0.5)) ? 0 : x < 67+round(2*Math.sin(y*0.32)) ? 1 : 2;
    const row = y < 41 + round(2*Math.sin(x*0.37)) ? 0 : 1;
    const u = x - [5, 35, 63][col]!, v = y - (row ? 38 : 9);
    if (u < 0 || u >= 36 || v < 0 || v >= 35) throw new Error("Broken shard " + x + "," + y);
    atlas[(row*35+v)*108 + col*36+u] = f.pixels[i]!;
  }
  save({ id:"FinishBreak", w:108, h:70, pixels:atlas });
}

function saveRival(frame: Frame) {
  const { pixels, w, h, id } = frame;
  const margin = (w - 64) / 2;
  if (pixels.some((pixel, i) => (pixel >>> 24) > 0 && (i%w < margin || i%w >= w - margin))) {
    save(frame);
    return;
  }
  const packed = new Uint32Array(64 * h);
  for (let y = 0; y < h; y++) {
    const start = y*w + margin;
    packed.set(pixels.subarray(start, start + 64), y * 64);
  }
  save({id, w:64, h, pixels:packed});
}

function rivals() {
  const crop = {w:70,h:40,x:35,y:16};
  for (const name of ["Amber", "Jade", "Violet"]) {
    const group = Array.from({length:7}, (_,i) => sample(name + i*6, 1/3, crop));
    for (const frame of group) {
      const {w, h, pixels} = frame;
      for (let i = 0; i < w*h; i++) {
        const shadow = 1 - ((i%w-35)/29)**2 - ((floor(i/w)-31)/7)**2;
        if (!pixels[i] && shadow > 0) pixels[i] = argb(194*shadow,5,8,27);
      }
      saveRival(frame);
    }
    for (const angle of [43,62,78]) {
      const frame = sample(name + "Over" + angle, 0.2, {w:40, h:36, x:20, y:19});
      group.push(frame);
      save(frame);
    }
    ids(name.toLowerCase() + "Views", group);
  }
  const echo = sample("Drive0", 1/3, crop);
  const {pixels, w} = echo;
  for (let i = 0; i < pixels.length; i++) {
    const p = pixels[i]!;
    if (!p) continue;
    const edge = !pixels[i-1] || !pixels[i+1] || !pixels[i-w] || !pixels[i+w];
    const luma = (p >> 8) & 255;
    pixels[i] = edge ? 0xffd0ffff : argb(floor(i/w)%4 ? 188 : 90,luma*0.64,44+luma*0.92,127+luma);
  }
  saveRival({...echo, id:"Pacer"});
}

function sharpenHull({ w, h, pixels }: Frame) {
  const source = pixels.slice();
  for (let i = w; i < w*(h-1); i++) {
    const centre = source[i]!;
    const alpha = centre >>> 24;
    if (!alpha || i%w === 0 || i%w === w-1) continue;
    const neighbours = [source[i-1]!, source[i+1]!, source[i-w]!, source[i+w]!];
    const channel = (shift: number) => {
      const c = (centre >> shift) & 255;
      let edge = 0;
      for (const p of neighbours) edge += (c - ((p >> shift) & 255)) * (p >>> 24);
      return c + edge * (0.14/255);
    };
    pixels[i] = argb(alpha, channel(16), channel(8), channel(0));
  }
}

function lowRivals() {
  const crop = {w:70, h:44, x:35, y:16};
  const start = bufferedPixelBytes;
  for (const [name, r, g, b] of [
    ["Amber", 104, 48, 6], ["Jade", 8, 98, 90], ["Violet", 102, 26, 78],
  ] as const) {
    const group: Frame[] = [];
    for (const [pitch, depth] of [[2, 2.2], [7, 3.6], [14, 4.2]] as const) {
      const yaws = pitch === 14 ? [0,8,16,24,32,40] : [0,4,8,12,16,20,24,32,40];
      for (const yaw of yaws) {
        const frame = sample(name + "Low" + pitch + "x" + yaw, 1/3, crop);
        sharpenHull(frame);
        const {w, x, y, pixels, anchor, scale} = frame;
        for (let i = 0; i < pixels.length; i++) {
          const u = i%w + 0.5 - x, v = floor(i/w) + 0.5 - y - 23.31;
          const shade = 1 - (u/32)**2 - (v/depth)**2;
          if (shade <= 0 || pixels[i]) continue;
          const jet = min(abs(u - anchor[0]*scale), abs(u - anchor[2]*scale));
          const light = exp(-jet*jet/52 - v*v/2.4);
          pixels[i] = argb(158*shade**1.5, 4+r*light, 6+g*light, 20+b*light);
        }
        saveRival(frame);
        group.push(frame);
      }
    }
    ids(name.toLowerCase() + "Low", group);
  }
  const bytes = bufferedPixelBytes - start;
  if (bytes >= 455000) throw new Error("Low rival poses exceed the pixel payload budget");
  console.log(bytes, "pixel bytes for low rivals");
}

const steer = Array.from({length:19}, (_, i) => sample("Drive"+2*i, 2/3, {w:118,h:70,x:62,y:25}));
const spin = Array.from({length:24}, (_, i) => sample("Drive"+(42+6*i), 0.407));
exportViews("CHASE", steer, true);
exportViews("SPIN", spin, true);
rivals();
debris();
const forward = decodePNG(readFileSync(join(source,"poses/Bonnet.png")));
if (forward.w !== 720 || forward.h !== 720) throw new Error("Wrong camera gate Bonnet");
const bonnet = {w:176,h:64,x:88,y:-25};
save({...bonnet,id:"Bonnet",pixels:resample(forward,88/120,bonnet,[0,0,0,0,0,0])});
console.log(bufferedPixelBytes, "pixel bytes for buffered vehicles");

for (const section of ["Dive", "Start"]) {
  exportViews(section.toUpperCase(), Array.from({length:101}, (_, i) => {
    const scale = section === "Dive" ? min(0.66, 0.323 + i*i*0.000034) : (0.302 + i*i*0.000025) * (1 - 0.19 * max(0, min(1, (i-30)/21, (99-i)/22)));
    return sample(section+i,scale);
  }),false);
}
exportViews("BOARD",Array.from({length:36}, (_,i) => boarding(i)),false);
exportViews("IDLE",Array.from({length:32}, (_,i) => sample("Idle"+(i+1),0.66)), false);
exportViews("PASS",Array.from({length:124}, (_,i) => sample("Pass"+i, i === 123 ? 1.20 : 0.70)),false);
console.log(peakStreamedPixelBytes, "pixel bytes in largest streamed pose");
lowRivals();
writeFileSync(join(dir,"machines.xml"), xml.join("\n")+"\n</drawables>\n");
writeFileSync(join(import.meta.dir,"source/Machines.mc"), tables.join("\n")+"\n}\n");
