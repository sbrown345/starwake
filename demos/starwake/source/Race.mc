import Toybox.Application;
import Toybox.Lang;
import Toybox.Math;

enum RaceMode { GARAGE, GRID, RACING, PARKED, FINISH, WRECK }
enum Pedal { BRAKING = -1, AUTO_DRIVE, FULL_POWER }
enum RaceEvent { COAST, IGNITION, TURBO, IMPACT, REPAIR, SLIPSTREAM, BREAKAWAY, REGRIP, STRIKE, KNOCKOUT }
enum Discipline {
    QUICK, CHAMPIONSHIP, SURVIVAL, DEATH_RACE, ELIMINATOR, REVENGE, SUDDEN_DEATH,
    GAUNTLET, DAILY, ENDLESS, GHOST, SHOWCASE, TRAINING
}
const COUNTDOWN_MS = 2400;
const GRID_MS = 4440;
const BOARD_MS = 900;
const FLYOVER_MS = GRID_MS - BOARD_MS;
const CRUISE_SPEED = 262.0;
const BOOST_SPEED = 356.0;
const DRIFT_LIMIT = 277.77778;
const POWER_SLIDE_LIMIT = 444.44444;
const BOOST_CUTOFF = 555.55556;
const SPEED_LIMIT = 833.33333;
const PIT_METRES = 112;
const LAP_METRES = 3200;
const FINISH_METRES = 9600;
const RUN_METRES = 19200;
const TUBE_ENTRY_SCALE = 0.42;
const STEER_RATE = 2.5;
const QUARTER_TURN = 0.5;
const OUTER_LANE = 0.54;
const LANE_SLIP = 0.2;
const ROLL_STICK = 0.6;
const TUBE_RATE = 2.8;
const PRESS_REACH = 0.86;
const ROAD_PULL = 0.45;
const AIR_PULL = 0.13;
const PAD_SPACING = 400;
const PAD_HALF_WIDTH = 0.36;
const RACE_SLOT = "circuit-v1";

class Race {
    const PAD_LINE = [-0.55, 0.54, 0.0, -0.53, 0.54, -0.55, 0.0, 0.52];
    private const RUN_LINE = [
        -0.55, 0.54, 0.0, -0.53, 0.54, -0.55, 0.0, 0.52,
        0.38, -0.33, 0.0, 0.52, 0.36, -0.54, 0.0, -0.52,
        -0.46, 0.0, 0.43, -0.31, 0.0, -0.48, 0.0, 0.51,
        -0.5, -0.3, 0.0, 0.41, -0.45, 0.5, -0.34, 0.0,
        0.54, 0.0, -0.47, -0.27, 0.31, 0.52, 0.0, -0.54,
        0.0, 0.53, 0.41, -0.48, -0.3, 0.51, 0.0, -0.37
    ];
    private const PACE = [245, 263, 277, 281, 286];
    private const LAUNCH_BOOST = [0, 0, 0, 44, 54];
    var field as Field = new Field();
    private const LEAD = [33.0, 61.0, 87.0, 119.0, 151.0];
    var mode as RaceMode = GARAGE;
    var tour as Tour = new Tour();
    var ghost as Ghost?;
    var travelled as Number = 0;
    var drain as Number = 0;
    var pulseAt as Number = 0;
    var risk as Array<Number> = [0, 0, 0, 0, 0, 0, 0, 0];
    var trouble as Array<Number> = [0, 0, 0, 0, 0, 0, 0, 0];
    var lineUse as Array<Number> = [0, 0, 0];
    var sector as Number = 0;
    var previousHits as Number = 0;
    var pending as DrawnRoute?;
    var kind as Discipline = QUICK;
    var tune as Number = 0;
    var pedal as Pedal = AUTO_DRIVE;
    var powerUntil as Number = 0;
    var heading as Float = 0.0;
    var velocity as Float = 0.0;
    var drift as Number = 0;
    var slideMs as Number = 0;
    var charge as Number = 0;
    var counter as Boolean = false;
    var neutral as Number = 0;
    var gripAt as Number = 0;
    var rail as Boolean = false;
    var railDrain as Number = 0;
    var trim as Float = 0.0;
    var pitGain as Number = 0;
    var attack as Number = 0;
    var attackMs as Number = 0;
    var reloadAt as Number = 0;
    var strikes as Number = 0;
    var branch as Number = 0;
    var boosts as Number = 0;
    var slides as Number = 0;
    var landings as Number = 0;
    var cuts as Number = 0;
    var hits as Number = 0;
    var unlocked as Boolean = false;
    var longRun as Boolean = false;
    var lapMetres as Number = LAP_METRES;
    var finishMetres as Number = FINISH_METRES;
    var event as RaceEvent = COAST;
    var elapsed as Number = -COUNTDOWN_MS;
    var distance as Float = 0.0;
    var speed as Float = 0.0;
    var line as Float = 0.0;
    var target as Float = 0.0;
    var stick as Float = 0.0;
    private var pull as Float = 0.0;
    private var rollLeft as Float = 0.0;
    var bank as Float = 0.0;
    var bend as Float = 0.0;
    var energy as Number = 100;
    var boostMs as Number = 0;
    var damageMs as Number = 0;
    var hitRival as Number = -1;
    var kick as Float = 0.0;
    var hardHit as Boolean = false;
    private var packScale as Float = 1.0;
    var touching as Number = 0;
    var repairMs as Number = 0;
    var draftMs as Number = 0;
    var lap as Number = 1;
    var place as Number = 6;
    var course as Course = new Course();
    var nextPad as Number = 0;
    var padLane as Float = -0.55;
    var pit as Boolean = false;
    var startGaps as Array<Float> = LEAD;
    var gaps as Array<Float> = LEAD.slice(0, 5) as Array<Float>;
    var lines as Array<Float> = GRID_LINES.slice(0, 5) as Array<Float>;

