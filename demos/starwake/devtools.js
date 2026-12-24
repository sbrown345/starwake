const [GARAGE, GRID] = [0, 1];
const [QUICK, CHAMPIONSHIP, DEATH_RACE, ELIMINATOR, REVENGE, SUDDEN_DEATH, GAUNTLET, ENDLESS, SHOWCASE, TRAINING] = [0, 1, 3, 4, 5, 6, 7, 9, 11, 12];
const [ROAD, CORKSCREW, LOOP, JUMP, TUNNEL, TUBE, , FORK, BOOST_ROAD, PIT_ROAD] = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9];
const [IN_TUBE, IN_HALF_PIPE] = [4, 6];
const [TECHNICIAN, BULLY, GAMBLER, DRIFTER, HUNTER] = [0, 1, 2, 3, 4];
const BRAKING = -1, LONG_RUN = 6;
const LAP_METRES = 3200, RUN_METRES = 19200;
const PAD_FIRST = 310, PAD_SPACING = 400, PAD_HALF_WIDTH = 0.36, PIT_METRES = 112;
const CRUISE_SPEED = 262, BOOST_SPEED = 356, DRIFT_LIMIT = 277.77778, POWER_SLIDE_LIMIT = 444.44444, BOOST_CUTOFF = 555.55556, RAIL_SPEED = 504;
const OUTER_LANE = 0.54, RAIL = 0.92;

const KINDS = ["Road", "Corkscrew", "Loop", "Jump", "Tunnel", "360 Tube", "Half-pipe", "Fork", "Boost road", "Pit road"];
const TACTICS = [
  "Inside line in bends, sprints on straights",
  "Rams whoever is close, you first",
  "Goes for the pads, trades health for sprints",
  "Swings wide, but is faster in bends",
  "Follows whoever leads the race",
  "Random lanes, random speeds",
];
const [WHITE, DIM, INK, TRACK, MINT, GOLD, RED, ORANGE, GREEN] = ["#eef4ff", "#94a3bd", "#0a1020", "#54678a", "#61ffe3", "#ffda5b", "#ff5470", "#ff9a3c", "#7dff8e"];
const WIDE = 800, TALL = 650, TURN = 2 * Math.PI;

const clamp = (v, low, high) => Math.max(low, Math.min(high, v));
const kmh = (mps) => Math.trunc(mps * 3.6).toLocaleString("en");
const seconds = (ms) => `${(ms / 1000).toFixed(1)} s`;
const hex = (colour) => `#${colour.toString(16).padStart(6, "0")}`;

function write(ctx, px, text, x, y, colour = WHITE, align = "left", size = 12) {
  ctx.font = `${size * px}px sans-serif`;
  ctx.textAlign = align;
  ctx.fillStyle = colour;
  ctx.fillText(text, x, y);
}

function line(ctx, colour, width, points) {
  ctx.strokeStyle = colour;
  ctx.lineWidth = width;
  ctx.beginPath();
  for (const [x, y] of points) ctx.lineTo(x, y);
  ctx.stroke();
}

function box(ctx, colour, x, y, w, h) {
  ctx.fillStyle = colour;
  ctx.fillRect(x, y, w, h);
}

function dot(ctx, x, y, r, colour, edge, width) {
  ctx.beginPath();
  ctx.arc(x, y, r, 0, TURN);
  ctx.fillStyle = colour;
  ctx.fill();
  ctx.strokeStyle = edge;
  ctx.lineWidth = width;
  ctx.stroke();
}

function badge(ctx, px, { place, mine }, x, y) {
  dot(ctx, x, y, 8 * px, mine ? RED : WHITE, INK, 1.5 * px);
  write(ctx, px, String(place), x, y + 4 * px, INK, "center", 11);
}

function meter(ctx, x, y, w, share, colour, mark) {
  box(ctx, "#2a3956", x, y, w, 8);
  box(ctx, colour, x, y, w * clamp(share, 0, 1), 8);
  if (mark !== undefined) box(ctx, WHITE, x + w * mark - 1, y - 3, 2, 14);
}

function open({ views, module }) {
  const garage = views.find((v) => "race" in v);
  if (!garage) return { waiting: views.some((v) => "game" in v) ? "This is Classic. The tabs show Grand Prix races." : "The opening film. Press START to skip it." };
  return { garage, race: garage.race, paddock: views.find((v) => "plan" in v), builder: views.find((v) => "undoRoute" in v), names: module("globals") };
}

const tab = (name, paint) => ({
  name,
  size: () => [WIDE, TALL],
  draw(ctx, app, px) {
    const game = open(app);
    if (game.waiting) write(ctx, px, game.waiting, WIDE / 2, TALL / 2, DIM, "center", 14);
    else paint(ctx, px, game);
  },
});

function racersOf({ gaps, lines, line: mine, field }) {
  const { pilots, health } = field, racers = [{ mine: true, gap: 0, lane: mine }];
  pilots.forEach((pilot, i) => { if (health[i] > 0) racers.push({ i, pilot, gap: gaps[i], lane: lines[i] }); });
  return racers.sort((a, b) => b.gap - a.gap).map((racer, n) => ({ ...racer, place: n + 1 }));
}

// Course

const PLAN_STEP = 8;
const MAP = { x: 20, y: 76, w: 540, h: 325 };
const SIDE = { x: 10, w: 780, ground: 512, metres: 3200 };
const LANES = { top: 548, h: 76 };

