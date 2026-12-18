import Toybox.Application;
import Toybox.Graphics;
import Toybox.Lang;
import Toybox.WatchUi;

const SECTION_COLORS = [0x61ffe3, 0xff709e, 0xaf94ff, 0xffda5b, 0x52baff, 0xff9861,
    0x9cddff, 0xffaaf4, 0xc3ff5c, 0xf5f7ff];
const BUILDER_TOP = 110;
const BUILDER_BOTTOM = 341;

enum BuilderPage { COURSES, CANVAS, SECTION, ASSIST, REVIEW, CLEAR_COURSE, DISCARD_EDITS }

class CourseBuilder extends WatchUi.View {
    private const KINDS = ["Road", "Corkscrew", "Loop", "Jump", "Tunnel", "360 Tube",
        "Half-pipe", "Fork", "Boost road", "Pit road"];
    private const GOALS = ["Improve flow", "Make faster", "Make technical", "Add stunts", "Make dangerous", "Surprise me"];
    private const LIMIT = 2 + 48 * 3;
    private const SLOT_KEY = "course-";
    private var owner as RaceView;
    private var page as BuilderPage = COURSES;
    private var slot as Number = 0;
    private var data as Array<Number> = [1, 1];
    private var edge as Number = 0;
    private var more as Boolean = false;
    private var draft as CourseAssist?;
    private var undoRoute as Array<Number>?;
    private var undoIsDirty as Boolean = false;
    private var dirty as Boolean = false;
    private var drawing as Boolean = false;
    private var note as String = "";

    function initialize(racer as RaceView) {
        View.initialize();
        owner = racer;
    }

    private function readSlot(n as Number) as Array<Number>? {
        try {
            var saved = Application.Storage.getValue(SLOT_KEY + n);
            if (validRoute(saved)) { return saved as Array<Number>; }
        } catch (e) {}
        return null;
    }

    private function save(play as Boolean) as Void {
        if (!validRoute(data)) {
            note = data[1] == 3 ? "Need 3 points" : "Need 2 points";
            return;
        }
        if (dirty) {
            try {
                Application.Storage.setValue(SLOT_KEY + slot, data as Array<Application.Storage.ValueType>);
            } catch (e) {
                note = "Save failed";
                return;
            }
            dirty = false;
            undoIsDirty = true;
        }
        note = "Saved to slot " + slot;
        if (play) {
            WatchUi.popView(WatchUi.SLIDE_IMMEDIATE);
            owner.raceRoute(data, slot);
        }
    }

    function back() as Void {
        if (page == COURSES) {
            WatchUi.popView(WatchUi.SLIDE_IMMEDIATE);
            return;
        }
        draft = null;
        if (page == CANVAS) {
            page = dirty ? DISCARD_EDITS : COURSES;
        } else {
            page = CANVAS;
        }
        WatchUi.requestUpdate();
    }

    private function changed() as Void {
        undoRoute = null;
        dirty = true;
    }

    private function addPoint(x as Number, y as Number, spacing as Number) as Void {
        var n = data.size();
        if (n == LIMIT) { return; }
        if (n > 2) {
            var dx = x - data[n - 3];
            var dy = y - data[n - 2];
            if (dx * dx + dy * dy < spacing * spacing) { return; }
        }
        data.add(x);
        data.add(y);
        data.add(0);
        changed();
        note = "";
    }

    private function closeCircuit() as Void {
        var n = data.size();
        if (data[1] == 3 && n >= 11 && data[2] == data[n - 3] && data[3] == data[n - 2]) {
            data[4] = data[n - 1];
            data = data.slice(0, n - 3) as Array<Number>;
        }
    }

    function drag(x as Number, y as Number, type as WatchUi.DragType) as Void {
        if (type == WatchUi.DRAG_TYPE_START) {
            drawing = page == CANVAS && y >= BUILDER_TOP && y < BUILDER_BOTTOM;
        }
        if (!drawing) { return; }
        var n = data.size();
        if (y >= BUILDER_TOP && y < BUILDER_BOTTOM && x >= 0 && x < 466) {
            addPoint(x, y, type == WatchUi.DRAG_TYPE_CONTINUE ? 44 : 16);
        }
        if (type == WatchUi.DRAG_TYPE_STOP) {
            drawing = false;
            closeCircuit();
        }
        if (n != data.size()) { WatchUi.requestUpdate(); }
    }

