import { parseArgs } from "node:util";

type Point = [x: number, y: number, kind: number];
type Layout = { name: string; spine: [number, number][]; signature: number[] };
const layouts: Layout[] = [
  { name: "Low Tide", signature: [6, 8], spine: [[60,300],[148,312],[212,274],[244,210],[302,148],[386,132],[395,210],[338,273],[250,315]] },
  { name: "Relay", signature: [7, 9], spine: [[64,200],[137,137],[235,130],[324,141],[393,210],[345,286],[250,315],[148,295],[98,247]] },
  { name: "Sundial", signature: [3, 6], spine: [[347,304],[397,237],[346,147],[243,128],[133,143],[66,209],[119,298],[207,298],[266,224],[195,195]] },
  { name: "Icefall", signature: [1, 7], spine: [[397,133],[275,131],[173,145],[76,174],[75,236],[164,240],[250,199],[335,241],[302,307],[174,320]] },
  { name: "New Arc", signature: [4, 6], spine: [[96,320],[65,222],[99,139],[163,182],[200,260],[246,301],[307,265],[335,192],[369,136],[399,216],[390,311]] },
  { name: "Meridian", signature: [2, 7], spine: [[85,140],[164,196],[122,253],[65,305],[165,320],[251,272],[299,198],[396,138],[312,127],[228,158],[212,231]] },
  { name: "Orbit", signature: [5, 6], spine: [[390,296],[293,302],[188,312],[82,282],[71,204],[145,145],[231,131],[322,152],[381,212],[297,248],[199,230],[144,191]] },
  { name: "Redshift", signature: [7, 3, 7], spine: [[63,153],[156,139],[231,194],[318,243],[406,298],[320,315],[226,299],[140,249],[66,285],[116,204],[245,145],[378,136]] },
  { name: "Vortex", signature: [5, 2, 7], spine: [[126,305],[64,237],[146,173],[244,126],[330,157],[392,232],[322,307],[235,316],[163,254],[222,199],[302,222],[356,172],[398,121]] },
  { name: "Tungsten", signature: [6, 1, 5], spine: [[66,305],[101,202],[171,139],[248,163],[312,230],[388,305],[394,214],[335,129],[271,198],[204,275],[127,298],[86,225],[69,129]] },
  { name: "Darkstar", signature: [7, 5, 6, 2], spine: [[405,206],[352,129],[271,132],[195,182],[112,213],[62,294],[163,310],[217,243],[280,240],[337,311],[401,272],[315,180],[176,131],[57,147]] },
  { name: "Zenith", signature: [5, 7, 2, 7], spine: [[65,317],[155,302],[243,220],[337,142],[406,195],[346,273],[247,314],[130,234],[63,149],[164,130],[256,158],[313,221],[274,282],[188,247],[85,201]] },
];
const minimum = [128, 768, 896, 576, 1152, 1536, 960, 896, 448, 448];
const lanes = [
  -.55, .54, 0, -.53, .54, -.55, 0, .52, .38, -.33, 0, .52, .36, -.54, 0, -.52,
  -.46, 0, .43, -.31, 0, -.48, 0, .51, -.5, -.3, 0, .41, -.45, .5, -.34, 0,
  .54, 0, -.47, -.27, .31, .52, 0, -.54, 0, .53, .41, -.48, -.3, .51, 0, -.37,
];

function random(seed: number) {
  return () => {
    seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
    return seed / 4294967296;
  };
}
const clamp = (x: number, min: number, max: number) => Math.min(max, Math.max(min, x));
const average = (values: number[]) => values.reduce((a, b) => a + b, 0) / values.length;

export function course(points: Point[]) {
  let metres = 0;
  const edges = points.slice(1).map(([x, y, kind], i) => {
    const dx = x - points[i]![0], dy = y - points[i]![1];
    const narrow = kind === 3 && points[i+2]?.[2] === 9;
    const length = Math.max(narrow ? 1088 : minimum[kind]!, Math.round(Math.hypot(dx, dy) * 5 / 64) * 64);
    const start = metres;
    metres += length;
    const air = kind === 3 ? Math.min(length - 192, 896) : 0;
    return { kind, start, length, narrow, end: metres, air, heading: Math.atan2(dy, dx), entry: 0, exit: 0 };
  });
  for (let i = 1; i < edges.length; i++) {
    const a = edges[i-1]!, b = edges[i]!;
    let turn = b.heading - a.heading;
    if (turn > Math.PI) turn -= 2 * Math.PI;
    if (turn < -Math.PI) turn += 2 * Math.PI;
    a.exit = b.entry = clamp(turn * .67, -1, 1);
  }
  const pads = [];
  for (let i = 0, at = 310; at < metres; i++, at += 400) {
    const kind = edges.find(edge => at < edge.end)!.kind;
    const lane = kind === 7 ? (i % 2 ? -.53 : .53) : lanes[i % lanes.length]!;
    pads.push({ at, lane, repair: kind === 9 || (kind !== 8 && kind !== 7 && i % 4 === 2) });
  }
  return { edges, metres, pads };
}
type Track = ReturnType<typeof course>;

