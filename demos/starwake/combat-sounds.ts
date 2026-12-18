import { rate, Track } from "./sounds.ts";

const { exp, sin, PI } = Math;
const wave = (cycles: number) => sin(2 * PI * cycles);

function drift(name: "RaceStrain" | "RaceRelease") {
  const loaded = name === "RaceStrain";
  const track = new Track(0.64);
  const tread = track.band(340, 170);
  const slip = track.band(950, 410);
  const air = track.band(1780, 680);
  let shaft = 0;
  track.add(0, 0.64, loaded ? 0.47 : 0.63, t => {
    const surge = 1 - exp(-6 * t);
    const flutter = wave(13 * t + 0.16 * wave(4 * t));
    const hz = loaded ? 126 - 48 * surge + 5 * flutter : 78 + 156 * surge;
    shaft += hz / rate;
    const rotor = wave(shaft) + 0.48 * wave(2 * shaft + 0.07 * flutter);
    const vanes = wave(5 * shaft + 0.17 * wave(shaft));
    const scrub = (1 + 0.16 * flutter) * (tread() + 0.73 * slip());
    const vent = air() * (0.8 + 0.2 * vanes);
    if (loaded) {
      return exp(-((t / 0.36) ** 4)) * (0.6 * rotor + scrub + 0.24 * vanes + 0.36 * vent);
    }
    return exp(-((t / 0.31) ** 3)) * (0.71 * rotor + 0.3 * vanes + (1.4 - surge) * scrub + surge * vent);
  }, loaded ? 0.048 : 0.026, 0.18);
  track.save(name);
}

function strike() {
  const track = new Track(0.64);
  const chamber = track.band(310, 180);
  const rush = track.band(910, 530);
  const wake = track.band(240, 150);
  track.add(0, 0.64, 1.28, t => {
    const pulse = 68 * t + 5 * (1 - exp(-31 * t));
    const pressure = wave(pulse) + 0.56 * wave(2.06 * pulse) + 0.32 * wave(3 * pulse);
    const swish = wake() * wave(430 * t + 125 * (1 - exp(-10 * t)));
    return exp(-15 * t) * pressure + exp(-9 * t) * chamber() +
      (1 - exp(-22 * t)) * exp(-10 * t) * (1.3 * rush() + 1.65 * swish);
  }, 0.016, 0.24);
  track.save("RaceStrike");
}

function detonation() {
  const track = new Track(0.88);
  const rumble = track.band(96, 64);
  const exhaust = track.band(252, 156);
  const roar = track.band(670, 460);
  const jet = track.band(1430, 690);
  track.add(0, 0.88, 1.05, t => {
    const pulse = 46 * t + 4.6 * (1 - exp(-23 * t));
    const surge = wave(pulse) + 0.62 * wave(2 * pulse) + 0.34 * wave(3.08 * pulse);
    const flow = (1 + 0.19 * wave(pulse)) * (roar() + 0.55 * jet());
    const plume = exp(-2.7 * t) * (rumble() + exhaust()) + exp(-4 * t) * flow;
    return exp(-8 * t) * surge + exp(-((t / 0.58) ** 4)) * plume;
  }, 0.026, 0.35);
  track.save("RaceDetonation");
}

drift("RaceStrain");
drift("RaceRelease");
strike();
detonation();
