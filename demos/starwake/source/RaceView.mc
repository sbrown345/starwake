import Toybox.Application;
import Toybox.Graphics;
import Toybox.Lang;
import Toybox.Math;
import Toybox.System;
import Toybox.WatchUi;

enum RaceChoice { HIDDEN = -1, START_RACE, STORE_RACE, LOAD_RACE, AUDIO, FEEDBACK, CLASSIC, LONG_RUN, BUILD_ROUTE, SET_CAMERA, CONTROL_GUIDE, QUIT }
function menuItem(row as Number, paused as Boolean) as RaceChoice {
    if (row == 6) { return QUIT; }
    if (row == 4) { return paused ? SET_CAMERA : CLASSIC; }
    if (row == 5) { return paused ? CONTROL_GUIDE : LONG_RUN; }
    return row as RaceChoice;
}
const RACE_MENU_TOP = 85;
const RACE_ROW = 48;
const MAX_FRAME_MS = 300;
const MAX_STEP_MS = 50;
const STICK_SPAN = 162.0;
const STICK_DEAD_ZONE = 0.12;
const FLICK_MS = 145;
const REAIM_PX = 30;
const TUBE_HOLD_MS = 450;
const ROAD_TOP = 99;
const ROAD_FOOT = 360;
const COLUMN = 24;
const COLUMNS = 19;
const COLUMNS_LEFT = 5;

class RaceView extends WatchUi.View {
    var race as Race = new Race();
    var choice as RaceChoice = HIDDEN;
    var nose as Boolean = false;
    var sound as GameSound = new GameSound();
    var feedback as RaceFeedback = new RaceFeedback();
    var best as Number = 0;
    private var customBest as Number = 0;
    var coach as Coach = new Coach();
    var tune as Number = 0;
    private var resultMs as Number = 0;
    private var resultPending as Boolean = false;
    private var endBest as Number = 0;
    private var board as Boolean = false;
    var runBest as Number = 0;
    private var world as RaceWorld?;
    private var hud as RaceHud;
    private var slot as Race?;
    private var note as String = "";
    private var last as Number = 0;
    private var dragX as Number = 0;
    private var dragY as Number = 0;
    private var dragAt as Number = 0;
    private var moved as Boolean = false;
    private var aimedX as Number?;
    private var before as Float = 0.0;
    private var finger as Number?;
    private var landedAt as Number = 0;
    private var columns as Array<WatchUi.Drawable> = [];
    private var feeling as Boolean = false;
    private var wrist as Wrist = new Wrist();
    var frames as Number = 0;
    private var demoMs as Number = -1;
    var flyover as Boolean = false;
    private var openGrid as Boolean = true;

    function initialize() {
        View.initialize();
        hud = new RaceHud();
        for (var i = 0; i < COLUMNS; i++) {
            columns.add(new WatchUi.Selectable({:identifier => i, :locX => COLUMNS_LEFT + i * COLUMN, :locY => ROAD_TOP,
                :width => COLUMN, :height => ROAD_FOOT - ROAD_TOP}));
        }
        var setting = Application.Storage.getValue("nose-cam");
        if (setting instanceof Boolean) { nose = setting; }
        var record = Application.Storage.getValue("circuit-best");
        if (record instanceof Number) { best = record; }
        var ratio = Application.Storage.getValue("gearing");
        if (ratio instanceof Number && ratio >= -7 && ratio <= 7) { tune = ratio; }
        record = Application.Storage.getValue("run-best");
        if (record instanceof Number) { runBest = record; }
    }

    function onShow() as Void {
        if (world == null) { world = new RaceWorld(); }
        last = System.getTimer();
        WatchUi.requestUpdate();
    }

    function onHide() as Void {
        saveResult();
        sound.quiet();
        if (choice == HIDDEN && (race.mode == RACING || race.mode == GRID)) { openMenu(); }
    }

    // A Selectable is the only thing that hears a finger land, but it keeps every
    // tap from the rest of the app, so the road has them only while driving.
    private function feel() as Void {
        var driving = choice == HIDDEN && (race.mode == RACING || race.mode == GRID);
        if (driving == feeling) { return; }
        feeling = driving;
        for (var i = 0; i < COLUMNS; i++) { (columns[i] as WatchUi.Selectable).setState(:stateDefault); }
        setLayout(driving ? columns : []);
    }

