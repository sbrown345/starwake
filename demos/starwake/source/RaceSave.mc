import Toybox.Application;
import Toybox.Lang;

const RACE_FORMAT = -2;

class RaceSave {
    function write(r as Race) as Boolean {
        var path = r.course.route;
        var route = [] as Array<Number>;
        if (path != null && path.slot > 0) {
            route.add(path.slot);
            route.addAll(path.data);
        }
        var body = [r.elapsed, (r.distance*1000).toNumber(), (r.speed*1000).toNumber(),
            (r.line*10000).toNumber(), (r.target*10000).toNumber(), r.energy, r.boostMs, r.damageMs,
            r.repairMs, r.draftMs, r.nextPad, r.hitRival, (r.kick*100).toNumber(), r.hardHit ? 1 : 0,
            r.place, r.touching, r.pitGain, r.tune, r.travelled, r.drain, r.pulseAt];
        var input = [(r.heading*10000).toNumber(), (r.velocity*10000).toNumber(), (r.bank*10000).toNumber(),
            (r.trim*1000).toNumber(), r.drift, r.slideMs, r.charge, r.counter ? 1 : 0, r.neutral,
            r.gripAt, r.rail ? 1 : 0, r.railDrain, r.attack, r.attackMs, r.reloadAt, r.strikes, r.branch, r.pedal];
        var grid = r.field;
        var cars = [grid.cursor, grid.decideAt, grid.seed, grid.pace, grid.memory, grid.leader,
            grid.kos, grid.cutAt] as Array<Number>;
        for (var i = 0; i < 5; i++) {
            cars.addAll([grid.pilots[i], grid.health[i], grid.speed[i], grid.order[i],
                grid.ram[i], grid.route[i], (r.gaps[i]*1000).toNumber(),
                (r.lines[i]*10000).toNumber(), (grid.aim[i]*10000).toNumber()] as Array<Number>);
        }
        var results = [r.hits, r.boosts, r.slides, r.landings, r.cuts] as Array<Number>;
        results.addAll(r.risk);
        results.addAll(r.trouble);
        results.addAll(r.lineUse);
        var ghost = r.ghost;
        var recording = ghost == null ? [] as Array<Number> : ghost.run;
        try {
            var state = [RACE_FORMAT, r.tour.pack(), route, body, input, cars, results, recording];
            Application.Storage.setValue(RACE_SLOT, state as Array<Application.Storage.ValueType>);
            return true;
        } catch (e) { return false; }
    }

    private function restoreBody(r as Race, a as Array<Number>) as Boolean {
        var forever = r.kind == DEATH_RACE || r.kind == ELIMINATOR;
        if (a[0] < 0 || a[0] > 2147481000 || a[1] < 0 || (!forever && a[1] >= r.finishMetres * 1000) ||
            a[2] < 0 || a[2] > 833334 || a[3].abs() > 10000 || a[4].abs() > 10000 ||
            a[5] < 1 || a[5] > 100 || a[6] < 0 || a[6] > 1520 || a[7] < 0 || a[7] > 870 ||
            a[8] < 0 || a[8] > 710 || a[9] < 0 || a[9] > 680 || a[10] < 0 ||
            a[10] > a[1] / (PAD_SPACING * 1000) + 1 || a[11] < -1 || a[11] > 4 || a[12].abs() > 44 ||
            a[13] < 0 || a[13] > 1 || a[14] < 1 || a[14] > 6 || a[15] < 0 || a[15] > 31 || a[16] < 0 || a[16] > 420 ||
            a[17].abs() > 7 || a[18] < 0 || a[19] < 0 || a[19] > 4 ||
            a[20] < 0 || a[20] > a[0] + 480 || (r.kind != ENDLESS && (a[18] != 0 || a[19] != 0))) { return false; }
        r.elapsed = a[0];
        r.distance = a[1] / 1000.0;
        r.speed = a[2] / 1000.0;
        r.line = a[3] / 10000.0;
        r.target = a[4] / 10000.0;
        r.energy = a[5];
        r.boostMs = a[6];
        r.damageMs = a[7];
        r.repairMs = a[8];
        r.draftMs = a[9];
        r.selectPad(a[10]);
        r.hitRival = a[11];
        r.kick = a[12] / 100.0;
        r.hardHit = a[13] == 1;
        r.place = a[14];
        r.touching = a[15];
        r.pitGain = a[16];
        r.travelled = a[18];
        r.drain = a[19];
        r.pulseAt = a[20];
        r.lap = r.longRun ? 1 : 1 + r.distance.toNumber() / r.lapMetres;
        r.unlocked = r.unlocked || r.lap > 1 || (r.longRun && r.distance >= r.finishMetres/3);
        r.course.locate(r.distance, r.longRun, r.lap);
        return true;
    }

