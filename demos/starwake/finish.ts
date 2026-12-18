import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { encodePNG } from "../../tools/monkeyjump/src/gfx/canvas.ts";

type Lens = [number, number, number, number, number, number, number, number, number];
type Shot = { x: number; y: number; zoom: number; pan: number; pitch: number; flag: number; lens: Lens };
type Pass = { halfWidth: number; stripe: number; shots: Shot[] };
const { floor, hypot, min, max, abs, round, sin, exp } = Math;
const byte = (x: number) => max(0, min(255, round(x)));
const color = (r: number, g: number, b: number) => byte(r)<<16 | byte(g)<<8 | byte(b);
const file = process.argv[2];
if (!file) throw new Error("Pass the output directory from finish.py");
const film: Pass = JSON.parse(readFileSync(join(file, "finish.json"), "utf8"));
const { stripe, halfWidth, shots } = film;
if (shots.length !== 124 || !shots.every(f => f.zoom > 0 && f.lens.length === 9 && f.lens.every(Number.isFinite))) {
  throw new Error("Expected a complete finish camera path");
}
const dir = join(import.meta.dir, "resources/drawables");
mkdirSync(join(dir, "finish"), { recursive: true });
const cell = stripe/11;
const xml = ["<drawables>"];
const cameras = [];
const plates = [];

function road(x: number, y: number, travel: number) {
  const lateral = abs(x)/halfWidth;
  if (lateral > 1) return 0;
  const z = y-travel;
  const repeat = z/160 - floor(z/160);
  const edge = exp(-abs(lateral-0.825)*25);
  const cast = exp(-(x*x/9400 + y*y/8000));
  const wash = exp(-((abs(x)-45)**2/500 + (y+99)**2/5800));
  let r, g, b;
  if (lateral > 0.82) {
    if (lateral > 0.985) return 0x0c1433;
    if (lateral > 0.942) return 0xff3166;
    if (lateral > 0.918) return 0x711336;
    if (lateral > 0.855) return (repeat*4+lateral*1.6)%1 < 0.61 ? 0xe3faff : 0x1c5884;
    if (lateral > 0.84) return 0x091836;
    return 0x7effff;
  }
  if (abs(z) < 1.5*cell) {
    const light = (floor(x/cell+11)+floor(z/cell+1.5))%2 === 0;
    r = light ? 255 : 14;
    g = light ? 255 : 13;
    b = light ? 255 : 36;
  } else if (abs(z) < 1.5*cell+4) {
    r = 97; g = 196; b = 246;
  } else if (abs(lateral-0.28) < 0.009 && repeat < 0.625) {
    r = 146; g = 189; b = 240;
  } else {
    const band = (lateral*7)%1;
    const seam = band < 0.042 || repeat < 0.019 ? -14 : band < 0.083 || repeat < 0.042 ? 11 : 0;
    const paint = lateral > 0.698 && lateral < 0.72 ? 58 : 0;
    const signal = lateral > 0.67 && lateral < 0.712 && repeat > 0.8;
    if (signal) return 0x8afaff;
    const fibre = sin(lateral*187)*3+sin(lateral*328)*6+sin(lateral*551)*4;
    const light = 22*exp(-((lateral-0.46)**2)*24) + fibre + seam;
    r = 26+light;
    g = 34+light+96*edge+paint;
    b = 62+light+122*edge+1.8*paint;
  }
  const shade = 1 - 0.86*cast;
  return color(r*shade+6*wash, g*shade+91*wash, b*shade+153*wash+10*cast);
}

for (const [i, shot] of shots.entries()) {
  const [a,b,c,d,e,f,g,j,k] = shot.lens;
  const hold = i === shots.length-1;
  const w = hold ? 180 : (i < 44 ? 106 : 84);
  const h = hold ? 110 : (i < 44 ? 58 : 55);
  const skyX = -63-330*shot.pan;
  const sun = skyX+912*326/604;
  const slope = -(a+halfWidth*g)/(b+halfWidth*j);
  const rail = -(c+halfWidth*k)/(b+halfWidth*j);
  const depth = 233-rail-233*slope + 233*hypot(1,slope);
  const stepX = 472/w;
  const stepY = (depth+14)/h;
  const left = -3;
  const top = rail + left*slope - 7;
  const pixels = new Uint32Array(w*h);
  for (let row = 0; row < h; row++) for (let col = 0; col < w; col++) {
    let n=0, red=0, green=0, blue=0;
    for (let u = 0.125; u < 1; u += 0.25) for (let v = 0.0625; v < 1; v += 0.125) {
      const x = (col+u)*stepX + left;
      const y = (row+v)*stepY + rail + slope*x - 7;
      const inverseDepth = g*x + j*y + k;
      if (inverseDepth <= 0) continue;
      const offset = hold ? 0 : ((u*0.625+v*1.75)%1 - 0.5) * 6;
      const p = road((a*x+b*y+c)/inverseDepth, (d*x+e*y+f)/inverseDepth, shot.flag+offset);
      if (!p) continue;
      red += p>>16 & 255;
      green += p>>8 & 255;
      blue += p & 255;
      n++;
    }
    if (n) {
      const x = (col+0.5)*stepX + left;
      const t = (row+0.5)*stepY;
      const shine = exp(-((x-sun)**2/5900 + t/140)) * (0.8 + 0.2*sin(t*2));
      pixels[row*w+col] = byte(n*255/32)<<24 | color(red/n+90*shine, green/n+31*shine, blue/n+16*shine);
    }
  }
  const soft = pixels.slice();
  for (let j = 0; j < soft.length; j++) {
    const center = soft[j]!;
    if (!center) continue;
    const up = soft[j-w] || center, down = soft[j+w] || center;
    const west = soft[j-1] || center, right = soft[j+1] || center;
    const detail = (shift: number) => {
      const mid = center>>>shift & 255;
      const high = ((up>>>shift & 255)+(down>>>shift & 255) + (west>>>shift & 255) + (right>>>shift & 255))/4;
      return mid + max(-mid*0.35, (mid-high) * 0.56);
    };
    pixels[j] = (center & 0xff000000) | color(detail(16),detail(8),detail(0));
  }
  const id = "Straight"+i;
  const name = "finish/"+id+".png";
  writeFileSync(join(dir,name), encodePNG(w,h,pixels,true));
  plates.push("Rez.Drawables."+id);
  cameras.push("[" + [shot.x,shot.y,shot.zoom,skyX,-7-3.5*(shot.pitch-8),stepX,stepX*slope,stepY,top]
    .map(v => v.toFixed(5)).join(", ") + "]");
  xml.push('    <bitmap id="'+id+'" filename="'+name+'" automaticPalette="false" packingFormat="png"/>');
}
writeFileSync(join(dir, "finish.xml"), xml.join("\n")+"\n</drawables>\n");
writeFileSync(join(import.meta.dir, "source/FinishLens.mc"),
  "import Toybox.Lang;\n\nfunction finishPlates() as Array<ResourceId> {\n    return [\n        " + plates.join(", ") +
  "\n    ];\n}\n\nfunction finishLenses() as Array<Array<Float>> {\n    return [\n        " + cameras.join(",\n        ") + "\n    ];\n}\n");
