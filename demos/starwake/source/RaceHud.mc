import Toybox.Application;
import Toybox.Graphics;
import Toybox.Lang;
import Toybox.WatchUi;

function raceTime(ms as Number) as String {
    return (ms / 60000) + ":" + ((ms / 1000) % 60).format("%02d") + "." + ((ms / 10) % 100).format("%02d");
}

function raceCount(n as Number, noun as String) as String {
    return n + " " + (n == 1 ? noun : noun + "s");
}

class Garage {
    private var title as WatchUi.BitmapResource = WatchUi.loadResource(Rez.Drawables.Wordmark) as WatchUi.BitmapResource;
    private var menuKey as Graphics.BufferedBitmap = tile(Rez.Drawables.MenuKey);
    private var start as WatchUi.BitmapResource = WatchUi.loadResource(Rez.Drawables.Launch) as WatchUi.BitmapResource;

    function draw(dc as Graphics.Dc) as Void {
        dc.drawBitmap(160, 28, menuKey);
        dc.drawBitmap(Pit.TITLE_X, Pit.TITLE_Y, title);
        dc.drawBitmap(55, 311, start);
    }
}

class RaceHud {
    private const TIP_MS = 3000;
    private const MINT = 0x61ffe3;
    private const GOLD = 0xffda5b;
    private const INK = 0x07101e;
    private const WHITE = 0xffffff;
    private var numberInk as {:tintColor as Number} = {:tintColor => GOLD};
    private var front as Garage?;
    private var visor as Graphics.BufferedBitmap = texture(Rez.Drawables.Visor);
    private var head as Graphics.BufferedBitmap;
    private var tail as Graphics.BufferedBitmap;
    private var badgeSurface as Graphics.Dc;
    private var badges as Dictionary<Number, Graphics.BufferedBitmap> = {};
    private var cruise as Graphics.BufferedBitmap;
    private var boosted as Graphics.BufferedBitmap;
    private var digits as Array<Graphics.BufferedBitmap> = [];
    private const words = ["BOOST", "MAX", "HEAL", "DRAFT", "LOW", "AIR", "360°", "SLIDE", "SPIN", "LOCK", "RAIL", "RAM", "CUT", "BRAKE", "GAS"];
    private var prompt as Graphics.BufferedBitmap;
    private var launch as Graphics.BufferedBitmap;
    private var lap as Number = 1;
    private var rank as Number = 0;
    private var meter as Number = 100;
    private var event as Number = QUICK;
    private var count as Number = -1;
    private var startTenth as Number = -1;
    private var badge as Number = -1;
    private var credited as Number = -1;
    private var taught as Number = 0;
    private var tipUntil as Number = 0;
    private var indicators as Array<Graphics.BufferedBitmap> = [];

    function initialize() {
        Pit.setup();
        openGarage();
        var known = Application.Storage.getValue("hud-tips");
        if (known instanceof Number) { taught = known; }
        head = blank(304, 62);
        tail = blank(312, 48);
        prompt = blank(256, 82);
        var dc = reset(head);
        dc.setAntiAlias(true);
        dc.setFill(0xf707101e);
        dc.fillPolygon([[36,0],[268,0],[292,16],[277,62],[27,62],[12,16]]);
        dc.setColor(Pit.HOT, Graphics.COLOR_TRANSPARENT);
        dc.fillPolygon([[15,17],[21,13],[34,53],[27,53]]);
        dc.fillPolygon([[283,13],[289,17],[277,53],[270,53]]);
        dc.setColor(MINT, Graphics.COLOR_TRANSPARENT);
        dc.fillRectangle(42, 45, 220, 7);
        dc.setColor(0x8093bb, Graphics.COLOR_TRANSPARENT);
        dc.fillRectangle(146, 15, 4, 17);
        dc.fillRectangle(154, 15, 4, 17);
        positionLabel(dc);
        label(dc, 220, 5, "LAP 1/3", WHITE);
        dc = reset(tail);
        badgeSurface = dc;
        dc.setAntiAlias(true);
        dc.setFill(0xf707101e);
        dc.fillPolygon([[0,0],[312,0],[292,48],[20,48]]);
        Pit.center(dc, 248, 24, "km/h", MINT, Pit.detail);
        var colors = [0xff7998, GOLD, 0x683853];
        for (var a = 0; a < 6; a++) {
            var arrow = blank(16, 30);
            dc = reset(arrow);
            var x = a < 3 ? 1 : 14;
            var edge = 15 - x;
            dc.setColor(colors[a % 3], Graphics.COLOR_TRANSPARENT);
            dc.fillPolygon([[x,15],[edge,1],[edge,29]]);
            indicators.add(arrow);
        }
        dc = tail.getDc();
        dc.drawBitmap(11, 9, indicators[0]);
        dc.drawBitmap(286, 9, indicators[3]);
        for (var i = 0; i < 10; i++) {
            var digit = blank(20, 38);
            label(reset(digit), 10, 0, i.toString(), WHITE);
            digits.add(digit);
        }
        cruise = dial(CRUISE_SPEED);
        boosted = dial(BOOST_SPEED);
        badges[0] = makeBadge(0, MINT);
        badges[1] = makeBadge(1, GOLD);
        badges[3] = makeBadge(3, GOLD);
        badges[9] = makeBadge(9, 0xadb9db);
        launch = blank(152, 42);
        dc = reset(launch);
        dc.setAntiAlias(true);
        dc.setFill(0xff61ffe3);
        dc.fillPolygon([[10,4],[150,4],[142,41],[2,41]]);
        label(dc, 76, 3, "GO!", INK);
    }

