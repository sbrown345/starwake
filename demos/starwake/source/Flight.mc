import Toybox.Lang;

enum FlightMode { TITLE, FLYING, PAUSED, WON, LOST }
enum Encounter { CLEAR, STAR, THORN, RESCUE, BLOCKED }

class Flight {
    const ROUTE = [
        ["x*.", ".x*", ".*x", "*x.", ".*x", "x.*", "x*x", "*x."],
        ["+x.", "x*.", ".x*", "x+x", "*x.", "x.*", ".+x", "x*."],
        ["xx*", "x*x", "*xx", "x*x", "xx*", "*xx", "x*x", "xx*"],
        ["x*x", "*xx", "xx*", "x*x", "xx*", "*xx"]
    ];
    const INTERVAL = [1400, 1250, 1120, 1030];
    const FIRST = 3100;
    const SHIELD_MS = 850;
    const MAX_CHARGE = 3;

    var mode as FlightMode = TITLE;
    var sector as Number = 0;
    var row as Number = 0;
    var lane as Number = 1;
    var hull as Number = 3;
    var score as Number = 0;
    var streak as Number = 0;
    var hits as Number = 0;
    var charge as Number = MAX_CHARGE;
    var clock as Number = 0;
    var entered as Number = 0;
    var shieldUntil as Number = 0;
    var contact as Number = -2000;
    var result as Encounter = CLEAR;
    var rows as Array<Array<Encounter>> = [];

    function initialize() {
        loadSector();
    }

    function loadSector() as Void {
        rows = [];
        var symbols = {"*" => STAR, "x" => THORN, "+" => RESCUE, "." => CLEAR};
        var course = ROUTE[sector];
        for (var i = 0; i < course.size(); i++) {
            var slots = course[i].toCharArray();
            var cells = [] as Array<Encounter>;
            for (var j = 0; j < slots.size(); j++) {
                cells.add(symbols[slots[j].toString()] as Encounter);
            }
            rows.add(cells);
        }
    }

    function steer(to as Number) as Void {
        if (mode == FLYING && to >= 0 && to <= 2) { lane = to; }
    }

    function pulse() as Void {
        if (charge == MAX_CHARGE && mode == FLYING) {
            charge = 0;
            shieldUntil = clock + SHIELD_MS;
        }
    }

    function remaining() as Number {
        return entered + FIRST + row * INTERVAL[sector] - clock;
    }

    function multiplier() as Number {
        return streak >= 5 ? 5 : (streak == 0 ? 1 : streak);
    }

    function advance(dt as Number) as Void {
        clock += dt;
        if (clock < entered + FIRST) { return; }
        if (hull == 0 || hits == 3 || row == rows.size()) {
            if (clock - contact < (hits == 3 ? 1550 : 900)) { return; }
            if (hull == 0 || (sector == 3 && hits < 3)) {
                mode = LOST;
            } else if (hits == 3) {
                score += hull * 500;
                mode = WON;
            } else {
                sector++;
                loadSector();
                row = 0;
                entered = clock;
                result = CLEAR;
            }
            return;
        }
        if (remaining() > 0) { return; }
        contact = clock;
        result = rows[row][lane];
        row++;
        if (result == THORN) {
            if (clock < shieldUntil) {
                result = BLOCKED;
                score += 50;
            } else {
                hull--;
                streak = 0;
            }
        } else if (result == CLEAR) {
            streak = 0;
        } else {
            streak++;
            score += 100 * multiplier();
            if (charge < MAX_CHARGE) { charge++; }
            if (result == RESCUE && hull < 3) { hull++; }
            if (sector == 3) { hits++; }
        }
    }
}
