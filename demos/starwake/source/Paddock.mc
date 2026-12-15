import Toybox.Application;
import Toybox.Graphics;
import Toybox.Lang;
import Toybox.Time;
import Toybox.Time.Gregorian;
import Toybox.WatchUi;

enum Screen { EVENTS, SETTINGS, PILOT, HOW_TO, SERIES_TABLE }

class Paddock extends WatchUi.View {
    private const TABS = ["ARCADE", "SERIES", "ARENA"];
    private const ICONS = [Pit.TRACK, Pit.WATCH, Pit.GHOST, Pit.INFINITY, Pit.FLAG,
        Pit.CUP, Pit.SHIELD, Pit.TARGET, Pit.BOLT, Pit.COMPASS,
        Pit.TARGET, Pit.WATCH, Pit.BOLT, Pit.BOOK, Pit.CHART];
    private const ITEMS = [SHOWCASE, DAILY, GHOST, ENDLESS, QUICK,
        CHAMPIONSHIP, SURVIVAL, REVENGE, GAUNTLET, TRAINING,
        DEATH_RACE, ELIMINATOR, SUDDEN_DEATH, -1, -2];
    private const RULES = [
        ["Hunt gold pads", "Boost from lap two"],
        ["Four rounds • most", "points takes the cup"],
        ["Qualify in the top 5", "Then 4, 3, 2 and 1"],
        ["Knock out all five", "KOs restore energy"],
        ["Last place is cut", "at 10s, then every 7s"],
        ["Beat your rival", "in 3 of 5 races"],
        ["One energy bar", "No pit repairs"],
        ["Carry your energy", "across three tracks"],
        ["Same track all day", "Three laps • UTC"],
        ["New road at speed", "Survive the drain"],
        ["Chase your best", "or set a first time"],
        ["Take the right fork", "for a faster line"],
        ["Personal challenge", "Drive a clean race"]
    ];
    private const HELP = [
        ["Steering", "Hold left or right", "Farther out turns faster", "Flick into a corner", "to break traction"],
        ["Drift boost", "Hold the other side", "Lift to cash it in", "Ride rails at a cost"],
        ["Combat", "Tap a side arrow to hit", "Gold means in reach", "Swipe up from speed", "to spin your machine"],
        ["Boost", "Tap the speed display", "lap 2 or a third in", "Hold green pit strips", "to restore energy"],
        ["Air & track", "Drag up for airtime", "Down for speed", "Bank in a half-pipe", "Cut right at a fork"],
        ["Drive", "Hold to steer", "Tap UP for full power", "Tap DOWN to brake", "Tap UP to go again"],
        ["Race controls", "BACK to spin", "START to boost", "Tap the top to pause", "Change view in pause"]
    ];
    private var owner as RaceView;
    var page as Screen = EVENTS;
    var row as Number = 0;
    var event as Discipline = QUICK;
    var selection as Number = 0;
    var tune as Number;
    private var saved as Tour?;
    private var entry as Tour = new Tour();
    private var plan as Array<Number>?;
    private var record as Number = 0;
    private var portrait as Number = -1;
    private var resume as Boolean = false;
    private var guide as Number = 0;
    private var changing as Boolean = false;
    private var touchX as Number = 0;
    private var touchY as Number = 0;

    function initialize(view as RaceView) {
        View.initialize();
        owner = view;
        tune = view.tune;
    }

    private function events(dc as Graphics.Dc) as Void {
        var tab = row / 5;
        Pit.stepper(dc, 62, 113, TABS[tab], Pit.WHITE);
        for (var i = 0; i < 5; i++) {
            var id = tab * 5 + i;
            var kind = ITEMS[id];
            var name = kind == -1 ? "How to drive" : (kind == -2 ? "Driver stats" : EVENT_NAMES[kind]);
            var y = 126 + i * 54;
            var width = 322 + (2 - (i-2).abs()) * 20;
            Pit.row(dc, 233-width/2, y, width, 48, ICONS[id], name, "", id == row, false);
            Pit.arrow(dc, 233+width/2-34, y, 1, id == row ? Pit.INK : Pit.EDGE);
        }
        for (var k = 0; k < 3; k++) {
            Pit.slab(dc, 177+k*39, 378, 33, 5, tab == k ? Pit.HOT : Pit.EDGE);
        }
        Pit.back(dc, 418, "GARAGE");
    }