// RouteEdge's lengths. A sketch is version, laps, then x, y and kind for each point.
function sketchSections(data) {
  const minimum = [128, 768, 896, 576, 1152, 1536, 960, 896, 448, 448];
  const count = (data.length - 2) / 3, closed = data[1] === 3, sections = [];
  const point = (i) => data.slice(2 + (i % count) * 3, 5 + (i % count) * 3);
  let start = 0;
  for (let i = 1; i < count + closed; i++) {
    const from = point(i - 1), to = point(i), kind = to[2], reach = Math.hypot(to[0] - from[0], to[1] - from[1]);
    if (!reach) continue;
    const least = kind === JUMP && point(i + 1)[2] === PIT_ROAD ? 1088 : minimum[kind];
    const end = start + Math.max(Math.trunc(Math.trunc(reach * 5 + 32) / 64) * 64, least);
    sections.push({ kind, start, end, from, to });
    start = end;
  }
  return sections;
}

// Course.locate's boundaries, with the plain road between them filled in.
function builtInSections({ TUBES, RUN, CIRCUIT }, longRun, lap) {
  const stunts = (longRun ? RUN : CIRCUIT).map(([start, end, kind]) => ({ start, end, kind }));
  (longRun ? TUBES : [[28, 53]]).forEach(([entry, exit], stage) => {
    const tube = longRun ? stage % 2 === 0 : lap !== 1, launch = exit * 32 + 32;
    stunts.push({ start: entry * 32, end: (tube ? exit - 2 : exit) * 32, kind: tube ? TUBE : TUNNEL });
    stunts.push({ start: launch, end: launch + (longRun ? 480 + (stage % 3) * 64 : 416), kind: JUMP });
  });
  const sections = [];
  let at = 0;
  for (const s of [...stunts.sort((a, b) => a.start - b.start), { start: longRun ? RUN_METRES : LAP_METRES }]) {
    if (s.start > at) sections.push({ kind: ROAD, start: at, end: s.start });
    if (s.end) sections.push(s);
    at = s.end;
  }
  return sections;
}

// Race.step's bends.
function bendAt(longRun, d) {
  if (longRun) return 0.76 * Math.sin(d * 0.00323 + 1.13 * Math.sin(d * 0.00137)) + 0.37 * Math.sin(d * 0.00721 + 0.4);
  return 0.83 * Math.sin(d * 0.003926991) + 0.42 * Math.sin(d * 0.007853982 + 0.4);
}

// The game stores no map of its own courses. This adds up their bends as track-reference.py does.
function builtInPlan(longRun, sections) {
  const steps = sections.at(-1).end / PLAN_STEP, points = [[0, 0]], turns = [];
  const loops = sections.filter((s) => s.kind === LOOP), loopAt = (i) => loops.find((s) => i * PLAN_STEP >= s.start && i * PLAN_STEP < s.end);
  for (let i = 0; i < steps; i++) {
    const bend = bendAt(longRun, i * PLAN_STEP);
    turns.push(loopAt(i) ? null : longRun ? 0.034 * bend : 0.26 * (bendAt(longRun, (i + 1) * PLAN_STEP) - bend));
  }
  const road = turns.filter((t) => t !== null), closing = longRun ? 0 : (TURN - road.reduce((a, b) => a + b, 0)) / road.length;
  let heading = 0, x = 0, y = 0;
  turns.forEach((turn, i) => {
    const loop = loopAt(i), angle = loop ? TURN * (i * PLAN_STEP - loop.start) / (loop.end - loop.start) : 0;
    const ahead = PLAN_STEP * Math.cos(angle), across = PLAN_STEP * 0.18 * (1 - Math.cos(angle));
    x += Math.sin(heading) * ahead + Math.cos(heading) * across;
    y += Math.sin(heading) * across - Math.cos(heading) * ahead;
    points.push([x, y]);
    if (!loop) heading += closing + turn;
  });
  return longRun ? points : points.map(([px, py], i) => [px - x * i / steps, py - y * i / steps]);
}

function planOf({ sketch, longRun, sections }) {
  if (sketch) return (d) => {
    const { from, to, start, end } = sections.find((s) => d < s.end) ?? sections.at(-1), part = clamp((d - start) / (end - start), 0, 1);
    return [from[0] + (to[0] - from[0]) * part, from[1] + (to[1] - from[1]) * part];
  };
  const points = builtInPlan(longRun, sections);
  return (d) => {
    const at = clamp(d / PLAN_STEP, 0, points.length - 1), i = Math.min(Math.floor(at), points.length - 2), [a, b] = [points[i], points[i + 1]];
    return [a[0] + (b[0] - a[0]) * (at - i), a[1] + (b[1] - a[1]) * (at - i)];
  };
}

// Tour.track
function leagueTrack({ kind, leg, pick }) {
  if (kind === CHAMPIONSHIP) return leg * 3;
  if (kind === REVENGE) return leg === 4 ? 11 : 1 + leg * 2;
  if (kind === GAUNTLET) return 2 + leg * 3;
  return kind === SHOWCASE || kind === TRAINING ? pick : -1;
}