    private function makeBadge(state as Number, ink as Number) as Graphics.BufferedBitmap {
        var sign = blank(102, 40);
        var dc = reset(sign);
        dc.setAntiAlias(true);
        dc.setColor(ink, Graphics.COLOR_TRANSPARENT);
        dc.fillPolygon([[0,0],[101,0],[91,40],[10,40]]);
        label(dc, 50, 2, words[state], INK);
        return sign;
    }

    private function dial(mps as Float) as Graphics.BufferedBitmap {
        var image = blank(74, 38);
        var face = reset(image);
        var speed = (mps * 3.6).toNumber();
        for (var x = 54; speed > 0; x -= 18) {
            face.drawBitmap(x, 0, digits[speed % 10]);
            speed /= 10;
        }
        return image;
    }

    private function blank(w as Number, h as Number) as Graphics.BufferedBitmap {
        return Graphics.createBufferedBitmap({:colorDepth => 16, :width => w, :height => h}).get() as Graphics.BufferedBitmap;
    }

    private function reset(b as Graphics.BufferedBitmap) as Graphics.Dc {
        var dc = b.getDc();
        dc.setColor(Graphics.COLOR_TRANSPARENT, Graphics.COLOR_TRANSPARENT);
        dc.clear();
        return dc;
    }

    private function label(dc as Graphics.Dc, x as Number, y as Number, s as String, color as Number) as Void {
        Pit.center(dc, x, y+19, s, color, Pit.body);
    }

    private function positionLabel(dc as Graphics.Dc) as Void {
        dc.setColor(GOLD, Graphics.COLOR_TRANSPARENT);
        dc.drawText(81, 24, Pit.body, "POS", Graphics.TEXT_JUSTIFY_RIGHT | Graphics.TEXT_JUSTIFY_VCENTER);
        dc.drawText(105, 24, Pit.body, "/6", Graphics.TEXT_JUSTIFY_LEFT | Graphics.TEXT_JUSTIFY_VCENTER);
    }

    private function openGarage() as Void {
        Pit.openGarage();
        front = new Garage();
    }

    function closeGarage() as Void {
        if (front == null) { return; }
        Pit.closeGarage();
        front = null;
    }

    function garage(dc as Graphics.Dc) as Void {
        if (front == null) { openGarage(); }
        dc.drawScaledBitmap(0, 0, 466, 466, visor);
        (front as Garage).draw(dc);
    }

    private function hint(r as Race) as String {
        switch (r.kind) {
            case DEATH_RACE: return "Swipe up to spin";
            case REVENGE: return "Beat " + PILOTS[r.tour.rival];
            case ELIMINATOR: return "First cut at 10s";
            case SURVIVAL: return "Finish top " + (5 - r.tour.leg);
            case GAUNTLET: return "Save energy";
            case SUDDEN_DEATH: return "No repairs";
            case GHOST: return r.ghost != null && (r.ghost as Ghost).saved != null ? "Catch the ghost" : "Set a ghost";
            case ENDLESS: return "Find green pits";
            case CHAMPIONSHIP: return "Round " + (r.tour.leg + 1) + " of 4";
        }
        return "Press a side to steer";
    }