const tick = 40;
const seconds = tick / 1000;
function pack(leaderPace = 286) {
  return [245, 263, 277, 281, leaderPace].map((pace, i) => {
    const lead = [33, 61, 87, 119, 151][i]!, surge = [0, 0, 0, 44, 54][i]!;
    const lane = [-.56, .49, -.08, .61, -.57][i]!;
    const position = new Float64Array(120000 / tick + 1);
    const line = new Float64Array(position.length);
    for (let j = 0; j < position.length; j++) {
      const t = j * seconds;
      const motion = t < 1.2 ? t * t / 2.4 : t - .6;
      position[j] = lead + motion * pace + Math.min(motion, 15) * surge;
      line[j] = lane * .72 + .30 * Math.sin(t * 1.14 + i * 2.6);
    }
    return { position, line };
  });
}
const stock = pack();

const pilots = {
  rookie: { cadence: 11, noise: .45, aim: .58, reserve: 60, lookahead: 140 },
  club: { cadence: 7, noise: .3, aim: .8, reserve: 35, lookahead: 172 },
  ace: { cadence: 4, noise: .11, aim: 1, reserve: 20, lookahead: 208 },
};
type Driver = keyof typeof pilots;
type Policy = "race" | "safe" | "recover" | "idle" | "spam" | "wall" | "weave";

function separation(line: number, target: number, tube: boolean) {
  const diff = line - target;
  return tube ? (diff > 1 ? diff - 2 : diff < -1 ? diff + 2 : diff) * 2.1 : diff;
}

