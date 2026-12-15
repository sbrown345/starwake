import Toybox.Graphics;
import Toybox.Lang;
import Toybox.System;
import Toybox.WatchUi;

// The watch starts chained updates no sooner than 21.7 ms apart (profile
// frameMin, fenix 9 Pro firmware 7.22), so a locked film shows each picture
// for exactly two of them.
const TICK_TENTHS_MS = 217;
const PRESENT_RESERVE_MS = 10;
const SLOW_DRAW_MS = 8;
const STEP_BUDGET_MS = 40;

class Film {
    private var pass as Pass;
    private var width as Number;
    private var fps as Number;
    private var lock as Boolean;
    private var count as Number;
    private var ahead as Number;
    private var segs as Array<Array<Number>>;
    private var ids as Array<Array<ResourceId>> = [];
    private var info as Array<Array<Number>> = [];
    private var held as Array<Array<WatchUi.BitmapResource or Null>> = [];
    private var looks as Array<{:transform as Graphics.AffineTransform, :filterMode as Graphics.FilterMode}> = [];
    private var jobs as Array<Array<Number>> = [];
    private var jobAt as Number = 0;
    private var startedAt as Number = 0;
    private var shownFrame as Number = -1;
    private var releasedTo as Number = 0;
    private var live as WatchUi.BitmapResource or Null;
    private var liveFrame as Number = -1;
    private var rollNext as Number = 0;
    private var streamSeg as Number = -1;
    private var streamNext as Number = 0;
    private var loadEst as Number = 30;
    private var stripEst as Number = 8;
    private var lowAhead as Number = 9999;
    private var rollLoads as Number = 0;
    private var streamLoads as Number = 0;
    private var streamMax as Number = 0;
    private var streamDoneAt as Number = -1;
    private var stalls as Array<Number> = [];
    private var lastWasFrame as Boolean = false;

    function initialize(v as Dictionary, screen as Number, p as Pass) {
        pass = p;
        width = screen;
        fps = v[:fps] as Number;
        lock = (v[:lock] == true) as Boolean;
        count = v[:count] as Number;
        ahead = v[:ahead] as Number;
        segs = v[:segs] as Array<Array<Number>>;
        for (var s = 0; s < segs.size(); s++) {
            var seg = segs[s];
            var set = seg[2];
            var inf = Lab.setInfo(set);
            ids.add(Lab.frames(set));
            info.add(inf);
            var side = inf[0];
            var scale = width.toFloat() / side;
            var xf = new Graphics.AffineTransform();
            xf.scale(scale, scale);
            looks.add({:transform => xf, :filterMode => inf[2] == 1 ? Graphics.FILTER_MODE_BILINEAR : Graphics.FILTER_MODE_POINT});
            var strips = inf[3] > 0 ? inf[3] : 1;
            var frames = seg[1] - seg[0];
            var mode = seg[3];
            var rolled = mode == 0 && ahead > 0 && segs.size() == 1;
            held.add(mode != 0 || rolled ? new Array<WatchUi.BitmapResource or Null>[frames * strips] : []);
            if (mode == 1) {
                for (var j = 0; j < frames * strips; j++) { jobs.add([s, j]); }
            } else if (mode == 2) {
                streamSeg = s;
            } else if (rolled) {
                var n = ahead < frames ? ahead : frames;
                for (var j = 0; j < n; j++) { jobs.add([s, j]); }
                rollNext = n;
            }
        }
    }

    function preloadTotal() as Number { return jobs.size(); }
    function preloaded() as Number { return jobAt; }

    function preloadStep(dc as Graphics.Dc) as Boolean {
        var began = System.getTimer();
        while (jobAt < jobs.size() && System.getTimer() - began < STEP_BUDGET_MS) {
            var job = jobs[jobAt];
            var t = System.getTimer();
            try {
                load(dc, job[0], job[1]);
            } catch (e) {
                pass.note = "preload failed at " + jobAt;
                if (rollNext > jobAt) { rollNext = jobAt; }
                jobAt = jobs.size();
                break;
            }
            pass.fills.add(System.getTimer() - t);
            jobAt++;
        }
        if (pass.fills.size() > 0) { loadEst = pick(pass.fills, 0.5); }
        return jobAt >= jobs.size();
    }

    private function load(dc as Graphics.Dc, s as Number, j as Number) as Void {
        var res = WatchUi.loadResource(ids[s][j]) as WatchUi.BitmapResource;
        dc.drawBitmap(0, 0, res);
        held[s][j] = res;
    }

