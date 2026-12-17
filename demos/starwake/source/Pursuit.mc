import Toybox.Attention;
import Toybox.Graphics;
import Toybox.Lang;
import Toybox.System;
import Toybox.Timer;
import Toybox.WatchUi;

class PursuitView extends PursuitFilm {
    enum Phase { READY, PLAYING, COVERED, LEAVING, LEFT }
    private const DURATION_MS = 16500;
    private const SPEAKER_Y = 350;
    private const SPEAKER_SIZE = 72;
    private const SPEAKER_REACH = 30;
    private const LAST_TOGGLE_MS = 1500;
    private const RELIGHT_MS = 5000;
    private var phase as Phase = READY;
    private var timer as Timer.Timer = new Timer.Timer();
    private var sound as GameSound?;
    private var playedFrom as Number?;
    private var litAt as Number?;
    private var speakerUsed as Boolean = false;
    private var speaker as WatchUi.BitmapResource?;

    function initialize(play as Boolean) {
        PursuitFilm.initialize();
        if (!play) { phase = COVERED; }
    }

    function onShow() as Void {
        if (phase == COVERED) { leave(); return; }
        if (phase != READY) { return; }
        phase = PLAYING;
        var audio = new GameSound();
        if (audio.supported()) {
            sound = audio;
            speaker = WatchUi.loadResource(Rez.Drawables.SoundOff) as WatchUi.BitmapResource;
        }
        try {
            if (startFilm()) { return; }
        } catch (e) {}
        finish();
    }

    function filmStarted() as Void {
        var audio = sound;
        if (audio != null) { audio.intro(0); }
        playedFrom = System.getTimer();
        timer.start(method(:finish), DURATION_MS, false);
    }

    // The loading screen offers the speaker. The film stays clear of it until it's used.
    private function speakerOffered() as Boolean {
        return sound != null && (playedFrom == null || speakerUsed);
    }

    function tap(x as Number, y as Number) as Void {
        var c = System.getDeviceSettings().screenWidth / 2;
        var near = (x - c).abs() < SPEAKER_SIZE / 2 + SPEAKER_REACH && y > SPEAKER_Y - SPEAKER_REACH;
        if (near && speakerOffered()) { toggleSound(); }
        else { finish(); }
    }

    // Starting a clip holds up the watch, so the film waits for the sound.
    function toggleSound() as Void {
        var audio = sound;
        if (phase != PLAYING || audio == null) { return; }
        var next = audio.mode == SILENT ? SCORE_ONLY : SILENT;
        var from = playedFrom;
        speakerUsed = true;
        if (from == null) { audio.select(next); return; }
        var now = System.getTimer();
        var played = now - from;
        if (!audio.ready() || played > DURATION_MS - LAST_TOGGLE_MS) { return; }
        audio.select(next);
        audio.intro(played);
        var held = System.getTimer() - now;
        playedFrom = from + held;
        delayFilm(held);
        timer.stop();
        timer.start(method(:finish), DURATION_MS - played, false);
    }

    function onUpdate(dc as Graphics.Dc) as Void {
        if (phase == PLAYING) {
            keepLit();
            try {
                PursuitFilm.onUpdate(dc);
                var icon = speaker;
                var audio = sound;
                if (icon != null && audio != null && audio.mode == SILENT && speakerOffered()) {
                    dc.drawBitmap((dc.getWidth() - SPEAKER_SIZE) / 2, SPEAKER_Y, icon);
                }
                return;
            } catch (e) { finish(); }
        }
        dc.setColor(Graphics.COLOR_WHITE, Pit.INK);
        dc.clear();
        dc.drawBitmap(Pit.TITLE_X, Pit.TITLE_Y, WatchUi.loadResource(Rez.Drawables.Wordmark) as WatchUi.BitmapResource);
    }

    private function keepLit() as Void {
        var now = System.getTimer();
        var lit = litAt;
        if (lit != null && now - lit < RELIGHT_MS) { return; }
        litAt = now;
        try { Attention.backlight(true); } catch (e) {}
    }

    private function stopPlayback() as Void {
        timer.stop();
        var audio = sound;
        if (audio != null) {
            if (playedFrom != null) { audio.quiet(); }
            sound = null;
        }
        speaker = null;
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

class PursuitControls extends TouchControls {
    private var view as PursuitView;

    function initialize(v as PursuitView) {
        TouchControls.initialize();
        view = v;
    }

    function press(x as Number, y as Number) as Void { view.tap(x, y); }

    function onKey(event as WatchUi.KeyEvent) as Boolean {
        var key = event.getKey();
        if (key == WatchUi.KEY_ENTER) { view.finish(); }
        else if (key == WatchUi.KEY_UP) { view.toggleSound(); }
        else { return false; }
        return true;
    }

    function onBack() as Boolean { view.finish(); return true; }
}