export function race(track: Track, driver: Driver, seed: number, tune = 0, policy: Policy = "race", rivals = stock, tunedBoost = false) {
  const rng = random(seed);
  const pilot = pilots[driver];
  const { metres, edges, pads } = track;
  let d = 0, speed = 0, line = 0, target = 0, energy = 100, boost = 0, damage = 0;
  let edge = 0, nextPad = 0, draft = 0, touching = 0, kick = 0, branch = 0, drift = 0;
  let velocity = 0, slide = 0, charge = 0, gripAt = 0, counter = false, railDrain = 0, pit = 0, slides = 0;
  let passes = 0, hits = 0, pickups = 0, paid = 0, drafts = 0, cuts = 0, rank = 6, atUnlock = 6;
  let free = 0, samples = 0, sum = 0, squares = 0, travelled = 0, frame = 0;
  let tube = false, flying = false;
  function grip(clean: boolean) {
    if (clean && counter && charge >= 180 && speed < 555.55556) {
      boost = Math.max(boost, 480 + charge);
      speed += charge * .085;
      slides++;
    }
    drift = charge = 0;
    gripAt = frame * tick + 280;
    velocity *= .5;
  }
  function scrape(side: number) {
    if (drift) grip(false);
    hits++;
    energy -= 10;
    damage = 870;
    boost = kick = 0;
    speed *= .69;
    target = clamp(line - side * .46, -1, 1);
  }
  while (energy > 0 && d < metres) {
    frame++;
    if (frame >= rivals[0]!.position.length) throw new Error("Race exceeded 120 seconds");
    const e = edges[edge]!;
    const along = d - e.start, left = e.end - d;
    const t = along / e.length;
    const bend = (t < .5 ? e.entry : e.exit) * (2 * t - 1) ** 2;
    const pad = pads[nextPad];
    const gap = pad ? pad.at - d : Infinity;
    const recovering = policy === "recover" && d < metres / 3;
    const auto = policy === "race" || policy === "safe" || (policy === "recover" && !recovering);
    if (frame % pilot.cadence === 1) {
      if (auto) {
        let aim = pad && gap < pilot.lookahead && (driver !== "rookie" || rng() > .45) ? pad.lane : 0;
        if (e.kind === 7 && left > 128) aim = policy === "safe" || driver === "rookie" ? -.4 : .5;
        if (flying && left - (e.length - e.air) / 2 < 90 && driver !== "rookie") aim = 0;
        if (driver === "ace" && draft > 0 && gap > 165) {
          for (const rival of rivals) {
            const delta = rival.position[frame-1]! - d;
            if (delta > 16 && delta < 74) aim = rival.line[frame-1]!;
          }
        }
        const correction = (flying ? .13 : .45) * bend * pilot.aim;
        const steer = tube ? -separation(line, aim, true) / (2.1 * 2.8 * seconds * pilot.cadence) : aim + correction;
        target = clamp(steer + pilot.noise * (2 * rng() - 1), -1, 1);
        if (drift && driver !== "rookie") target = slide >= 320 ? 0 : -.26 * drift;
      } else {
        target = policy === "wall" || recovering ? 1 : policy === "weave" ? (frame % 16 < 8 ? 1 : -1) : 0;
      }
    }
    if (d >= metres / 3 && !boost && energy > 20 && speed < 555.55556 &&
        (policy === "spam" || (auto && frame % pilot.cadence === 1 && energy > pilot.reserve && (gap > 160 || pad?.repair)))) {
      energy -= 20;
      boost = 1520;
      paid++;
    }
    let rail = false;
    if (tube) {
      const remaining = left - 384;
      if (remaining < 110) line *= Math.max(0, 1 - speed * seconds / remaining);
      else if (Math.abs(target) >= .08) line += target * seconds * 2.8;
      if (line > 1) line -= 2;
      if (line < -1) line += 2;
    } else {
      const push = kick * Math.max(0, damage - 510) / 360;
      const delta = target - (flying ? .13 : .45) * bend * Math.min(1, speed / 250) - line + push - (e.kind === 6 ? .12 * line : 0);
      const automatic = speed > 315 && Math.abs(target) > .77 && Math.abs(bend) > .75 && Math.abs(delta) > .75;
      const flick = auto && driver === "ace" && e.kind !== 7 && Math.abs(bend) > .44 && gap > 155 && Math.abs(line) < .55;
      if (!drift && !flying && speed >= 160 && damage <= 380 && frame * tick >= gripAt && (automatic || flick)) {
        drift = Math.sign(flick ? bend : target);
        slide = charge = 0;
        counter = false;
        velocity += drift * 1.15;
      }
      if (drift) {
        slide += tick;
        if (target * drift < -.16) counter = true;
        if (Math.abs(bend) > .22 && speed > 170 && Math.abs(line) < .9) {
          charge = Math.min(960, charge + (counter ? 2 : 1) * tick);
        }
        if ((Math.abs(target) < .18 && slide >= 230 && (counter || slide > 460)) || slide >= 1900) {
          grip(Math.abs(target) < .18 && Math.abs(line) < .78 && slide < 1900);
        }
      }
      const pull = drift ? delta * 5.3 + drift * (counter ? .21 : .84) : delta * 8.4;
      velocity += (pull - velocity) * seconds * (flying ? 9 : drift ? 5 : 14);
      line += velocity * seconds;
      const bound = e.kind === 6 ? 1 : .92;
      if (Math.abs(line) > bound) {
        const side = Math.sign(line);
        line = side * bound;
        velocity = 0;
        if (e.kind === 6) velocity = -side * .9;
        else if (drift === side && speed > 185) {
          rail = true;
          railDrain += tick;
          energy -= Math.floor(railDrain / 32);
          railDrain %= 32;
        } else if (!flying && !damage) scrape(side);
      }
    }
    boost = Math.max(0, boost - tick);
    damage = Math.max(0, damage - tick);
    let limit = boost ? 356 : 262 - (tube || flying ? 0 : 40 * line * line);
    if (!boost || tunedBoost) limit += 3.5 * tune;
    let thrust = boost ? 390 : 202 - 11 * tune;
    if (drift && charge) {
      limit = boost ? 444.44444 : 277.77778;
      thrust += 12 - tune * 3;
    }
    if (rail) {
      limit = 504;
      thrust = 155;
    }
    if (flying) thrust += 50;
    if (!boost && e.kind === 2 && along > 160 && left > 64) {
      limit -= 32 * Math.sin(2 * Math.PI * (along - 160) / (e.length - 224));
    }
    speed += clamp(limit - speed, -(rail ? 40 : 126) * seconds, thrust * seconds);
    const step = seconds * speed;
    if (e.kind === 7 && along >= 128 && left > 128) {
      if (!branch) {
        branch = line > .17 ? 1 : -1;
        if (branch === 1) cuts++;
      }
      if (branch === 1 && (line < .18 || line > .83)) {
        if (!damage) scrape(line > .83 ? 1 : -1);
        line = clamp(line, .18, .83);
        velocity = 0;
      } else if (branch === -1 && line > -.1) {
        line = -.1;
        velocity = 0;
      }
    } else branch = 0;
    const progress = branch === 1 ? step / .82 : step;
    travelled += Math.min(step, metres - d);
    d += progress;
    if (d >= e.end && d < metres) edge++;
    const current = edges[edge]!;
    const offset = d - current.start;
    const nowTube = current.kind === 5 && offset >= 96 && d < current.end - 384;
    if (tube && !nowTube) line = target = 0;
    if (!tube && nowTube) line *= .42;
    const airborne = offset >= (current.length - current.air) / 2 && offset < (current.length + current.air) / 2;
    if ((!tube && nowTube) || (!flying && airborne)) {
      if (drift) grip(false);
      velocity *= .25;
    }
    tube = nowTube;
    if (flying && !airborne) {
      if (e.narrow && Math.abs(line) > .56) {
        const side = Math.sign(line);
        line = side * .5;
        velocity = -side;
        if (!damage) scrape(side);
      } else if (Math.abs(line) < .3 && !damage) boost = Math.max(boost, e.narrow ? 1400 : 900);
    }
    flying = airborne;
    if (pad && (d >= pad.at || (pad.repair && pad.at - d < 112))) {
      if (Math.abs(separation(line, pad.lane, tube)) < .36) {
        if (!pit) pickups++;
        if (pad.repair) {
          const gain = Math.floor(pit / 12);
          pit = Math.min(420, pit + tick);
          energy = Math.min(100, energy + Math.floor(pit / 12) - gain);
        } else if (speed < 555.55556) boost = Math.max(boost, 1200);
      }
      if (d >= pad.at) {
        nextPad++;
        pit = 0;
      }
    }
    let near = 0, place = 1, drafting = false;
    for (let i = 0; i < rivals.length; i++) {
      const rival = rivals[i]!;
      const delta = rival.position[frame]! - d;
      if (delta > 0) place++;
      if (delta <= -8 || delta >= 74) continue;
      const lateral = separation(line, rival.line[frame]!, tube);
      if (delta > 10) {
        if (Math.abs(lateral) < .26) drafting = true;
      } else if (Math.abs(lateral) < .36) {
        near |= 1 << i;
        if (!(touching & (1 << i)) && !damage && !boost) {
          const closing = (progress - (rival.position[frame]! - rival.position[frame-1]!)) / seconds;
          const hard = delta > 0 && closing > 0 && Math.abs(lateral) < .19;
          const side = Math.abs(lateral) < .04 ? (line > 0 ? -1 : 1) : Math.sign(lateral);
          kick = side * (hard ? .28 : .43);
          speed *= hard ? .86 - Math.min(120, closing) * .001 : .955;
          energy -= hard ? 9 : 3;
          damage = 870;
          hits++;
        }
      }
    }
    touching = near;
    draft = drafting && !boost && !damage ? draft + tick : 0;
    if (draft >= 680) {
      boost = 960;
      draft = 0;
      drafts++;
    }
    passes += Math.max(0, rank - place);
    rank = place;
    if (d < metres / 3) atUnlock = rank;
    if (frame * tick > 2000) {
      samples++;
      sum += speed;
      squares += speed * speed;
      if (!damage && speed >= 245) free++;
    }
  }
  const wreck = energy <= 0;
  return { ms: frame * tick, wreck, metres: travelled, hits, passes, rank, pickups, paid, cuts, drafts, slides, energy,
    comeback: !wreck && atUnlock > 3 && rank === 1, behind: atUnlock > 3,
    flow: free / samples, spread: Math.sqrt(Math.max(0, squares / samples - (sum / samples) ** 2)) };
}

