import Toybox.Application;
import Toybox.Graphics;
import Toybox.Lang;
import Toybox.System;
import Toybox.WatchUi;

class PursuitFilm extends WatchUi.View {
    private const BANK_SIZE = 32;
    private var startedAt as Number?;
    private var shown as Number = -1;
    private var picture as WatchUi.BitmapResource?;

    function initialize() {
        View.initialize();
    }

    function supported() as Boolean { return true; }

    function filmStarted() as Void {}

    function startFilm() as Boolean {
        filmStarted();
        startedAt = System.getTimer();
        WatchUi.requestUpdate();
        return true;
    }

    function onUpdate(dc as Graphics.Dc) as Void {
        var start = startedAt;
        if (start == null) { dc.clear(); return; }
        var index = (System.getTimer() - start) * PursuitFrames.COUNT / PursuitFrames.DURATION_MS;
        if (index >= PursuitFrames.COUNT) { index = PursuitFrames.COUNT - 1; }
        if (index != shown) {
            var id = PursuitFrames.BANK[index / BANK_SIZE][index % BANK_SIZE];
            picture = null;
            picture = Application.loadResource(id) as WatchUi.BitmapResource;
            shown = index;
        }
        dc.drawBitmap(0, 0, picture as WatchUi.BitmapResource);
        WatchUi.requestUpdate();
    }

    function delayFilm(ms as Number) as Void {
        var start = startedAt;
        if (start != null) { startedAt = start + ms; }
    }

    function stopFilm() as Void {
        startedAt = null;
        picture = null;
        shown = -1;
    }
}