    private function nearestEdge(x as Number, y as Number) as Number {
        var best = 20 * 20;
        var hit = 0;
        var n = data.size();
        for (var i = data[1] == 3 && n >= 11 ? 2 : 5; i < n; i += 3) {
            var prev = i == 2 ? n - 3 : i - 3;
            var dx = data[i] - data[prev];
            var dy = data[i + 1] - data[prev + 1];
            var px = x - data[prev];
            var py = y - data[prev + 1];
            var len2 = dx * dx + dy * dy;
            if (len2 == 0) { continue; }
            var t = px * dx + py * dy;
            if (t < 0) { t = 0; }
            if (t > len2) { t = len2; }
            px -= dx * t / len2;
            py -= dy * t / len2;
            var d = px * px + py * py;
            if (d < best) { best = d; hit = i; }
        }
        return hit;
    }

    private function edit(x as Number, y as Number) as Void {
        note = "";
        if (y >= 20 && y < 79 && x >= 84 && x <= 382) {
            if (x < 150) { back(); return; }
            if (x < 250) {
                if (validRoute(data)) { page = ASSIST; }
                else { note = data[1] == 3 ? "Need 3 points" : "Need 2 points"; }
                return;
            }
            data[1] = data[1] == 1 ? 3 : 1;
            if (data.size() >= 5 && data[1] == 1) { data[4] = 0; }
            closeCircuit();
            changed();
        } else if (y >= BUILDER_TOP && y < BUILDER_BOTTOM) {
            edge = nearestEdge(x, y);
            if (edge > 0) { more = data[edge + 2] >= 6; page = SECTION; }
            else { addPoint(x, y, 1); }
        } else if (y >= 397 && x >= 120 && x <= 346) {
            save(true);
        } else if (y >= BUILDER_BOTTOM && y < 397 && x >= 60 && x <= 406) {
            if (x >= 290) { save(false); }
            else if (data.size() > 2) {
                var original = undoRoute;
                if (x < 176 && original != null) {
                    data = original;
                    dirty = undoIsDirty;
                    undoRoute = null;
                    note = "Sketch restored";
                } else if (x < 176) {
                    data = data.slice(0, data.size() - 3) as Array<Number>;
                    closeCircuit();
                    changed();
                } else { page = CLEAR_COURSE; }
            }
        }
    }

    function tap(x as Number, y as Number) as Void {
        if (page == COURSES) {
            if (y >= 385) { back(); return; }
            if (y < 100 || y >= 370 || x < 55 || x > 411) { return; }
            slot = 1 + (y - 100) / 90;
            var saved = readSlot(slot);
            undoRoute = null;
            data = saved == null ? [1, 1] : saved;
            closeCircuit();
            dirty = saved != null && saved.size() != data.size();
            note = "";
            page = CANVAS;
        } else if (page == CANVAS) {
            edit(x, y);
        } else if (page == ASSIST) {
            if (y >= 390) { back(); return; }
            if (y < 90 || x < 78 || x > 388) { return; }
            var goal = ((y - 90) / 50) as AssistGoal;
            draft = new CourseAssist(data, goal);
            page = REVIEW;
        } else if (page == REVIEW) {
            if (y >= 390 && x >= 109 && x < 357) {
                var proposal = draft as CourseAssist;
                if (x >= 233 && (proposal.corners > 0 || proposal.features.size() > 0)) {
                    undoRoute = data;
                    undoIsDirty = dirty;
                    data = proposal.route;
                    dirty = true;
                    note = "Applied · Undo to revert";
                }
                back();
                return;
            }
        } else if (page == SECTION) {
            if (y >= 390) {
                if (x <= 233) { back(); return; }
                more = !more;
            } else if (y < 102) {
                if (x < 165 && edge > (data[1] == 3 && data.size() >= 11 ? 2 : 5)) { edge -= 3; }
                if (x > 301 && edge + 3 < data.size()) { edge += 3; }
                more = data[edge + 2] >= 6;
            } else if (x >= 87 && x <= 379) {
                var kind = more ? 6 + (y - 102) / 72 : (y - 102) / 48;
                if (data[edge + 2] != kind) {
                    data[edge + 2] = kind;
                    changed();
                }
                note = (edge == 2 ? "Return" : "Section " + (edge - 2) / 3) + " · " + KINDS[kind];
                page = CANVAS;
            }
        } else if (x >= 110 && x <= 356 && y >= 195 && y < 257) {
            if (page == CLEAR_COURSE) {
                data = [1, data[1]];
                changed();
                page = CANVAS;
            } else { page = COURSES; }
        } else if (y >= 270 && y < 332) { back(); }
        WatchUi.requestUpdate();
    }