type Result = ReturnType<typeof race>;
type Run = typeof race;
const cost = (r: Result) => r.wreck ? 120000 : r.ms;

function evaluate(track: Track, seed: number, trials: number, run: Run) {
  const rookies: Result[] = [], club: Result[] = [], aces: Result[] = [], safe: Result[] = [], recovery: Result[] = [];
  for (let i = 0; i < trials; i++) {
    const trial = seed + i * 65537;
    const tune = (i % 3 - 1) * 5;
    rookies.push(run(track, "rookie", trial, tune));
    club.push(run(track, "club", trial, tune));
    aces.push(run(track, "ace", trial, tune));
    safe.push(run(track, "ace", trial, tune, "safe"));
    recovery.push(run(track, "club", trial, tune, "recover"));
  }
  const field = [...rookies, ...club, ...aces];
  const finish = (rs: Result[]) => average(rs.map(r => Number(!r.wreck)));
  const pace = (rs: Result[]) => average(rs.map(r => r.wreck ? track.metres * 5 : r.ms));
  const aceMs = pace(aces);
  const behind = recovery.filter(r => r.behind);
  const spam = run(track, "ace", seed, 7, "spam");
  const gain = (pace(safe) - aceMs) / aceMs;
  const risk = average(aces.map((r, i) => r.hits - safe[i]!.hits));
  return {
    slides: average(aces.map(r => r.slides)), spamMs: cost(spam), flow: average(field.map(r => r.flow)),
    spread: average(field.map(r => r.spread)),
    passes: average(field.map(r => r.passes)),
    gap: pace(rookies) / aceMs - 1,
    comeback: behind.length ? behind.filter(r => r.comeback).length / behind.length : 0,
    chaseStarts: behind.length,
    rookieFinish: finish(rookies), clubFinish: finish(club), aceFinish: finish(aces),
    aceWins: average(aces.map(r => Number(!r.wreck && r.rank === 1))),
    hits: average(rookies.map(r => r.hits)), gain, risk, aceMs, clubMs: pace(club), rookieMs: pace(rookies),
  };
}