function pickCourse({ garage, race, paddock, builder, names }) {
  const make = (title, sketch, longRun, lap = 1) => {
    const sections = sketch ? sketchSections(sketch) : builtInSections(race.course, longRun, lap);
    return { title, sketch, longRun: sketch ? sketch[1] === 1 : longRun, sections, metres: sections.at(-1).end, lap };
  };
  const named = (tour) => [names.EVENT_NAMES[tour.kind], names.LAB_NAMES[leagueTrack(tour)]].filter(Boolean).join(": ");
  if (race.mode !== GARAGE) {
    const { kind, tour, course, longRun, lap } = race, sketch = course.route?.data;
    const title = kind ? named(tour) : longRun ? "19.2 KM" : "3 LAPS";
    return make(sketch && !kind ? "Your own course" : title, sketch, longRun, longRun ? 1 : lap);
  }
  if (builder) return builder.data.length >= (builder.data[1] === 3 ? 11 : 8) ? make("Your drawing", builder.data, false) : null;
  if (paddock?.plan) return make(named(paddock.entry), paddock.plan, false);
  if (paddock && [REVENGE, TRAINING].includes(paddock.event)) return null;
  const long = paddock ? paddock.selection === 1 : garage.choice === LONG_RUN;
  return make(long ? "19.2 KM" : "3 LAPS", undefined, long);
}

function padsOf({ sketch, longRun, sections, metres, lap }, { kind: event, PAD_LINE, RUN_LINE }) {
  const pads = [], before = (lap - 1) * metres, finish = metres * (longRun ? 1 : 3), endless = event === DEATH_RACE || event === ELIMINATOR;
  for (let index = Math.max(0, Math.ceil((before - PAD_FIRST) / PAD_SPACING)); ; index++) {
    const at = PAD_FIRST + PAD_SPACING * index, metre = at - before;
    if (metre >= metres || (at >= finish && !endless)) return pads;
    const kind = sketch ? sections.find((s) => metre < s.end).kind : ROAD;
    const lane = kind === FORK ? (index % 2 ? -0.53 : 0.53) : longRun ? RUN_LINE[index % 48] : PAD_LINE[index % 8];
    const pit = event !== SUDDEN_DEATH && kind !== BOOST_ROAD && kind !== FORK && (kind === PIT_ROAD || index % 4 === 2);
    pads.push({ index, metre, lane, pit });
  }
}

function fitPlan({ sections, metres }, place) {
  const points = [];
  for (let d = 0; d <= metres; d += 32) points.push(place(d));
  const xs = points.map(([x]) => x), ys = points.map(([, y]) => y), [left, top] = [Math.min(...xs), Math.min(...ys)];
  const [w, h] = [Math.max(...xs) - left, Math.max(...ys) - top], scale = Math.min(MAP.w / w, MAP.h / h);
  return (d) => {
    const [x, y] = place(d);
    return [MAP.x + (MAP.w - w * scale) / 2 + (x - left) * scale, MAP.y + (MAP.h - h * scale) / 2 + (y - top) * scale];
  };
}

function checker(ctx, px, [x, y], angle) {
  ctx.save();
  ctx.translate(x, y);
  ctx.rotate(angle);
  for (let i = 0; i < 8; i++) box(ctx, (i + (i >> 2)) % 2 ? INK : "#fff", ((i >> 2) - 1) * 4 * px, (i % 4 - 2) * 4 * px, 4 * px, 4 * px);
  ctx.restore();
}

function drawMap(ctx, px, course, at, pads, race, colours) {
  ctx.lineJoin = "round";
  for (const { kind, start, end } of course.sections) {
    const points = [];
    for (let d = start; d < end; d += 16) points.push(at(d));
    line(ctx, colours[kind], 6 * px, [...points, at(end)]);
  }
  for (const { index, metre, pit } of pads) {
    const next = race.mode !== GARAGE && index === race.nextPad;
    dot(ctx, ...at(metre), (next ? 5 : 3) * px, pit ? GREEN : ORANGE, next ? "#fff" : INK, 1.5 * px);
  }
  if (course.longRun) {
    const [x, y] = at(0), [aheadX, aheadY] = at(24), angle = Math.atan2(aheadY - y, aheadX - x);
    dot(ctx, x, y, 5 * px, INK, WHITE, 2 * px);
    write(ctx, px, "Start", Math.max(24, x - 24 * Math.cos(angle)), y + 4 - 18 * Math.sin(angle), WHITE, "center");
  }
  const end = course.longRun ? course.metres : 0, flag = at(end), near = at(end ? end - 24 : 24);
  if (!course.sketch && !course.longRun) {
    const loop = course.sections.find((s) => s.kind === LOOP), [x, y] = at((loop.start + loop.end) / 2);
    ["The loop,", "from above"].forEach((words, i) => write(ctx, px, words, x - 26, y + i * 15, colours[LOOP], "right"));
  }
  checker(ctx, px, flag, Math.atan2(near[1] - flag[1], near[0] - flag[0]));
}

// A side view stretched to the length of road, where a loop still has to look like one.
const LOOP_SWING = 0.3;
function profileAt({ sections }, d, lane = 0) {
  const s = sections.find((e) => d < e.end) ?? sections.at(-1), t = (d - s.start) / (s.end - s.start), span = s.end - s.start;
  if (s.kind === LOOP) return [d + LOOP_SWING * span * Math.sin(TURN * t), span / TURN * (1 - Math.cos(TURN * t))];
  if (s.kind === JUMP) return [d, (48 + 2240 * t) * (1 - t) * 68 / 466];
  if (s.kind === TUBE) return [d, 48 * (1 - Math.cos(Math.PI * lane))];
  return [d, 0];
}