    function land(x as Number) as Void {
        finger = x;
        landedAt = race.elapsed;
        dragX = x;
        before = race.target;
        aimedX = null;
        if (race.course.stunt == TUBE) { race.roll((x - 233) / STICK_SPAN); }
        else { follow(x); }
        push();
    }

    // On the road the car heads for the finger, so only a drift and a long
    // press in the tube keep turning it.
    private function push() as Void {
        var x = finger;
        if (x == null) { return; }
        var held = race.drift != 0 || (race.course.stunt == TUBE &&
            (race.elapsed - landedAt >= TUBE_HOLD_MS || (x - dragX).abs() > REAIM_PX));
        race.stick = held ? stick(x) : 0.0;
    }

    private function turnWrist() as Void {
        if (race.mode != RACING || finger != null) { wrist.settle(); return; }
        var to = wrist.read(race.target);
        if (to == null) { return; }
        var held = race.drift != 0 || race.course.stunt == TUBE;
        race.stick = held ? stick(233 + (to * STICK_SPAN).toNumber()) : 0.0;
        if (!held) { race.aim(to); }
    }

    function openMenu() as Void {
        if (choice != HIDDEN) { return; }
        saveResult();
        sound.quiet();
        if (race.mode == RACING) { race.mode = PARKED; }
        lift();
        wrist.settle();
        var saved = new Race();
        slot = saved.restore() ? saved : null;
        choice = START_RACE;
        note = "";
        feel();
        WatchUi.requestUpdate();
    }

    private function allowed(item as RaceChoice) as Boolean {
        if (item == SET_CAMERA || item == CONTROL_GUIDE) { return race.mode == PARKED || race.mode == GRID; }
        if (item == STORE_RACE) { return race.mode == PARKED; }
        if (item == LOAD_RACE) { return slot != null; }
        if (item == CLASSIC || item == LONG_RUN || item == BUILD_ROUTE) { return race.mode != PARKED && race.mode != GRID; }
        return true;
    }

    function back() as Boolean {
        saveResult();
        if (feedback.row >= 0) { feedback.row = -1; WatchUi.requestUpdate(); return true; }
        if (board) { board = false; WatchUi.requestUpdate(); return true; }
        if (choice != HIDDEN) {
            if (race.mode == PARKED || race.mode == GRID) {
                (world as RaceWorld).releaseCamera();
                race = new Race();
            }
            choice = HIDDEN;
            slot = null;
            last = System.getTimer();
        } else if (race.mode == GARAGE) {
            return false;
        } else if (race.mode == RACING || race.mode == GRID) {
            openMenu();
        } else {
            sound.quiet();
            race = new Race();
        }
        WatchUi.requestUpdate();
        return true;
    }