    private function variant() as String {
        if (resume && saved != null) { return "Continue " + ((saved as Tour).leg+1) + "/" + ROUNDS[event]; }
        if (saved != null) { return event == REVENGE ? "New • " + PILOTS[selection] : "New series"; }
        if (event == REVENGE) { return PILOTS[selection]; }
        if (event == QUICK || event == GHOST) { return selection == 0 ? "3 laps" : "19.2 km"; }
        if (event == SHOWCASE) { return LAB_NAMES[selection]; }
        if (event == TRAINING) { return LAB_NAMES[owner.coach.suggested]; }
        if (event == DAILY) {
            var date = Gregorian.utcInfo(new Time.Moment(entry.seed * 86400), Time.FORMAT_MEDIUM);
            return date.day + " " + date.month + " " + date.year;
        }
        if (event == CHAMPIONSHIP) { return "4 rounds"; }
        if (event == SURVIVAL) { return "5 rounds"; }
        if (event == GAUNTLET) { return "3 stages"; }
        if (event == ENDLESS) { return "Distance record"; }
        return event == SUDDEN_DEATH ? "3 laps" : "Last one standing";
    }

    private function choices() as Number {
        if (event == REVENGE) { return saved == null ? 6 : 7; }
        if (saved != null || event == QUICK || event == GHOST) { return 2; }
        if (event == SHOWCASE) { return LAB_NAMES.size(); }
        return 1;
    }

    private function preview() as Void {
        portrait = -1;
        plan = null;
        record = 0;
        if (resume) { entry = saved as Tour; return; }
        entry = new Tour();
        entry.start(event, event == TRAINING ? owner.coach.suggested : selection);
        if (event == TRAINING) { entry.goal = owner.coach.goal; }
        if (event == REVENGE) {
            var grid = entry.roster();
            for (var i = 0; i < grid.size(); i++) {
                if (grid[i] == selection) { portrait = i; break; }
            }
        } else if (event != TRAINING) { plan = entry.sketch(0); }
        if (event == ENDLESS) {
            var metres = Application.Storage.getValue("endless-best");
            if (metres instanceof Number && metres > 0) { record = metres; }
        } else if (event == GHOST) {
            record = new Ghost(selection == 1, true).previous;
        } else if (event == SHOWCASE || event == DAILY) {
            var time = Application.Storage.getValue(event == DAILY ? "daily-time" : "event-" + SHOWCASE + "-" + selection);
            if (numbers(time, 2, 2)) {
                var best = time as Array<Number>;
                if (best[0] == entry.seed && best[1] > 0) { record = best[1]; }
            }
        }
    }

    private function miniMap(dc as Graphics.Dc, v as Array<Number>) as Void {
        var firstX = 37 + v[2] / 3;
        var firstY = 111 + v[3] / 3;
        var x = firstX;
        var y = firstY;
        dc.setPenWidth(5);
        for (var i = 5; i < v.size(); i += 3) {
            var nextX = 37 + v[i] / 3;
            var nextY = 111 + v[i+1] / 3;
            dc.setColor(SECTION_COLORS[v[i+2]], Graphics.COLOR_TRANSPARENT);
            dc.drawLine(x, y, nextX, nextY);
            dc.fillCircle(nextX, nextY, 2);
            x = nextX;
            y = nextY;
        }
        if (v[1] == 3) {
            dc.setColor(SECTION_COLORS[v[4]], Graphics.COLOR_TRANSPARENT);
            dc.drawLine(x, y, firstX, firstY);
        } else {
            dc.setColor(Pit.WARM, Graphics.COLOR_TRANSPARENT);
            dc.fillCircle(x, y, 6);
        }
        dc.setPenWidth(1);
        dc.setColor(Pit.WHITE, Graphics.COLOR_TRANSPARENT);
        dc.fillCircle(firstX, firstY, 6);
        dc.setColor(Pit.INK, Graphics.COLOR_TRANSPARENT);
        dc.fillCircle(firstX, firstY, 3);
    }