function drawStrips(ctx, px, course, pads, race, racers, colours) {
  const { x, w, ground, metres: span } = SIDE, { top, h } = LANES, racing = race.mode !== GARAGE, scale = w / Math.min(span, course.metres);
  const here = racing ? race.distance - (course.lap - 1) * course.metres : 0, from = clamp(here - 500, 0, Math.max(0, course.metres - span)), to = from + w / scale;
  const across = (d) => x + (d - from) * scale, laneY = (lane) => top + h * (lane + 1) / 2, spot = (d, lane) => { const [m, up] = profileAt(course, d, lane); return [across(m), ground - up * scale]; };
  write(ctx, px, "From the side", x, ground - 92, DIM);
  write(ctx, px, "Lanes", x, top + h + 16, DIM);
  write(ctx, px, `${(from / 1000).toFixed(1)} to ${(to / 1000).toFixed(1)} km. The race goes right, so left lanes are on top.`, x + w, top + h + 16, DIM, "right");
  ctx.save();
  ctx.beginPath();
  ctx.rect(x, ground - 88, w, top + h - ground + 88);
  ctx.clip();
  box(ctx, "#131c30", x, top, w, h);
  for (const lane of [-1 / 3, 1 / 3]) line(ctx, "#2c3a57", px, [[x, laneY(lane)], [x + w, laneY(lane)]]);
  for (const s of course.sections) {
    if (s.end < from || s.start > to) continue;
    const colour = colours[s.kind], a = across(s.start), b = across(s.end), points = [];
    for (let i = 0; i <= 40; i++) points.push(spot(s.start + (s.end - s.start) * Math.min(i / 40, 0.9999)));
    if (s.kind === TUNNEL || s.kind === TUBE) {
      ctx.fillStyle = `${colour}33`;
      ctx.fillRect(a, ground - 96 * scale, b - a, 96 * scale);
      line(ctx, colour, px, [[a, ground - 96 * scale], [b, ground - 96 * scale]]);
    }
    if (s.kind === CORKSCREW) for (const side of [-1, 1]) line(ctx, colour, 2 * px, points.map(([along], i) => [along, ground - 60 * scale * (1 + side * Math.cos(TURN * (i / 40) ** 2 * (3 - i / 20)))]));
    else {
      ctx.setLineDash(s.kind === JUMP ? [3 * px, 4 * px] : []);
      line(ctx, colour, 3 * px, points);
      ctx.setLineDash([]);
    }
    if (s.kind === ROAD) continue;
    box(ctx, `${colour}2b`, a, top, b - a, h);
    if ((b - a) > 70 * px) write(ctx, px, KINDS[s.kind], clamp((a + b) / 2, x + 40, x + w - 40), ground + 22, colour, "center");
  }
  for (const { metre, lane, pit } of pads) {
    const long = Math.max((pit ? PIT_METRES : 24) * scale, 5), high = PAD_HALF_WIDTH * h;
    box(ctx, pit ? GREEN : ORANGE, across(metre) - (pit ? long : long / 2), laneY(lane) - high / 2, long, high);
  }
  if (racing) {
    line(ctx, `${RED}99`, px, [[across(here), ground - 88], [across(here), top + h]]);
    for (const racer of [...racers.filter((r) => !r.mine).reverse(), racers.find((r) => r.mine)]) {
      let d = here + racer.gap;
      if (!course.longRun && (d < 0 || d > course.metres)) d -= Math.floor(d / course.metres) * course.metres;
      if (d < from || d > to) continue;
      badge(ctx, px, racer, ...spot(d, racer.lane));
      badge(ctx, px, racer, across(d), laneY(racer.lane));
    }
  }
  ctx.restore();
}

function drawCourse(ctx, px, game) {
  const { race, names } = game, course = pickCourse(game);
  if (!course) return write(ctx, px, "Pick or draw a course to see it here.", WIDE / 2, TALL / 2, DIM, "center", 14);
  const racing = race.mode !== GARAGE, colours = names.SECTION_COLORS.map(hex), at = fitPlan(course, planOf(course)), pads = padsOf(course, race), racers = racersOf(race);
  colours[ROAD] = TRACK;
  write(ctx, px, course.title, 10, 22, WHITE, "left", 16);
  const laps = course.longRun ? "One way" : racing ? (race.kind === DEATH_RACE || race.kind === ELIMINATOR ? `Lap ${race.lap}` : `Lap ${race.lap} of 3`) : "Three laps";
  write(ctx, px, `${laps}, ${(course.metres / 1000).toFixed(1)} km`, 10, 42, DIM);
  if (!course.sketch) write(ctx, px, "The game keeps no map: this adds up its bends", 10, 60, DIM);
  drawMap(ctx, px, course, at, pads, race, colours);
  const left = 610;
  let y = 22;
  if (racing) {
    const here = race.distance - (course.lap - 1) * course.metres;
    for (const racer of [...racers.filter((r) => !r.mine).reverse(), racers.find((r) => r.mine)]) {
      let d = here + racer.gap;
      if (!course.longRun && (d < 0 || d > course.metres)) d -= Math.floor(d / course.metres) * course.metres;
      if (d >= 0 && d <= course.metres) badge(ctx, px, racer, ...at(d));
    }
    for (const racer of racers) {
      badge(ctx, px, racer, left, y);
      write(ctx, px, racer.mine ? "You" : names.PILOTS[racer.pilot], left + 16, y + 4);
      if (!racer.mine) write(ctx, px, metresAway(racer.gap), 790, y + 4, DIM, "right");
      y += 22;
    }
    y += 14;
  }
  for (const kind of [...new Set(course.sections.map((s) => s.kind))].sort()) {
    line(ctx, colours[kind], 6 * px, [[left - 8, y], [left + 8, y]]);
    write(ctx, px, KINDS[kind], left + 16, y + 4, DIM);
    y += 20;
  }
  dot(ctx, left, y, 4 * px, ORANGE, INK, px);
  write(ctx, px, "Boost pad", left + 16, y + 4, DIM);
  dot(ctx, left, y + 20, 4 * px, GREEN, INK, px);
  write(ctx, px, "Pit: gives energy back", left + 16, y + 24, DIM);
  drawStrips(ctx, px, course, pads, race, racers, colours);
}