    function action() as Void {
        if (board) { board = false; WatchUi.requestUpdate(); return; }
        if (race.mode == GRID && choice == HIDDEN && flyover) {
            flyover = false;
            (world as RaceWorld).clearGrid();
            if (race.elapsed < -COUNTDOWN_MS) {
                race.elapsed = -COUNTDOWN_MS;
                sound.begin(race);
            }
            last = System.getTimer();
            return;
        }
        if (choice == QUIT) {
            sound.quiet();
            System.exit();
        } else if (choice == AUDIO) {
            sound.cycle();
            note = "";
        } else if (choice == FEEDBACK) {
            if (feedback.row < 0) { feedback.row = 0; }
            else { feedback.select(sound); }
            note = "";
        } else if (choice == SET_CAMERA) {
            nose = !nose;
            prepareCamera();
            note = "";
            try { Application.Storage.setValue("nose-cam", nose); }
            catch (e) { note = "VIEW NOT SAVED"; }
        } else if (choice == CONTROL_GUIDE) {
            var guide = new Paddock(self);
            guide.drivingHelp();
            WatchUi.pushView(guide, new PaddockControls(guide), WatchUi.SLIDE_IMMEDIATE);
            return;
        } else if (choice == BUILD_ROUTE) {
            choice = HIDDEN;
            slot = null;
            race = new Race();
            openBuilder();
            return;
        } else if (choice == CLASSIC) {
            choice = HIDDEN;
            slot = null;
            race = new Race();
            hud.closeGarage();
            world = null;
            var classic = new StarwakeView();
            WatchUi.switchToView(classic, new StarwakeDelegate(classic), WatchUi.SLIDE_IMMEDIATE);
            return;
        } else if (choice == STORE_RACE) {
            if (race.save()) {
                slot = race;
                note = "SAVED";
                choice = START_RACE;
            } else { note = "SAVE FAILED"; }
        } else if (choice == LOAD_RACE) {
            flyover = false;
            (world as RaceWorld).clearGrid();
            race = slot as Race;
            hud.prepare(race);
            loadRecord(race.course.route);
            choice = START_RACE;
            note = "LOADED";
        } else if (race.mode == RACING) {
            race.boost();
        } else if (race.mode == PARKED || (race.mode == GRID && choice == START_RACE)) {
            prepareCamera();
            if (race.mode == PARKED) { race.mode = RACING; }
            slot = null;
            choice = HIDDEN;
            sound.begin(race);
            last = System.getTimer();
        } else if (choice == HIDDEN && (race.mode == FINISH || race.mode == WRECK)) {
            var series = race.tour;
            if (series.rounds() > 1 && series.qualified && series.leg < series.rounds()) {
                play(series, race.tune, null);
            } else {
                var copy = new Tour();
                copy.start(series.kind, series.kind == REVENGE ? series.rival : series.pick);
                copy.seed = series.seed;
                copy.goal = series.goal;
                play(copy, race.tune, series.kind == QUICK ? race.course.route : null);
            }
            return;
        } else if (race.mode != GRID) {
            var quick = new Tour();
            quick.pick = choice == LONG_RUN ? 1 : 0;
            play(quick, tune, null);
            return;
        }
        WatchUi.requestUpdate();
    }

    private function prepareCamera() as Void {
        hud.closeGarage();
        (world as RaceWorld).setCamera(nose);
    }

    private function openBuilder() as Void {
        var builder = new CourseBuilder(self);
        WatchUi.pushView(builder, new BuilderControls(builder), WatchUi.SLIDE_IMMEDIATE);
    }

    private function loadRecord(route as DrawnRoute?) as Void {
        customBest = 0;
        if (route == null || route.slot == 0) { return; }
        var record = Application.Storage.getValue("route-best-" + route.slot);
        if (!(record instanceof Array) || record.size() != route.data.size() + 1 || !(record[0] instanceof Number)) { return; }
        for (var i = 0; i < route.data.size(); i++) {
            if (!(record[i+1] instanceof Number) || (record[i+1] as Number) != route.data[i]) { return; }
        }
        customBest = record[0] as Number;
    }

    function play(series as Tour, gearing as Number, route as DrawnRoute?) as Void {
        saveResult();
        slot = null;
        board = false;
        resultMs = 0;
        tune = gearing;
        loadRecord(route);
        race = new Race();
        race.begin(series, gearing, route, coach.rivals[series.rival]);
        hud.prepare(race);
        prepareCamera();
        flyover = race.elapsed < -COUNTDOWN_MS;
        (world as RaceWorld).prepareGrid(race);
        var start = race.course;
        openGrid = start.route == null || (start.stunt == LEVEL && start.channel == 0 &&
            start.entry > 17 && start.launchGap > 352 && !race.pit);
        choice = HIDDEN;
        sound.begin(race);
        last = System.getTimer();
        WatchUi.requestUpdate();
    }

    function raceRoute(data as Array<Number>, id as Number) as Void {
        play(new Tour(), tune, new DrawnRoute(data, id));
    }

    function showroom(dc as Graphics.Dc, tab as Number, portrait as Number) as Void {
        (world as RaceWorld).showroom(dc, tab, portrait);
    }

    private function events() as Void {
        saveResult();
        sound.quiet();
        slot = null;
        choice = HIDDEN;
        race = new Race();
        var pad = new Paddock(self);
        WatchUi.pushView(pad, new PaddockControls(pad), WatchUi.SLIDE_IMMEDIATE);
    }

    function move(dir as Number) as Void {
        if (feedback.row >= 0) {
            feedback.row = (feedback.row + dir + FEEDBACK_ROWS) % FEEDBACK_ROWS;
            WatchUi.requestUpdate();
        } else if (choice != HIDDEN) {
            do {
                choice = ((choice + dir + QUIT + 1) % (QUIT + 1)) as RaceChoice;
            } while (!allowed(choice));
            note = "";
            WatchUi.requestUpdate();
        } else if (race.mode == RACING || race.mode == GRID) {
            race.throttle(dir < 0);
        } else if (dir < 0 && race.mode == GARAGE) { events(); }
        else { openMenu(); }
    }

