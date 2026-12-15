import Toybox.Application;
import Toybox.Attention;
import Toybox.Audio;
import Toybox.Graphics;
import Toybox.Lang;
import Toybox.System;
import Toybox.Timer;
import Toybox.WatchUi;

class FilmLabApp extends Application.AppBase {
    function initialize() {
        AppBase.initialize();
    }

    function getInitialView() as [WatchUi.Views] or [WatchUi.Views, WatchUi.InputDelegates] {
        var view = new LabView();
        return [view, new LabControls(view)];
    }
}

class Pass {
    var shown as Number = 0;
    var skipped as Number = 0;
    var misses as Number = 0;
    var firstMs as Number = 0;
    var lastMs as Number = 0;
    var gaps as Array<Number> = [];
    var decodes as Array<Number> = [];
    var fills as Array<Number> = [];
    var slots as Number = 0;
    var updates as Number = 0;
    var ranMs as Number = 0;
    var note as String = "";

    function fps() as Float {
        if (shown < 2 || lastMs <= firstMs) { return 0.0; }
        return (shown - 1) * 1000.0 / (lastMs - firstMs);
    }

    function recentFps() as Float {
        var n = gaps.size();
        if (n == 0) { return 0.0; }
        var from = n > 8 ? n - 8 : 0;
        var sum = 0;
        for (var i = from; i < n; i++) { sum += gaps[i]; }
        return sum > 0 ? (n - from) * 1000.0 / sum : 0.0;
    }
}

function pick(values as Array<Number>, fraction as Float) as Number {
    var n = values.size();
    if (n == 0) { return 0; }
    var top = largest(values);
    var counts = new Array<Number>[top + 1];
    for (var i = 0; i <= top; i++) { counts[i] = 0; }
    for (var i = 0; i < n; i++) {
        var x = values[i] < 0 ? 0 : values[i];
        counts[x] = counts[x] + 1;
    }
    var rank = (fraction * (n - 1) + 0.5).toNumber();
    var seen = 0;
    for (var x = 0; x <= top; x++) {
        seen += counts[x];
        if (seen > rank) { return x; }
    }
    return top;
}

function largest(values as Array<Number>) as Number {
    var m = 0;
    for (var i = 0; i < values.size(); i++) { if (values[i] > m) { m = values[i]; } }
    return m;
}

class LabAnimation extends WatchUi.AnimationDelegate {
    private var view as LabView;

    function initialize(v as LabView) {
        AnimationDelegate.initialize();
        view = v;
    }

    function onAnimationEvent(event as WatchUi.AnimationEvent, options as Dictionary) as Void {
        if (event == WatchUi.ANIMATION_EVENT_COMPLETE) { view.motionDone(""); }
        else if (event == WatchUi.ANIMATION_EVENT_CANCELED) { view.motionDone("cancelled"); }
    }
}

class LabView extends WatchUi.View {
    enum Phase { CARD, CACHING, PLAYING, RESULT, SUMMARY }
    private const CARD_MS = 1500;
    private const RESULT_MS = 2200;
    private const ROWS = 5;

    private var phase as Phase = CARD;
    private var index as Number = 0;
    private var music as Boolean = true;
    private var litAt as Number = -10000;
    private var page as Number = 0;
    private var timer as Timer.Timer = new Timer.Timer();
    private var width as Number;
    private var v as Dictionary = {};
    private var pass as Pass = new Pass();
    private var fpsSilent as Array<Float or Null>;
    private var fpsMusic as Array<Float or Null>;
    private var worst as Array<Number or Null>;

    private var ids as Array<ResourceId> = [];
    private var startedAt as Number = 0;
    private var shownFrame as Number = -1;
    private var picture as WatchUi.BitmapResource?;
    private var held as Array<WatchUi.BitmapResource> = [];
    private var probe as Array<Graphics.BufferedBitmap> = [];
    private var pictureId as Number = -1;
    private var layer as WatchUi.AnimationLayer?;
    private var slots as Array<Graphics.BufferedBitmap> = [];
    private var slotFrame as Array<Number> = [];
    private var nextLoad as Number = 0;
    private var top as Number = 0;
    private var film as Film?;
    private var cap as Cap?;
    private var shown as Number = 0;
    private var whole as {:transform as Graphics.AffineTransform, :filterMode as Graphics.FilterMode} or Null;

