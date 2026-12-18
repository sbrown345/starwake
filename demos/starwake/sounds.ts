import { writeFileSync } from "node:fs";
import { encodeWav } from "../../tools/monkeyjump/src/sim/sound.ts";

export const rate = 16000;
const { sin, exp, min, round, tanh, PI } = Math;
type Voice = (seconds: number) => number;

export class Track {
  private readonly samples: Float32Array;
  private seed = 31;

  constructor(seconds: number, private readonly loop = false) {
    this.samples = new Float32Array(round(seconds * rate));
  }

  noise() {
    this.seed = (Math.imul(1664525, this.seed) + 1013904223) >>> 0;
    return this.seed / 2 ** 31 - 1;
  }

  add(start: number, duration: number, level: number, voice: Voice, attack = 0.003, release = 0.022) {
    const offset = round(start * rate);
    const count = round(duration * rate);
    for (let i = 0; i < count; i++) {
      const index = offset + i;
      if (!this.loop && index >= this.samples.length) break;
      const t = i / rate;
      const env = min(1, t / attack, (count - i - 1) / (release * rate));
      this.samples[index % this.samples.length]! += level * env * voice(t);
    }
  }

  band(hz: number, widthHz: number) {
    const angle = 2 * PI * hz / rate;
    const decay = exp(-PI * widthHz / rate);
    const gain = 2 * sin(angle) * Math.sqrt(1 - decay);
    const feedback = 2 * decay * Math.cos(angle);
    let last = 0, previous = 0;
    return () => {
      const sample = gain * this.noise() + feedback * last - decay ** 2 * previous;
      previous = last;
      last = sample;
      return sample;
    };
  }

  strike(at: number, level: number, bodyHz: number, duration = 0.09) {
    const body = this.band(bodyHz, 100);
    const shell = this.band(bodyHz * 2.37, 180);
    this.add(at, duration, level, t =>
      exp(-5 * t / duration) * (body() + 0.7 * shell()) + 1.3 * exp(-270 * t) * this.noise(), 0.0004);
  }

  save(name: string, tailSeconds = 0) {
    const dest = import.meta.dir + "/resources/audio/" + name + ".wav";
    if (!tailSeconds) { writeFileSync(dest, this.wav()); return; }
    const length = this.samples.length / rate;
    const overrun = new Track(length + tailSeconds);
    overrun.samples.set(this.samples);
    const hiss = this.band(1230, 590);
    const shaft = this.band(325, 90);
    overrun.add(length - 0.14, tailSeconds + 0.14, 0.085, t =>
      exp(-7*t) * (0.53*hiss() + shaft() + sin(2*PI*t*(182 - 70*t))), 0.048, 0.072);
    writeFileSync(dest, overrun.wav());
  }

  wav(loopTailSeconds = 0) {
    const n = this.samples.length;
    const mix = this.samples.map(v => tanh(v));
    const length = n + round(loopTailSeconds * rate);
    const pcm = Float32Array.from({ length }, (_, index) => {
      const i = index % n;
      const fade = min(1, index / 8, (length - index - 1) / (this.loop ? 8 : 0.025 * rate));
      const adjacent = mix[(i + n - 1) % n]! + mix[(i + 1) % n]!;
      return 0.75 * (0.74 * mix[i]! + 0.13 * adjacent) * fade;
    });
    return encodeWav(pcm, rate);
  }
}

if (import.meta.main) {
  const relay = new Track(0.13);
  const seal = relay.band(530, 220);
  const fan = relay.band(1020, 460);
  relay.add(0, 0.13, 0.83, t => seal() + 0.7*exp(-28*t)*fan(), 0.023, 0.096);
  relay.save("enable");

  const pickup = new Track(0.155);
  const intake = pickup.band(1630, 610);
  pickup.add(0, 0.083, 0.65, intake, 0.07, 0.009);
  pickup.strike(0.067, 1.35, 1030);
  pickup.strike(0.081, 0.62, 1860, 0.052);
  pickup.save("pickup");

  const repair = new Track(0.64);
  const inlet = repair.band(320, 170);
  const shimmer = repair.band(1820, 720);
  const charge = repair.band(145, 85);
  repair.add(0, 0.64, 0.92, t => {
    const lift = 1 - exp(-6 * t);
    const phase = 2 * PI * (1360 * t - 195 * lift);
    const wash = (1 - lift) * inlet() + 0.58 * lift * shimmer();
    return exp(-((t / 0.24) ** 2)) * (wash + charge() * (sin(phase) + 0.38 * sin(1.5 * phase)));
  }, 0.115, 0.24);
  repair.save("repair");

  const damage = new Track(0.24);
  damage.strike(0, 2.24, 306, 0.18);
  const scrape = damage.band(918, 640);
  damage.add(0.007, 0.215, 0.84, t => exp(-8 * t) * (scrape() + 0.7 * damage.noise()), 0.003, 0.073);
  damage.strike(0.059, 0.91, 524);
  damage.strike(0.138, 0.5, 875);
  damage.save("damage");

  const shield = new Track(0.19);
  shield.strike(0, 1.38, 1590, 0.071);
  const edge = shield.band(2930, 410);
  shield.add(0.005, 0.175, 0.72, t => exp(-13 * t) * edge(), 0.005, 0.06);
  for (const at of [0.032, 0.055, 0.072, 0.081]) {
    shield.strike(at, 0.88 - 7 * at, 918, 0.037);
  }
  shield.save("deflect");
}