    function drag(x as Number, y as Number, type as WatchUi.DragType) as Boolean {
        var lifted = type == WatchUi.DRAG_TYPE_STOP;
        if (lifted) { finger = null; race.stick = 0.0; }
        if (choice != HIDDEN || (race.mode != RACING && race.mode != GRID)) { return false; }
        if (type == WatchUi.DRAG_TYPE_START) {
            dragX = x;
            dragY = y;
            dragAt = race.elapsed;
            if (finger == null) { before = race.target; landedAt = race.elapsed; }
            moved = false;
        }
        var dx = x - dragX;
        var dy = dragY - y;
        if (dragY >= ROAD_FOOT) {
            if (!moved && dy > 54 && dy > dx.abs()) {
                race.strike(2);
                moved = true;
            }
            return moved;
        }
        if (race.course.stunt == JUMP && dy.abs() > 12) {
            race.trim = dy > 96 ? 1.0 : (dy < -96 ? -1.0 : dy / 96.0);
        } else if (!moved && race.elapsed - dragAt <= FLICK_MS && dx.abs() >= 69 && dx.abs() > dy.abs()) {
            race.steer(before);
            race.flick(dx > 0 ? 1 : -1);
            moved = true;
        }
        if (lifted) {
            var used = moved || aimedX != null;
            aimedX = null;
            return used;
        }
        if (dragY >= ROAD_TOP) {
            finger = x;
            push();
            if (!moved) { follow(x); }
        }
        return moved || aimedX != null;
    }

    function lift() as Void {
        finger = null;
        race.stick = 0.0;
        aimedX = null;
    }

    // The watch's first drag event comes well before a hold or a lift, so the car
    // answers it at once. A flick puts back the line it started from.
    private function follow(x as Number) as Void {
        var was = aimedX;
        if (was != null && (x - was).abs() <= REAIM_PX) { return; }
        aim(x);
        aimedX = x;
    }

    private function aim(x as Number) as Void {
        if (race.course.stunt != TUBE && race.drift == 0) { race.aim((x - 233) / STICK_SPAN); }
    }

    function hold(x as Number, y as Number) as Boolean {
        var road = choice == HIDDEN && (race.mode == RACING || race.mode == GRID) && y >= ROAD_TOP && y < ROAD_FOOT;
        if (!road) { return false; }
        follow(x);
        finger = x;
        landedAt = race.elapsed - TUBE_HOLD_MS;
        push();
        return true;
    }

    function stick(x as Number) as Float {
        var offset = (x - 233) / STICK_SPAN;
        var reach = offset.abs();
        if (reach <= STICK_DEAD_ZONE) { return 0.0; }
        reach = reach >= 1 ? 1.0 : (reach - STICK_DEAD_ZONE) / (1 - STICK_DEAD_ZONE);
        return offset < 0 ? -reach * reach : reach * reach;
    }

    function tap(x as Number, y as Number) as Void {
        if (board) { back(); return; }
        if (feedback.row >= 0) {
            if (x < 65 || x > 401 || y < FEEDBACK_TOP || y >= FEEDBACK_TOP + FEEDBACK_ROWS * FEEDBACK_ROW) { return; }
            feedback.row = (y - FEEDBACK_TOP) / FEEDBACK_ROW;
            action();
            return;
        }
        if (choice != HIDDEN) {
            if (y < 81 && race.mode != PARKED && race.mode != GRID) { events(); return; }
            if (y >= RACE_MENU_TOP + 7 * RACE_ROW) {
                if (allowed(BUILD_ROUTE) && x > 129 && x < 337) {
                    choice = BUILD_ROUTE;
                    action();
                } else { back(); }
                return;
            }
            if (x < 89 || x > 377 || y < RACE_MENU_TOP) { return; }
            var item = menuItem((y - RACE_MENU_TOP) / RACE_ROW, race.mode == PARKED || race.mode == GRID);
            if (!allowed(item)) { return; }
            choice = item == AUDIO && x >= FEEDBACK_BUTTON ? FEEDBACK : item;
            action();
        } else if (race.mode == FINISH || race.mode == WRECK) {
            if (resultMs < FINISH_HOLD_MS) { resultMs = FINISH_HOLD_MS; WatchUi.requestUpdate(); }
            else if (y < 102) { openMenu(); }
            else if (y >= 398) { events(); }
            else if (y < 346 && race.tour.rounds() > 1) { board = true; WatchUi.requestUpdate(); }
            else { action(); }
        } else if (race.mode == GARAGE && y >= 152 && y < 363) { events(); }
        else if (y < ROAD_TOP) {
            openMenu();
        } else if (race.mode == RACING || race.mode == GRID) {
            if (y < ROAD_FOOT) {
                if (race.course.stunt == TUBE) { race.roll((x - 233) / STICK_SPAN); }
                else { race.aim((x - 233) / STICK_SPAN); }
                return;
            }
            if (x < 156 || x > 310) { race.strike(x < 156 ? -1 : 1); }
            else { race.boost(); }
        } else {
            if (race.mode == GARAGE && x > 233 && y >= 360) { choice = LONG_RUN; }
            action();
        }
    }

