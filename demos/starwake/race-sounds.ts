import { writeFileSync } from "node:fs";
import { rate, Track } from "./sounds.ts";

const tick = 60 / 160 / 4;
const { sin, exp, min, tanh, PI } = Math;
const wave = (cycles: number) => sin(2 * PI * cycles);
const hz = (midi: number) => 440 * 2 ** ((midi - 69) / 12);

function kick(track: Track, at: number, level = 1) {
  track.add(at, 0.28, level, t => {
    const p = 57 * t + 2.8 * (1 - exp(-40 * t)) + 0.85 * (1 - exp(-430 * t));
    return exp(-14 * t) * (0.8 * wave(p) + 0.46 * wave(2 * p) + 0.34 * wave(3 * p) + 0.2 * wave(5 * p)) +
      0.68 * exp(-230 * t) * track.noise();
  }, 0.0006);
}

function snare(track: Track, at: number, level = 1) {
  track.add(at, 0.24, level, t => {
    const p = 188 * t + 1.8 * (1 - exp(-65 * t));
    const snap = exp(-24 * (t % 0.011)) * exp(-19 * t);
    return 0.66 * exp(-25 * t) * (wave(p) + 0.52 * wave(1.63 * p)) +
      (0.85 * snap + 0.28 * exp(-160 * t)) * track.noise();
  }, 0.0005);
}

function cymbal(track: Track, at: number, duration: number, level: number) {
  let last = 0;
  track.add(at, duration, level, t => {
    const n = track.noise();
    const hiss = n - 0.85 * last;
    last = n;
    return exp(-5 * t / duration) * (hiss + 0.27 * wave(4513 * t) * wave(1307 * t));
  }, 0.001);
}

function lead(track: Track, at: number, duration: number, note: number, level: number) {
  const f = hz(note);
  const voice = (t: number) => {
    const p = f * (t + 0.0016 * exp(-42 * t) + 0.00013 * wave(5.9 * t) * min(1, t * 7));
    const edge = 0.32 + 0.4 * exp(-19 * t);
    return (0.76 + 0.24 * exp(-8 * t)) * (wave(p) + 0.36 * wave(p * 1.004) +
      edge * (wave(2 * p) + 0.67 * wave(3 * p) + 0.39 * wave(5 * p)));
  };
  track.add(at, duration, level, voice, 0.007, 0.045);
  track.add(at + 3 * tick, duration, level * 0.22, voice, 0.012, 0.065);
  track.add(at + 6 * tick, duration, level * 0.09, voice, 0.018, 0.08);
}

function rhythm(track: Track, at: number, root: number, third: number, fifth: number, lift: boolean) {
  const f = hz(root);
  const bassLine = [
    [0, 2, 1], [2, 1, 1], [3, 2, 2], [5, 1, 1], [6, 2, 1],
    [8, 2, 1], [10, 1, 1], [11, 2, 2], [13, 1, 1.5], [14, 2, 1],
  ] as const;
  for (const [step, length, ratio] of bassLine) {
    const bass = f * ratio;
    track.add(at + step * tick, tick * length * 0.93, step % 4 === 0 ? 0.23 : 0.34, t => {
      const p = bass * t;
      return exp(-3 * t) * (0.62 * wave(p) + 0.55 * wave(2 * p) +
        (0.24 + 0.48 * exp(-21 * t)) * (wave(3 * p) + 0.7 * wave(4 * p) + 0.4 * wave(6 * p)));
    });
  }

  const chords = lift
    ? [[0, 6], [6, 4], [10, 6]] as const
    : [[0, 1.6], [3, 1.6], [6, 3.6], [10, 1.6], [12, 1.6], [14, 1.6]] as const;
  for (const [step, length] of chords) {
    track.add(at + step * tick, length * tick, 0.21, t => {
      const p = 2 * f * t;
      const strings = wave(p) + 0.8 * wave(1.502 * p) + 0.56 * wave(1.993 * p) + 0.35 * wave(3.01 * p);
      return exp(-(lift ? 1.6 : 6) * t) * tanh(1.9 * strings + 0.5 * exp(-80 * t) * track.noise());
    });
    track.add(at + step * tick + 0.009, length * tick, 0.085, t =>
      exp(-4 * t) * (wave(4 * f * t) + wave(hz(third) * t) + wave(hz(fifth) * t)));
  }
}