    function initialize() {
        View.initialize();
        width = System.getDeviceSettings().screenWidth;
        fpsSilent = new Array<Float or Null>[Lab.COUNT];
        fpsMusic = new Array<Float or Null>[Lab.COUNT];
        worst = new Array<Number or Null>[Lab.COUNT];
    }

    function onShow() as Void {
        System.println("#F start clip=" + Lab.CLIP_START_MS + "+" + Lab.CLIP_MS + " variants=" + Lab.COUNT);
        card();
    }

    function onHide() as Void {
        System.println("#F hidden i=" + index + " sound=" + (music ? 1 : 0));
        timer.stop();
        release();
    }

    private function keepLit() as Void {
        var now = System.getTimer();
        if (now - litAt < 5000 || !(Attention has :backlight)) { return; }
        litAt = now;
        try { Attention.backlight(true); } catch (e) {}
    }

    private function card() as Void {
        keepLit();
        v = Lab.variant(index);
        pass = new Pass();
        phase = CARD;
        timer.start(method(:afterCard), CARD_MS, false);
        WatchUi.requestUpdate();
    }

    function afterCard() as Void {
        if (phase != CARD) { return; }
        if (num(:kind) == 4) {
            var f = new Film(v, width, pass);
            film = f;
            if (f.preloadTotal() > 0) {
                phase = CACHING;
                WatchUi.requestUpdate();
            } else {
                begin();
            }
        } else if (num(:kind) == 3) {
            cap = new Cap(v, pass);
            phase = CACHING;
            WatchUi.requestUpdate();
        } else if (num(:kind) == 2) {
            probe = [];
            phase = CACHING;
            WatchUi.requestUpdate();
        } else if (num(:kind) == 1 && (num(:cache) > 0 || v[:hold] == true)) {
            prepareFrames();
            phase = CACHING;
            WatchUi.requestUpdate();
        } else {
            begin();
        }
    }

    private function num(key as Symbol) as Number {
        var x = v[key];
        return x instanceof Number ? x : 0;
    }

    private function text(key as Symbol) as String {
        var x = v[key];
        return x instanceof String ? x : "";
    }

    private function bandHeight() as Number {
        return num(:tall) > 0 ? num(:tall) : num(:side);
    }

    private function prepareFrames() as Void {
        ids = Lab.frames(num(:set));
        var side = num(:side);
        var scale = width.toFloat() / side;
        shown = (bandHeight() * scale + 0.5).toNumber();
        top = (width - shown) / 2;
        var xf = new Graphics.AffineTransform();
        xf.scale(scale, scale);
        var filter = v[:smooth] == true ? Graphics.FILTER_MODE_BILINEAR : Graphics.FILTER_MODE_POINT;
        whole = {:transform => xf, :filterMode => filter};
        var k = num(:cache);
        slots = [];
        slotFrame = [];
        try {
            for (var i = 0; i < k; i++) {
                slots.add(Graphics.createBufferedBitmap({:width => side, :height => bandHeight(), :colorDepth => 16}).get() as Graphics.BufferedBitmap);
                slotFrame.add(-1);
            }
        } catch (e) {
            pass.note = "pool full at " + slots.size();
        }
        pass.slots = slots.size();
        nextLoad = 0;
    }

    private function begin() as Void {
        phase = PLAYING;
        if (music) { startMusic(num(:kind) == 4 ? num(:start) : Lab.CLIP_START_MS); }
        startedAt = System.getTimer();
        var f = film;
        if (f != null) {
            f.begin(startedAt);
            WatchUi.requestUpdate();
            return;
        }
        if (num(:kind) == 0) {
            playMotion();
            return;
        }
        if (ids.size() == 0) { prepareFrames(); }
        shownFrame = -1;
        WatchUi.requestUpdate();
    }

    private function playMotion() as Void {
        if (!(WatchUi has :AnimationLayer)) {
            motionDone("no AnimationLayer");
            return;
        }
        var side = num(:side);
        var offset = (width - side) / 2;
        try {
            var film = new WatchUi.AnimationLayer(v[:anim] as ResourceId, {:locX => offset, :locY => offset});
            addLayer(film);
            layer = film;
            timer.start(method(:motionTimeout), num(:count) * 1000 / num(:fps) + 4000, false);
            startedAt = System.getTimer();
            if (!film.play({:delegate => new LabAnimation(self)})) { motionDone("play refused"); }
        } catch (e) {
            motionDone("play failed");
        }
    }

    function motionTimeout() as Void { motionDone("timeout"); }