type Metrics = ReturnType<typeof evaluate>;
function score(track: Track, m: Metrics, level: number) {
  const kinds = track.edges.map(e => e.kind);
  const repeats = kinds.filter((kind, i) => kind === kinds[i-1]).length;
  const challenge = level / (layouts.length - 1);
  const targetLength = 6080 + 6100 * challenge;
  const choice = kinds.includes(7) ? 1 - Math.abs(m.gain - .025) * 25 - Math.abs(m.risk - .3) * .3 : 0;
  return 4 * m.flow + Math.min(m.passes, 6) * .4 + m.comeback + choice
    + 3 * m.aceWins + m.aceFinish * 5 + m.clubFinish * 4 + m.rookieFinish * (4 - 2 * challenge)
    + new Set(kinds).size * .35 - repeats * .7 - Math.max(0, 1.06 - m.spamMs / m.aceMs) * 40
    - Math.max(0, m.aceMs / m.clubMs - 1) * 30
    - Math.abs(m.spread - 36) / 12 - Math.abs(m.gap - (.06 + .08 * challenge)) * 16
    - Math.abs(track.metres - targetLength) / 700 - Math.abs(m.hits - (1 + challenge * 4)) * .35;
}

type Candidate = { points: Point[]; fitness: number };
function breed(layout: Layout, level: number, parents: Candidate[], rng: () => number) {
  const pick = <T>(list: T[]) => list[Math.floor(rng() * list.length)]!;
  const kinds = level < 3 ? [0, 1, 3, 4, 6, 8, 9] : [0, 1, 2, 3, 4, 5, 6, 7, 8, 9];
  const n = layout.spine.length;
  const inside = () => 2 + Math.floor(rng() * (n - 3));
  const jitter = () => Math.round(38 * rng() - 19);
  const a = parents.length && rng() > .12 ? pick(parents).points : undefined;
  const b = a && pick(parents).points;
  const split = inside();
  const points = layout.spine.map(([x, y], i): Point => {
    const inherited = (i < split ? a : b)?.[i];
    if (inherited) return [...inherited];
    return [clamp(x + jitter(), 50, 416), clamp(y + jitter(), 115, 335),
      i < 2 || i === n - 1 ? 0 : pick(kinds)];
  });
  if (a) {
    const changed = inside();
    points[changed]![2] = pick(kinds);
    const index = Math.floor(rng() * n);
    const [x, y] = layout.spine[index]!;
    points[index]![0] = clamp(x + jitter(), 50, 416);
    points[index]![1] = clamp(y + jitter(), 115, 335);
  }
  const available = points.slice(2, -1);
  for (const kind of layout.signature) {
    const point = available.find(p => p[2] === kind) ?? pick(available);
    point[2] = kind;
    available.splice(available.indexOf(point), 1);
  }
  return points;
}