const cruiseOf = ({ kind, field }, pilot) => (kind === QUICK ? field.QUICK_CRUISE : field.CRUISE)[pilot];
const metresAway = (gap) => Math.abs(gap) < 1 ? "beside you" : `${Math.abs(Math.round(gap)).toLocaleString("en")} m ${gap < 0 ? "behind" : "ahead"}`;

// Rivals

const ROAD_VIEW = { x: 20, y: 40, w: 250, h: 560, ahead: 240, behind: 40 };

function intent(race, i, names) {
  const { field, elapsed: now, bend, place, gaps } = race, pilot = field.pilots[i], ram = field.ram[i], who = field.leader;
  const sprint = field.speed[i] - cruiseOf(race, pilot) - field.pace;
  if (race.mode === GRID) return ["Waits for GO", DIM];
  if (ram < 0 && now < -ram) return [`Shaken: no steering for ${seconds(-ram - now)}`, GOLD];
  if (ram > 0 && now < ram) return ["Ramming you!", RED];
  if (field.route[i] > 0) return ["Takes the shortcut on the right", WHITE];
  if (field.route[i] < 0) return ["Takes the main road on the left", WHITE];
  if (race.kind === DEATH_RACE) return [Math.abs(gaps[i]) < 48 ? "Fighting you" : gaps[i] > 0 ? "Slows down to fight you" : "Speeds up to fight you", RED];
  if (i === 4 && field.parPace > 0) return ["Drives at the pace of the par time", WHITE];
  if (pilot === BULLY) return Math.abs(gaps[i]) < 92 ? ["Moves onto your lane to ram you", RED] : ["Waits for you to come within 92 m", WHITE];
  if (pilot === HUNTER) return place === 1 ? ["You lead, so it hunts you", RED] : who === i ? ["Leads the race", WHITE] : [`Follows ${names.PILOTS[field.pilots[who]]}, who leads`, WHITE];
  if (pilot === TECHNICIAN) return sprint > 40 ? ["Sprints on the straight", ORANGE] : Math.abs(bend) < 0.2 ? ["Drives down the middle", WHITE] : [`Takes the inside of this ${bend > 0 ? "right" : "left"} bend`, WHITE];
  if (pilot === GAMBLER) return sprint > 40 ? ["Sprints, for 9 health", ORANGE] : ["Heads for your next pad's lane", WHITE];
  if (pilot === DRIFTER) return sprint > 30 ? ["Drifts wide, faster in the bend", ORANGE] : ["Waits for a sharper bend", WHITE];
  return sprint > 40 ? ["Random burst of speed", ORANGE] : [`Random lane, ${sprint < 0 ? "a bit slow" : "a bit fast"}`, WHITE];
}

function drawAround(ctx, px, race, racers, names, sprites) {
  const { x, y, w, h, ahead, behind } = ROAD_VIEW, scale = h / (ahead + behind), zero = y + ahead * scale;
  const laneX = (lane) => x + w * (lane + 1) / 2, gapY = (gap) => zero - gap * scale;
  write(ctx, px, "Around you", x, y - 14, WHITE, "left", 16);
  ctx.save();
  ctx.beginPath();
  ctx.rect(x, y, w, h);
  ctx.clip();
  box(ctx, "#131c30", x, y, w, h);
  for (const lane of [-1 / 3, 1 / 3]) line(ctx, "#2c3a57", px, [[laneX(lane), y], [laneX(lane), y + h]]);
  for (const side of [-RAIL, RAIL]) line(ctx, TRACK, 3 * px, [[laneX(side), y], [laneX(side), y + h]]);
  const { pit, padLane } = race, padGap = PAD_FIRST + PAD_SPACING * race.nextPad - race.distance;
  box(ctx, `${pit ? GREEN : ORANGE}aa`, laneX(padLane - PAD_HALF_WIDTH), gapY(padGap + (pit ? 0 : 12)), w * PAD_HALF_WIDTH, (pit ? PIT_METRES : 24) * scale);
  const mine = race.line, { aim } = race.field, reach = race.reloadAt > race.elapsed ? "#8896b0" : GOLD;
  box(ctx, `${reach}22`, laneX(mine - 0.85), gapY(28), w * 0.85, 53 * scale);
  ctx.strokeStyle = `${reach}aa`;
  ctx.lineWidth = px;
  ctx.strokeRect(laneX(mine - 0.85), gapY(28), w * 0.85, 53 * scale);
  for (const { i, gap, lane, mine: me } of racers) {
    if (me || gap > ahead || gap < -behind) continue;
    box(ctx, `${MINT}30`, laneX(lane - 0.26), gapY(gap - 10), w * 0.26, 64 * scale);
    const to = laneX(aim[i]), front = gapY(gap) - 26;
    line(ctx, WHITE, 1.5 * px, [[laneX(lane), gapY(gap)], [to, front]]);
    line(ctx, WHITE, 2 * px, [[to - 5, front + 6], [to, front], [to + 5, front + 6]]);
  }
  for (const racer of racers) {
    const { i, pilot, gap, lane, mine: me } = racer;
    if (gap > ahead || gap < -behind) continue;
    const image = me ? sprites.you : sprites.rivals[i], tall = 50 * image.height / image.width;
    ctx.drawImage(image, laneX(lane) - 25, gapY(gap) - tall / 2, 50, tall);
    write(ctx, px, me ? "You" : names.PILOTS[pilot], clamp(laneX(lane), x + 26, x + w - 26), gapY(gap) + 26, me ? RED : WHITE, "center");
  }
  ctx.restore();
  const key = y + h + 18;
  box(ctx, `${reach}66`, x, key - 9, 10, 10);
  write(ctx, px, "Your ram reaches here", x + 14, key, DIM);
  box(ctx, `${MINT}66`, x + 148, key - 9, 10, 10);
  write(ctx, px, "Draft: free boost", x + 162, key, DIM);
  line(ctx, WHITE, 2 * px, [[x, key + 18], [x + 5, key + 12], [x + 10, key + 18]]);
  write(ctx, px, "Where a rival is steering", x + 14, key + 19, DIM);
}