    private function text(dc as Graphics.Dc, x as Number, y as Number, s as String, color as Number) as Void {
        Pit.center(dc, x, y, s, color, Pit.detail);
    }

    private function button(dc as Graphics.Dc, x as Number, y as Number, width as Number, s as String, bg as Number, fg as Number) as Void {
        Pit.slab(dc, x - width / 2, y - 22, width, 44, bg);
        Pit.center(dc, x, y, s, fg, width < 130 ? Pit.caption : Pit.body);
    }

    private function preview(dc as Graphics.Dc, route as Array<Number>, x as Number, y as Number) as Void {
        dc.setPenWidth(4);
        var n = route.size();
        for (var i = route[1] == 3 ? 2 : 5; i < n; i += 3) {
            var prev = i == 2 ? n - 3 : i - 3;
            dc.setColor(page == SECTION && edge != i ? Pit.DIM : SECTION_COLORS[route[i + 2]], Graphics.COLOR_TRANSPARENT);
            dc.drawLine(x + route[prev] / 4, y + route[prev + 1] / 4, x + route[i] / 4, y + route[i + 1] / 4);
        }
    }

    private function courses(dc as Graphics.Dc) as Void {
        Pit.heading(dc, 57, "MY COURSES");
        for (var i = 1; i <= 3; i++) {
            var y = 145 + (i - 1) * 90;
            var saved = readSlot(i);
            Pit.slab(dc, 57, y-40, 352, 80, Pit.PLATE);
            Pit.slab(dc, 57, y-40, 72, 80, saved == null ? Pit.EDGE : Pit.HOT);
            Pit.center(dc, 93, y, "0" + i, saved == null ? Pit.WHITE : Pit.INK, Pit.body);
            if (saved == null) {
                Pit.center(dc, 225, y, "New course", Pit.WHITE, Pit.body);
                Pit.mark(dc, 356, y, Pit.PENCIL, Pit.COOL);
            } else {
                var laps = saved[1] == 3;
                var sections = (saved.size() - 2)/3 - (laps ? 0 : 1);
                Pit.center(dc, 193, y-14, laps ? "3 laps" : "One way", Pit.WHITE, Pit.body);
                Pit.center(dc, 193, y+17, raceCount(sections, "section"), Pit.DIM, Pit.caption);
                preview(dc, saved, 259, y-56);
            }
        }
        Pit.back(dc, 412, "BACK");
    }

    private function sections(dc as Graphics.Dc) as Void {
        preview(dc, data, 175, 9);
        if (edge > (data[1] == 3 && data.size() >= 11 ? 2 : 5)) {
            Pit.slab(dc, 95, 56, 58, 42, Pit.PLATE);
            Pit.arrow(dc, 124, 77, -1, Pit.WARM);
        }
        if (edge + 3 < data.size()) {
            Pit.slab(dc, 313, 56, 58, 42, Pit.PLATE);
            Pit.arrow(dc, 342, 77, 1, Pit.WARM);
        }
        var start = more ? 6 : 0;
        var end = more ? KINDS.size() : 6;
        var stride = more ? 72 : 48;
        var selected = data[edge + 2];
        for (var i = start; i < end; i++) {
            var y = 102 + stride / 2 + stride * (i - start);
            var active = selected == i;
            Pit.panel(dc, 89, y, 288, 43, active);
            Pit.slab(dc, 119, y-10, 20, 20, SECTION_COLORS[i]);
            Pit.center(dc, 245, y, KINDS[i], active ? Pit.INK : Pit.WHITE, Pit.body);
        }
        button(dc, 174, 412, 108, "Back", Pit.PLATE, Pit.WHITE);
        button(dc, 292, 412, 112, more ? "First" : "More", Pit.PLATE, Pit.COOL);
        Pit.arrow(dc, more ? 253 : 329, 412, more ? -1 : 1, Pit.COOL);
    }