    private function updateHeader(r as Race, kind as Discipline) as Number {
        var position = 0;
        var progress;
        var decimal = -1;
        if (kind == DEATH_RACE) {
            progress = r.field.count;
            position = r.field.kos;
        } else if (kind == ELIMINATOR) {
            progress = (r.field.cutAt - (r.elapsed < 0 ? 0 : r.elapsed) + 999) / 1000;
            position = r.place + r.field.count * 10;
        } else if (kind == GHOST) {
            var echo = r.ghost;
            progress = echo == null || echo.saved == null ? -100000 : echo.lead / 100;
        } else {
            progress = r.lap;
            if (r.longRun) {
                var tenth = kind == ENDLESS ? (r.travelled + r.distance.toNumber()) / 100 :
                    (r.finishMetres - r.distance.toNumber() + 99) / 100;
                progress = -(tenth / 10);
                if (tenth < 1000) { decimal = tenth % 10; }
            }
        }
        if (rank != position || lap != progress || event != kind) {
            var h = head.getDc();
            if (rank != position || event != kind) {
                rank = position;
                h.setColor(INK, Graphics.COLOR_TRANSPARENT);
                h.fillRectangle(33, 5, 111, 38);
                if (kind == DEATH_RACE) { label(h, 84, 5, raceCount(rank, "KO"), GOLD); }
                else if (kind == ELIMINATOR) { label(h, 84, 5, "POS " + r.place + "/" + (r.field.count + 1), GOLD); }
                else { positionLabel(h); }
            }
            if (lap != progress || event != kind) {
                lap = progress;
                h.setColor(INK, Graphics.COLOR_TRANSPARENT);
                h.fillRectangle(160, 5, 111, 38);
                var caption = "";
                var ink = WHITE;
                if (kind == DEATH_RACE) { caption = progress + " LEFT"; }
                else if (kind == ELIMINATOR) {
                    caption = "CUT " + progress + "s";
                    if (progress <= 3) { ink = 0xff7998; }
                } else if (kind == GHOST) {
                    caption = "SET PB";
                    if (progress != -100000) {
                        var tenths = progress.abs();
                        caption = (progress < 0 ? "+" : "-") + tenths/10 + "." + tenths%10 + "s";
                        ink = progress < 0 ? 0xff7998 : MINT;
                    }
                } else if (decimal >= 0) {
                    h.setColor(WHITE, Graphics.COLOR_TRANSPARENT);
                    h.drawText(210, 24, Pit.body, progress.abs() + ".", Graphics.TEXT_JUSTIFY_RIGHT | Graphics.TEXT_JUSTIFY_VCENTER);
                    h.drawText(235, 24, Pit.detail, "km", Graphics.TEXT_JUSTIFY_LEFT | Graphics.TEXT_JUSTIFY_VCENTER);
                } else if (r.longRun) { caption = progress.abs() + " km"; }
                else { caption = "LAP " + lap + "/3"; }
                if (decimal < 0) { label(h, 220, 5, caption, ink); }
            }
            if (event != kind) { count = -1; }
            event = kind;
        }
        return decimal;
    }

    private function ready(r as Race) as Void {
        credited = -1;
        count = 3;
        var p = reset(prompt);
        p.setFill(0xe0071028);
        p.setAntiAlias(true);
        p.fillPolygon([[14,0],[256,0],[242,82],[0,82]]);
        Pit.slab(p, 31, 0, 194, 3, Pit.HOT);
        label(p, 111, 4, "READY", GOLD);
        Pit.center(p, 128, 58, hint(r), WHITE, Pit.detail);
    }

    private function teach(r as Race, state as Number) as Void {
        taught |= 1 << state;
        tipUntil = r.elapsed + TIP_MS;
        count = -1;
        var p = reset(prompt);
        p.setFill(0xe0071028);
        p.setAntiAlias(true);
        p.fillPolygon([[10,0],[256,0],[246,60],[0,60]]);
        label(p, 128, -2, words[state], state == 6 ? GOLD : 0xadb9db);
        Pit.center(p, 128, 43, state == 6 ? "Drive up the walls" : "Boost opens " +
            (r.longRun ? "at " + (r.finishMetres / 1500.0).format("%.1f") + " km" : "on lap 2"), WHITE, Pit.detail);
    }

    function remember() as Void {
        try { Application.Storage.setValue("hud-tips", taught); } catch (e) {}
    }

    function prepare(r as Race) as Void {
        tipUntil = 0;
        startTenth = updateHeader(r, r.kind);
        if (r.mode == GRID) { ready(r); }
    }

