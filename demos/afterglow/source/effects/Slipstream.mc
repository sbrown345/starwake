import Toybox.Application;
import Toybox.Graphics;
import Toybox.Lang;
import Toybox.Math;
import Toybox.WatchUi;

class Slipstream extends Scene {
    private var sky as Graphics.BufferedBitmap;
    private var skies as Array<Array<Number>> = [];
    private var skyPhase as Number = -1;
    private var gate as Graphics.BufferedBitmap;
    private var farGate as Graphics.BufferedBitmap;
    private var ship as Graphics.BufferedBitmap;
    private var flame as Graphics.BufferedBitmap;
    private var matrix as Graphics.AffineTransform = new Graphics.AffineTransform();
    private var options as {:transform as Graphics.AffineTransform, :filterMode as Graphics.FilterMode};
    private var gateOptions as {:transform as Graphics.AffineTransform, :filterMode as Graphics.FilterMode, :tintColor as Number};
    private var last as Number = -1;
    private var travel as Float = 0.0;
    private var bank as Float = 0.0;
    private var altitude as Float = 0.0;

    function initialize() {
        Scene.initialize();
        var source = Application.loadResource(Rez.Drawables.VoidSky) as WatchUi.BitmapResource;
        sky = Graphics.createBufferedBitmap({:width => source.getWidth(), :height => source.getHeight(), :palette => SKY_INDEX}).get() as Graphics.BufferedBitmap;
        sky.getDc().drawBitmap(0, 0, source);
        for (var cut = 0; cut < 64; cut += 8) {
            skies.add(SKY_RAMP.slice(cut, 64).addAll(SKY_RAMP.slice(0, cut)) as Array<Number>);
        }
        gate = texture(Rez.Drawables.Gate);
        farGate = texture(Rez.Drawables.FarGate);
        ship = texture(Rez.Drawables.Skimmer);
        flame = texture(Rez.Drawables.Flare);
        options = {:transform => matrix, :filterMode => Graphics.FILTER_MODE_BILINEAR};
        gateOptions = {:transform => matrix, :filterMode => Graphics.FILTER_MODE_BILINEAR, :tintColor => 0xffffff};
    }

    function draw(dc as Graphics.Dc, time as Number) as Void {
        var age = time - fired;
        var boost = age < 1700 ? 1 - age / 1700.0 : 0.0;
        var dt = time - last;
        if (last < 0 || dt > 100) { dt = 22; }
        last = time;
        advance(dt, boost);
        var t = time * 0.001;
        var steer = targetX == 233 ? (strikes % 2 == 1 ? 1.0 : -1.0) : (targetX - 233) / 233.0;
        bank += (0.55 * Math.sin(t * 1.72).toFloat() + boost * steer - bank) * dt * 0.009;
        altitude += ((targetY - 233) * 0.38 * boost - altitude) * dt * 0.009;
        tunnel(dc, t, bank, altitude, boost);
        var px = 233 + bank * 64;
        var py = 286 + altitude + 7 * Math.sin(t * 6).toFloat() - 54 * boost;
        skimmer(dc, px, py, bank * 0.51, boost, 1.0);
    }

    function advance(dt as Number, boost as Float) as Void {
        travel += dt * (0.0024 + 0.009 * boost);
        if (travel >= 16) { travel -= 16; }
    }

    function tunnel(dc as Graphics.Dc, t as Float, lean as Float, rise as Float, boost as Float) as Void {
        var passed = travel.toNumber();
        var phase = travel - passed;
        var color = (passed * 2 + (t * 5).toNumber()) & 31;
        var shade = color >> 2;
        if (shade != skyPhase) {
            sky.setPalette(skies[shade]);
            skyPhase = shade;
        }
        dc.drawScaledBitmap(-32 - (lean * 20).toNumber(), -32, 530, 530, sky);
        var xf = matrix;
        var opts = gateOptions;
        var hues = GATE_RAMP;
        var front = ((1 - boost) * (1 - boost) * 18).toNumber();
        var hoop = farGate;
        var radius = 31;
        var focal = 14.4;
        var turn = t * 0.91;
        var steerX = lean * 78;
        var nearest = phase > 0.6 ? 1 : 0;
        for (var i = 14; i >= nearest; i--) {
            if (i == 5) {
                hoop = gate;
                radius = 124;
                focal = 3.6;
            }
            var z = i - phase + 1;
            var scale = focal / (z + 0.35);
            var curve = turn + z * 0.117;
            var depth = z / (z + 2);
            var x = 233 + (92 * Math.sin(curve).toFloat() - steerX) * depth;
            var y = 219 + (73 * Math.cos(curve * 1.28).toFloat() - rise) * depth;
            var angle = t + z * 0.132 + lean;
            var c = Math.cos(angle).toFloat() * scale;
            var s = Math.sin(angle).toFloat() * scale;
            xf.setMatrix([c, -s, x - radius * (c - s), s, c, y - radius * (s + c)]);
            opts[:tintColor] = i == front ? 0xfff6ce : (i == front + 1 ? 0xffb737 : hues[(color + i * 2) & 31]);
            dc.drawBitmap2(0, 0, hoop, opts);
        }
    }

    function skimmer(dc as Graphics.Dc, px as Float, py as Float, roll as Float, boost as Float, scale as Float) as Void {
        var xf = matrix;
        var opts = options;
        var cos = Math.cos(roll).toFloat() * scale;
        var sin = Math.sin(roll).toFloat() * scale;
        xf.setMatrix([cos, -sin, px - cos * 72 + sin * 48, sin, cos, py - sin * 72 - cos * 48]);
        dc.drawBitmap2(0, 0, ship, opts);
        var size = ((24 + boost * 27) * scale).toNumber();
        for (var j = -26; j <= 26; j += 52) {
            var fx = (px + cos * j - sin * 35).toNumber();
            var fy = (py + sin * j + cos * 35).toNumber();
            dc.drawScaledBitmap(fx - size, fy - (18 * scale).toNumber(), size * 2, ((46 + boost * 56) * scale).toNumber(), flame);
        }
    }
}
