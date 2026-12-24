import Toybox.Lang;
import Toybox.Math;

enum Style { TECHNICIAN, BULLY, GAMBLER, DRIFTER, HUNTER, ROOKIE }
const PILOTS = ["Sable", "Knox", "Vega", "Flux", "Kestrel", "Pip"];
const STYLES = ["Technician", "Bully", "Gambler", "Drifter", "Hunter", "Rookie"];

const GRID_LINES = [-0.56, 0.49, -0.08, 0.61, -0.57];

class Field {
    private const CRUISE = [280, 255, 263, 263, 277, 239];
    private const QUICK_CRUISE = [320, 288, 286, 292, 290, 264];
    var pilots as Array<Number> = [5, 1, 2, 3, 0];
    var speed as Array<Number> = [239, 255, 263, 263, 280];
    var aim as Array<Float> = GRID_LINES.slice(0, 5) as Array<Float>;
    var health as Array<Number> = [100, 100, 100, 100, 100];
    var ram as Array<Number> = [0, 0, 0, 0, 0];
    var route as Array<Number> = [0, 0, 0, 0, 0];
    var order as Array<Number> = [0, 1, 2, 3, 4];
    var live as Number = 31;
    var count as Number = 5;
    var cursor as Number = 0;
    var decideAt as Number = 0;
    var seed as Number = 0;
    var pace as Number = 0;
    var parPace as Number = 0;
    var target as Number = -1;
    var memory as Number = 0;
    var leader as Number = 4;
    var victim as Number = -1;
    var blastAt as Number = -1000;
    var blastLine as Float = 0.0;
    var blastGap as Float = 0.0;
    var kos as Number = 0;
    var lastKO as Number = -1000;
    var inRange as Number = 0;
    var cutAt as Number = 10000;

    function grid(r as Race, skill as Number, grudge as Number) as Void {
        var series = r.tour;
        seed = r.kind == CHAMPIONSHIP ? 3 : series.seed;
        pace = skill;
        target = r.kind == REVENGE ? series.rival : -1;
        memory = target < 0 ? 0 : grudge;
        pilots = series.roster();
        for (var j = 0; j < 5; j++) {
            speed[j] = cruise(r, pilots[j]);
        }
    }

    private function cruise(r as Race, style as Number) as Number {
        return (r.kind == QUICK ? QUICK_CRUISE : CRUISE)[style] + pace;
    }

    function remove(r as Race, i as Number, credit as Boolean) as Void {
        if ((live & (1 << i)) == 0) { return; }
        victim = i;
        blastAt = r.elapsed;
        blastLine = r.lines[i];
        blastGap = r.gaps[i];
        health[i] = 0;
        live &= ~(1 << i);
        count--;
        r.gaps[i] = -100000.0;
        if (credit) {
            kos++;
            lastKO = r.elapsed;
            if (r.kind == DEATH_RACE) { r.energy = r.energy >= 85 ? 100 : r.energy + 15; }
        }
    }

    function hit(r as Race, i as Number, side as Number, force as Number) as Void {
        health[i] -= force;
        if (health[i] <= 0) {
            remove(r, i, true);
        } else {
            speed[i] -= 57;
            if (speed[i] < 140) { speed[i] = 140; }
            var pos = r.lines[i] + side * 0.38;
            r.lines[i] = pos > 0.93 ? 0.93 : (pos < -0.93 ? -0.93 : pos);
            aim[i] = r.lines[i];
            ram[i] = -r.elapsed - 690;
            r.event = STRIKE;
        }
        r.hitRival = i;
        r.hardHit = force > 30;
    }

    function think(r as Race) as Void {
        var now = r.elapsed;
        decideAt = now + 76;
        var i = cursor;
        cursor = i == 4 ? 0 : i + 1;
        if (health[i] == 0) { return; }
        var gap = r.gaps[i];
        var style = pilots[i];
        seed = (seed * 25173 + 13849) & 65535;
        var v = cruise(r, style);
        var lane = GRID_LINES[i] * 0.55;
        var bend = r.bend;
        var aggression = style == BULLY || (style == HUNTER && r.place <= 2);
        if (style == TECHNICIAN) {
            lane = bend * 0.38;
            if (r.bend.abs() < 0.2 && seed < 9000 && health[i] > 72) { v += 47; health[i] -= 5; }
        } else if (style == GAMBLER) {
            if (seed < 15400 && health[i] > 9) { v += 72; health[i] -= 9; }
            lane = r.padLane;
        } else if (style == DRIFTER) {
            lane = -bend * 0.55;
            if (bend.abs() > 0.53) { v += 39; }
        } else if (style == ROOKIE) {
            lane = (seed - 32768) / 44800.0;
            v += (seed >> 10) - 37;
            if (seed < 5500) { v += 108; }
        } else if (style == HUNTER) {
            if (r.place == 1) { lane = r.line; v += 20; }
            else { lane = r.lines[leader]; v += leader == i ? -8 : 10; }
        } else {
            lane = gap.abs() < 92 ? r.line : -lane;
            v += 7;
        }
        if (i == 4 && parPace > 0) { v = parPace + (now < 15600 ? 54 : 0); }
        var fight = r.kind == DEATH_RACE;
        if (pilots[i] == target) {
            v += 9 + memory;
            if (memory > 0 && gap.abs() < 45) { aggression = true; }
        }
        if (fight) {
            var push = (gap * 0.75).toNumber();
            v = (v + r.speed.toNumber()) / 2 - (push < -95 ? -95 : (push > 95 ? 95 : push));
            if (v < 162) { v = 162; }
            aggression = aggression || seed < 13800;
            if (gap.abs() < 48) { lane = aggression ? r.line : GRID_LINES[i]; }
        }
        if (r.course.channel == FORK) {
            var at = gap - r.course.channelGap;
            if (at >= -104 && at < r.course.channelMetres) {
                if (route[i] == 0) {
                    route[i] = style == GAMBLER || (style != TECHNICIAN && seed < 26400) ? 1 : -1;
                }
                lane = route[i] > 0 ? 0.49 : -0.52;
                if (route[i] > 0 && at >= 0) {
                    v = v * 100 / 82;
                    if (style == GAMBLER && seed < 14000) { health[i] -= 14; v -= 68; }
                }
            } else { route[i] = 0; }
        } else { route[i] = 0; }
        if (health[i] <= 0) { remove(r, i, false); return; }
        if (aggression && now > ram[i].abs() && route[i] == 0) {
            if (gap.abs() < 19 && (r.line - r.lines[i]).abs() < 0.58) {
                lane = r.line;
                ram[i] = now + 350;
            } else if (fight || style == BULLY || style == HUNTER) {
                var next = leader == i ? (i + 1) % 5 : leader;
                if (health[next] > 0 && (gap - r.gaps[next]).abs() < 19 && (r.lines[next] - r.lines[i]).abs() < 0.42) {
                    health[next] -= fight ? 22 : 8;
                    if (health[next] <= 0) { remove(r, next, false); }
                    ram[i] = -now - 1020;
                }
            }
        }
        if (ram[i] >= 0 || now + ram[i] > 0) { speed[i] = v; aim[i] = lane; }
    }
}