    function countdown(dc as Graphics.Dc, r as Race) as Void {
        var elapsed = r.elapsed;
        var now = elapsed < 0 ? 1 + ((-elapsed - 1) / 800) : 0;
        if (count < 0) { ready(r); }
        if (count > 0 && now == 0) { prompt.getDc().drawBitmap(52, 0, launch); }
        count = now;
        dc.drawBitmap(105, 108, prompt);
        if (now > 0) { dc.drawBitmap2(274, 112, digits[now], numberInk); }
    }

    function drive(dc as Graphics.Dc, r as Race) as Void {
        var kind = r.kind;
        var elapsed = r.elapsed;
        var energy = r.energy;
        var healing = r.repairMs > 0;
        var pedal = r.pedal;
        var velocity = r.speed;
        var staged = r.mode == GRID;
        var decimal = staged ? startTenth : updateHeader(r, kind);
        var level = healing ? energy + 101 : energy;
        if (meter != level) {
            meter = level;
            var bar = head.getDc();
            var width = 220 * energy / 100;
            if (width < 220) {
                bar.setColor(0x3b445f, Graphics.COLOR_TRANSPARENT);
                bar.fillRectangle(42+width, 45, 220-width, 7);
            }
            bar.setColor(healing ? 0xa2ff88 : (energy <= 20 ? 0xff4c69 : MINT), Graphics.COLOR_TRANSPARENT);
            bar.fillRectangle(42, 45, width, 7);
        }
        dc.drawBitmap(81, 36, head);
        if (decimal >= 0) { dc.drawBitmap(290, 41, digits[decimal]); }
        if (kind != DEATH_RACE && kind != ELIMINATOR) {
            dc.drawBitmap2(165, 41, digits[r.place], numberInk);
        }
        var state;
        if (pedal == BRAKING) { state = 13; }
        else if (r.attackMs > 0) { state = r.attack == 2 ? 8 : 11; }
        else if (r.drift != 0) { state = r.rail ? 10 : 7; }
        else if (pedal == FULL_POWER && elapsed < r.powerUntil && r.boostMs == 0) { state = 14; }
        else if (r.branch > 0) { state = 12; }
        else {
            state = staged ? 0 : healing ? 2 : r.course.air > 0 ? 5 : r.boostMs > 0 ? 1 :
                r.course.stunt == TUBE ? 6 : r.draftMs > 0 ? 3 : (energy <= 20 ? 4 : 0);
            if (state == 0 && !r.unlocked) { state = 9; }
        }
        var reach = staged ? 0 : (r.reloadAt > elapsed && elapsed > 0 ? 4 : r.field.inRange);
        if (badge != state) {
            var dcBadge = badgeSurface;
            var sign = badges.get(state);
            if (sign != null) {
                dcBadge.drawBitmap(33, 4, sign);
            } else {
                dcBadge.setFill(state == 4 || state == 8 || state == 11 || state == 13 ? 0xffff7998 :
                    (state == 2 || state == 14 ? 0xff61ffe3 : 0xffffda5b));
                dcBadge.fillPolygon([[33,4],[134,4],[124,44],[43,44]]);
                dcBadge.setColor(INK, Graphics.COLOR_TRANSPARENT);
                dcBadge.drawText(83, 25, Pit.body, words[state], Graphics.TEXT_JUSTIFY_CENTER | Graphics.TEXT_JUSTIFY_VCENTER);
            }
            badge = state;
        }
        dc.drawBitmap(77, 363, tail);
        if (reach == 4) {
            dc.drawBitmap(88, 372, indicators[2]);
            dc.drawBitmap(363, 372, indicators[5]);
        } else if (reach > 0) {
            if ((reach & 1) != 0) { dc.drawBitmap(88, 372, indicators[1]); }
            if ((reach & 2) != 0) { dc.drawBitmap(363, 372, indicators[4]); }
        }
        if (r.charge > 0) {
            dc.setColor(r.counter ? MINT : GOLD, Graphics.COLOR_TRANSPARENT);
            dc.fillRectangle(111, 410, r.charge / 4, 5);
        }
        if (staged) {
            dc.drawBitmap(267, 369, digits[0]);
        } else if (velocity == CRUISE_SPEED || velocity == BOOST_SPEED) {
            dc.drawBitmap(213, 369, velocity == CRUISE_SPEED ? cruise : boosted);
        } else {
            var speed = (velocity * 3.6).toNumber();
            var nums = digits;
            dc.drawBitmap(267, 369, nums[speed % 10]);
            if (speed >= 10) { dc.drawBitmap(249, 369, nums[speed / 10 % 10]); }
            if (speed >= 100) { dc.drawBitmap(231, 369, nums[speed / 100 % 10]); }
            if (speed >= 1000) { dc.drawBitmap(213, 369, nums[speed / 1000]); }
        }
        if (elapsed < 620 && (elapsed < 0 || count >= 0)) {
            countdown(dc, r);
        } else if (elapsed - r.field.lastKO < 760) {
            if (credited != r.field.lastKO) {
                credited = r.field.lastKO;
                count = -1;
                tipUntil = 0;
                var p = reset(prompt);
                p.setFill(0xed270e28);
                p.fillRoundedRectangle(29, 0, 198, 42, 6);
                label(p, 128, 3, kind == DEATH_RACE ? "KO   +15" : "KNOCKOUT", GOLD);
            }
            dc.drawBitmap(105, 108, prompt);
        } else if (elapsed < tipUntil) {
            dc.drawBitmap(105, 108, prompt);
        } else if ((state == 6 || state == 9) && (taught & (1 << state)) == 0) {
            teach(r, state);
        }
    }

