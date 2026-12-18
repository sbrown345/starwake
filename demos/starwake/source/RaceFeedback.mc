import Toybox.Application;
import Toybox.Attention;
import Toybox.Graphics;
import Toybox.Lang;

const FEEDBACK_TOP = 80;
const FEEDBACK_ROW = 53;
const FEEDBACK_ROWS = 6;
const FEEDBACK_BUTTON = 319;
enum Vibration { VIBE_OFF, VIBE_HITS, VIBE_ALL }

class RaceFeedback {
    var row as Number = -1;
    var flashes as Boolean = false;
    var wrist as Boolean = false;
    var vibration as Vibration = VIBE_HITS;
    var flashUntil as Number = 0;
    private var nextPulse as Number = 0;
    private var tap as Array<Attention.VibeProfile> = [];
    private var contact as Array<Attention.VibeProfile> = [];
    private var crash as Array<Attention.VibeProfile> = [];
    private var recover as Array<Attention.VibeProfile> = [];
    private var edge as Graphics.BufferedBitmap = texture(Rez.Drawables.Impact);
    private var xf as Graphics.AffineTransform = new Graphics.AffineTransform();
    private var ink as {:transform as Graphics.AffineTransform, :filterMode as Graphics.FilterMode, :tintColor as Number};

    function initialize() {
        ink = {:transform => xf, :filterMode => Graphics.FILTER_MODE_BILINEAR, :tintColor => 0xffffff};
        if (Attention has :vibrate) {
            tap = [new Attention.VibeProfile(32, 38)];
            contact = [new Attention.VibeProfile(45, 52)];
            crash = [new Attention.VibeProfile(85, 105)];
            recover = [tap[0], new Attention.VibeProfile(0, 64), new Attention.VibeProfile(46, 42)];
        }
        try {
            var mode = Application.Storage.getValue("vibration");
            if (mode instanceof Number && mode >= VIBE_OFF && mode <= VIBE_ALL) { vibration = mode as Vibration; }
            var glow = Application.Storage.getValue("flashes");
            if (glow instanceof Boolean) { flashes = glow; }
            var wheel = Application.Storage.getValue("wrist");
            if (wheel instanceof Boolean) { wrist = wheel; }
        } catch (e) {}
    }

    function select(sound as GameSound) as Void {
        if (row == 0) { sound.select(sound.mode == SCORE_ONLY ? SILENT : SCORE_ONLY); }
        else if (row == 1) { sound.select(sound.mode == FX_ONLY ? SILENT : FX_ONLY); }
        else if (row == 2) {
            vibration = ((vibration + 2) % 3) as Vibration;
            try { Application.Storage.setValue("vibration", vibration); } catch (e) {}
        } else if (row == 3) {
            flashes = !flashes;
            flashUntil = 0;
            try { Application.Storage.setValue("flashes", flashes); } catch (e) {}
        } else if (row == 4) {
            wrist = !wrist;
            try { Application.Storage.setValue("wrist", wrist); } catch (e) {}
        } else { row = -1; }
    }

    function signal(r as Race, now as Number) as Void {
        var event = r.event;
        var hit = event == IMPACT || event == KNOCKOUT || event == STRIKE;
        var repair = event == REPAIR;
        if (!hit && !repair && event != TURBO && event != SLIPSTREAM && event != REGRIP) { return; }
        if (flashes && now >= flashUntil + 260) {
            ink[:tintColor] = hit ? 0xff355d : (repair ? 0x55ffae : 0x52dbff);
            flashUntil = now + 165;
        }
        if (vibration == VIBE_OFF || now < nextPulse || !(Attention has :vibrate)) { return; }
        if (vibration == VIBE_HITS && (!hit || (event == IMPACT && r.hitRival < 0))) { return; }
        nextPulse = now + 260;
        var hard = event == KNOCKOUT || (hit && r.hitRival >= 0 && r.hardHit);
        try { Attention.vibrate(repair ? recover : hard ? crash : hit ? contact : tap); }
        catch (e) {}
    }

    function draw(dc as Graphics.Dc, now as Number) as Void {
        var scale = 233.0/16 + (now + 165 - flashUntil)*0.017;
        var origin = 233 - 16*scale;
        xf.setMatrix([scale, 0.0, origin, 0.0, scale, origin]);
        dc.drawBitmap2(0, 0, edge, ink);
    }
}
