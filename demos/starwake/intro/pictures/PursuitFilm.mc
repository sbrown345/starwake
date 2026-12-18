import Toybox.Graphics;
import Toybox.Lang;
import Toybox.System;
import Toybox.WatchUi;

// The first SHARP pictures are full size and the rest half size, drawn doubled.
// A sharp strip of the title goes over the half-size pictures at the end.
class PursuitFilm extends WatchUi.View {
    enum Stage { STOPPED, LOADING, RUNNING }
    private const AHEAD = 60;
    private const FIRST_LOAD = 45;
    private const LOADING_MS = 40;
    private const LEAD_IN_MS = 60;
    private const FIRST_KEPT = 10;
    private const LOW_QUEUE = 24;
    private const LOW_QUEUE_LATE_MS = 8;
    private const KEEP_MARGIN_MS = 4;
    private const INITIAL_LOAD_MS = 25;

    private var stage as Stage = STOPPED;
    private var ids as Array<ResourceId> = [];
    private var titleIds as Array<ResourceId> = [];
    private var pictures as Array<WatchUi.BitmapResource or Null> = [];
    private var titles as Array<WatchUi.BitmapResource or Null> = [];
    private var loaded as Number = 0;
    private var titlesLoaded as Number = 0;
    private var keepAt as Number = 0;
    private var startedAt as Number = 0;
    var shown as Number = -1;
    private var loadMs as Number = INITIAL_LOAD_MS;
    private var cover as WatchUi.BitmapResource?;

    function initialize() { View.initialize(); }

    function supported() as Boolean { return true; }

    function filmStarted() as Void {}

    function startFilm() as Boolean {
        ids = PursuitPictures.pictures();
        titleIds = PursuitPictures.titles();
        pictures = new Array<WatchUi.BitmapResource or Null>[ids.size()];
        titles = new Array<WatchUi.BitmapResource or Null>[titleIds.size()];
        loaded = 0;
        titlesLoaded = 0;
        keepAt = 0;
        shown = -1;
        loadMs = INITIAL_LOAD_MS;
        cover = WatchUi.loadResource(Rez.Drawables.Cover) as WatchUi.BitmapResource;
        stage = LOADING;
        WatchUi.requestUpdate();
        return true;
    }

    function delayFilm(ms as Number) as Void { startedAt += ms; }

    function stopFilm() as Void {
        stage = STOPPED;
        ids = [];
        titleIds = [];
        pictures = [];
        titles = [];
        cover = null;
    }

    function onUpdate(dc as Graphics.Dc) as Void {
        if (stage == LOADING) { loadFirst(dc); }
        else if (stage == RUNNING) { showNext(dc); }
        else { dc.clear(); return; }
        WatchUi.requestUpdate();
    }

    // A bitmap decodes at its first draw, so each is drawn here, under the cover.
    private function loadFirst(dc as Graphics.Dc) as Void {
        var until = System.getTimer() + LOADING_MS;
        while (System.getTimer() < until && titlesLoaded < titles.size()) {
            if (loaded < FIRST_LOAD) {
                loadPicture(dc);
            } else {
                var title = WatchUi.loadResource(titleIds[titlesLoaded]) as WatchUi.BitmapResource;
                dc.drawBitmap(0, 0, title);
                titles[titlesLoaded] = title;
                titlesLoaded++;
            }
        }
        dc.drawBitmap(0, 0, cover as WatchUi.BitmapResource);
        var total = FIRST_LOAD + titles.size();
        var c = dc.getWidth() / 2;
        dc.setPenWidth(6);
        dc.setColor(Pit.HOT, Graphics.COLOR_TRANSPARENT);
        dc.drawArc(c, c, c - 5, Graphics.ARC_COUNTER_CLOCKWISE, 225, 226 + 89 * (loaded + titlesLoaded) / total);
        if (titlesLoaded < titles.size()) { return; }
        stage = RUNNING;
        cover = null;
        filmStarted();
        startedAt = System.getTimer() + LEAD_IN_MS;
    }