    function configure(run as Boolean, route as DrawnRoute?) as Void {
        course.route = route;
        course.edge = 0;
        longRun = route == null ? run : route.data[1] == 1;
        lapMetres = route == null ? (run ? RUN_METRES : LAP_METRES) : route.metres;
        finishMetres = longRun ? lapMetres : lapMetres * 3;
        if (kind == DEATH_RACE || (route != null && finishMetres < 3200)) {
            if (finishMetres < 3200) { packScale = finishMetres / 3200.0; }
            for (var i = 0; i < 5; i++) {
                gaps[i] = kind == DEATH_RACE ? 12.0 + i * 16 : LEAD[i] * packScale;
            }
            startGaps = gaps.slice(0, 5) as Array<Float>;
        }
        course.locate(0.0, longRun, 1);
        selectPad(0);
        unlocked = kind == DEATH_RACE || kind == ELIMINATOR || kind == ENDLESS;
    }

    function begin(series as Tour, setting as Number, custom as DrawnRoute?, grudge as Number) as Void {
        tour = series;
        kind = series.kind;
        tune = setting;
        var path = custom == null ? series.route(series.leg) : custom;
        configure((kind == QUICK || kind == GHOST) && series.pick == 1, path);
        var skill = 0;
        if (kind == SURVIVAL || kind == REVENGE) { skill = series.leg * 6 - 5; }
        if (kind == ELIMINATOR) { skill = 5; }
        if (kind == GAUNTLET) { energy = series.reserve; }
        var trial = series.track();
        if (trial >= 0 && kind != REVENGE && kind != TRAINING) {
            var seconds = LAB_PAR_MS[trial] * 0.001 - 0.6;
            field.parPace = ((finishMetres - 151 - 54 * (seconds > 15 ? 15 : seconds)) / seconds).toNumber();
        }
        field.grid(self, skill, grudge);
        if (path == null && (kind == QUICK || kind == GHOST)) { ghost = new Ghost(longRun, kind == GHOST); }
        if (kind == ENDLESS) { pending = series.route(series.leg + 1); }
        if (kind != QUICK) { elapsed = -GRID_MS; }
        mode = GRID;
    }

