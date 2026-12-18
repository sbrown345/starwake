import Toybox.Application;
import Toybox.Lang;
import Toybox.System;
import Toybox.Time;

const EVENT_NAMES = ["Quick Race", "Championship", "Survival", "Death Race", "Eliminator",
    "Rival Revenge", "Sudden Death", "Gauntlet", "Daily Circuit", "Endless Road",
    "Ghost Challenge", "League Tracks", "Coach"];
const ROUNDS = [1, 4, 5, 1, 1, 5, 1, 3, 1, 1, 1, 1, 1];

function numbers(data as Object?, minimum as Number, maximum as Number) as Boolean {
    if (!(data instanceof Array) || data.size() < minimum || data.size() > maximum) { return false; }
    for (var i = 0; i < data.size(); i++) {
        if (!(data[i] instanceof Number) || (data[i] as Number) < -2147483647) { return false; }
    }
    return true;
}

function utcDay() as Number {
    return Time.now().value() / 86400;
}

class Director {
    private var seed as Number;

    function initialize(key as Number, stage as Number) {
        seed = (key * 2753 + stage * 11713 + LAB_VERSION) & 65535;
    }

    private function roll(limit as Number) as Number {
        seed = (seed * 25173 + 13849) & 65535;
        return (seed >> 5) % limit;
    }

    function design(daily as Boolean, difficulty as Number) as Array<Number> {
        var level = difficulty > 8 ? 8 : difficulty;
        var index = daily ? roll(12) : level + roll(4);
        var pattern = leagueRoute(index);
        var n = (pattern.size() - 2) / 3;
        if (daily) { n = 7 + roll(3); }
        var route = [1, daily ? 3 : 1] as Array<Number>;
        var mirror = roll(2) == 1;
        var sequence = n >= 8 ? roll(3) : 1;
        var strain = 0;
        var last = 0;
        for (var i = 0; i < n; i++) {
            var p = i * 3 + 2;
            var x = pattern[p] + roll(33) - 16;
            var y = pattern[p+1] + roll(25) - 12;
            if (mirror) { x = 465 - x; }
            if (i > 0 && x == route[p-3] && y == route[p-2]) { x++; }
            var k = pattern[p+2];
            if (i == 0 || i == n - 1) { k = 0; }
            else if (i == 1) { k = 8; }
            else if (last == 3) { k = 9; }
            else if (i == n - 2) { k = strain >= 2 ? 9 : 8; }
            else if (i == 2) { k = roll(2) == 0 ? 6 : 7; }
            else if (sequence == 0 && i < 6) { k = i == 3 ? 4 : (i == 4 ? 1 : 3); }
            else if (strain >= 3) { k = 9; }
            else if (i == 3) { k = sequence == 1 ? 5 : 2; }
            else if (i == 5) { k = sequence == 1 ? 3 : 1; }
            else if (k == last || roll(3) == 0) { k = 1 + roll(7); }
            if (k == 0 || k >= 8) { strain = 0; }
            else { strain += k == 2 || k == 5 ? 2 : 1; }
            route.add(x);
            route.add(y);
            route.add(k);
            last = k;
        }
        return route;
    }
}

class Tour {
    private const AWARDS = [10, 7, 5, 3, 2, 1];
    var kind as Discipline = QUICK;
    var seed as Number = 0;
    var leg as Number = 0;
    var pick as Number = 0;
    var rival as Number = 0;
    var reserve as Number = 100;
    var wins as Number = 0;
    var goal as Number = 0;
    var points as Array<Number> = [0, 0, 0, 0, 0, 0, 0];
    var qualified as Boolean = true;
    var rank as Number = 1;
    var stored as Boolean = true;

    function start(event as Discipline, selection as Number) as Void {
        kind = event;
        if (kind == DAILY) { seed = utcDay(); }
        if (kind == SURVIVAL || kind == ENDLESS) {
            seed = (Time.now().value() ^ System.getTimer()) & 65535;
        }
        if (kind == REVENGE) { rival = selection; }
        else { pick = selection; }
    }

    function rounds() as Number { return ROUNDS[kind]; }