function drawRivals(ctx, px, { race, names, garage }) {
  const { field, mode } = race, sprites = spritesOf(garage.world), left = 310, right = 790;
  if (mode === GARAGE) {
    const { pilots } = field;
    write(ctx, px, "Who you race", 20, 26, WHITE, "left", 16);
    names.PILOTS.forEach((name, pilot) => {
      const y = 76 + pilot * 96, image = sprites.rivals[pilots.indexOf(pilot)];
      if (image) ctx.drawImage(image, 20, y - 26, 90, 90 * image.height / image.width);
      else write(ctx, px, "Events only", 65, y, DIM, "center");
      write(ctx, px, name, 130, y, WHITE, "left", 16);
      write(ctx, px, `${names.STYLES[pilot]}, cruises at ${kmh(cruiseOf(race, pilot))} km/h`, 130, y + 20, DIM);
      write(ctx, px, TACTICS[pilot], 130, y + 40);
    });
    return;
  }
  const racers = racersOf(race);
  drawAround(ctx, px, race, racers, names, sprites);
  write(ctx, px, "What they are doing", left, 26, WHITE, "left", 16);
  write(ctx, px, "One decides every 0.08 s, in turn", right, 26, DIM, "right");
  const out = field.pilots.map((pilot, i) => ({ i, pilot, out: true })).filter(({ i }) => field.health[i] <= 0);
  let y = 60;
  for (const racer of [...racers, ...out]) {
    if (racer.mine) {
      badge(ctx, px, racer, left + 8, y);
      write(ctx, px, `You, ${kmh(race.speed)} km/h`, left + 26, y + 4, RED);
      y += 40;
      continue;
    }
    const { i, pilot, gap } = racer, health = field.health[i];
    if (!racer.out) badge(ctx, px, racer, left + 8, y);
    const image = sprites.rivals[i];
    ctx.globalAlpha = racer.out ? 0.3 : 1;
    ctx.drawImage(image, left - 6, y + 14, 28, 28 * image.height / image.width);
    ctx.globalAlpha = 1;
    write(ctx, px, names.PILOTS[pilot], left + 26, y + 5, racer.out ? DIM : WHITE, "left", 15);
    write(ctx, px, names.STYLES[pilot], left + 92, y + 4, DIM);
    if (racer.out) write(ctx, px, "Out of the race", left + 26, y + 26, DIM);
    else {
      write(ctx, px, metresAway(gap), right, y + 4, WHITE, "right");
      const [doing, colour] = intent(race, i, names);
      write(ctx, px, doing, left + 26, y + 26, colour, "left", 13);
      write(ctx, px, `${kmh(mode === GRID ? 0 : field.speed[i])} km/h`, right, y + 26, DIM, "right");
      meter(ctx, left + 26, y + 38, 150, health / 100, health <= 56 ? RED : MINT);
      write(ctx, px, `health ${health}`, left + 186, y + 46, DIM);
    }
    y += 100;
  }
}

function spritesOf(world) {
  const cars = world.rivals.map((views) => views[0]);
  return { you: world.car[0], rivals: cars };
}

// Machine

const SPEED = { x: 10, w: 780, y: 58, h: 20, most: RAIL_SPEED };

