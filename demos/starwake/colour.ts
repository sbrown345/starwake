import { readFileSync } from "node:fs";
import { Canvas, decodePNG } from "../../tools/monkeyjump/src/gfx/canvas.ts";
import { blit, Raster } from "../../tools/monkeyjump/src/gfx/raster.ts";

const noise = decodePNG(readFileSync(import.meta.dir + "/../../art/blue-noise.png"));

export function threshold(x: number, y: number) {
  return ((noise.get(x & 63, y & 63) & 255) + 0.5) / 256;
}

export function ditherTile(image: Canvas) {
  for (let i = 0; i < image.px.length; i++) {
    const c = image.px[i]!;
    const t = threshold(i % image.w, Math.floor(i / image.w));
    const value = (shift: number) => Math.round(Math.floor(((c >>> shift) & 255) * 31 / 255 + t) * 255 / 31);
    image.px[i] = (c & 0xff000000) | (value(16) << 16) | (value(8) << 8) | value(0);
  }
}

export function skyline(city: Canvas, ground: Canvas) {
  const composite = new Canvas(city.w, city.h, true);
  composite.px.fill(0xff080823);
  const raster = new Raster(composite);
  blit(raster, ground, 0, 0, { m: [city.w / ground.w, 0, 0, 386 / ground.h, 0, 180], bilinear: true });
  blit(raster, city, 0, 0);
  ditherTile(composite);
  return composite;
}