    private function saveResult() as Void {
        if (!resultPending) { return; }
        resultPending = false;
        coach.store();
        var echo = race.ghost;
        if (race.mode == FINISH && echo != null && (echo.previous == 0 || race.elapsed < echo.previous)) {
            if (!echo.commit(race.elapsed)) { coach.tip = "Ghost save failed"; }
        }
    }

    private function finish(r as Race) as Void {
        feel();
        coach.log(r);
        resultPending = true;
        var path = r.course.route;
        var clock = r.elapsed;
        endBest = 0;
        try {
            if (r.tour.rounds() > 1) {
                r.tour.complete(r);
                if (!r.tour.stored) { coach.tip = "Series save failed"; }
            } else if (r.kind == QUICK || r.kind == GHOST) {
                endBest = path != null ? customBest : (r.longRun ? runBest : best);
                if (r.mode == FINISH) {
                    var echo = r.ghost;
                    if (r.kind == GHOST && echo != null && echo.previous > 0) {
                        coach.tip = clock < echo.previous ? "Ghost beaten" : "+" + raceTime(clock - echo.previous);
                    }
                    if (endBest == 0 || clock < endBest) {
                        endBest = clock;
                        if (path != null) {
                            customBest = clock;
                            var record = [clock] as Array<Number>;
                            record.addAll(path.data);
                            Application.Storage.setValue("route-best-" + path.slot, record as Array<Application.Storage.ValueType>);
                        } else {
                            if (r.longRun) { runBest = clock; } else { best = clock; }
                            Application.Storage.setValue(r.longRun ? "run-best" : "circuit-best", clock);
                        }
                    }
                }
            } else if (r.kind == ENDLESS) {
                var metres = r.travelled + r.distance.toNumber();
                var old = Application.Storage.getValue("endless-best");
                endBest = old instanceof Number && old > metres ? old : metres;
                Application.Storage.setValue("endless-best", endBest);
            } else if (r.kind != TRAINING && r.mode == FINISH) {
                var id = r.kind == DAILY ? "daily-time" : "event-" + r.kind + "-" + r.tour.pick;
                var time = Application.Storage.getValue(id);
                endBest = clock;
                if (numbers(time, 2, 2)) {
                    var pair = time as Array<Number>;
                    if (pair[0] == r.tour.seed && pair[1] > 0 && pair[1] < clock) { endBest = pair[1]; }
                }
                Application.Storage.setValue(id, [r.tour.seed, endBest]);
            }
        } catch (e) { coach.tip = "Record save failed"; }
        resultMs = 0;
        last = System.getTimer();
    }