// Race.step's limit, term by term.
function topSpeed({ boostMs, tune, line: lane, drift, charge, rail, trim, pedal, course }) {
  const { stunt, pitch } = course, flying = stunt === JUMP, boosting = boostMs > 0;
  if (pedal === BRAKING) return [["Braking", 0]];
  const terms = [];
  if (rail) terms.push(["Riding the rail", RAIL_SPEED]);
  else if (drift && charge > 0) terms.push(boosting ? ["Boosted slide", POWER_SLIDE_LIMIT] : ["Slide in a bend", DRIFT_LIMIT]);
  else if (boosting) terms.push(["Boost", BOOST_SPEED]);
  else {
    terms.push(["Cruise", CRUISE_SPEED]);
    if (stunt !== IN_TUBE && !flying) terms.push(["away from the middle", -40 * lane * lane]);
    terms.push(["your tuning", tune * 3.5]);
  }
  if (flying) terms.push(["tilting up in the air", -78 * trim]);
  else if (pitch > 0 && !boosting) terms.push([Math.sin(pitch) > 0 ? "climbing" : "coming down", -32 * Math.sin(pitch)]);
  return terms.filter(([, mps], i) => !i || Math.abs(mps) * 3.6 >= 1);
}

function drawSpeed(ctx, px, race) {
  const { x, w, y, h, most } = SPEED, { speed, boostMs } = race, terms = topSpeed(race), limit = terms.reduce((sum, [, mps]) => sum + mps, 0), at = (mps) => x + w * Math.min(mps / most, 1);
  write(ctx, px, "Speed", x, 22, WHITE, "left", 16);
  box(ctx, "#1d2942", x, y, w, h);
  box(ctx, boostMs > 0 ? GOLD : MINT, x, y, at(speed) - x, h);
  for (const [name, mps] of [["cruise", CRUISE_SPEED], ["boost", BOOST_SPEED], ["boosted slide", POWER_SLIDE_LIMIT], ["rail", RAIL_SPEED]]) {
    line(ctx, DIM, px, [[at(mps), y + h], [at(mps), y + h + 6]]);
    [name, kmh(mps)].forEach((words, i) => write(ctx, px, words, at(mps), y + h + 20 + i * 15, DIM, mps === most ? "right" : "center"));
  }
  line(ctx, WHITE, 3 * px, [[at(limit), y - 5], [at(limit), y + h + 3]]);
  write(ctx, px, `top speed now ${kmh(limit)}`, clamp(at(limit), x + 66, x + w - 66), y - 10, WHITE, "center");
  write(ctx, px, `${kmh(speed)} km/h`, x + 8, y + 15, speed > 60 ? INK : WHITE, "left", 13);
  let total = 0;
  const sum = terms.map(([name, mps], i) => {
    const before = Math.trunc(total * 3.6), change = Math.trunc((total += mps) * 3.6) - before;
    return i ? `${change < 0 ? "−" : "+"} ${Math.abs(change)} ${name}` : `${name} ${kmh(mps)}`;
  }).join("  ");
  write(ctx, px, terms.length > 1 ? `${sum}  =  ${kmh(limit)} km/h` : `${sum} km/h`, x, 136, WHITE, "left", 13);
}

function drawSteering(ctx, px, race, car) {
  const { line: lane, target, course, drift, bend, padLane, pit, distance, nextPad } = race, near = PAD_FIRST + PAD_SPACING * nextPad - distance < PAD_SPACING, colour = pit ? GREEN : ORANGE;
  const x = 200, wide = 170, flat = 305, tall = 56, width = tall * car.width / car.height;
  write(ctx, px, "Across the road, from behind you", 10, 170, WHITE, "left", 16);
  if (course.stunt === IN_TUBE) {
    const r = 72, y = 262, on = (l, out = 0) => [x + (r + out) * Math.sin(Math.PI * l), y + (r + out) * Math.cos(Math.PI * l)], arc = [];
    for (let l = -1; l <= 1.01; l += 0.05) arc.push(on(l));
    line(ctx, TRACK, 4 * px, arc);
    if (near) line(ctx, colour, 8 * px, [-1, -0.5, 0, 0.5, 1].map((t) => on(padLane + PAD_HALF_WIDTH * t / 2.1)));
    ctx.save();
    ctx.translate(...on(lane, -20));
    ctx.rotate(-Math.PI * lane);
    ctx.drawImage(car, -width / 3, -tall / 3, width / 1.5, tall / 1.5);
    ctx.restore();
    write(ctx, px, "In the tube the road is the whole ring,", 10, 362, DIM);
    return write(ctx, px, "and sides don't slow you down", 10, 380, DIM);
  }
  const bank = (l) => (course.stunt === IN_HALF_PIPE ? Math.max(0, Math.abs(l) * 193 - 66) * wide / 193 : 0), on = (l) => [x + wide * l, flat - bank(l)], edge = course.stunt === IN_HALF_PIPE ? 1 : RAIL, road = [];
  for (let l = -edge; l <= edge + 0.001; l += edge / 20) road.push(on(l));
  line(ctx, TRACK, 4 * px, road);
  for (const l of [-OUTER_LANE, 0, OUTER_LANE]) dot(ctx, ...on(l), 3 * px, DIM, INK, px);
  if (edge === RAIL) for (const side of [-1, 1]) line(ctx, RED, 4 * px, [[x + wide * edge * side, flat + 2], [x + wide * edge * side, flat - 16]]);
  if (near) line(ctx, colour, 8 * px, [-1, -0.5, 0, 0.5, 1].map((t) => on(padLane + PAD_HALF_WIDTH * t)));
  const [cx, cy] = on(lane), [tx, ty] = on(target);
  ctx.drawImage(car, cx - width / 2, cy - tall, width, tall);
  line(ctx, WHITE, 2 * px, [[tx - 6, ty + 20], [tx, ty + 10], [tx + 6, ty + 20]]);
  if (drift && Math.abs(bend) > 0.05) {
    const out = -Math.sign(bend), end = x + out * (30 + 90 * Math.abs(bend));
    line(ctx, GOLD, 2 * px, [[x, 205], [end, 205]]);
    line(ctx, GOLD, 2 * px, [[end - 7 * out, 199], [end, 205], [end - 7 * out, 211]]);
    write(ctx, px, "the bend pushes a slide out", x, 194, GOLD, "center");
  }
  write(ctx, px, "White mark: the lane you asked for. Dots: the three lanes.", 10, 344, DIM);
  write(ctx, px, edge === RAIL ? "Red: a rail. Hitting it costs 10 energy and a third of your speed." : "A half-pipe has no rails. Its banks throw you back.", 10, 362, DIM);
}

