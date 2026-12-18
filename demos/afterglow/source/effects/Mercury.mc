import Toybox.Graphics;
import Toybox.Lang;
import Toybox.Math;

class Mercury extends Scene {
    private var studio as Graphics.BufferedBitmap;
    private var pearl as Graphics.BufferedBitmap;

    function initialize() {
        Scene.initialize();
        studio = texture(Rez.Drawables.Studio);
        pearl = texture(Rez.Drawables.Pearl);
    }

    function draw(dc as Graphics.Dc, time as Number) as Void {
        dc.drawScaledBitmap(0, 0, 466, 466, studio);
        var shape = strikes & 3;
        var age = time - fired;
        var t = age < 850 ? age / 850.0 : 1.0;
        var blend = t * t * (3 - 2 * t);
        var lift = Math.sin(t * 3.14159).toFloat();
        var angle = (t < 1 ? (fired % 7570) + age : time % 7570) * 0.00083;
        var heart = 0.22 * Math.sin(time * 0.002).toFloat();
        var spin = (shape == 1 ? heart : angle) * blend + (shape == 2 ? heart : angle) * (1 - blend) + 6.28318 * blend;
        var tilt = 1.85 * Math.sin(time * 0.0017).toFloat();
        var scale = 0.92 + 0.045 * Math.sin(time * 0.003).toFloat() - lift * 0.18;
        var c = Math.cos(spin).toFloat() * scale;
        var s = Math.sin(spin).toFloat() * scale;
        var prev = CURVES[(shape + 3) & 3];
        var next = CURVES[shape];
        var radius = RADII;
        var tex = pearl;
        var count = radius.size();
        for (var i = 0; i < count; i++) {
            var p = next[i];
            var x = p >> 16;
            var y = (p << 16) >> 16;
            if (t < 1) {
                var q = prev[i];
                x += (((q >> 16) - x) * (1 - blend)).toNumber();
                y += ((((q << 16) >> 16) - y) * (1 - blend)).toNumber();
            }
            var r = radius[i];
            var px = 233 + (x * c - y * s + (r - 26) * tilt).toNumber();
            var py = 233 + (x * s + y * c).toNumber();
            dc.drawScaledBitmap(px - r, py - r, r + r, r + r, tex);
        }
    }
}