    function onUpdate(dc as Graphics.Dc) as Void {
        var now = System.getTimer();
        if (TOUCH_LOG) { frames++; }
        var dt = now - last;
        last = now;
        if (dt < 0) { dt = 0; }
        else if (dt > MAX_FRAME_MS) { dt = MAX_FRAME_MS; }
        var r = race;
        feel();
        if (board) { drawStandings(dc, r.tour); return; }
        if (choice != HIDDEN) {
            showroom(dc, 0, -1);
            dc.setAntiAlias(true);
            if (feedback.row >= 0) { hud.feedback(dc, feedback, sound); return; }
            hud.menu(dc, r, choice, slot, sound.label(), note, nose);
            return;
        }
        var mode = r.mode;
        if (mode == GARAGE) {
            var first = demoMs < 0;
            demoMs = first ? 0 : demoMs + dt;
            (world as RaceWorld).fly(dc, r, demoMs, true);
            hud.garage(dc);
            if (first) { last = System.getTimer(); }
        } else if (mode == FINISH || mode == WRECK) {
            if (resultMs >= FINISH_HOLD_MS) { saveResult(); }
            resultMs += dt;
            (world as RaceWorld).film.draw(dc, r, resultMs);
            if (resultMs >= FINISH_HOLD_MS && !resultPending) { hud.result(dc, r, endBest, coach.tip); return; }
        } else {
            if (flyover) {
                r.elapsed += dt;
                if (r.elapsed < -BOARD_MS) {
                    sound.race(r);
                    (world as RaceWorld).fly(dc, r, r.elapsed + GRID_MS, false);
                    if (r.elapsed >= -COUNTDOWN_MS) { hud.countdown(dc, r); }
                    WatchUi.requestUpdate();
                    return;
                }
                flyover = false;
                (world as RaceWorld).clearGrid();
                dt = 0;
            }
            if (feedback.wrist) { turnWrist(); }
            push();
            if (dt <= MAX_STEP_MS || r.elapsed + dt <= 0) {
                r.step(dt);
            } else {
                while (dt > 0) {
                    var slice = dt > MAX_STEP_MS ? MAX_STEP_MS : dt;
                    r.step(slice);
                    if (r.mode == FINISH || r.mode == WRECK) { break; }
                    dt -= slice;
                }
            }
            if (r.event != COAST) { feedback.signal(r, now); }
            sound.race(r);
            r.event = COAST;
            mode = r.mode;
            var over = mode == FINISH || mode == WRECK;
            if (over) { finish(r); }
            if (nose && mode == GRID && openGrid && r.elapsed >= -BOARD_MS) {
                (world as RaceWorld).board(dc, r, r.elapsed + BOARD_MS);
            } else {
                (world as RaceWorld).draw(dc, r, r.elapsed + COUNTDOWN_MS, nose && (mode != GRID || !openGrid));
            }
            if (feedback.flashUntil > now) { feedback.draw(dc, now); }
            // Saving the time and loading the film's pictures are each slow, so the film starts on the next frame.
            if (over) {
                (world as RaceWorld).releaseCamera();
                last = System.getTimer();
            } else { hud.drive(dc, r); }
        }
        WatchUi.requestUpdate();
    }
}

class RaceControls extends TouchControls {
    private var view as RaceView;

    function initialize(v as RaceView) {
        TouchControls.initialize();
        view = v;
    }

    function onKeyPressed(event as WatchUi.KeyEvent) as Boolean {
        var k = event.getKey();
        if (k == WatchUi.KEY_ENTER) { view.action(); }
        else if (k == WatchUi.KEY_DOWN) { view.move(1); }
        else { return false; }
        return true;
    }

    function press(x as Number, y as Number) as Void { view.tap(x, y); }
    function hold(x as Number, y as Number) as Boolean { return view.hold(x, y); }
    function dragged(x as Number, y as Number, type as WatchUi.DragType) as Boolean { return view.drag(x, y, type); }
    function lifted() as Void { view.lift(); }
    function trace() as String { return " f=" + view.frames + " m=" + view.race.mode + " to=" + view.race.target.format("%.2f") + " at=" + view.race.line.format("%.2f"); }

    function onSelectable(event as WatchUi.SelectableEvent) as Boolean {
        var column = event.getInstance();
        var x = COLUMNS_LEFT + (column.identifier as Number) * COLUMN + COLUMN / 2;
        if (column.getState() == :stateHighlighted) {
            view.land(x);
            note("land", [x, 0]);
        } else if (column.getState() == :stateDefault) {
            view.lift();
            note("lift", [x, 0]);
        }
        return true;
    }

    function onPreviousPage() as Boolean { view.move(-1); return true; }

    function onBack() as Boolean {
        if (view.choice == HIDDEN && view.race.mode == RACING) {
            view.race.strike(2);
            return true;
        }
        return view.back();
    }
    function onMenu() as Boolean { view.openMenu(); return true; }
}