    function feedback(dc as Graphics.Dc, prefs as RaceFeedback, sound as GameSound) as Void {
        Pit.heading(dc, 57, "FEEDBACK");
        var names = ["Music only", "Effects only", "Vibration", "Flashes"];
        var icons = [Pit.NOTE, Pit.SPEAKER, Pit.VIBRATION, Pit.LIGHT];
        var values = [sound.mode == SCORE_ONLY ? "ON" : "OFF", sound.mode == FX_ONLY ? "ON" : "OFF",
            prefs.vibration == VIBE_HITS ? "HITS" : (prefs.vibration == VIBE_ALL ? "ALL" : "OFF"),
            prefs.flashes ? "ON" : "OFF"];
        for (var i = 0; i < 4; i++) {
            var y = FEEDBACK_TOP + FEEDBACK_ROW*i + 28;
            Pit.row(dc, 65, y, 336, 54, icons[i], names[i], values[i], prefs.row == i, false);
        }
        if (prefs.row == 4) { Pit.action(dc, 368, 212, "DONE"); }
        else {
            Pit.slab(dc, 130, 345, 206, 46, Pit.PLATE);
            Pit.center(dc, 233, 368, "DONE", Pit.WARM, Pit.body);
        }
    }

    function menu(dc as Graphics.Dc, r as Race, selection as Number, slot as Race?, audio as String, note as String, nose as Boolean) as Void {
        count = -1;
        var paused = r.mode == PARKED;
        var driving = paused || r.mode == GRID;
        if (driving || note.length() > 0) {
            Pit.heading(dc, 49, note.length() > 0 ? note : paused ? "PAUSED" : "GRID");
        } else {
            Pit.nameplate(dc, 128, 51, "EVENTS + TUNE", Pit.WHITE);
            Pit.arrow(dc, 329, 51, 1, Pit.HOT);
        }
        var names = [driving ? "Resume" : "3 laps", "Save", "Load", "Sound",
            driving ? "Camera" : "Classic", driving ? "Controls" : "19.2 km", "Exit"];
        var icons = [driving ? Pit.PLAY : Pit.FLAG, Pit.DISK, Pit.FOLDER, Pit.SPEAKER,
            driving ? Pit.CAMERA : Pit.GAMEPAD, driving ? Pit.BOOK : Pit.ROAD, Pit.EXIT];
        for (var i = 0; i < 7; i++) {
            var active = menuItem(i, driving) == selection;
            var disabled = (i == 1 && !paused) || (i == 2 && slot == null);
            var y = RACE_MENU_TOP + RACE_ROW * i + 21;
            var value = "";
            if (i == 1 && paused) { value = r.longRun ? "RUN" : "LAP " + r.lap; }
            if (i == 2) { value = slot == null ? "EMPTY" : (slot.longRun ? "RUN" : "LAP " + slot.lap); }
            if (i == 3) { value = audio; }
            if (i == 4 && driving) { value = nose ? "NOSE" : "CHASE"; }
            Pit.row(dc, 89, y, i == 3 ? 226 : 288, 43, icons[i], names[i], value, active, disabled);
            if (i == 3) {
                Pit.slab(dc, FEEDBACK_BUTTON, y-21, 58, 43, selection == FEEDBACK ? Pit.HOT : Pit.EDGE);
                Pit.mark(dc, FEEDBACK_BUTTON+29, y, Pit.SLIDERS, selection == FEEDBACK ? Pit.INK : Pit.WHITE);
            }
        }
        if (driving) { Pit.back(dc, 435, "GARAGE"); }
        else {
            if (selection == BUILD_ROUTE) { Pit.slab(dc, 143, 418, 180, 34, Pit.HOT); }
            Pit.mark(dc, 179, 435, Pit.PENCIL, selection == BUILD_ROUTE ? Pit.INK : Pit.WARM);
            Pit.center(dc, 252, 435, "BUILDER", selection == BUILD_ROUTE ? Pit.INK : Pit.WHITE, Pit.caption);
        }
    }