    private function setup(dc as Graphics.Dc) as Void {
        Pit.heading(dc, 51, EVENT_NAMES[event].toUpper());
        if (choices() > 1) { Pit.stepper(dc, 114, 147, variant(), Pit.WARM); }
        else { Pit.center(dc, 233, 114, variant(), Pit.WARM, Pit.body); }
        var a = RULES[event][0];
        var b = RULES[event][1];
        var current = saved;
        if (resume && current != null) {
            a = current.kind == REVENGE ? PILOTS[current.rival] + " • " + raceCount(current.wins, "win") :
                current.kind == GAUNTLET ? "Energy " + current.reserve + "%" : "Rank " + current.rank + " • " + raceCount(current.points[6], "pt");
            b = "Tap for standings";
        } else if (event == TRAINING) {
            b = owner.coach.goal == 5 ? "Beat " + raceTime(LAB_PAR_MS[owner.coach.suggested]) : CHALLENGES[owner.coach.goal];
        } else if (event == SHOWCASE) {
            a = "Par   " + raceTime(LAB_PAR_MS[selection]);
            b = record == 0 ? "Track " + (selection+1) + " of " + LAB_NAMES.size() : "Best   " + raceTime(record);
        } else if (event == DAILY) {
            a = "3 laps • UTC";
            b = record == 0 ? "Set a time" : "Best " + raceTime(record);
        } else if (event == ENDLESS) {
            a = "Survive the drain";
            b = record == 0 ? "Go the distance" : "Best   " + record + " m";
        } else if (event == CHAMPIONSHIP) {
            a = "Start • " + LAB_NAMES[entry.track()];
            b = "Most points wins";
        } else if (event == GAUNTLET) {
            a = "Start • " + LAB_NAMES[entry.track()];
            b = "Keep your energy";
        } else if (event == SURVIVAL) {
            a = "Qualify top 5";
            b = "Then 4, 3, 2, 1";
        } else if (event == REVENGE) {
            a = STYLES[selection];
            b = "Win 3 of 5 races";
        } else if (event == GHOST) {
            if (record > 0) { b = raceTime(record); }
        } else if (event == QUICK && selection != 0) { b = "Boost after 6.4 km"; }
        if (plan != null) { miniMap(dc, plan as Array<Number>); }
        var centre = plan != null || portrait >= 0 ? 304 : 233;
        Pit.center(dc, centre, 168, a, Pit.WHITE, Pit.body);
        Pit.center(dc, centre, 202, b, record > 0 || resume ? Pit.COOL : Pit.DIM, Pit.detail);
        Pit.slab(dc, 43, 236, 380, 88, Pit.INK);
        Pit.center(dc, 114, 258, "ACCEL", Pit.COOL, Pit.caption);
        Pit.center(dc, 233, 259, (tune > 0 ? "+" : "") + tune, Pit.WHITE, Pit.body);
        Pit.center(dc, 352, 258, "SPEED", Pit.WARM, Pit.caption);
        for (var i = -7; i <= 7; i++) {
            var x = 233 + i * 21;
            var lit = i < 0 ? tune <= i : tune >= i;
            var tint = i < 0 ? (lit ? Pit.COOL : 0x275b7b) : (lit ? Pit.HOT : 0x873d31);
            if (i == tune) { Pit.slab(dc, x-11, 281, 22, 36, Pit.WHITE); }
            else { Pit.slab(dc, x-9, 289, 18, 20, i == 0 ? Pit.DIM : tint); }
        }
        Pit.action(dc, 361, 240, resume ? "CONTINUE" : "RACE");
        Pit.back(dc, 419, "BACK");
    }