type Phrase = [step: number, note: number, ticks: number][];
const hook: Phrase = [[0, 76, 3], [3, 71, 1.5], [6, 74, 2], [8, 76, 1.6], [10, 79, 3], [13, 78, 1], [14, 74, 2]];
const answer: Phrase = [[0, 76, 5], [6, 74, 1.6], [8, 71, 2.6], [11, 67, 1], [12, 69, 2], [14, 71, 2]];
const climb: Phrase = [[0, 71, 2], [2, 74, 1], [3, 79, 3], [6, 81, 2], [8, 83, 4], [12, 81, 1.6], [14, 79, 1.6]];
const score: [root: number, third: number, fifth: number, melody: Phrase][] = [
  [40, 67, 71, hook],
  [36, 64, 67, answer],
  [43, 71, 74, climb],
  [38, 66, 69, [[0, 78, 4], [5, 81, 2], [7, 76, 2], [10, 74, 3], [14, 71, 1], [15, 74, 1]]],
  [40, 67, 71, hook],
  [36, 64, 67, answer],
  [45, 72, 76, [[0, 72, 3], [3, 76, 2], [6, 79, 3], [9, 76, 1], [10, 81, 3], [13, 79, 1], [14, 76, 2]]],
  [35, 63, 66, [[0, 75, 4], [4, 78, 1.8], [6, 83, 5], [12, 78, 2], [14, 75, 2]]],
  [36, 64, 67, [[0, 76, 6], [6, 79, 4], [10, 84, 5]]],
  [38, 66, 69, [[0, 81, 5], [6, 78, 3], [9, 76, 1], [10, 74, 3], [14, 78, 2]]],
  [40, 67, 71, [[0, 79, 6], [6, 83, 3], [9, 79, 1], [10, 86, 5]]],
  [43, 71, 74, [[0, 83, 5], [6, 81, 2], [8, 79, 3], [11, 74, 1], [12, 71, 2], [14, 74, 2]]],
  [36, 64, 67, hook],
  [45, 72, 76, [[0, 76, 4], [4, 79, 1.8], [6, 81, 3], [10, 84, 3], [13, 83, 1], [14, 81, 2]]],
  [38, 66, 69, [[0, 78, 3], [3, 74, 2], [6, 78, 2], [8, 81, 3], [11, 78, 1], [12, 86, 4]]],
  [35, 63, 66, [[0, 83, 5], [6, 78, 3], [10, 75, 2], [12, 71, 2], [14, 75, 2]]],
];

const variations: [number[], Phrase][] = [
  [[6, 1, 2, 3], [[0, 72, 5], [6, 71, 1], [7, 69, 4], [12, 64, 2], [14, 67, 2]]],
  [[0, 6, 1, 7], [[1, 64, 2], [4, 67, 2], [7, 71, 1], [8, 72, 3], [12, 71, 1], [14, 69, 2]]],
  [[8, 2, 9, 0], [[0, 76, 8], [9, 74, 2], [12, 79, 4]]],
  [[6, 3, 7, 7], [[0, 69, 2], [3, 72, 2], [6, 71, 2], [8, 69, 3], [11, 66, 3], [14, 63, 2]]],
  [[1, 3, 0, 2], [[0, 79, 7], [8, 76, 2], [10, 74, 5]]],
  [[6, 6, 1, 3], [[0, 72, 12], [12, 76, 2], [14, 79, 2]]],
  [[2, 3, 0, 0], [[0, 83, 5], [6, 81, 3], [10, 79, 5]]],
  [[1, 6, 7, 7], [[0, 67, 4], [4, 69, 4], [8, 71, 4], [12, 75, 4]]],
  [[0, 0, 1, 3], [[0, 76, 2], [3, 71, 1], [4, 76, 3], [7, 79, 2], [10, 81, 3], [13, 83, 3]]],
  [[2, 1, 6, 3], [[0, 74, 3], [3, 76, 2], [6, 79, 4], [10, 76, 3], [14, 72, 2]]],
  [[1, 3, 0, 6], [[0, 84, 6], [6, 83, 2], [9, 79, 1], [10, 76, 6]]],
  [[1, 3, 7, 0], [[0, 79, 2], [3, 76, 3], [6, 74, 2], [8, 71, 3], [12, 76, 4]]],
];
for (const [group, [changes, motif]] of variations.entries()) {
  for (const [bar, id] of changes.entries()) {
    const [root, third, fifth, answer] = score[id]!;
    const phrase: Phrase = bar === 0 ? motif : bar === 1 ? answer :
      bar === 2 ? motif.map(([s, n, l]) => [s, n - 12, l]) :
      [[0, fifth, 3], [3, third, 1.5], [6, root + 36, 4], [10, fifth, 3], [13, group % 2 ? 75 : 74, 3]];
    score.push([root, third, fifth, phrase]);
  }
}

