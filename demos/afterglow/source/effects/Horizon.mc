import Toybox.Application;
import Toybox.Graphics;
import Toybox.Lang;
import Toybox.Math;
import Toybox.WatchUi;

class Horizon extends Scene {
    private var disk as Graphics.BufferedBitmap;
    private var flare as Graphics.BufferedBitmap;
    private var shock as Graphics.BufferedBitmap?;
    private var spectra as Array<Array<Number>> = [];
    private var azimuth as Float = 0.0;

    function initialize() {
        Scene.initialize();
        var source = Application.loadResource(Rez.Drawables.Horizon) as WatchUi.BitmapResource;
        disk = Graphics.createBufferedBitmap({:width => source.getWidth(), :height => source.getHeight(), :palette => INDEX_COLORS}).get() as Graphics.BufferedBitmap;
        disk.getDc().drawBitmap(0, 0, source);
        flare = texture(Rez.Drawables.Flare);
        for (var i = 0; i < 32; i++) {
            var colors = i < 16 ? FIRE : ICE;
            var cut = (i % 16) * 16;
            spectra.add(colors.slice(cut, 256).addAll(colors.slice(0, cut)) as Array<Number>);
        }
    }

    function trigger(x as Number, y as Number, time as Number) as Void {
        Scene.trigger(x, y, time);
        if (shock == null) { shock = texture(Rez.Drawables.Shock); }
        azimuth = x == 233 && y == 233 ? strikes * 2.4 : Math.atan2(y - 233, x - 233).toFloat();
    }

    function draw(dc as Graphics.Dc, now as Number) as Void {
        drawAtZoom(dc, now, 1.0);
    }

    function distant(dc as Graphics.Dc, now as Number) as Void {
        disk.setPalette(spectra[((strikes & 1) << 4) + ((now / 21) & 15)]);
        dc.drawBitmap(0, 0, disk);
    }

    function drawAtZoom(dc as Graphics.Dc, now as Number, zoomScale as Float) as Void {
        var age = now - fired;
        var impact = age - 700;
        var shift = (now / 21) & 15;
        var consumed = impact < 0 ? strikes - 1 : strikes;
        var blue = (consumed & 1) != 0;
        disk.setPalette(spectra[blue ? 16 + shift : shift]);
        var cx = 233;
        var cy = 233;
        var rad = 233;
        if (zoomScale == 0) {
            dc.drawBitmap(0, 0, disk);
        } else {
            var zoom = 12 + (11 * Math.sin(now * 0.0018)).toNumber();
            if (impact >= 0 && impact < 900) {
                zoom += (80 * Math.sin(impact * 0.00349)).toNumber();
            }
            zoom = (zoom * zoomScale).toNumber();
            cx += (zoom * 0.5 * Math.sin(now * 0.0013)).toNumber();
            cy += (zoom * 0.3 * Math.cos(now * 0.0016)).toNumber();
            rad += zoom;
            dc.drawScaledBitmap(cx - rad, cy - rad, rad * 2, rad * 2, disk);
        }
        var a = now * 0.0014;
        var sx = (rad * 0.74 * Math.cos(a)).toNumber();
        var sy = (rad * 0.12 * Math.sin(a)).toNumber();
        if (sy > 0 || sx.abs() > rad * 0.38) {
            dc.setBlendMode(Graphics.BLEND_MODE_ADDITIVE);
            dc.drawBitmap(cx + sx - 48, cy + sy - (sx * 0.36).toNumber() - 32, flare);
            dc.setBlendMode(Graphics.BLEND_MODE_DEFAULT);
        }
        if (age < 700) {
            var angle0 = azimuth;
            var star = flare;
            for (var k = 0; k < 15; k++) {
                var f = (age - k * 12) / 700.0;
                if (f < 0) { break; }
                var angle = angle0 + f * f * 7;
                var dist = (1 - f) * 200;
                var x = cx + (dist * Math.cos(angle)).toNumber();
                var y = cy + (dist * Math.sin(angle)).toNumber();
                var size = 54 - k * 3;
                dc.drawScaledBitmap(x - size, y - size, size * 2, size * 2, star);
            }
        } else if (impact < 750) {
            var r = 12 + impact / 2;
            dc.drawScaledBitmap(cx - r, cy - r, r * 2, r * 2, shock as Graphics.BufferedBitmap);
            var bloom = (750 - impact) / 3;
            dc.drawScaledBitmap(cx - bloom, cy - bloom, bloom * 2 + 1, bloom * 2 + 1, flare);
        }
    }
}