    function motionDone(note as String) as Void {
        if (phase != PLAYING || num(:kind) != 0) { return; }
        timer.stop();
        pass.ranMs = System.getTimer() - startedAt;
        pass.note = note;
        finish();
    }

    private function startMusic(offsetMs as Number) as Void {
        if (!((Toybox has :Audio) && (Audio has :Output))) { return; }
        try {
            var clip = Application.loadResource(Rez.Audios.PursuitMusic) as Audio.AudioResource;
            Audio.Output.play(clip, offsetMs);
        } catch (e) {}
    }

    private function stopMusic() as Void {
        if (!music || !((Toybox has :Audio) && (Audio has :Output))) { return; }
        try { Audio.Output.stop(); } catch (e) {}
    }

    private function release() as Void {
        stopMusic();
        var anim = layer;
        if (anim != null) {
            layer = null;
            anim.stop();
            removeLayer(anim);
        }
        picture = null;
        pictureId = -1;
        slots = [];
        slotFrame = [];
        held = [];
        probe = [];
        ids = [];
        film = null;
        cap = null;
    }

    private function finish() as Void {
        var frames = num(:count);
        var kind = num(:kind);
        if (kind == 1 || kind == 4) { pass.ranMs = System.getTimer() - startedAt; }
        var f = film;
        var c = cap;
        var extra = f != null ? f.report() : c != null ? c.report() : "";
        release();
        var fps = num(:kind) == 0
            ? (pass.ranMs > 0 && pass.note.length() == 0 ? frames * 1000.0 / pass.ranMs : 0.0)
            : pass.fps();
        if (music) { fpsMusic[index] = fps; } else { fpsSilent[index] = fps; }
        if (kind == 1 || kind == 4) { worst[index] = largest(pass.gaps); }
        System.println("#F i=" + index + " name=" + text(:name) + " sound=" + (music ? 1 : 0)
            + " frames=" + frames + " fpsTarget=" + num(:fps) + " shown=" + pass.shown + " fps=" + fps.format("%.2f")
            + " ran=" + pass.ranMs + " gapMed=" + pick(pass.gaps, 0.5) + " gap90=" + pick(pass.gaps, 0.9)
            + " gapMax=" + largest(pass.gaps) + " decMed=" + pick(pass.decodes, 0.5) + " decMax=" + largest(pass.decodes)
            + " miss=" + pass.misses + " slots=" + pass.slots + " fillMed=" + pick(pass.fills, 0.5) + " upd=" + pass.updates + extra + (pass.note.length() > 0 ? " note=" + pass.note : ""));
        phase = RESULT;
        timer.start(method(:afterResult), RESULT_MS, false);
        WatchUi.requestUpdate();
    }

    function afterResult() as Void {
        if (phase != RESULT) { return; }
        index++;
        if (index >= Lab.COUNT) {
            index = 0;
            if (!music) {
                phase = SUMMARY;
                page = 0;
                System.println("#F done");
                WatchUi.requestUpdate();
                return;
            }
            music = false;
        }
        card();
    }

    function skip(step as Number) as Void {
        if (phase == SUMMARY) {
            var pages = (Lab.COUNT + ROWS - 1) / ROWS;
            page = (page + step + pages) % pages;
            WatchUi.requestUpdate();
            return;
        }
        timer.stop();
        if (phase == PLAYING) { System.println("#F i=" + index + " skipped"); }
        release();
        index = (index + step + Lab.COUNT) % Lab.COUNT;
        card();
    }

    function select() as Void {
        if (phase == SUMMARY) {
            index = 0;
            music = true;
            card();
        }
    }

    function toggleSound() as Void {
        music = !music;
        WatchUi.requestUpdate();
    }

    function back() as Boolean {
        if (phase == SUMMARY) { return false; }
        timer.stop();
        release();
        phase = SUMMARY;
        page = 0;
        WatchUi.requestUpdate();
        return true;
    }

    function onUpdate(dc as Graphics.Dc) as Void {
        keepLit();
        if (phase == PLAYING) {
            pass.updates++;
            var f = film;
            if (f != null) {
                if (f.step(dc)) {
                    WatchUi.requestUpdate();
                    return;
                }
                finish();
            } else if (num(:kind) == 1) {
                if (playFrame(dc)) { return; }
            } else {
                dc.setColor(Graphics.COLOR_BLACK, Graphics.COLOR_BLACK);
                dc.clear();
                return;
            }
        }
        dc.setColor(Graphics.COLOR_WHITE, Graphics.COLOR_BLACK);
        dc.clear();
        if (phase == CARD) { drawCard(dc); }
        else if (phase == CACHING) { cacheStep(dc); }
        else if (phase == RESULT) { drawResult(dc); }
        else { drawSummary(dc); }
    }