const mixes = ["RaceTheme", "RaceLead", "RaceBoost", "RaceDraft", "RaceFinal"] as const;
type Mix = typeof mixes[number];
const cueStarts = [12, 24, 36, 48, 60, 72, 84];

function theme(mix: Mix) {
  const track = new Track(score.length * 16 * tick, true);
  for (const [bar, [root, third, fifth, melody]] of score.entries()) {
    const at = bar * 16 * tick;
    const lift = (bar >= 8 && bar < 12) || (bar >= 32 && bar < 48);
    const breakdown = bar >= 32 && bar < 40 && mix !== "RaceFinal";
    const pursuit = mix === "RaceDraft";
    const fill = bar % 4 === 3;
    rhythm(track, at, root, third, fifth, lift);
    if (lift) {
      const arp = [root + 24, fifth, third, fifth + 12, root + 36, fifth, third + 12, fifth];
      for (const [i, note] of arp.entries()) {
        track.add(at + (2 * i + 1) * tick, 0.19, 0.115, t =>
          exp(-21 * t) * (wave(hz(note) * t) + 0.37 * wave(2.002 * hz(note) * t)));
      }
    }
    for (const [step, note, length] of melody) {
      lead(track, at + step * tick, length * tick + 0.025, note, pursuit ? 0.07 : mix === "RaceLead" ? 0.14 : 0.25);
      if (lift) lead(track, at + step * tick, length * tick, note - 12, 0.115);
    }
    if (mix === "RaceLead") {
      const counter = bar % 2 ? [third + 12, fifth + 12, root + 36, fifth] : [root + 36, fifth + 12, third + 12, fifth];
      for (const [i, note] of counter.entries()) lead(track, at + i * 4 * tick, 3.85 * tick, note, 0.23);
    }
    if (pursuit) {
      for (let i = 0; i < 16; i++) {
        const f = hz(i % 4 === 3 ? fifth : root + 24);
        track.add(at + tick * i, tick, 0.4, t => exp(-18 * t) * tanh(2.4 * wave(f*t) + 0.78 * wave(2*f*t)));
      }
    }
    if (mix === "RaceBoost") {
      const chord = [root + 12, fifth - 12, root + 24, third, fifth, root + 36];
      for (const [step, voice] of [0, 1, 2, 0, 1, 2, 3, 4, 0, 1, 2, 3, 1, 2, 4, 5].entries()) {
        const freq = hz(chord[voice]!);
        track.add(at + step * tick, 1.86 * tick, step % 4 === 0 ? 0.34 : 0.25, t => {
          const p = freq * t;
          return exp(-13*t) * tanh(wave(p) + 0.6*wave(1.006*p) + 0.45*wave(2*p));
        }, 0.006, 0.05);
      }
    }
    if (bar % 8 === 7) {
      for (const note of [root + 24, third, fifth]) {
        const f = hz(note);
        track.add(at + 8*tick, 9*tick, 0.095, t => wave(f*t) + 0.62*wave(0.996*f*t), 7*tick, 2*tick);
      }
    }
    if (mix === "RaceFinal" || bar >= 56) {
      for (const step of [2, 5, 7, 10, 13, 15]) kick(track, at + tick * step, 0.74);
      for (const step of [1, 3, 7, 9, 11, 15]) cymbal(track, at + tick * step, 0.084, 0.24);
      for (const step of [2, 10]) snare(track, at + tick * step, 0.72);
    }
    const kicks = breakdown ? [0, 7] : fill ? [0, 6, 8, 11] : bar % 4 === 2 ? [0, 3, 6, 8, 12, 14] : [0, 4, 8, 12];
    for (const step of kicks) kick(track, at + step * tick, step % 4 === 0 ? 1 : 0.79);
    snare(track, at + (breakdown ? 8 : 4) * tick);
    if (!breakdown) snare(track, at + 12 * tick);
    if (bar % 4 === 0) cymbal(track, at, 1.24, 0.23);
    for (let step = 0; step < 16; step += 2) {
      const open = step % 4 === 2;
      cymbal(track, at + step * tick, open ? 0.175 : 0.068, open ? 0.19 : 0.14);
    }
    if (bar % 8 === 3) {
      for (const step of [10, 13.5, 14, 15]) snare(track, at + step * tick, step === 10 ? 0.43 : 0.66);
    } else if (fill) {
      for (const [i, note] of [55, 52, 47, 43].entries()) {
        track.add(at + (12 + i) * tick, 0.22, 0.48, t =>
          exp(-14 * t) * wave(hz(note) * t + 1.1 * (1 - exp(-49 * t))));
      }
    }
  }
  const pcm = track.wav(1);
  const length = mix === "RaceBoost" || mix === "RaceDraft" ? 12 : 24;
  for (const start of [0, ...cueStarts]) {
    const trim = start ? `atrim=start=${start}:duration=${length + 0.35},asetpts=PTS-STARTPTS,afade=t=in:d=0.002,` : "";
    const encoded = Bun.spawnSync(["ffmpeg", "-v", "error", "-i", "pipe:0", "-af", trim + "volume=-4dB", "-c:a", "libopus",
      "-b:a", "24k", "-vbr", "off", "-application", "audio", "-fflags", "+bitexact", "-flags:a", "+bitexact",
      "-f", "opus", "pipe:1"], { stdin: pcm });
    if (encoded.exitCode) throw new Error(encoded.stderr.toString());
    writeFileSync(import.meta.dir + "/resources/audio/" + mix + (start || "") + ".ogg", encoded.stdout);
  }
}