    function roster() as Array<Number> {
        var pilots = [ROOKIE, BULLY, GAMBLER, DRIFTER, TECHNICIAN] as Array<Number>;
        var offset = kind == CHAMPIONSHIP ? 3 : seed % 6;
        var missing = true;
        for (var i = 0; i < 5; i++) {
            pilots[i] = (pilots[i] + offset) % 6;
            if (pilots[i] == rival) { missing = false; }
        }
        if (kind == REVENGE && missing) { pilots[4] = rival; }
        return pilots;
    }

    function track() as Number {
        if (kind == CHAMPIONSHIP) { return leg * 3; }
        if (kind == REVENGE) { return leg == 4 ? 11 : 1 + leg * 2; }
        if (kind == GAUNTLET) { return 2 + leg * 3; }
        if (kind == SHOWCASE || kind == TRAINING) { return pick; }
        return -1;
    }

    function sketch(stage as Number) as Array<Number>? {
        var index = track();
        if (index >= 0) { return leagueRoute(index); }
        if (kind == DAILY || kind == ENDLESS || kind == SURVIVAL) {
            var director = new Director(seed, stage);
            return director.design(kind == DAILY, kind == SURVIVAL ? stage * 2 : stage);
        }
        return null;
    }

    function route(stage as Number) as DrawnRoute? {
        var data = sketch(stage);
        return data == null ? null : new DrawnRoute(data, 0);
    }

    function pack() as Array<Number> {
        var data = [LAB_VERSION, kind, seed, leg, pick, rival, reserve, wins, goal] as Array<Number>;
        data.addAll(points);
        return data;
    }

    function unpack(value as Object?) as Boolean {
        if (!numbers(value, 16, 16)) { return false; }
        var a = value as Array<Number>;
        if (a[0] != LAB_VERSION || a[1] < QUICK || a[1] > TRAINING || a[2] < 0 || a[2] > 65535 ||
            a[3] < 0 || (a[1] == ENDLESS ? a[3] > 100000 : a[3] >= ROUNDS[a[1]]) ||
            a[4] < 0 || a[4] >= LAB_NAMES.size() || a[5] < 0 || a[5] >= 6 ||
            a[6] < 1 || a[6] > 100 || a[7] < 0 || a[7] > 5 || a[8] < 0 || a[8] > 5 ||
            ((a[1] == QUICK || a[1] == GHOST) && a[4] > 1) ||
            (a[1] == REVENGE && a[7] > a[3])) { return false; }
        for (var i = 9; i < 16; i++) { if (a[i] < 0 || a[i] > 50) { return false; } }
        kind = a[1] as Discipline;
        seed = a[2];
        leg = a[3];
        pick = a[4];
        rival = a[5];
        reserve = a[6];
        wins = a[7];
        goal = a[8];
        points = a.slice(9, 16) as Array<Number>;
        standings();
        return true;
    }

    function resume(event as Discipline) as Boolean {
        try {
            var saved = Application.Storage.getValue("series-" + event);
            return unpack(saved) && kind == event && rounds() > 1;
        } catch (e) { return false; }
    }

    function standings() as Void {
        rank = 1;
        for (var i = 0; i < 6; i++) {
            if (points[i] > points[6]) { rank++; }
        }
    }

    function complete(r as Race) as Void {
        var alive = r.mode == FINISH;
        var grid = r.field;
        if (alive) { points[6] += AWARDS[r.place-1]; }
        var ahead = 0;
        for (var n = 4; n >= 0; n--) {
            var i = grid.order[n];
            var who = grid.pilots[i];
            if (kind == REVENGE && who == rival && alive && r.gaps[i] <= 0) { wins++; }
            if (grid.health[i] <= 0) { continue; }
            if (alive && ahead == r.place-1) { ahead++; }
            points[who] += AWARDS[ahead];
            ahead++;
        }
        standings();
        if (kind == SURVIVAL) { qualified = alive && r.place <= 5 - leg; }
        if (kind == GAUNTLET) {
            qualified = alive;
            if (alive) { reserve = r.energy; }
        }
        leg++;
        if (leg == rounds() && kind == REVENGE) { qualified = wins >= 3; }
        if (leg == rounds() && kind == CHAMPIONSHIP) { qualified = rank == 1; }
        try {
            if (leg < rounds() && qualified) {
                Application.Storage.setValue("series-" + kind, pack() as Array<Application.Storage.ValueType>);
            } else { Application.Storage.deleteValue("series-" + kind); }
        } catch (e) { stored = false; }
    }
}