    private function extend() as Void {
        var old = lapMetres;
        tour.leg++;
        travelled += old;
        distance -= old;
        var path = pending as DrawnRoute;
        course.route = path;
        course.edge = 0;
        selectPad(0);
        lapMetres = path.metres;
        finishMetres = lapMetres;
        field.pace = tour.leg < 10 ? tour.leg * 3 : 30;
        pending = null;
        course.locate(distance, true, 1);
    }

    function steer(x as Float) as Void {
        target = x < -1 ? -1.0 : (x > 1 ? 1.0 : x);
    }

    // A finger never steers into the rail by itself.
    function aim(x as Float) as Void {
        steer(x.abs() < PRESS_REACH ? x : (x < 0 ? -PRESS_REACH : PRESS_REACH));
    }

    private function turn(by as Float) as Void {
        var to = target + by;
        if (drift == 0 && to * by > 0) { aim(to); }
        else { steer(to); }
    }

    // The pads lie close to three lanes, so one press always moves the car by one.
    function shift(side as Number) as Void {
        if (drift != 0 || (branch != 0 && side != branch)) { return; }
        if (course.stunt == TUBE) {
            rollLeft = next(line + rollLeft, side, QUARTER_TURN) - line;
            return;
        }
        var to = next(target, side, OUTER_LANE);
        if (to.abs() > OUTER_LANE) { to = OUTER_LANE * side; }
        if ((to - target) * side <= 0) { return; }
        if (mode == RACING && (field.inRange & (side < 0 ? 1 : 2)) != 0) { strike(side); }
        steer(to);
    }

    private function next(from as Float, side as Number, gap as Float) as Float {
        return side * gap * Math.floor(from * side / gap + 1 + LANE_SLIP).toFloat();
    }

    function throttle(accelerate as Boolean) as Void {
        if (mode != RACING && mode != GRID) { return; }
        if (accelerate) {
            pedal = FULL_POWER;
            powerUntil = elapsed < 0 ? 720 : elapsed + 720;
        } else {
            pedal = BRAKING;
            if (drift != 0) { grip(false); }
            draftMs = 0;
            boostMs = 0;
        }
    }

    function boost() as Void {
        if (pedal == BRAKING) { throttle(true); return; }
        if (mode == RACING && unlocked && boostMs == 0 && energy > 20 && speed < BOOST_CUTOFF) {
            boosts++;
            energy -= 20;
            boostMs = 1520;
            event = TURBO;
        }
    }

    function selectPad(index as Number) as Void {
        nextPad = index;
        padLane = padLine(index);
        pit = repairPad(index);
        pitGain = 0;
    }

    function padDistance() as Float {
        return 310 + PAD_SPACING * nextPad - distance;
    }

    function padLine(index as Number) as Float {
        var path = course.route;
        if (path != null && path.padKind(index) == FORK) { return (index & 1) == 0 ? 0.53 : -0.53; }
        return longRun ? RUN_LINE[index % 48] : PAD_LINE[index & 7];
    }

    function repairPad(index as Number) as Boolean {
        if (kind == SUDDEN_DEATH) { return false; }
        var path = course.route;
        if (path != null) {
            var type = path.padKind(index);
            if (type == 8 || type == FORK) { return false; }
            if (type == 9) { return true; }
        }
        return (index & 3) == 2;
    }

    function flick(side as Number) as Void {
        if (mode != RACING || pedal == BRAKING || speed < 160 || damageMs > 380 || drift != 0 || elapsed < gripAt ||
            course.stunt == TUBE || course.stunt == JUMP || attackMs > 0) { return; }
        drift = side;
        slideMs = 0;
        charge = 0;
        counter = false;
        neutral = 0;
        velocity += side * 1.15;
        event = BREAKAWAY;
    }

    function strike(side as Number) as Void {
        if (mode != RACING || elapsed < reloadAt || damageMs > 600 || speed < 55) { return; }
        attack = side;
        strikes = 0;
        if (side == 2) {
            attackMs = 630;
            reloadAt = elapsed + 1580;
            speed *= 0.92;
        } else {
            attackMs = 335;
            reloadAt = elapsed + 660;
            velocity += side * 2.15;
            steer(target + side * 0.24);
        }
    }