function turbine(track: Track, at: number, duration: number, level: number) {
  let prev = 0, prev2 = 0;
  track.add(at, duration, level, t => {
    const u = t / duration;
    const speed = 1 - exp(-3.5 * u * u);
    const angle = 2 * PI * (380 + 3260 * speed) / rate;
    const damping = 0.93;
    const air = 2 * damping * Math.cos(angle) * prev - damping ** 2 * prev2 + 0.54 * sin(angle) * track.noise();
    prev2 = prev;
    prev = air;
    const p = duration * (74 * u + 515 * u ** 2);
    const motor = wave(p) + 0.56 * wave(2.01 * p) + 0.34 * wave(3.027 * p) + 0.26 * wave(5.1 * p);
    return (0.45 + 0.55 * wave(0.5 * u)) * (air + 0.54 * motor + 0.26 * track.noise());
  }, 0.018, duration * 0.32);
}

function exhaust(track: Track, at: number, duration: number, level: number) {
  const chamber = track.band(670, 270);
  const blades = track.band(1280, 580);
  const air = track.band(2580, 1460);
  let spin = 0;
  track.add(at, duration, level, t => {
    spin += (93 + 7 * wave(1.42 * t) + 5 * wave(3.1 * t) + 13 * track.noise()) / rate;
    const pressure = 0.88 + 0.21 * wave(2.67 * t) + 0.07 * wave(7.3 * t);
    const flow = 0.78 + 0.32 * wave(spin) + 0.17 * wave(2.07 * spin);
    return pressure * (flow * (0.86 * chamber() + 0.92 * blades()) + 0.45 * air());
  }, 0.004, 0.01);
}

function thrust() {
  const track = new Track(0.48);
  const pressure = track.band(398, 132);
  track.add(0, 0.21, 0.82, t => pressure() * exp(-12*t), 0.019, 0.110);
  exhaust(track, 0.012, 0.235, 0.52);
  turbine(track, 0.018, 0.46, 0.84);
  track.save("RaceThrust");
}