    private function loadPicture(dc as Graphics.Dc) as Void {
        var picture = WatchUi.loadResource(ids[loaded]) as WatchUi.BitmapResource;
        dc.drawBitmap(0, 0, picture);
        pictures[loaded] = picture;
        loaded++;
    }

    // The watch pushes the screen when onUpdate returns, so loading first and
    // drawing on the deadline spaces the pictures evenly.
    private function showNext(dc as Graphics.Dc) as Void {
        var now = System.getTimer();
        var frame = shown + 1;
        var due = now < startedAt ? 0 : (now - startedAt) * PursuitPictures.FPS / 1000;
        if (due > frame) { frame = due; }
        if (frame >= ids.size()) { dc.clear(); return; }
        for (var i = shown < 0 ? 0 : shown; i < frame; i++) {
            pictures[i] = null;
            var old = i - PursuitPictures.TITLE_FIRST;
            if (old >= 0 && old < titles.size()) { titles[old] = null; }
        }
        shown = frame;
        if (loaded < frame) { loaded = frame; }
        var target = startedAt + frame * 1000 / PursuitPictures.FPS;
        if (loaded == frame) { loadPicture(dc); }
        if (frame < PursuitPictures.SHARP) {
            // The GPU draws these after onUpdate returns, so too many in the long lead-in make the first picture late.
            keepWaiting(dc, frame == 0 ? FIRST_KEPT : FIRST_LOAD - PursuitPictures.SHARP + titles.size(), target - KEEP_MARGIN_MS);
        } else {
            if (keepAt < FIRST_LOAD) { keepAt = FIRST_LOAD; }
            keepWaiting(dc, 1, target);
            loadAhead(dc, frame, target);
        }
        while (System.getTimer() < target) {}
        var picture = pictures[frame] as WatchUi.BitmapResource;
        if (frame < PursuitPictures.SHARP) { dc.drawBitmap(0, 0, picture); }
        else { dc.drawScaledBitmap(0, 0, dc.getWidth(), dc.getHeight(), picture); }
        var t = frame - PursuitPictures.TITLE_FIRST;
        if (t < 0 || t >= titles.size()) { return; }
        dc.drawBitmap(PursuitPictures.TITLE_X, PursuitPictures.TITLE_Y, titles[t] as WatchUi.BitmapResource);
    }

    // The graphics pool evicts the least recently drawn bitmaps, held or not, so
    // pictures just shown outlive preloaded ones still waiting. Drawing a waiting
    // one keeps it: the half-size pictures from FIRST_LOAD, then the titles.
    private function keepWaiting(dc as Graphics.Dc, most as Number, until as Number) as Void {
        var end = FIRST_LOAD + titles.size();
        var kept = 0;
        for (var i = PursuitPictures.SHARP; i < end && kept < most && (kept == 0 || System.getTimer() < until); i++) {
            if (keepAt >= end) { keepAt = shown < PursuitPictures.SHARP ? PursuitPictures.SHARP : FIRST_LOAD; }
            if (keepAt < PursuitPictures.SHARP) { keepAt = PursuitPictures.SHARP; }
            var waiting = keepAt < FIRST_LOAD ? pictures[keepAt] : titles[keepAt - FIRST_LOAD];
            keepAt++;
            if (waiting != null) {
                dc.drawBitmap(0, 0, waiting);
                kept++;
            }
        }
    }

    private function loadAhead(dc as Graphics.Dc, frame as Number, target as Number) as Void {
        var loads = 0;
        while (loaded < ids.size() && loaded - frame <= AHEAD) {
            // There is time for one load a picture, so a skipped one is never made
            // up. With few waiting, a load may run a little past the deadline.
            var late = loads == 0 && loaded - frame <= LOW_QUEUE ? LOW_QUEUE_LATE_MS : 0;
            var began = System.getTimer();
            if (target + late - began < loadMs) {
                if (loads == 0) { loadMs--; }
                return;
            }
            loadPicture(dc);
            loadMs = (loadMs * 3 + System.getTimer() - began + 2) / 4;
            loads++;
        }
    }
}