    private function grip(clean as Boolean) as Void {
        if (clean && counter && charge >= 180 && speed < BOOST_CUTOFF) {
            var reward = 480 + charge;
            if (boostMs < reward) { boostMs = reward; }
            speed += charge * 0.085;
            slides++;
            event = REGRIP;
        }
        drift = 0;
        gripAt = elapsed + 280;
        rail = false;
        charge = 0;
        velocity *= 0.5;
    }

    private function scrape(side as Float) as Void {
        if (drift != 0) { grip(false); }
        hits++;
        hitRival = -1;
        energy -= 10;
        damageMs = 870;
        boostMs = 0;
        speed *= 0.69;
        aim(target);
        event = IMPACT;
    }

    private function collide(i as Number, lateral as Float, gap as Float, dt as Number) as Void {
        var closing = (gaps[i] - gap) * 1000 / dt;
        var side = lateral > 0 ? 1.0 : -1.0;
        if (lateral.abs() < 0.04) { side = line > 0 ? -1.0 : 1.0; }
        hardHit = gap > 0 && closing > 0 && lateral.abs() < 0.19;
        hits++;
        if (drift != 0) { grip(false); }
        hitRival = i;
        kick = side * (hardHit ? 0.28 : 0.43);
        var loss = hardHit ? 0.14 + (closing > 120 ? 120 : closing) * 0.001 : 0.045;
        speed *= 1 - loss;
        if (field.ram[i] >= elapsed) {
            hardHit = true;
            energy -= 14;
            field.ram[i] = -elapsed - 1290;
        } else { energy -= hardHit ? 9 : 3; }
        damageMs = 870;
        draftMs = 0;
        bank += kick * 0.65;
        field.health[i] -= hardHit ? 16 : 9;
        if (field.health[i] <= 0) { field.remove(self, i, true); return; }
        event = IMPACT;
    }

    private function separation(lane as Float) as Float {
        var offset = line - lane;
        if (course.stunt == TUBE) {
            if (offset > 1) { offset -= 2; }
            if (offset < -1) { offset += 2; }
            offset *= 2.1;
        }
        return offset;
    }