    function result(dc as Graphics.Dc, r as Race, best as Number, tip as String) as Void {
        var series = r.tour;
        var multi = series.rounds() > 1;
        var next = multi && series.qualified && series.leg < series.rounds();
        var heading = r.mode == WRECK ? "WRECKED" : r.place == 1 ? "VICTORY" : "PLACE " + r.place + "/6";
        if (r.kind == ENDLESS) { heading = (r.travelled + r.distance.toNumber()) + " m"; }
        else if (r.kind == ELIMINATOR && r.mode == WRECK) { heading = "ELIMINATED"; }
        else if (multi && !next) { heading = series.qualified ? "CHAMPION" : "TOUR OVER"; }
        dc.setAntiAlias(true);
        dc.drawScaledBitmap(0, 0, 466, 466, visor);
        Pit.center(dc, 233, 53, heading, Pit.WHITE, Pit.title);
        var clock = raceTime(r.elapsed);
        if (r.kind == DEATH_RACE) { clock = raceCount(r.field.kos, "KO") + "  •  " + clock; }
        else if (r.kind == REVENGE) { clock = raceCount(series.wins, "win") + "  •  " + series.leg + "/5"; }
        else if (multi) { clock = "RANK " + series.rank + "   " + raceCount(series.points[6], "pt"); }
        Pit.center(dc, 233, 92, clock, Pit.WARM, Pit.body);
        Pit.slab(dc, 55, 267, 356, 78, Pit.INK);
        Pit.center(dc, 233, 289, tip, Pit.WHITE, Pit.body);
        var detail = raceCount(r.hits, "hit") + "   " + raceCount(r.slides, "slide");
        if (multi) { detail = "STANDINGS  >"; }
        else if (r.kind == ENDLESS) { detail = "BEST   " + best + " m"; }
        else if (best > 0) { detail = "BEST   " + raceTime(best); }
        Pit.center(dc, 233, 323, detail, Pit.COOL, Pit.caption);
        Pit.action(dc, 371, 252, next ? "NEXT RACE" : "RETRY");
        Pit.back(dc, 423, "EVENTS");
    }
}

function drawStandings(dc as Graphics.Dc, series as Tour) as Void {
    dc.setColor(Pit.WHITE, Pit.INK);
    dc.clear();
    dc.setAntiAlias(true);
    Pit.heading(dc, 56, "STANDINGS");
    var seen = 63;
    var pilots = series.roster();
    for (var k = 0; k < pilots.size(); k++) { seen &= ~(1 << pilots[k]); }
    for (var n = 0; n < 6; n++) {
        var id = -1;
        var score = -1;
        for (var i = 6; i >= 0; i--) {
            if ((seen & (1 << i)) == 0 && series.points[i] > score) {
                id = i;
                score = series.points[i];
            }
        }
        seen |= 1 << id;
        var y = 112 + 49*n;
        Pit.panel(dc, 80, y, 306, 44, id == 6);
        var ink = id == 6 ? Pit.INK : (score == 0 ? Pit.DIM : Pit.WHITE);
        Pit.center(dc, 124, y, (n+1).toString(), id == 6 ? Pit.INK : Pit.WARM, Pit.body);
        dc.setColor(ink, Graphics.COLOR_TRANSPARENT);
        dc.drawText(153, y, Pit.body, id == 6 ? "YOU" : PILOTS[id], Graphics.TEXT_JUSTIFY_LEFT | Graphics.TEXT_JUSTIFY_VCENTER);
        dc.drawText(364, y, Pit.caption, raceCount(score, "pt"), Graphics.TEXT_JUSTIFY_RIGHT | Graphics.TEXT_JUSTIFY_VCENTER);
    }
    Pit.back(dc, 412, "BACK");
}