function drawEnergy(ctx, px, { energy, kind, pitGain }) {
  const x = 460;
  write(ctx, px, "Energy", x, 170, WHITE, "left", 16);
  write(ctx, px, `${energy} of 100`, 790, 170, energy <= 20 ? RED : WHITE, "right", 13);
  meter(ctx, x, 184, 330, energy / 100, energy <= 20 ? RED : MINT, 0.2);
  const rows = [["START boost, needs more than 20", "−20"], ["A rival rams you", "−14"], ["You hit a rail", "−10"], ["You run into a rival", "−9"], ["You brush a rival", "−3"], ["You boost into a rival, which loses 27", "0"], [pitGain > 0 ? `Pit strip, so far +${Math.trunc(pitGain / 12)}` : "Pit strip, for its whole length", kind === SUDDEN_DEATH ? "none here" : "+35"]];
  rows.forEach(([what, cost], i) => {
    write(ctx, px, what, x, 220 + i * 22, DIM);
    write(ctx, px, cost, 790, 220 + i * 22, cost[0] === "+" ? GREEN : cost[0] === "−" ? RED : DIM, "right");
  });
  write(ctx, px, kind === ENDLESS ? "This race drains it as well. At zero you wreck." : "At zero you wreck", x, 220 + rows.length * 22, DIM);
}

function boosts(race) {
  const { energy, unlocked, longRun, finishMetres, draftMs, drift, charge, counter, course, line: lane, padLane, pit, nextPad, distance, speed } = race, { stunt, launchGap, phase, narrow } = course;
  let side = padLane - lane;
  if (stunt === IN_TUBE) side -= 2 * Math.round(side / 2);
  const gap = PAD_FIRST + PAD_SPACING * nextPad - distance, lined = Math.abs(side) < PAD_HALF_WIDTH, flying = stunt === JUMP, middle = Math.abs(lane) < 0.3, ready = counter && charge >= 180;
  const padSays = `${Math.max(0, Math.round(gap))} m, ${lined ? "in your lane" : side < 0 ? "to your left" : "to your right"}`;
  return [
    ["Boost pad", "1.2 s for driving over it", 1 - gap / PAD_SPACING, undefined, pit ? `Next is a pit, in ${padSays}` : `Next in ${padSays}`, lined && !pit],
    ["Slipstream", "1.0 s for 0.7 s behind a rival", draftMs / 680, undefined, draftMs > 0 ? "Stay behind it" : "Get 10 to 74 m behind a rival", draftMs > 0],
    ["Slide", "0.7 s or more, longer the more you charge", charge / 960, 180 / 960, !drift ? "Flick sideways in a bend" : ready ? `Let go now for ${seconds(480 + charge)}` : counter ? "Keep holding" : "Now steer the other way", !!drift],
    ["START", "1.5 s for 20 energy", energy / 100, 0.2, !unlocked ? (longRun ? `Locked until ${(finishMetres / 3000).toFixed(1)} km` : "Locked until lap 2") : energy > 20 ? "Ready" : "Needs more energy", unlocked && energy > 20],
    ["Landing", `${narrow ? "1.4" : "0.9"} s for landing in the middle`, flying ? phase : 0, undefined, flying ? (middle ? "In the middle" : "Steer to the middle") : launchGap > 0 && launchGap < 10000 ? `Jump in ${Math.round(launchGap)} m` : "At the next jump", flying && middle],
  ].map((row) => (speed >= BOOST_CUTOFF ? [...row.slice(0, 4), "Too fast for more boost", false] : row));
}

function drawMachine(ctx, px, { race, garage }) {
  drawSpeed(ctx, px, race);
  drawSteering(ctx, px, race, garage.world.car[0]);
  drawEnergy(ctx, px, race);
  const { boostMs } = race;
  write(ctx, px, "Five ways to get a boost", 10, 420, WHITE, "left", 16);
  write(ctx, px, boostMs > 0 ? `${seconds(boostMs)} left` : "None now", 600, 420, boostMs > 0 ? GOLD : DIM, "right");
  meter(ctx, 610, 412, 180, boostMs / 1520, GOLD);
  boosts(race).forEach(([name, gives, share, mark, says, good], i) => {
    const y = 456 + i * 40;
    write(ctx, px, name, 10, y, WHITE, "left", 14);
    write(ctx, px, gives, 100, y, DIM);
    meter(ctx, 370, y - 9, 150, share, good ? GOLD : TRACK, mark);
    write(ctx, px, says, 536, y, good ? GOLD : WHITE);
  });
}

export default [tab("Course", drawCourse), tab("Rivals", drawRivals), tab("Machine", drawMachine)];