    private function traffic(dt as Number, advance as Float) as Void {
        var grid = field;
        if (elapsed >= grid.decideAt) { grid.think(self); }
        var rank = 1;
        var drafting = false;
        var near = 0;
        var targets = 0;
        var tube = course.stunt == TUBE;
        var seconds = dt * 0.001;
        var step = elapsed < 1200 ? seconds * elapsed / 1200 : seconds;
        var blend = seconds * 4.2;
        var aim = grid.aim;
        var rates = grid.speed;
        var dist = gaps;
        var lanes = lines;
        var order = grid.order;
        var here = line;
        var path = branch;
        var lastGap = -200000.0;
        var prev = -1;
        var live = grid.live;
        for (var n = 0; n < 5; n++) {
            var i = order[n];
            if (live != 31 && (live & (1 << i)) == 0) { continue; }
            var old = dist[i];
            var gap = old + rates[i] * step - advance;
            var lane = lanes[i];
            lane += (aim[i] - lane) * blend;
            lanes[i] = lane;
            if (gap > 0) { rank++; }
            if ((gap > -25 && gap < 74) || (old > -8 && gap <= -25)) {
                var lateral = tube ? separation(lane) : here - lane;
                var bit = 1 << i;
                var together = path == 0 || grid.route[i] == 0 || path == grid.route[i];
                var reach = 0;
                if (gap < 28 && together && lateral > -0.85 && lateral < 0.85) {
                    reach = lateral >= 0.14 ? 1 : (lateral <= -0.14 ? 2 : 3);
                    targets |= reach;
                }
                if (reach != 0 && attackMs > 0 && (strikes & bit) == 0 &&
                    (attack == 2 || lateral * attack < 0.14)) {
                    strikes |= bit;
                    grid.hit(self, i, attack == 2 ? (lateral > 0 ? -1 : 1) : attack, attack == 2 ? 56 : 68);
                    if (grid.health[i] == 0) {
                        if (gap > 0) { rank--; }
                        continue;
                    }
                } else if (together && gap > 10 && gap < 74 && lateral > -0.26 && lateral < 0.26) {
                    drafting = true;
                } else if (together && gap <= 10 && (gap > -8 || old > -8) && lateral > -0.36 && lateral < 0.36) {
                    near |= bit;
                    if ((touching & bit) == 0 && damageMs == 0 && attackMs == 0) {
                        if (boostMs == 0) {
                            collide(i, lateral, gap, dt);
                        } else { grid.hit(self, i, lateral > 0 ? -1 : 1, 27); }
                        if (grid.health[i] == 0) {
                            if (gap > 0) { rank--; }
                            continue;
                        }
                    }
                }
            }
            if (gap < lastGap) {
                var at = n;
                for (var j = n-1; j >= 0; j--) {
                    var other = order[j];
                    if ((grid.live & (1 << other)) == 0) { continue; }
                    if (dist[other] <= gap) { break; }
                    order[at] = other;
                    at = j;
                }
                order[at] = i;
            } else { lastGap = gap; prev = i; }
            dist[i] = gap;
        }
        grid.leader = prev;
        if (kind == ELIMINATOR && elapsed >= grid.cutAt) {
            grid.cutAt += 7000;
            if (rank > grid.count) { mode = WRECK; }
            else {
                for (var j = 0; j < 5; j++) {
                    var last = order[j];
                    if (grid.health[last] > 0) { grid.remove(self, last, false); break; }
                }
            }
        }
        if (grid.count == 0 && (kind == DEATH_RACE || kind == ELIMINATOR)) { mode = FINISH; }
        grid.inRange = targets;
        touching = near;
        place = rank;
        if (drafting && boostMs == 0 && damageMs == 0 && pedal != BRAKING) {
            draftMs += dt;
            if (draftMs >= 680) {
                boostMs = 960;
                event = SLIPSTREAM;
                draftMs = 0;
            }
        } else { draftMs = 0; }
        if (grid.lastKO == elapsed) { event = KNOCKOUT; }
    }