    private function instructions(dc as Graphics.Dc) as Void {
        Pit.stepper(dc, 67, 121, "DRIVING", Pit.WHITE);
        var help = HELP[guide];
        Pit.center(dc, 233, 135, help[0], Pit.WARM, Pit.body);
        for (var i = 1; i < help.size(); i++) {
            Pit.center(dc, 233, 141 + (5 - help.size())*20 + i*42, help[i], Pit.WHITE, Pit.body);
        }
        for (var j = 0; j < HELP.size(); j++) {
            Pit.slab(dc, 144+j*26, 363, 22, 5, guide == j ? Pit.HOT : Pit.EDGE);
        }
        Pit.back(dc, 416, "BACK");
    }

    private function profile(dc as Graphics.Dc) as Void {
        var c = owner.coach;
        Pit.heading(dc, 55, "DRIVER STATS");
        var stats = [c.runs, c.wrecks, c.boosts];
        var names = ["RUNS", "WRECKS", "BOOSTS"];
        for (var i = 0; i < 3; i++) {
            var x = 119 + 114*i;
            Pit.slab(dc, x-58, 103, 116, 78, Pit.PLATE);
            Pit.center(dc, x, 126, stats[i].toString(), Pit.WHITE, Pit.body);
            Pit.center(dc, x, 158, names[i], Pit.COOL, Pit.caption);
        }
        var line = c.peak(c.lines);
        var worst = c.peak(c.risk);
        Pit.center(dc, 233, 214, c.runs == 0 ? "Race to learn your line" : "Line • " + (line == 0 ? "left" : line == 1 ? "centre" : "right"), Pit.WHITE, Pit.body);
        Pit.center(dc, 233, 252, c.risk[worst] == 0 ? "No impacts yet" : "Hot spot • sector " + (worst+1) + "/8", Pit.WARM, Pit.detail);
        Pit.center(dc, 233, 285, c.spread == 0 ? "Compare two GP runs" : "Time swing " + raceTime(c.spread), Pit.DIM, Pit.detail);
        Pit.action(dc, 349, 242, "COACH");
        Pit.back(dc, 415, "BACK");
    }

    function onUpdate(dc as Graphics.Dc) as Void {
        owner.showroom(dc, row/5, page == SETTINGS ? portrait : -1);
        dc.setAntiAlias(true);
        if (page == EVENTS) { events(dc); }
        else if (page == SETTINGS) { setup(dc); }
        else if (page == HOW_TO) { instructions(dc); }
        else if (page == PILOT) { profile(dc); }
        else if (saved != null) { drawStandings(dc, saved as Tour); }
    }

    function drivingHelp() as Void {
        page = HOW_TO;
        guide = HELP.size() - 2;
    }

    function back() as Void {
        if (page == EVENTS || owner.choice == CONTROL_GUIDE) { WatchUi.popView(WatchUi.SLIDE_IMMEDIATE); return; }
        page = page == SERIES_TABLE ? SETTINGS : EVENTS;
        WatchUi.requestUpdate();
    }

    private function choose() as Void {
        var item = ITEMS[row];
        if (item < 0) {
            page = item == -1 ? HOW_TO : PILOT;
            guide = 0;
        } else {
            event = item as Discipline;
            var series = new Tour();
            resume = ROUNDS[event] > 1 && series.resume(event);
            saved = resume ? series : null;
            selection = event == REVENGE ? owner.coach.peak(owner.coach.rivals) : 0;
            page = SETTINGS;
            preview();
        }
        WatchUi.requestUpdate();
    }