    private function header(dc as Graphics.Dc) as Void {
        var c = width / 2;
        dc.setColor(0x7fd4ff, Graphics.COLOR_TRANSPARENT);
        dc.drawText(c, 52, Graphics.FONT_XTINY, (index + 1) + " / " + Lab.COUNT + (music ? "  MUSIC" : "  SILENT"), Graphics.TEXT_JUSTIFY_CENTER);
        dc.setColor(Graphics.COLOR_WHITE, Graphics.COLOR_TRANSPARENT);
        dc.drawText(c, 100, Graphics.FONT_MEDIUM, text(:name), Graphics.TEXT_JUSTIFY_CENTER);
    }

    private function drawCard(dc as Graphics.Dc) as Void {
        header(dc);
        dc.setColor(0xc8c8c8, Graphics.COLOR_TRANSPARENT);
        dc.drawText(width / 2, 170, Graphics.FONT_XTINY, wrap(text(:detail)), Graphics.TEXT_JUSTIFY_CENTER);
        dc.setColor(0x8a8a8a, Graphics.COLOR_TRANSPARENT);
        dc.drawText(width / 2, 300, Graphics.FONT_XTINY, "UP/DOWN skip", Graphics.TEXT_JUSTIFY_CENTER);
        dc.drawText(width / 2, 332, Graphics.FONT_XTINY, "MENU sound, BACK results", Graphics.TEXT_JUSTIFY_CENTER);
    }

    private function wrap(s as String) as String {
        var comma = s.find(", ");
        if (comma == null) { return s; }
        var head = s.substring(0, comma) as String;
        var tail = s.substring(comma + 2, s.length()) as String;
        return head + "\n" + wrap(tail);
    }

    private function cacheStep(dc as Graphics.Dc) as Void {
        var f = film;
        var c = cap;
        if (f != null) {
            var done = f.preloadStep(dc);
            progress(dc, "Preloading", f.preloaded(), f.preloadTotal());
            if (done) { begin(); } else { WatchUi.requestUpdate(); }
            return;
        }
        if (c != null) {
            var going = c.step(dc);
            dc.setColor(Graphics.COLOR_WHITE, Graphics.COLOR_BLACK);
            dc.clear();
            if (going) {
                header(dc);
                dc.setColor(0xc8c8c8, Graphics.COLOR_TRANSPARENT);
                dc.drawText(width / 2, 190, Graphics.FONT_SMALL, c.status(), Graphics.TEXT_JUSTIFY_CENTER);
                WatchUi.requestUpdate();
            } else {
                finish();
                drawResult(dc);
            }
            return;
        }
        if (num(:kind) == 2) {
            probeStep(dc);
            return;
        }
        var hold = v[:hold] == true;
        var k = hold ? num(:count) : slots.size();
        var target = k < num(:count) ? k : num(:count);
        if (nextLoad < target) {
            var t = System.getTimer();
            if (hold) {
                var res = WatchUi.loadResource(ids[nextLoad]) as WatchUi.BitmapResource;
                dc.drawBitmap(0, 0, res);
                held.add(res);
            } else {
                decodeInto(nextLoad);
            }
            pass.fills.add(System.getTimer() - t);
            nextLoad++;
            dc.setColor(Graphics.COLOR_WHITE, Graphics.COLOR_BLACK);
            dc.clear();
        }
        header(dc);
        dc.setColor(0xc8c8c8, Graphics.COLOR_TRANSPARENT);
        dc.drawText(width / 2, 190, Graphics.FONT_SMALL, "Caching " + nextLoad + " / " + target, Graphics.TEXT_JUSTIFY_CENTER);
        var bar = width - 160;
        dc.setColor(0x333333, Graphics.COLOR_TRANSPARENT);
        dc.fillRectangle(80, 260, bar, 10);
        dc.setColor(0xffb000, Graphics.COLOR_TRANSPARENT);
        dc.fillRectangle(80, 260, bar * nextLoad / (target > 0 ? target : 1), 10);
        if (nextLoad >= target) {
            begin();
        } else {
            WatchUi.requestUpdate();
        }
    }

