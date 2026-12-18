import Toybox.Graphics;
import Toybox.Lang;
import Toybox.Timer;
import Toybox.WatchUi;

class PursuitView extends PursuitFilm {
    enum Phase { READY, PLAYING, COVERED, LEAVING, LEFT }
    private const DURATION_MS = 16500;
    private var phase as Phase = READY;
    private var timer as Timer.Timer = new Timer.Timer();
    private var sound as GameSound?;

    function initialize(play as Boolean) {
        PursuitFilm.initialize();
        if (!play) { phase = COVERED; }
    }

    function onShow() as Void {
        if (phase == COVERED) { leave(); return; }
        if (phase != READY) { return; }
        phase = PLAYING;
        try {
            var audio = new GameSound();
            sound = audio;
            audio.intro();
            if (startFilm()) {
                timer.start(method(:finish), DURATION_MS, false);
                return;
            }
        } catch (e) {}
        finish();
    }

    function onUpdate(dc as Graphics.Dc) as Void {
        if (phase == PLAYING) {
            try { PursuitFilm.onUpdate(dc); return; }
            catch (e) { finish(); }
        }
        dc.setColor(Graphics.COLOR_WHITE, Pit.INK);
        dc.clear();
        dc.drawBitmap(Pit.TITLE_X, Pit.TITLE_Y, WatchUi.loadResource(Rez.Drawables.Wordmark) as WatchUi.BitmapResource);
    }

    private function stopPlayback() as Void {
        timer.stop();
        var audio = sound;
        if (audio != null) {
            audio.quiet();
            sound = null;
        }
        stopFilm();
    }

    function onHide() as Void {
        if (phase == LEFT) { return; }
        phase = COVERED;
        stopPlayback();
    }

    function finish() as Void {
        if (phase == PLAYING) { leave(); }
    }

    private function leave() as Void {
        phase = LEAVING;
        stopPlayback();
        WatchUi.requestUpdate();
        timer.start(method(:openGarage), 50, false);
    }

    function openGarage() as Void {
        if (phase != LEAVING) { return; }
        phase = LEFT;
        var view = new RaceView();
        WatchUi.switchToView(view, new RaceControls(view), WatchUi.SLIDE_IMMEDIATE);
    }
}

class PursuitControls extends WatchUi.BehaviorDelegate {
    private var view as PursuitView;

    function initialize(v as PursuitView) {
        BehaviorDelegate.initialize();
        view = v;
    }

    function onSelect() as Boolean { view.finish(); return true; }
    function onTap(event as WatchUi.ClickEvent) as Boolean { return onSelect(); }
    function onBack() as Boolean { return onSelect(); }
}