function grid() {
  const flyover = 2.04;
  const launch = flyover + 2.4;
  const track = new Track(launch + 0.4);
  const duct = track.band(247, 125);
  const fan = track.band(643, 340);
  const low = track.band(144, 74);
  let turbinePhase = 0;
  track.add(0, flyover, 0.32, t => {
    const u = t / flyover;
    turbinePhase += (47 + 2.6*wave(1.8*t) + 9*u + 5*track.noise()) / rate;
    const spool = wave(turbinePhase) + 0.42*wave(2*turbinePhase + 0.45);
    return (0.1+u*0.9) * (low() + (0.78+0.39*spool)*duct() + u*(fan()*0.37 + spool*0.34));
  }, 0.19, 0.045);
  const inlet = track.band(336, 156);
  const manifold = track.band(825, 385);
  let spin = turbinePhase;
  track.add(flyover, 2.8, 0.42, t => {
    const throttle = t < 2.4 ? 0.18 * t + 0.25 * (1 - wave(1.25 * t + 0.25)) : 1;
    spin += (40 + 81 * throttle + 8 * track.noise()) / rate;
    const flow = 0.62 + 0.37*wave(spin) + 0.19*wave(2.04*spin);
    return (0.53 + throttle) * (flow * (inlet() + 0.68 * manifold()) + 0.33*wave(2*spin));
  }, 0.024, 0.12);
  for (let i = 0; i <= 3; i++) {
    const at = flyover + i*0.8;
    const seat = track.band(270 + 33*i, 118);
    const vent = track.band(1270 + 97*i, 580);
    track.add(at, 0.34, 0.83, t => {
      const p = (91 + 7*i)*t + 1.83*(1-exp(-38*t));
      return exp(-11*t)*(0.69*seat() + 0.42*wave(2*p) + 0.32*wave(3*p));
    }, 0.016, 0.15);
    track.add(at + 0.027, 0.28, 0.27, t => exp(-8*t)*vent(), 0.043, 0.17);
  }
  exhaust(track, launch, 0.4, 0.76);
  track.save("RaceGrid", 0.14);
}

function crash() {
  const track = new Track(0.58);
  track.add(0, 0.32, 1.16, t => exp(-17 * t) * (track.noise() + wave(87 * t + 3 * (1 - exp(-72 * t)))), 0.0004);
  for (const f of [309, 763, 1321, 2173, 3383]) {
    track.add(0, 0.44, 0.34, t => exp(-11 * t) * wave(f * t + 0.12 * wave(64 * t)), 0.001);
  }
  track.add(0.03, 0.39, 0.52, t => {
    const p = 1740 * t - 1280 * t ** 2 + 0.23 * wave(45 * t);
    const grind = track.noise() + 0.52 * wave(p) + 0.38 * wave(1.78 * p);
    return (0.62 + 0.23 * wave(72 * t) + 0.15 * wave(137 * t)) * grind;
  }, 0.016, 0.2);
  for (let i = 0; i < 17; i++) {
    const at = 0.09 + i * 0.026 + 0.011 * track.noise();
    const f = 2320 + 1570 * track.noise();
    track.add(at, 0.076, 0.32 - 0.014 * i, t =>
      exp(-63 * t) * (wave(f * t) + 0.6 * wave(1.63 * f * t) + track.noise()), 0.0004);
  }
  track.save("RaceCrash", 0.14);
}

function finish() {
  const track = new Track(3.2);
  const chords = [
    [0, 3, 40, 64, 68, 71],
    [3, 1, 40, 68, 71, 76],
    [4, 2, 45, 69, 73, 76],
    [6, 2, 47, 71, 75, 78],
    [8, 3, 45, 73, 76, 81],
    [11, 1, 47, 71, 75, 78],
    [12, 12, 40, 71, 76, 80, 83],
  ] as const;
  for (const [step, length, bass, ...notes] of chords) {
    const at = step / 8;
    kick(track, at, 0.8);
    track.add(at, length / 8, 0.42, t => exp(-2.8 * t) * (wave(hz(bass) * t) + wave(2 * hz(bass) * t)));
    for (const note of notes) {
      lead(track, at, length / 8, note, 0.175);
    }
  }
  for (const at of [0, 1, 1.5]) cymbal(track, at, 1, 0.27);
  for (const at of [0.25, 0.75, 1.25, 1.3125, 1.375, 1.4375]) snare(track, at, 0.64);
  for (const [i, note] of [76, 80, 83, 88, 92, 95, 100].entries()) {
    track.add(1.5 + i / 12, 1.1, 0.19, t => exp(-5 * t) * (wave(hz(note) * t) + 0.3 * wave(2 * hz(note) * t)));
  }
  track.save("RaceFinish");
}

if (!Bun.argv.includes("--cues")) {
  for (const mix of mixes) theme(mix);
  const cues = mixes.flatMap(mix => cueStarts.map(start => mix + start));
  writeFileSync(import.meta.dir + "/resources/audio/phrases.xml", [
    "<resources>", "    <audios>",
    ...cues.map(id => `        <audio id="${id}" filename="${id}.ogg"/>`),
    "    </audios>", "</resources>", ""
  ].join("\n"));
}
thrust();
grid();
crash();
finish();
