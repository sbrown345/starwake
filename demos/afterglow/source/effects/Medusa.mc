import Toybox.Graphics;
import Toybox.Lang;
import Toybox.Math;

class Medusa extends Scene {
    private var water as Graphics.BufferedBitmap;
    private var bell as Graphics.BufferedBitmap;
    private var silk as Graphics.BufferedBitmap;
    private var matrix as Graphics.AffineTransform = new Graphics.AffineTransform();
    private var options as {:transform as Graphics.AffineTransform, :filterMode as Graphics.FilterMode};

    function initialize() {
        Scene.initialize();
        water = texture(Rez.Drawables.Deep);
        bell = texture(Rez.Drawables.Bell);
        silk = texture(Rez.Drawables.Silk);
        options = {:transform => matrix, :filterMode => Graphics.FILTER_MODE_POINT};
    }

    function draw(dc as Graphics.Dc, time as Number) as Void {
        var t = time * 0.001;
        var age = time - fired;
        var kick = age < 1300 ? Math.sin(age * 0.002417).toFloat() : 0.0;
        dc.drawScaledBitmap(0, 0, 466, 466, water);
        for (var j = 0; j < 3; j++) {
            var bx = 61 + j * 169 + (Math.sin(t + j) * 30).toNumber();
            var by = 530 - ((time / (26 + j * 7) + j * 278) % 710);
            var w = 37 + j * 17 + (6 * Math.sin(t * 2 + j)).toNumber();
            dc.drawScaledBitmap(bx - 23, by, 46, 87, silk);
            dc.drawScaledBitmap(bx - w / 2, by - 30, w, 42, bell);
        }
        var beat = Math.sin(t * 3.8).toFloat();
        var x = 233 + (52 * Math.sin(t * 0.95) + (targetX - 233) * kick * 0.32).toNumber();
        var y = 214 + (23 * Math.cos(t * 1.9) - kick * 37).toNumber();
        var width = 261 + (beat * 26 - kick * 64).toNumber();
        var height = 168 - (beat * 21 - kick * 37).toNumber();
        var xf = matrix;
        var opts = options;
        var tails = silk;
        var prev = 0.0;
        var stretch = 1.0 + kick * 0.38;
        var sx = width / 248.0;
        for (var i = 0; i < 14; i++) {
            var next = (i + 1) * (3.2 + kick * 3) * Math.sin(t * 3.4 - i * 0.45).toFloat();
            var slope = (next - prev) / 18;
            var top = (i * 18 * stretch).toNumber();
            var end = ((i + 1) * 18 * stretch).toNumber();
            dc.setClip(0, y + top, 466, end - top);
            xf.setMatrix([sx, slope, x - 96 * sx + prev - slope * i * 18, 0.0, stretch, y.toFloat()]);
            dc.drawBitmap2(0, 0, tails, opts);
            prev = next;
        }
        dc.clearClip();
        dc.drawScaledBitmap(x - width / 2, y - height * 73 / 100, width, height, bell);
        if (age < 1800) {
            for (var k = 0; k < 5; k++) {
                var angle = k * 1.25664 + age * 0.00085;
                var r = 28 + age * 0.23;
                var px = x + (r * Math.cos(angle)).toNumber();
                var py = y + (r * Math.sin(angle)).toNumber();
                var size = 26 + (age / 32) + (7 * Math.cos(t * 12 + k)).toNumber();
                dc.drawScaledBitmap(px - size / 3, py, size * 2 / 3, size, silk);
                dc.drawScaledBitmap(px - size / 2, py - size / 2, size, size * 3 / 4, bell);
            }
        }
    }
}