    function begin(now as Number) as Void { startedAt = now; }

    private function frameAt(elapsed as Number) as Number {
        if (lock) { return ((elapsed * 10 + TICK_TENTHS_MS / 2) / TICK_TENTHS_MS) / 2; }
        return elapsed * fps / 1000;
    }

    private function segOf(frame as Number) as Number {
        for (var s = 0; s < segs.size(); s++) {
            if (frame < segs[s][1]) { return s; }
        }
        return segs.size() - 1;
    }

    function step(dc as Graphics.Dc) as Boolean {
        var now = System.getTimer();
        var due = frameAt(now - startedAt);
        if (due >= count) { return false; }
        if (due != shownFrame) {
            if (shownFrame >= 0) {
                pass.skipped += due - shownFrame - 1;
                pass.gaps.add(now - pass.lastMs);
            } else {
                pass.firstMs = now;
            }
            pass.lastMs = now;
            pass.shown++;
            shownFrame = due;
            release(due);
            lastWasFrame = true;
            var t = System.getTimer();
            draw(dc, due, true);
            pass.decodes.add(System.getTimer() - t);
        } else {
            background(dc, now, due);
            lastWasFrame = false;
            draw(dc, due, false);
        }
        if (rollNext > 0 && rollNext < count && rollNext - due < lowAhead) { lowAhead = rollNext - due; }
        dc.setColor(Graphics.COLOR_WHITE, Graphics.COLOR_TRANSPARENT);
        dc.drawText(width / 2, 18, Graphics.FONT_XTINY, pass.recentFps().format("%.0f"), Graphics.TEXT_JUSTIFY_CENTER);
        return true;
    }

    private function release(due as Number) as Void {
        while (releasedTo < due) {
            var s = segOf(releasedTo);
            var strips = info[s][3] > 0 ? info[s][3] : 1;
            if (held[s].size() > 0) {
                var j = (releasedTo - segs[s][0]) * strips;
                for (var k = 0; k < strips; k++) { held[s][j + k] = null; }
            }
            releasedTo++;
        }
    }

    private function background(dc as Graphics.Dc, now as Number, due as Number) as Void {
        if (lastWasFrame == false) { return; }
        var slack = TICK_TENTHS_MS / 10 - PRESENT_RESERVE_MS - (System.getTimer() - now);
        for (var n = 0; n < 4; n++) {
            var t = System.getTimer();
            if (streamSeg >= 0 && streamNext < held[streamSeg].size() && slack > stripEst) {
                load(dc, streamSeg, streamNext);
                streamNext++;
                var dt = System.getTimer() - t;
                stripEst = (stripEst * 3 + dt + 3) / 4;
                streamLoads++;
                if (dt > streamMax) { streamMax = dt; }
                if (streamNext >= held[streamSeg].size()) { streamDoneAt = due; }
                slack -= dt;
            } else if (rollNext > 0 && rollNext < count && rollNext - due < ahead && slack > loadEst) {
                load(dc, 0, rollNext);
                rollNext++;
                var dt = System.getTimer() - t;
                loadEst = (loadEst * 3 + dt + 3) / 4;
                rollLoads++;
                slack -= dt;
            } else {
                return;
            }
        }
    }

    private function picture(dc as Graphics.Dc, s as Number, j as Number, fresh as Boolean) as WatchUi.BitmapResource {
        if (held[s].size() > 0) {
            var r = held[s][j];
            if (r != null) { return r; }
            if (fresh) { pass.misses++; }
            var loaded = WatchUi.loadResource(ids[s][j]) as WatchUi.BitmapResource;
            held[s][j] = loaded;
            return loaded;
        }
        var frame = segs[s][0] + j;
        if (frame != liveFrame || live == null) {
            live = null;
            live = WatchUi.loadResource(ids[s][j]) as WatchUi.BitmapResource;
            liveFrame = frame;
        }
        return live as WatchUi.BitmapResource;
    }