function distinct(points: Point[]) {
  return points.every(([x, y], i) => points.every(([a, b], j) =>
    i === j || (x - a) ** 2 + (y - b) ** 2 >= (Math.abs(i - j) === 1 ? 40 : 24) ** 2));
}

function parTime({ rookieMs, clubMs, aceMs }: Metrics, level: number) {
  const target = level < 8 ? clubMs + (rookieMs - clubMs) * (7 - level) / 9 : clubMs + (aceMs - clubMs) * (level - 7) / 5;
  return Math.round(target / 100) * 100;
}

const probes: Policy[] = ["idle", "spam", "wall", "weave"];
function audit(track: Track, seed: number, par: number, run: Run) {
  const motion = par / 1000 - .6;
  const leaderPace = (track.metres - 151 - Math.min(15, motion) * 54) / motion;
  const adjusted = pack(leaderPace);
  const beatLeader = (driver: Driver, policy: Policy) => {
    let wins = 0;
    for (let tune = -7; tune <= 7; tune++) {
      const r = run(track, driver, seed + (tune + 7) * 65537, tune, policy, adjusted);
      if (!r.wreck && r.rank === 1) wins++;
    }
    return wins;
  };
  const parLeader = { leaderPace, rookie: beatLeader("rookie", "race"), club: beatLeader("club", "race"),
    ace: beatLeader("ace", "race"), spam: beatLeader("ace", "spam") };
  const tune = Array.from({ length: 15 }, (_, i) => {
    const trials = (boost: boolean) => Array.from({ length: 12 }, (_, j) =>
      run(track, "club", seed + j * 65537, i - 7, "race", stock, boost));
    const attempts = trials(false);
    return { tune: i - 7, meanMs: Math.round(average(attempts.map(cost))), wrecks: attempts.filter(r => r.wreck).length,
      tunedBoostMs: Math.round(average(trials(true).map(cost))) };
  });
  const best = tune.reduce((a, b) => a.meanMs < b.meanMs ? a : b);
  const exploits = probes.map(policy => {
    const attempts = tune.map(t => run(track, "ace", seed, t.tune, policy));
    const fastest = attempts.reduce((a, b) => cost(a) < cost(b) ? a : b);
    return { policy, ms: fastest.wreck ? null : fastest.ms, wins: attempts.filter(r => !r.wreck && r.rank === 1).length };
  });
  return { tune, best, exploits, parLeader };
}

export function evolve(seed: number, quick = false) {
  const rng = random(seed);
  const generations = quick ? 2 : 32, population = quick ? 8 : 64;
  let races = 0, wrecks = 0, metres = 0, candidates = 0;
  const run: Run = (...args) => {
    const result = race(...args);
    races++;
    if (result.wreck) wrecks++;
    metres += result.metres;
    return result;
  };
  const winners = layouts.map((layout, level) => {
    const seen = new Set<string>();
    let elite: Candidate[] = [];
    let initial = 0;
    for (let round = 0; round < generations; round++) {
      const pool = [...elite];
      for (let i = 0; i < population;) {
        const points = breed(layout, level, elite, rng);
        if (!distinct(points)) continue;
        const key = points.flat().join(",");
        if (seen.has(key)) continue;
        seen.add(key);
        candidates++;
        i++;
        const track = course(points);
        pool.push({ points, fitness: score(track, evaluate(track, seed, 3, run), level) });
      }
      elite = pool.sort((a, b) => b.fitness - a.fitness).slice(0, population / 4);
      if (!round) initial = elite[0]!.fitness;
    }
    const finalists = elite.map(({ points }) => {
      const track = course(points);
      const m = evaluate(track, seed ^ 0x45abd, 12, run);
      let spam = Infinity;
      for (let tune = -7; tune <= 7; tune++) spam = Math.min(spam, cost(run(track, "ace", seed, tune, "spam")));
      const margin = (spam - parTime(m, level)) / 1000;
      return { points, fitness: score(track, m, level) + 4 * Math.min(0, margin - .3) };
    });
    const { points } = finalists.sort((a, b) => b.fitness - a.fitness)[0]!;
    const track = course(points);
    const metrics = evaluate(track, seed ^ 0x7f4a7c15, 30, run);
    const par = parTime(metrics, level);
    const checks = audit(track, seed ^ 0x2d65f, par, run);
    const difficulty = metrics.rookieMs / 1000 + metrics.hits + 40 * metrics.gap + (metrics.clubMs - par) / 500;
    return { name: layout.name, route: [1, 1, ...points.flat()], metres: track.metres, par, difficulty,
      initial, evolved: elite[0]!.fitness, ...metrics, ...checks };
  }).sort((a, b) => a.difficulty - b.difficulty);
  return { seed, generations, population, candidates, races, wrecks, km: Math.floor(metres / 1000), winners };
}