    function step(dt as Number) as Void {
        elapsed += dt;
        if (mode == GRID) {
            if (elapsed < 0) { return; }
            mode = RACING;
            event = IGNITION;
            dt = elapsed;
        }
        var seconds = dt * 0.001;
        var track = course;
        var oneWay = longRun;
        var corner;
        if (track.route != null) {
            corner = track.bend;
        } else if (oneWay) {
            var turn = distance * 0.00323 + 1.13 * Math.sin(distance * 0.00137);
            corner = (0.76 * Math.sin(turn) + 0.37 * Math.sin(distance * 0.00721 + 0.4)).toFloat();
        } else {
            var angle = distance * 0.003926991;
            corner = (0.83 * Math.sin(angle) + 0.42 * Math.sin(angle * 2 + 0.4)).toFloat();
        }
        bend = corner;
        if (dt <= 0) { return; }
        var surface = track.stunt;
        var flying = surface == JUMP;
        var inTube = surface == TUBE;
        if (attackMs > 0) {
            attackMs -= dt;
            if (attackMs <= 0) { attackMs = 0; attack = 0; }
        }
        var input = stick;
        var entrySpeed = speed;
        if (inTube) {
            var left = (1 - track.phase) * track.span;
            if (input != 0) { rollLeft = 0.0; }
            else if (rollLeft != 0) {
                input = rollLeft < 0 ? -ROLL_STICK : ROLL_STICK;
                var reach = input * seconds * TUBE_RATE;
                if (reach.abs() > rollLeft.abs()) {
                    input = rollLeft / (seconds * TUBE_RATE);
                    reach = rollLeft;
                }
                rollLeft -= reach;
            }
            var rate = input;
            if (attackMs > 0 && attack != 2) { rate += attack * 0.42; }
            if (left < 110) { rollLeft = 0.0; rate = -line * entrySpeed / (left * TUBE_RATE); }
            var turnStep = rate * seconds * TUBE_RATE;
            if (left < 110 && turnStep.abs() > line.abs()) { line = 0.0; }
            else { line += turnStep; }
            if (line > 1) { line -= 2; }
            if (line < -1) { line += 2; }
            bank = input * 0.65;
        } else {
            var traction = entrySpeed < 250 ? entrySpeed / 250 : 1.0;
            pull = (flying ? AIR_PULL : ROAD_PULL) * corner * traction;
            if (input != 0) { turn(input * STEER_RATE * seconds); }
            var delta = target - (drift == 0 ? 0.0 : pull) - line;
            if (damageMs > 510 && hitRival >= 0) { delta += kick * (damageMs - 510) / 360; }
            if (surface == HALF_PIPE) { delta -= line * 0.12; }
            if (attackMs > 0 && attack != 2) { delta += attack * 0.32; }
            heading += (delta - heading) * (dt < 56 ? seconds * 17 : 1.0);
            if (drift == 0 && entrySpeed > 315 && target.abs() > 0.77 && corner.abs() > 0.75 &&
                delta.abs() > 0.75 && elapsed >= gripAt) { flick(target > 0 ? 1 : -1); }
            if (drift != 0) {
                slideMs += dt;
                if (input * drift < 0) { counter = true; }
                if (corner.abs() > 0.22 && entrySpeed > 170 && line.abs() < 0.9) {
                    charge += counter ? dt * 2 : dt;
                    if (charge > 960) { charge = 960; }
                }
                neutral = input == 0 ? neutral + dt : 0;
                if ((neutral >= (counter ? 55 : 400) && slideMs >= 230) || slideMs >= 1900) {
                    grip(neutral >= 55 && line.abs() < 0.78 && slideMs < 1900);
                }
            }
            var slide = drift;
            var rate = flying ? 9 : (slide != 0 ? 5 : 14);
            var push = slide != 0 ? delta * 5.3 + slide * (counter ? 0.21 : 0.84) : delta * 8.4;
            velocity += (push - velocity) * (dt * rate > 1000 ? 1.0 : seconds * rate);
            line += velocity * seconds;
            bank += (heading * 0.69 + corner * 0.18 + slide * 0.54 - bank) * (dt < 84 ? seconds * 11.5 : 1.0);
            var edge = surface == HALF_PIPE ? 1.0 : 0.92;
            rail = false;
            if (line < -edge || line > edge) {
                var side = line < 0 ? -1.0 : 1.0;
                line = edge * side;
                velocity = 0.0;
                if (surface == HALF_PIPE) {
                    velocity = -side * 0.9;
                } else if (drift == side && speed > 185) {
                    rail = true;
                    railDrain += dt;
                    energy -= railDrain / 32;
                    railDrain %= 32;
                } else if (!flying && damageMs == 0) { scrape(side); }
            }
        }
        if (boostMs > 0) { boostMs = boostMs > dt ? boostMs - dt : 0; }
        if (damageMs > 0) { damageMs = damageMs > dt ? damageMs - dt : 0; }
        if (repairMs > 0) { repairMs = repairMs > dt ? repairMs - dt : 0; }
        var boosting = boostMs > 0;
        var limit = boosting ? BOOST_SPEED : (inTube || flying ? CRUISE_SPEED : CRUISE_SPEED - 40 * line * line);
        if (!boosting) { limit += tune * 3.5; }
        var thrust = boosting ? 390 : 202 - tune * 11;
        if (drift != 0 && charge > 0) {
            limit = boosting ? POWER_SLIDE_LIMIT : DRIFT_LIMIT;
            thrust += 12 - tune * 3;
        }
        if (rail) { limit = 504.0; thrust = 155; }
        if (flying) {
            limit -= 78 * trim;
            thrust += 50;
        } else if (track.pitch > 0 && !boosting) { limit -= 32 * Math.sin(track.pitch).toFloat(); }
        var nextSpeed = speed;
        if (pedal == BRAKING) {
            var floor = flying ? 120.0 : 0.0;
            nextSpeed -= seconds * (flying ? 90 : 365);
            if (nextSpeed < floor) { nextSpeed = floor; }
        } else if (nextSpeed < limit) {
            if (pedal == FULL_POWER && !boosting) { thrust += 105; }
            nextSpeed += seconds * thrust;
            if (nextSpeed > limit) { nextSpeed = limit; }
        } else if (nextSpeed > limit) {
            nextSpeed -= seconds * (rail ? 40 : 126);
            if (nextSpeed < limit) { nextSpeed = limit; }
        }
        if (nextSpeed > SPEED_LIMIT) { nextSpeed = SPEED_LIMIT; }
        speed = nextSpeed;
        var move = seconds * nextSpeed;
        if (surface == FORK) {
            var along = -track.channelGap;
            if (along >= 0 && along < track.channelMetres) {
                if (branch == 0) {
                    branch = line > 0.17 ? 1 : -1;
                    if (branch > 0) { cuts++; }
                }
                if (branch == 1) {
                    move *= 1.2195122;
                    if (line < 0.18 || line > 0.83) {
                        if (damageMs == 0) { scrape(line > 0.83 ? 1.0 : -1.0); }
                        line = line < 0.18 ? 0.18 : 0.83;
                        velocity = 0.0;
                    }
                } else if (line > -0.1) {
                    line = -0.1;
                    velocity = 0.0;
                }
            } else { branch = 0; }
        }
        var travelledTo = distance + move;
        distance = travelledTo;
        var currentLap = oneWay ? lap : 1 + travelledTo.toNumber() / lapMetres;
        if (!oneWay) { lap = currentLap; }
        if (!unlocked && (currentLap >= 2 || (oneWay && travelledTo >= finishMetres / 3))) { unlocked = true; }
        track.locate(travelledTo, oneWay, currentLap);
        var nextSurface = track.stunt;
        if (inTube && nextSurface != TUBE) { line = 0.0; target = 0.0; rollLeft = 0.0; }
        if ((!inTube && nextSurface == TUBE) || (!flying && nextSurface == JUMP)) {
            if (drift != 0) { grip(false); }
            velocity *= 0.25;
            if (nextSurface == TUBE) { line *= TUBE_ENTRY_SCALE; }
        }
        if (flying && nextSurface != JUMP) {
            trim = 0.0;
            if (track.narrow && line.abs() > 0.56) {
                var side = line > 0 ? 1.0 : -1.0;
                line = side * 0.5;
                velocity = -side;
                if (damageMs == 0) { scrape(side); }
            } else if (line.abs() < 0.3 && damageMs == 0 && pedal != BRAKING) {
                var reward = track.narrow ? 1400 : 900;
                if (boostMs < reward) { boostMs = reward; }
                landings++;
                event = TURBO;
            }
        }
        var gap = 310 + PAD_SPACING * nextPad - travelledTo;
        if (gap < PIT_METRES && (gap <= 0 || pit) && (310 + PAD_SPACING * nextPad < finishMetres || kind == DEATH_RACE || kind == ELIMINATOR)) {
            var offset = separation(padLane);
            if (offset > -PAD_HALF_WIDTH && offset < PAD_HALF_WIDTH) {
                if (pit) {
                    if (energy < 100 && pitGain < 420) {
                        var before = pitGain / 12;
                        pitGain += dt;
                        if (pitGain > 420) { pitGain = 420; }
                        var gain = pitGain / 12 - before;
                        if (gain > 0) {
                            if (before == 0) { event = REPAIR; }
                            energy += gain;
                            if (energy > 100) { energy = 100; }
                            repairMs = 710;
                        }
                    }
                } else if (speed < BOOST_CUTOFF && pedal != BRAKING) {
                    if (boostMs < 1200) { boostMs = 1200; }
                    event = TURBO;
                }
            }
            if (gap <= 0) { selectPad(nextPad+1); }
        }
        traffic(dt, move);
        if (elapsed >= pulseAt || previousHits != hits) {
            pulseAt = elapsed + 480;
            if (previousHits != hits) {
                sector = (distance.toNumber() % lapMetres) * 8 / lapMetres;
                risk[sector]++;
                var feature = flying ? JUMP : course.stunt;
                trouble[feature]++;
                previousHits = hits;
            }
            var slot = line < -0.25 ? 0 : (line > 0.25 ? 2 : 1);
            lineUse[slot]++;
            if (kind == ENDLESS) {
                if (pending == null) { pending = tour.route(tour.leg + 1); }
                drain += 1 + (tour.leg < 4 ? tour.leg : 4);
                if (drain >= 5) { energy--; drain -= 5; }
            }
        }
        var echo = ghost;
        if (echo != null) {
            if (distance >= echo.next && move > 0) { echo.capture(self, move, dt); }
            if (echo.saved != null) { echo.playback(elapsed); }
        }
        if (energy <= 0) {
            energy = 0;
            mode = WRECK;
        } else if (kind == ENDLESS && distance >= finishMetres) { extend(); }
        else if (distance >= finishMetres && kind != DEATH_RACE && kind != ELIMINATOR) {
            if (!longRun) { lap = 3; }
            mode = FINISH;
        }
    }