    private function launch() as Void {
        try { Application.Storage.setValue("gearing", tune); } catch (e) {}
        WatchUi.popView(WatchUi.SLIDE_IMMEDIATE);
        owner.play(entry, tune, null);
    }

    function move(dir as Number) as Void {
        if (page == EVENTS) { row = (row + dir + 15) % 15; }
        else if (page == SETTINGS) { tune = (tune + dir + 22) % 15 - 7; }
        else if (page == HOW_TO) { guide = (guide + dir + HELP.size()) % HELP.size(); }
        else { back(); return; }
        WatchUi.requestUpdate();
    }

    function turn(dir as Number) as Void {
        if (page == EVENTS) { row = ((row/5 + dir + 3) % 3) * 5; }
        else if (page == SETTINGS) {
            if (choices() == 1) { return; }
            if (saved != null && event == REVENGE) {
                var index = ((resume ? 6 : selection) + dir + 7) % 7;
                resume = index == 6;
                if (!resume) { selection = index; }
            } else if (saved != null) { resume = !resume; }
            else { selection = (selection + dir + choices()) % choices(); }
            preview();
        } else { move(dir); return; }
        WatchUi.requestUpdate();
    }

    function enter() as Void {
        if (page == EVENTS) { choose(); }
        else if (page == SETTINGS) { launch(); }
        else if (page == PILOT) { row = 9; choose(); }
        else { back(); }
    }

    function tap(x as Number, y as Number) as Void {
        if (y >= 393) { back(); return; }
        if (page == EVENTS) {
            if (y < 100) { turn(x < 233 ? -1 : 1); }
            else if (y < 369) { row = (row/5)*5 + (y-100)/54; choose(); }
        } else if (page == SETTINGS) {
            if (y < 85) { back(); }
            else if (y < 147) { turn(x < 233 ? -1 : 1); }
            else if (y < 228 && resume) { page = SERIES_TABLE; WatchUi.requestUpdate(); }
            else if (y >= 235 && y < 330) { adjust(x); }
            else if (y >= 330) { launch(); }
        } else if (page == HOW_TO) { turn(x < 233 ? -1 : 1); }
        else if (page == PILOT && y > 315) { enter(); }
        else { back(); }
    }

    private function adjust(x as Number) as Void {
        tune = x < 86 ? -7 : (x >= 380 ? 7 : (x - 76) / 21 - 7);
        WatchUi.requestUpdate();
    }

    function drag(x as Number, y as Number, type as WatchUi.DragType) as Void {
        if (type == WatchUi.DRAG_TYPE_START) {
            touchX = x;
            touchY = y;
            changing = page == SETTINGS && y >= 235 && y < 330;
        }
        if (changing) { adjust(x); }
        else if (type == WatchUi.DRAG_TYPE_STOP && (x - touchX).abs() >= 54 && (x - touchX).abs() > (y - touchY).abs()) {
            turn(x > touchX ? -1 : 1);
        }
    }
}

class PaddockControls extends WatchUi.BehaviorDelegate {
    private var page as Paddock;

    function initialize(v as Paddock) { BehaviorDelegate.initialize(); page = v; }

    function onTap(event as WatchUi.ClickEvent) as Boolean {
        var p = event.getCoordinates();
        page.tap(p[0], p[1]);
        return true;
    }

    function onDrag(event as WatchUi.DragEvent) as Boolean {
        var p = event.getCoordinates();
        page.drag(p[0], p[1], event.getType());
        return true;
    }

    function onKeyPressed(event as WatchUi.KeyEvent) as Boolean {
        var key = event.getKey();
        if (key == WatchUi.KEY_ENTER) { page.enter(); }
        else if (key == WatchUi.KEY_UP) { page.move(-1); }
        else if (key == WatchUi.KEY_DOWN) { page.move(1); }
        else { return false; }
        return true;
    }

    function onMenu() as Boolean { page.turn(1); return true; }
    function onBack() as Boolean { page.back(); return true; }
}