    private function progress(dc as Graphics.Dc, label as String, done as Number, total as Number) as Void {
        dc.setColor(Graphics.COLOR_WHITE, Graphics.COLOR_BLACK);
        dc.clear();
        header(dc);
        dc.setColor(0xc8c8c8, Graphics.COLOR_TRANSPARENT);
        dc.drawText(width / 2, 190, Graphics.FONT_SMALL, label + " " + done + " / " + total, Graphics.TEXT_JUSTIFY_CENTER);
        var bar = width - 160;
        dc.setColor(0x333333, Graphics.COLOR_TRANSPARENT);
        dc.fillRectangle(80, 260, bar, 10);
        dc.setColor(0xffb000, Graphics.COLOR_TRANSPARENT);
        dc.fillRectangle(80, 260, bar * done / (total > 0 ? total : 1), 10);
    }

    private function probeStep(dc as Graphics.Dc) as Void {
        var full = false;
        try {
            for (var i = 0; i < 4 && probe.size() < 400; i++) {
                var buffer = Graphics.createBufferedBitmap({:width => 233, :height => 233, :colorDepth => 16}).get();
                if (buffer == null) { full = true; break; }
                probe.add(buffer as Graphics.BufferedBitmap);
            }
        } catch (e) {
            full = true;
        }
        var n = probe.size();
        header(dc);
        dc.setColor(0xc8c8c8, Graphics.COLOR_TRANSPARENT);
        dc.drawText(width / 2, 190, Graphics.FONT_SMALL, n + " buffers, " + (n * 233 * 233 * 2 / 1048576) + " MB", Graphics.TEXT_JUSTIFY_CENTER);
        if (full || n >= 400) {
            pass.slots = n;
            pass.note = full ? "pool full" : "probe limit";
            probe = [];
            finish();
        } else {
            WatchUi.requestUpdate();
        }
    }

    private function decodeInto(frame as Number) as Void {
        var slot = frame % slots.size();
        var res = WatchUi.loadResource(ids[frame]) as WatchUi.BitmapResource;
        slots[slot].getDc().drawBitmap(0, 0, res);
        slotFrame[slot] = frame;
    }