    function save() as Boolean {
        return new RaceSave().write(self);
    }

    function restore() as Boolean {
        var data;
        try { data = Application.Storage.getValue(RACE_SLOT); } catch (e) { return false; }
        if (data instanceof Array && data.size() == 8 && data[0] instanceof Number && (data[0] as Number) == RACE_FORMAT) {
            return new RaceSave().read(self, data);
        }
        if (!(data instanceof Array) || (data.size() != 11 && data.size() != 15 && (data.size() < 24 || data.size() > 162))) { return false; }
        if (!numbers(data, 11, 162)) { return false; }
        var v = data as Array<Number>;
        if (v.size() >= 15) {
            if (v[11] < 0 || v[11] > 1 || v[12] < -1 || v[12] > 4 || v[13].abs() > 44 ||
                v[14] < 0 || v[14] > 1) { return false; }
            var route = null;
            if (v.size() > 15) {
                var path = v.slice(16, v.size());
                if (!validRoute(path) || v[15] < 1 || v[15] > 3 || (path[1] == 1) != (v[11] == 1)) { return false; }
                route = new DrawnRoute(path, v[15]);
            }
            tour.pick = v[11];
            configure(v[11] == 1, route);
            hitRival = v[12];
            kick = v[13] / 100.0;
            hardHit = v[14] == 1;
        }
        var limit = finishMetres;
        if (v[0] < 0 || v[1] < 0 || v[1] >= limit * 1000 || v[2] < 0 || v[2] > 356000 ||
            v[3].abs() > 10000 || v[4].abs() > 10000 || v[5] <= 0 || v[5] > 100 ||
            v[6] < 0 || v[6] > 1520 || v[7] < 0 || v[7] > 870 || v[8] < 0 ||
            v[8] > 710 || v[9] < 0 || v[9] > 680 || v[10] < 0 || v[10] > (limit + 89) / PAD_SPACING) { return false; }
        elapsed = v[0];
        distance = v[1] / 1000.0;
        speed = v[2] / 1000.0;
        line = v[3] / 10000.0;
        target = v[4] / 10000.0;
        energy = v[5];
        boostMs = v[6];
        damageMs = v[7];
        repairMs = v[8];
        draftMs = v[9];
        selectPad(v[10]);
        lap = longRun ? 1 : 1 + distance.toNumber() / lapMetres;
        course.locate(distance, longRun, lap);
        unlocked = lap > 1 || (longRun && distance >= finishMetres / 3);
        var loaded = course.route;
        if (loaded != null) { bend = course.bend; }
        var secs = elapsed * 0.001;
        var driving = secs < 1.2 ? secs * secs / 2.4 : secs - 0.6;
        place = 1;
        for (var i = 0; i < 5; i++) {
            var rival = LEAD[i] + driving * PACE[i] + (driving < 15 ? driving : 15) * LAUNCH_BOOST[i];
            gaps[i] = rival * packScale + driving * 230 * (1 - packScale) - distance;
            if (gaps[i] > 0) { place++; }
        }
        mode = PARKED;
        return true;
    }
}