    private function assistMenu(dc as Graphics.Dc) as Void {
        Pit.heading(dc, 51, "COURSE ASSIST");
        var icons = [Pit.ROAD, Pit.BOLT, Pit.TRACK, Pit.INFINITY, Pit.LIGHT, Pit.COMPASS];
        for (var i = 0; i < GOALS.size(); i++) {
            var y = 115 + 50*i;
            Pit.row(dc, 78, y, 310, 45, icons[i], GOALS[i], "", false, false);
            Pit.arrow(dc, 354, y, 1, i == SURPRISE ? Pit.HOT : Pit.EDGE);
        }
        Pit.back(dc, 415, "CANCEL");
    }

    private function review(dc as Graphics.Dc, proposal as CourseAssist) as Void {
        Pit.center(dc, 233, 43, "PREVIEW", Pit.WARM, Pit.body);
        text(dc, 233, 82, GOALS[proposal.goal], Pit.WHITE);
        grid(dc, proposal.route);
        var changes = proposal.features;
        var summary = proposal.corners == 0 ? "" : proposal.corners + (proposal.corners == 1 ? " corner" : " corners");
        if (changes.size() > 0) {
            if (proposal.corners > 0) { summary += " + "; }
            summary += KINDS[changes[0]];
            if (changes.size() > 1) { summary += " + " + KINDS[changes[1]]; }
        }
        if (summary.length() == 0) {
            text(dc, 233, 367, "No changes", Pit.WARM);
            button(dc, 233, 415, 144, "Back", Pit.PLATE, Pit.WHITE);
        } else {
            text(dc, 233, 367, summary, Pit.WARM);
            button(dc, 172, 415, 114, "Cancel", Pit.PLATE, Pit.WHITE);
            button(dc, 294, 415, 114, "Accept", Pit.HOT, Pit.INK);
        }
    }

    private function grid(dc as Graphics.Dc, route as Array<Number>) as Void {
        var n = route.size();
        dc.setColor(0x101f31, Graphics.COLOR_TRANSPARENT);
        dc.fillRectangle(0, BUILDER_TOP, 466, BUILDER_BOTTOM - BUILDER_TOP);
        dc.setColor(0x243b52, Graphics.COLOR_TRANSPARENT);
        dc.setPenWidth(1);
        for (var x = 33; x < 466; x += 40) { dc.drawLine(x, BUILDER_TOP, x, BUILDER_BOTTOM); }
        for (var y = 125; y < BUILDER_BOTTOM; y += 40) { dc.drawLine(0, y, 465, y); }
        if (page == REVIEW && (draft as CourseAssist).corners > 0) {
            dc.setColor(Pit.DIM, Graphics.COLOR_TRANSPARENT);
            dc.setPenWidth(3);
            var original = data;
            for (var p = 5; p < n; p += 3) {
                dc.drawLine(original[p - 3], original[p - 2], original[p], original[p + 1]);
            }
        }
        if (route[1] == 3 && n >= 11) {
            dc.setPenWidth(4);
            dc.setColor(SECTION_COLORS[route[4]], Graphics.COLOR_TRANSPARENT);
            dc.drawLine(route[n - 3], route[n - 2], route[2], route[3]);
        }
        dc.setPenWidth(9);
        for (var i = 5; i < n; i += 3) {
            dc.setColor(SECTION_COLORS[route[i + 2]], Graphics.COLOR_TRANSPARENT);
            dc.drawLine(route[i - 3], route[i - 2], route[i], route[i + 1]);
        }
        dc.setColor(Pit.WHITE, Graphics.COLOR_TRANSPARENT);
        for (var j = 5; j < n - 3; j += 3) { dc.fillCircle(route[j], route[j + 1], 6); }
        if (n >= 5) {
            dc.setColor(Pit.COOL, Graphics.COLOR_TRANSPARENT);
            dc.fillCircle(route[2], route[3], 13);
            dc.setColor(Pit.INK, Graphics.COLOR_TRANSPARENT);
            dc.fillCircle(route[2], route[3], 7);
        }
        if (n >= 8) {
            dc.setColor(Pit.WARM, Graphics.COLOR_TRANSPARENT);
            var endX = route[n - 3];
            var endY = route[n - 2];
            dc.fillCircle(endX, endY, 13);
            dc.setColor(Pit.INK, Graphics.COLOR_TRANSPARENT);
            dc.fillRectangle(endX - 7, endY - 7, 7, 7);
            dc.fillRectangle(endX, endY, 7, 7);
        }
    }