    private function restoreInput(r as Race, a as Array<Number>) as Boolean {
        if (a[0].abs() > 40000 || a[1].abs() > 400000 || a[2].abs() > 40000 || a[3].abs() > 1000 ||
            a[4].abs() > 1 || a[5] < 0 || a[5] > 2000 || a[6] < 0 || a[6] > 960 ||
            a[7] < 0 || a[7] > 1 || a[8] < 0 || a[8] > 2000 || a[9] < 0 || a[9] > r.elapsed + 280 ||
            a[10] < 0 || a[10] > 1 || (a[10] == 1 && a[4] == 0) ||
            a[11] < 0 || a[11] > 31 || a[12] < -1 || a[12] > 2 || a[13] < 0 || a[13] > 630 ||
            (a[12] == 0) != (a[13] == 0) || a[14] < 0 || a[14] > r.elapsed + 1580 ||
            a[15] < 0 || a[15] > 31 || a[16].abs() > 1) { return false; }
        r.heading = a[0] / 10000.0;
        r.velocity = a[1] / 10000.0;
        r.bank = a[2] / 10000.0;
        r.trim = a[3] / 1000.0;
        r.drift = a[4];
        r.slideMs = a[5];
        r.charge = a[6];
        r.counter = a[7] == 1;
        r.neutral = a[8];
        r.gripAt = a[9];
        r.rail = a[10] == 1;
        r.railDrain = a[11];
        r.attack = a[12];
        r.attackMs = a[13];
        r.reloadAt = a[14];
        r.strikes = a[15];
        r.branch = a[16];
        if (a.size() > 17) {
            if (a[17] < BRAKING || a[17] > FULL_POWER || (a[17] == BRAKING && (a[4] != 0 || r.boostMs > 0))) { return false; }
            r.pedal = a[17] as Pedal;
        }
        return true;
    }

    private function restoreCars(r as Race, a as Array<Number>) as Boolean {
        var grid = r.field;
        if (a[0] < 0 || a[0] >= 5 || a[1] < 0 || a[1] > r.elapsed + 76 ||
            a[2] < 0 || a[2] > 65535 || a[3].abs() > 60 ||
            a[4] < 0 || a[4] > 8 || a[5] < -1 || a[5] > 4 || a[6] < 0 || a[6] > 5 || a[7] < 0 || a[7] > 45000) { return false; }
        grid.cursor = a[0];
        grid.decideAt = a[1];
        grid.seed = a[2];
        grid.pace = a[3];
        grid.memory = a[4];
        grid.leader = a[5];
        grid.kos = a[6];
        grid.cutAt = a[7];
        var order = 0;
        for (var i = 0; i < 5; i++) {
            var p = 8 + i * 9;
            if (a[p] != grid.pilots[i] || a[p+1] < 0 || a[p+1] > 100 || a[p+2] < 0 || a[p+2] > 900 ||
                a[p+3] < 0 || a[p+3] > 4 || a[p+4].abs() > r.elapsed + 1290 || a[p+5].abs() > 1 ||
                a[p+7].abs() > 10000 || a[p+8].abs() > 10000) { return false; }
            order |= 1 << a[p+3];
            grid.health[i] = a[p+1];
            grid.speed[i] = a[p+2];
            grid.order[i] = a[p+3];
            grid.ram[i] = a[p+4];
            grid.route[i] = a[p+5];
            r.gaps[i] = a[p+6] / 1000.0;
            r.lines[i] = a[p+7] / 10000.0;
            grid.aim[i] = a[p+8] / 10000.0;
            if (grid.health[i] == 0) {
                grid.live &= ~(1 << i);
                grid.count--;
                r.gaps[i] = -100000.0;
            }
        }
        return order == 31 && grid.kos <= 5 - grid.count && (grid.leader >= 0 || grid.count == 0);
    }

    function read(r as Race, v as Array<Application.Storage.ValueType>) as Boolean {
        if (v.size() != 8 || !numbers(v[2], 0, 147) || !numbers(v[3], 21, 21) ||
            !numbers(v[4], 17, 18) || !numbers(v[5], 53, 53) || !numbers(v[6], 24, 24) ||
            !numbers(v[7], 0, 321)) { return false; }
        var series = new Tour();
        if (!series.unpack(v[1])) { return false; }
        var route = null;
        var path = v[2] as Array<Number>;
        if (path.size() > 0) {
            var data = path.slice(1, path.size()) as Array<Number>;
            if (series.kind != QUICK || !validRoute(data) || path[0] < 1 || path[0] > 3) { return false; }
            route = new DrawnRoute(data, path[0]);
        }
        var state = v[3] as Array<Number>;
        r.begin(series, state[17], route, 0);
        if (!restoreBody(r, state) || !restoreInput(r, v[4] as Array<Number>) ||
            !restoreCars(r, v[5] as Array<Number>)) { return false; }
        var stats = v[6] as Array<Number>;
        for (var i = 0; i < stats.size(); i++) {
            if (stats[i] < 0 || stats[i] > 10000000) { return false; }
        }
        r.hits = stats[0];
        r.previousHits = r.hits;
        r.boosts = stats[1];
        r.slides = stats[2];
        r.landings = stats[3];
        r.cuts = stats[4];
        r.risk = stats.slice(5, 13);
        r.trouble = stats.slice(13, 21);
        r.lineUse = stats.slice(21, 24);
        var echo = r.ghost;
        var recorded = v[7] as Array<Number>;
        if (recorded.size() == 0) { r.ghost = null; }
        else if (echo == null || !echo.resume(recorded, r)) { return false; }
        r.mode = PARKED;
        return true;
    }
}