    private function playFrame(dc as Graphics.Dc) as Boolean {
        var now = System.getTimer();
        var fps = num(:fps);
        var count = num(:count);
        var due = (now - startedAt) * fps / 1000;
        if (due >= count) {
            finish();
            return false;
        }
        var cached = slots.size() > 0;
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
            if (cached) {
                if (slotFrame[due % slots.size()] != due) {
                    var t = System.getTimer();
                    decodeInto(due);
                    pass.decodes.add(System.getTimer() - t);
                    pass.misses++;
                }
                if (nextLoad <= due) { nextLoad = due + 1; }
                drawBuffer(dc, due);
            } else {
                var t = System.getTimer();
                drawResource(dc, due);
                pass.decodes.add(System.getTimer() - t);
            }
        } else if (cached) {
            drawBuffer(dc, due);
        } else {
            drawResource(dc, due);
        }
        if (cached && v[:refill] == true && nextLoad < count && nextLoad - due < slots.size()) {
            var t = System.getTimer();
            decodeInto(nextLoad);
            pass.decodes.add(System.getTimer() - t);
            nextLoad++;
        }
        dc.setColor(Graphics.COLOR_WHITE, Graphics.COLOR_TRANSPARENT);
        dc.drawText(width / 2, 18, Graphics.FONT_XTINY, pass.recentFps().format("%.0f"), Graphics.TEXT_JUSTIFY_CENTER);
        WatchUi.requestUpdate();
        return true;
    }

    private function drawBuffer(dc as Graphics.Dc, frame as Number) as Void {
        bars(dc);
        var buffer = slots[frame % slots.size()];
        if (v[:smooth] == true) { dc.drawBitmap2(0, top, buffer, whole); }
        else { dc.drawScaledBitmap(0, top, width, shown, buffer); }
    }

    private function bars(dc as Graphics.Dc) as Void {
        if (top <= 0) { return; }
        dc.setColor(Graphics.COLOR_BLACK, Graphics.COLOR_BLACK);
        dc.fillRectangle(0, 0, width, top);
        dc.fillRectangle(0, top + shown, width, width - top - shown);
    }

    private function drawResource(dc as Graphics.Dc, frame as Number) as Void {
        if (frame != pictureId) {
            picture = null;
            picture = frame < held.size() ? held[frame] : WatchUi.loadResource(ids[frame]) as WatchUi.BitmapResource;
            pictureId = frame;
        }
        var bitmap = picture as WatchUi.BitmapResource;
        bars(dc);
        if (num(:side) == width) {
            dc.drawBitmap(0, top, bitmap);
        } else if (v[:smooth] == true) {
            dc.drawBitmap2(0, top, bitmap, whole);
        } else {
            dc.drawScaledBitmap(0, top, width, shown, bitmap);
        }
    }

    private function drawResult(dc as Graphics.Dc) as Void {
        header(dc);
        var c = width / 2;
        var fps = music ? fpsMusic[index] : fpsSilent[index];
        var big = fps == null ? "-" : (fps as Float).format("%.1f") + " fps";
        dc.setColor(0xffb000, Graphics.COLOR_TRANSPARENT);
        dc.drawText(c, 170, Graphics.FONT_LARGE, big, Graphics.TEXT_JUSTIFY_CENTER);
        dc.setColor(0xc8c8c8, Graphics.COLOR_TRANSPARENT);
        var lines;
        if (num(:kind) == 2) {
            lines = pass.slots + " buffers of 233x233 16-bit\n" + pass.note;
        } else if (num(:kind) == 3) {
            lines = pass.slots + " frames stayed loaded\nload " + pick(pass.fills, 0.5) + " ms each\n" + pass.note;
        } else if (num(:kind) == 0) {
            lines = "ran " + pass.ranMs + " ms for " + (num(:count) * 1000 / num(:fps)) + " ms\n"
                + "frames dropped: not visible to apps" + (pass.note.length() > 0 ? "\n" + pass.note : "");
        } else {
            lines = "shown " + pass.shown + " of " + num(:count) + " frames\n"
                + "gap " + pick(pass.gaps, 0.5) + " ms, 90% " + pick(pass.gaps, 0.9) + ", worst " + largest(pass.gaps) + "\n"
                + "decode " + pick(pass.decodes, 0.5) + " ms, worst " + largest(pass.decodes)
                + (pass.slots > 0 ? "\ncached " + pass.slots + ", misses " + pass.misses : "");
        }
        dc.drawText(c, 250, Graphics.FONT_XTINY, lines, Graphics.TEXT_JUSTIFY_CENTER);
    }

    private function drawSummary(dc as Graphics.Dc) as Void {
        var c = width / 2;
        var pages = (Lab.COUNT + ROWS - 1) / ROWS;
        dc.setColor(0x7fd4ff, Graphics.COLOR_TRANSPARENT);
        dc.drawText(c, 50, Graphics.FONT_XTINY, "fps silent / music  " + (page + 1) + "/" + pages, Graphics.TEXT_JUSTIFY_CENTER);
        for (var r = 0; r < ROWS; r++) {
            var i = page * ROWS + r;
            if (i >= Lab.COUNT) { break; }
            var y = 90 + r * 50;
            dc.setColor(Graphics.COLOR_WHITE, Graphics.COLOR_TRANSPARENT);
            dc.drawText(70, y, Graphics.FONT_XTINY, (Lab.variant(i)[:name] as String), Graphics.TEXT_JUSTIFY_LEFT);
            dc.setColor(0xffb000, Graphics.COLOR_TRANSPARENT);
            dc.drawText(width - 70, y, Graphics.FONT_XTINY, rate(fpsSilent[i]) + " / " + rate(fpsMusic[i]), Graphics.TEXT_JUSTIFY_RIGHT);
        }
        dc.setColor(0xc8c8c8, Graphics.COLOR_TRANSPARENT);
        dc.drawText(c, 372, Graphics.FONT_XTINY, "START again, BACK exit", Graphics.TEXT_JUSTIFY_CENTER);
    }

    private function rate(x as Float or Null) as String {
        return x == null ? "-" : (x as Float).format("%.1f");
    }
}

class LabControls extends WatchUi.BehaviorDelegate {
    private var view as LabView;

    function initialize(v as LabView) {
        BehaviorDelegate.initialize();
        view = v;
    }

    function onNextPage() as Boolean { view.skip(1); return true; }
    function onPreviousPage() as Boolean { view.skip(-1); return true; }
    function onSelect() as Boolean { return true; }

    function onKey(event as WatchUi.KeyEvent) as Boolean {
        if (event.getKey() == WatchUi.KEY_ENTER) {
            view.select();
            return true;
        }
        return false;
    }
    function onMenu() as Boolean { view.toggleSound(); return true; }
    function onBack() as Boolean { return view.back(); }

    function onTap(event as WatchUi.ClickEvent) as Boolean {
        return true;
    }
}