    private function canvas(dc as Graphics.Dc) as Void {
        var n = data.size();
        var laps = data[1] == 3;
        var ready = n >= (laps ? 11 : 8);
        Pit.slab(dc, 89, 35, 60, 42, Pit.PLATE);
        Pit.arrow(dc, 109, 56, -1, Pit.WARM);
        Pit.center(dc, 130, 56, slot.toString(), Pit.WHITE, Pit.caption);
        button(dc, 200, 56, 96, "Assist", Pit.PLATE, ready ? Pit.COOL : Pit.DIM);
        button(dc, 316, 56, 128, laps ? "3 laps" : "One way", Pit.PLATE, Pit.WARM);
        var hint = n == 2 ? "Tap or drag to draw" : (n == 5 ? "Add another point" : "Tap a line to edit");
        if (n == LIMIT) { hint = "Full · Undo to draw"; }
        text(dc, 233, 92, note.length() == 0 ? hint : note, note.length() == 0 ? Pit.DIM : Pit.WHITE);
        grid(dc, data);
        button(dc, 119, 369, 104, "Undo", Pit.PLATE, n == 2 ? Pit.DIM : Pit.WHITE);
        button(dc, 233, 369, 104, "Clear", Pit.PLATE, n == 2 ? Pit.DIM : 0xff8577);
        button(dc, 347, 369, 104, "Save", Pit.PLATE, ready ? Pit.COOL : Pit.DIM);
        if (ready) { Pit.action(dc, 412, 224, dirty ? "Save & race" : "RACE"); }
        else { button(dc, 233, 412, 224, "RACE", Pit.PLATE, Pit.DIM); }
    }

    function onUpdate(dc as Graphics.Dc) as Void {
        dc.setColor(Pit.WHITE, Pit.INK);
        dc.clear();
        dc.setAntiAlias(true);
        if (page == COURSES) { courses(dc); }
        else if (page == CANVAS) { canvas(dc); }
        else if (page == SECTION) { sections(dc); }
        else if (page == ASSIST) { assistMenu(dc); }
        else if (page == REVIEW) { review(dc, draft as CourseAssist); }
        else {
            var clear = page == CLEAR_COURSE;
            Pit.mark(dc, 233, 82, Pit.PENCIL, Pit.HOT);
            Pit.center(dc, 233, 136, clear ? "Clear the drawing?" : "Discard changes?", Pit.WHITE, Pit.title);
            button(dc, 233, 226, 246, clear ? "Clear" : "Discard", 0xff8577, Pit.INK);
            button(dc, 233, 301, 246, "Keep editing", Pit.PLATE, Pit.WHITE);
        }
    }
}

class BuilderControls extends WatchUi.BehaviorDelegate {
    private var view as CourseBuilder;

    function initialize(builder as CourseBuilder) {
        BehaviorDelegate.initialize();
        view = builder;
    }

    function onDrag(event as WatchUi.DragEvent) as Boolean {
        var pt = event.getCoordinates();
        view.drag(pt[0], pt[1], event.getType());
        return true;
    }

    function onTap(event as WatchUi.ClickEvent) as Boolean {
        var pt = event.getCoordinates();
        view.tap(pt[0], pt[1]);
        return true;
    }

    function onBack() as Boolean { view.back(); return true; }
}