type Report = ReturnType<typeof evolve>;
export function render({ winners }: Report) {
  const routes = winners.map((w, i) => "        case " + i + ": return " + JSON.stringify(w.route) + ";").join("\n");
  return `import Toybox.Lang;

const LAB_VERSION = 1;
const LAB_NAMES = ${JSON.stringify(winners.map(w => w.name))};
const LAB_PAR_MS = ${JSON.stringify(winners.map(w => w.par))};

function leagueRoute(index as Number) as Array<Number> {
    switch (index) {
${routes}
    }
    throw new InvalidValueException("Unknown league course");
}
`;
}

function summary({ seed, candidates, races, wrecks, km, winners }: Report) {
  const pct = (v: number) => (100 * v).toFixed(1) + "%";
  console.log(`Seed ${seed}, ${candidates} courses, ${races} simulated starts, ${wrecks} wrecks, ${km} km driven`);
  console.log("Course      m par s  flow SD m/s pass  gap  rally    cut hits    win tune");
  for (const w of winners) {
    console.log(w.name.padEnd(9), String(w.metres).padStart(5), (w.par / 1000).toFixed(1), pct(w.flow),
      w.spread.toFixed(1), w.passes.toFixed(1), pct(w.gap), pct(w.comeback), pct(w.gain), w.risk.toFixed(1),
      pct(w.aceWins), w.best.tune);
  }
  for (const policy of probes) {
    const matches = winners.filter(w => w.exploits.some(e => e.policy === policy && e.ms !== null && e.ms <= w.par));
    const wins = winners.reduce((n, w) => n + w.exploits.find(e => e.policy === policy)!.wins, 0);
    console.log(`${policy} beat or tied par on ${matches.length}/12, won ${wins}/180`, matches.map(w => w.name).join(", "));
  }
  const wins = (policy: "rookie" | "club" | "ace" | "spam") => winners.reduce((n, w) => n + w.parLeader[policy], 0);
  console.log(`Leader paced to par, wins per 180 starts: rookie ${wins("rookie")}, club ${wins("club")}, ace ${wins("ace")}, spam ${wins("spam")}.`);
  const mean = (tune: number) => average(winners.map(w => w.tune[tune + 7]!.meanMs));
  const best = winners[0]!.tune.map(t => t.tune).sort((a, b) => mean(a) - mean(b))[0]!;
  const tunedGain = average(winners.map(w => w.tune[7]!.tunedBoostMs - w.tune[14]!.tunedBoostMs));
  console.log(`Applying tune to boost too saves +7 an average ${Math.round(tunedGain)} ms over neutral.`);
  const advantage = Math.round(mean(0) - mean(best));
  console.log(`Best mean club tune ${best}, ${advantage} ms saved over neutral. Wrecks cost 120 s.`);
  if (advantage < tick) console.log("Keep neutral. The mean advantage is below one simulation step.");
}

if (import.meta.main) {
  const { values } = parseArgs({ args: Bun.argv.slice(2), options: {
    seed: { type: "string", default: "20261212" }, quick: { type: "boolean" }, json: { type: "boolean" },
    write: { type: "boolean" }, check: { type: "boolean" },
  } });
  const seed = Number(values.seed);
  if (!Number.isInteger(seed) || seed < 0 || seed > 0xffffffff || !values.seed?.trim()) throw new Error("Expected a 32-bit unsigned seed");
  if (values.write && (values.quick || values.check)) throw new Error("--write requires a full run without --check");
  const report = evolve(seed, values.quick);
  if (values.json) console.log(JSON.stringify(report));
  else summary(report);
  const output = import.meta.dir + "/source/LeagueData.mc";
  if (values.write) await Bun.write(output, render(report));
  if (values.check && await Bun.file(output).text() !== render(report)) throw new Error("LeagueData.mc differs");
}
