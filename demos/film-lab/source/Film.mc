import Toybox.Graphics;
import Toybox.Lang;
import Toybox.System;
import Toybox.WatchUi;

const SLOW_DRAW_MS = 8;
const STEP_BUDGET_MS = 40;
const LEAD_IN_MS = 60;
const MIN_LOAD_ESTIMATE_MS = 5;
const TITLE_JOB = -1;
const KEEP_MARGIN_MS = 4;
const LOW_QUEUE = 24;
const LOW_QUEUE_LATE_MS = 8;
const STALL_MS = 100;

class Film {
    private var pass as Pass;
    private var width as Number;
    private var fps as Number;
    private var paced as Boolean;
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
    private var nextLoad as Number = 0;
    private var loadEstimateMs as Number = 25;
    private var lowAhead as Number = 9999;
    private var returnedAt as Number = 0;
    private var pushes as Array<Number> = [];
    private var lateCount as Number = 0;
    private var lateMax as Number = 0;
    private var short as Number = 0;
    private var long as Number = 0;
    private var titleIds as Array<ResourceId> = [];
    private var titles as Array<WatchUi.BitmapResource or Null> = [];
    private var titleFirst as Number = 0;
    private var titleX as Number = 0;
    private var titleY as Number = 0;
    private var drawSumMs as Number = 0;
    private var drawMaxMs as Number = 0;
    private var titleCount as Number = 0;
    private var titleSumMs as Number = 0;
    private var titleMaxMs as Number = 0;
    private var titleLate as Number = 0;
    private var keepAt as Number = 0;
    private var introJobs as Number = 0;
    private var drainedAt as Number = -1;
    private var lastPushMs as Number = 0;
    private var stalls as String = "";

