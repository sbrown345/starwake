import Toybox.Application;
import Toybox.Lang;

const CHALLENGES = ["Finish without hits", "Link 2 drift boosts", "Land in the middle",
    "Take a shortcut", "Finish with 60%", "Beat par"];

class Coach {
    var runs as Number = 0;
    var boosts as Number = 0;
    var wrecks as Number = 0;
    var best as Number = 0;
    var lastRun as Number = 0;
    var spread as Number = 0;
    var goal as Number = 1;
    var suggested as Number = 0;
    var risk as Array<Number> = [0, 0, 0, 0, 0, 0, 0, 0];
    var trouble as Array<Number> = [0, 0, 0, 0, 0, 0, 0, 0];
    var lines as Array<Number> = [0, 0, 0];
    var rivals as Array<Number> = [0, 0, 0, 0, 0, 0];
    var stored as Boolean = true;
    var tip as String = "";

    function initialize() {
        try {
            var value = Application.Storage.getValue("driving");
            if (!numbers(value, 34, 34)) { return; }
            var a = value as Array<Number>;
            if (a[0] != 1 || a[7] > 5 || a[8] >= LAB_NAMES.size()) { return; }
            for (var i = 1; i < a.size(); i++) {
                if (a[i] < 0 || a[i] > (i >= 28 ? 8 : 100000000)) { return; }
            }
            runs = a[1];
            boosts = a[2];
            wrecks = a[3];
            best = a[4];
            lastRun = a[5];
            spread = a[6];
            goal = a[7];
            suggested = a[8];
            risk = a.slice(9, 17) as Array<Number>;
            trouble = a.slice(17, 25) as Array<Number>;
            lines = a.slice(25, 28) as Array<Number>;
            rivals = a.slice(28, 34) as Array<Number>;
        } catch (e) {}
    }

    function peak(a as Array<Number>) as Number {
        var largest = 0;
        for (var i = 1; i < a.size(); i++) {
            if (a[i] > a[largest]) { largest = i; }
        }
        return largest;
    }

    function achieved(r as Race) as Boolean {
        if (r.mode != FINISH) { return false; }
        switch (r.tour.goal) {
            case 0: return r.hits == 0;
            case 1: return r.slides >= 2;
            case 2: return r.landings > 0;
            case 3: return r.cuts > 0;
            case 4: return r.energy >= 60;
        }
        return r.elapsed < LAB_PAR_MS[r.tour.pick];
    }

    function log(r as Race) as Void {
        runs++;
        boosts += r.boosts;
        if (r.mode == WRECK) { wrecks++; }
        for (var i = 0; i < 8; i++) {
            risk[i] += r.risk[i];
            trouble[i] += r.trouble[i];
        }
        for (var j = 0; j < 3; j++) { lines[j] += r.lineUse[j]; }
        for (var k = 0; k < 5; k++) {
            var who = r.field.pilots[k];
            if (r.field.health[k] <= 0 || (r.hitRival == k && r.hits > 0)) {
                rivals[who] = rivals[who] >= 7 ? 8 : rivals[who] + 2;
            } else if (r.gaps[k] > 0 && rivals[who] > 0) { rivals[who]--; }
        }
        if (!r.longRun && (r.kind == QUICK || r.kind == GHOST) && r.mode == FINISH && r.course.route == null) {
            if (lastRun != 0) {
                var change = (lastRun - r.elapsed).abs();
                spread = spread == 0 ? change : (spread * 3 + change) / 4;
            }
            lastRun = r.elapsed;
            if (best == 0 || best > lastRun) { best = lastRun; }
        }
        var issue = peak(trouble);
        if (r.mode == WRECK || boosts > runs * 5) {
            goal = 4;
            suggested = 1;
        } else if (issue == JUMP && trouble[issue] > 0) {
            goal = 2;
            suggested = 0;
        } else if (r.hits > 1 || spread > 2600) {
            goal = 0;
            suggested = issue == TUBE ? 3 : 2;
        } else if (r.slides < 2) {
            goal = 1;
            suggested = 2;
        } else if (peak(lines) != 2 || r.cuts == 0) {
            goal = 3;
            suggested = 1;
        } else {
            goal = 5;
            suggested = runs % 12;
        }
        if (r.kind == TRAINING && achieved(r)) {
            goal = (r.tour.goal + 1) % 6;
            suggested = [2, 2, 0, 1, 1, 3][goal];
        }
        if (r.kind == TRAINING) { tip = achieved(r) ? "Challenge clear" : CHALLENGES[r.tour.goal]; }
        else if (r.mode == WRECK && r.energy == 0) { tip = "Hold green pit strips"; }
        else if (r.kind == DEATH_RACE && r.field.kos == 5) { tip = "Clean sweep"; }
        else if (r.hits > 0) { tip = "Watch sector " + (peak(r.risk) + 1) + " of 8"; }
        else if (r.slides > 0) { tip = raceCount(r.slides, "drift boost"); }
        else if (r.landings > 0) { tip = raceCount(r.landings, "clean landing"); }
        else { tip = "Flick • counter • centre"; }
    }

    function store() as Void {
        var data = [1, runs, boosts, wrecks, best, lastRun, spread, goal, suggested] as Array<Number>;
        data.addAll(risk);
        data.addAll(trouble);
        data.addAll(lines);
        data.addAll(rivals);
        try { Application.Storage.setValue("driving", data as Array<Application.Storage.ValueType>); }
        catch (e) { stored = false; }
    }
}