    private function draw(dc as Graphics.Dc, frame as Number, fresh as Boolean) as Void {
        var s = segOf(frame);
        var inf = info[s];
        var side = inf[0];
        var shown = ((inf[1] * width).toFloat() / side + 0.5).toNumber();
        var top = (width - shown) / 2;
        var j = frame - segs[s][0];
        var strips = inf[3];
        var t = System.getTimer();
        if (strips > 0) {
            var h = (inf[1] + strips - 1) / strips;
            var parts = [] as Array<WatchUi.BitmapResource>;
            for (var k = 0; k < strips; k++) { parts.add(picture(dc, s, j * strips + k, fresh && k == 0)); }
            bars(dc, top, shown);
            for (var k = 0; k < strips; k++) { dc.drawBitmap(0, top + k * h, parts[k]); }
        } else {
            var r = picture(dc, s, j, fresh);
            bars(dc, top, shown);
            if (side == width) { dc.drawBitmap(0, top, r); }
            else if (inf[2] == 1) { dc.drawBitmap2(0, top, r, looks[s]); }
            else { dc.drawScaledBitmap(0, top, width, shown, r); }
        }
        if (fresh && System.getTimer() - t > 60) { stalls.add(frame); }
    }

    private function bars(dc as Graphics.Dc, top as Number, shown as Number) as Void {
        dc.setColor(Graphics.COLOR_BLACK, Graphics.COLOR_BLACK);
        if (top <= 0) {
            dc.clear();
            return;
        }
        dc.fillRectangle(0, 0, width, top);
        dc.fillRectangle(0, top + shown, width, width - top - shown);
    }

    function report() as String {
        var period = lock ? 2 * TICK_TENTHS_MS / 10 : 1000 / fps;
        var short = 0;
        var long = 0;
        for (var i = 0; i < pass.gaps.size(); i++) {
            if (pass.gaps[i] * 4 < period * 3) { short++; }
            else if (pass.gaps[i] * 4 > period * 5) { long++; }
        }
        var out = " short=" + short + " long=" + long + " lock=" + (lock ? 1 : 0);
        if (ahead > 0) { out += " ahead=" + ahead + " lowAhead=" + (lowAhead == 9999 ? -1 : lowAhead) + " rolled=" + rollLoads; }
        if (streamSeg >= 0) {
            out += " streamed=" + streamLoads + "/" + held[streamSeg].size() + " streamMax=" + streamMax
                + " streamDoneAt=" + streamDoneAt + " needAt=" + segs[streamSeg][0];
        }
        if (stalls.size() > 0) { out += " stallFirst=" + stalls[0] + " stalls=" + stalls.size(); }
        return out;
    }
}

class Cap {
    private var pass as Pass;
    private var ids as Array<ResourceId>;
    private var held as Array<WatchUi.BitmapResource or Null>;
    private var loaded as Number = 0;
    private var checking as Boolean = false;
    private var at as Number = 0;
    private var resident as Number = -1;
    private var slowMs as Number = 0;

    function initialize(v as Dictionary, p as Pass) {
        pass = p;
        ids = Lab.frames(v[:set] as Number);
        var n = v[:count] as Number;
        if (n < ids.size()) { ids = ids.slice(0, n); }
        held = new Array<WatchUi.BitmapResource or Null>[ids.size()];
    }

    function status() as String {
        return checking ? "Checking " + (loaded - 1 - at) + " / " + loaded : "Loading " + loaded + " / " + ids.size();
    }

    function step(dc as Graphics.Dc) as Boolean {
        var began = System.getTimer();
        if (!checking) {
            while (loaded < ids.size() && System.getTimer() - began < STEP_BUDGET_MS) {
                var t = System.getTimer();
                try {
                    var res = WatchUi.loadResource(ids[loaded]) as WatchUi.BitmapResource;
                    dc.drawBitmap(0, 0, res);
                    held[loaded] = res;
                } catch (e) {
                    pass.note = "load failed at " + loaded;
                    checking = true;
                    break;
                }
                pass.fills.add(System.getTimer() - t);
                loaded++;
            }
            if (loaded >= ids.size()) { checking = true; }
            at = loaded - 1;
            return true;
        }
        while (at >= 0 && System.getTimer() - began < STEP_BUDGET_MS) {
            var t = System.getTimer();
            dc.drawBitmap(0, 0, held[at] as WatchUi.BitmapResource);
            var dt = System.getTimer() - t;
            if (dt > SLOW_DRAW_MS) {
                resident = loaded - 1 - at;
                slowMs = dt;
                break;
            }
            at--;
        }
        if (resident < 0 && at >= 0) { return true; }
        if (resident < 0) { resident = loaded; }
        pass.slots = resident;
        return false;
    }

    function report() as String {
        return " loaded=" + loaded + " resident=" + resident + " slowMs=" + slowMs;
    }
}