    function initialize(v as Dictionary, screen as Number, p as Pass) {
        pass = p;
        width = screen;
        fps = v[:fps] as Number;
        paced = (v[:paced] == true) as Boolean;
        count = v[:count] as Number;
        ahead = v[:ahead] as Number;
        segs = v[:segs] as Array<Array<Number>>;
        var pre = v[:pre] as Number;
        var queued = 0;
        for (var s = 0; s < segs.size(); s++) {
            var seg = segs[s];
            var inf = Lab.setInfo(seg[2]);
            ids.add(Lab.frames(seg[2]).slice(seg[0] - inf[3], seg[1] - inf[3]));
            info.add(inf);
            var scale = width.toFloat() / inf[0];
            var xf = new Graphics.AffineTransform();
            xf.scale(scale, scale);
            looks.add({:transform => xf, :filterMode => inf[2] == 1 ? Graphics.FILTER_MODE_BILINEAR : Graphics.FILTER_MODE_POINT});
            var frames = seg[1] - seg[0];
            var preloaded = seg[3] == 1;
            held.add(preloaded || paced ? new Array<WatchUi.BitmapResource or Null>[frames] : []);
            var n = preloaded ? frames : paced ? pre - queued : 0;
            if (n > frames) { n = frames; }
            for (var j = 0; j < n; j++) { jobs.add([s, j]); }
            if (preloaded && s == 0) { introJobs = n; }
            if (!preloaded) { queued += n; }
        }
        if (v[:titleSet] != null) {
            titleIds = Lab.frames(v[:titleSet] as Number);
            titles = new Array<WatchUi.BitmapResource or Null>[titleIds.size()];
            titleFirst = v[:titleFirst] as Number;
            titleX = v[:titleX] as Number;
            titleY = v[:titleY] as Number;
            for (var j = 0; j < titleIds.size(); j++) { jobs.add([TITLE_JOB, j]); }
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
                jobAt = jobs.size();
                break;
            }
            pass.fills.add(System.getTimer() - t);
            jobAt++;
        }
        return jobAt >= jobs.size();
    }

    private function load(dc as Graphics.Dc, s as Number, j as Number) as Void {
        var title = s == TITLE_JOB;
        var res = WatchUi.loadResource(title ? titleIds[j] : ids[s][j]) as WatchUi.BitmapResource;
        dc.drawBitmap(0, 0, res);
        if (title) { titles[j] = res; } else { held[s][j] = res; }
    }

    function begin(now as Number) as Void { startedAt = now + LEAD_IN_MS; }

    private function segOf(frame as Number) as Number {
        for (var s = 0; s < segs.size(); s++) {
            if (frame < segs[s][1]) { return s; }
        }
        return segs.size() - 1;
    }

    function step(dc as Graphics.Dc) as Boolean {
        return paced ? pacedStep(dc) : freeStep(dc);
    }

    private function freeStep(dc as Graphics.Dc) as Boolean {
        var now = System.getTimer();
        var due = now < startedAt ? 0 : (now - startedAt) * fps / 1000;
        if (due >= count) { return false; }
        var fresh = due != shownFrame;
        if (fresh) { show(due, now); }
        var t = System.getTimer();
        draw(dc, due, fresh);
        if (fresh) { pass.decodes.add(System.getTimer() - t); }
        return true;
    }

    // The watch pushes the screen when onUpdate returns, so loading first and
    // drawing on the deadline puts every push the same time after its deadline.
    private function pacedStep(dc as Graphics.Dc) as Boolean {
        var entered = System.getTimer();
        if (returnedAt > 0) {
            lastPushMs = entered - returnedAt;
            pushes.add(lastPushMs);
        }
        var frame = shownFrame + 1;
        var due = entered < startedAt ? 0 : (entered - startedAt) * fps / 1000;
        if (due > frame) { frame = due; }
        if (frame >= count) { return false; }
        release(frame);
        var target = startedAt + frame * 1000 / fps;
        var s = segOf(frame);
        if (held[s][frame - segs[s][0]] == null) {
            pass.misses++;
            timedLoad(dc, frame);
        }
        if (segs[s][3] == 1) {
            keepWaiting(dc, introJobs, jobs.size(), target - KEEP_MARGIN_MS);
        } else {
            keepWaiting(dc, jobs.size() - titles.size(), 1, target);
            loadAhead(dc, frame, target);
        }
        while (System.getTimer() < target) {}
        var now = System.getTimer();
        if (now - target > 4) {
            lateCount++;
            if (titles.size() > 0 && frame >= titleFirst) { titleLate++; }
        }
        if (now - target > lateMax) { lateMax = now - target; }
        if (shownFrame >= 0 && now - pass.lastMs > STALL_MS && stalls.length() < 60) {
            stalls += " stall=" + frame + ":" + (now - pass.lastMs) + ":push" + lastPushMs;
        }
        show(frame, now);
        draw(dc, frame, true);
        returnedAt = System.getTimer();
        return true;
    }

    // The graphics pool evicts the least recently drawn bitmaps, held or not, so
    // pictures that were just shown outlive preloaded ones still waiting. Drawing
    // a waiting picture keeps it. The film is drawn over it.
    private function keepWaiting(dc as Graphics.Dc, first as Number, most as Number, until as Number) as Void {
        var n = jobs.size();
        var kept = 0;
        for (var i = first; i < n && kept < most && (kept == 0 || System.getTimer() < until); i++) {
            if (keepAt >= n || keepAt < first) { keepAt = first; }
            var job = jobs[keepAt];
            keepAt++;
            var waiting = job[0] == TITLE_JOB ? titles[job[1]] : held[job[0]][job[1]];
            if (waiting != null) {
                dc.drawBitmap(0, 0, waiting);
                kept++;
            }
        }
    }

    private function loadAhead(dc as Graphics.Dc, frame as Number, target as Number) as Void {
        if (nextLoad <= frame) { nextLoad = frame + 1; }
        var loads = 0;
        while (nextLoad < count && nextLoad - frame <= ahead) {
            var s = segOf(nextLoad);
            if (held[s][nextLoad - segs[s][0]] == null) {
                // At one load a picture, a skipped load is never made up: the queue
                // only shrinks. So when it is low, a load may run past the deadline.
                var lateMs = loads == 0 && nextLoad - frame <= LOW_QUEUE ? LOW_QUEUE_LATE_MS : 0;
                if (target + lateMs - System.getTimer() < loadEstimateMs) {
                    // Otherwise one slow load could raise the estimate past the
                    // spare time and stop all loading.
                    if (loads == 0 && loadEstimateMs > MIN_LOAD_ESTIMATE_MS) { loadEstimateMs--; }
                    break;
                }
                timedLoad(dc, nextLoad);
                loads++;
            }
            nextLoad++;
        }
        if (nextLoad < count && nextLoad - frame - 1 < lowAhead) {
            lowAhead = nextLoad - frame - 1;
            if (lowAhead == 0) { drainedAt = frame; }
        }
    }

    private function timedLoad(dc as Graphics.Dc, frame as Number) as Void {
        var s = segOf(frame);
        var t = System.getTimer();
        load(dc, s, frame - segs[s][0]);
        var ms = System.getTimer() - t;
        pass.decodes.add(ms);
        loadEstimateMs = (loadEstimateMs * 3 + ms + 2) / 4;
    }

    private function show(frame as Number, now as Number) as Void {
        if (shownFrame >= 0) {
            pass.skipped += frame - shownFrame - 1;
            var gap = now - pass.lastMs;
            pass.gaps.add(gap);
            if (gap * fps < 750) { short++; }
            else if (gap * fps > 1250) { long++; }
        } else {
            pass.firstMs = now;
        }
        pass.lastMs = now;
        pass.shown++;
        shownFrame = frame;
        release(frame);
    }

    private function release(frame as Number) as Void {
        while (releasedTo < frame) {
            var s = segOf(releasedTo);
            if (held[s].size() > 0) { held[s][releasedTo - segs[s][0]] = null; }
            var j = releasedTo - titleFirst;
            if (j >= 0 && j < titles.size()) { titles[j] = null; }
            releasedTo++;
        }
    }

    private function picture(s as Number, j as Number, fresh as Boolean) as WatchUi.BitmapResource {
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
        var shown = ((inf[1] * width).toFloat() / inf[0] + 0.5).toNumber();
        var top = (width - shown) / 2;
        var r = picture(s, frame - segs[s][0], fresh);
        var t = System.getTimer();
        if (top > 0) {
            dc.setColor(Graphics.COLOR_BLACK, Graphics.COLOR_BLACK);
            dc.fillRectangle(0, 0, width, top);
            dc.fillRectangle(0, top + shown, width, width - top - shown);
        }
        if (inf[0] == width) { dc.drawBitmap(0, top, r); }
        else if (inf[2] == 1) { dc.drawBitmap2(0, top, r, looks[s]); }
        else { dc.drawScaledBitmap(0, top, width, shown, r); }
        var drawn = System.getTimer();
        drawSumMs += drawn - t;
        if (drawn - t > drawMaxMs) { drawMaxMs = drawn - t; }
        var j = frame - titleFirst;
        if (j < 0 || j >= titles.size()) { return; }
        var title = titles[j];
        if (title == null) { return; }
        dc.drawBitmap(titleX, titleY, title);
        var ms = System.getTimer() - drawn;
        titleCount++;
        titleSumMs += ms;
        if (ms > titleMaxMs) { titleMaxMs = ms; }
    }

    private function mean(sum as Number, n as Number) as String {
        return n > 0 ? (sum.toFloat() / n).format("%.1f") : "-";
    }

    function report() as String {
        var out = " short=" + short + " long=" + long + " paced=" + (paced ? 1 : 0);
        if (!paced) { return out; }
        return out + " late4=" + lateCount + " lateMax=" + lateMax + " push=" + pick(pushes, 0.5) + "/" + pick(pushes, 0.9)
            + " preload=" + jobs.size() + " ahead=" + ahead + " lowAhead=" + (lowAhead == 9999 ? -1 : lowAhead)
            + " loads=" + pass.decodes.size() + " draw=" + mean(drawSumMs, pass.shown) + "/" + drawMaxMs
            + " title=" + titleCount + ":" + mean(titleSumMs, titleCount) + "/" + titleMaxMs + " titleLate=" + titleLate
            + " drained=" + drainedAt + stalls;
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
