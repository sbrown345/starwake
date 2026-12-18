import Toybox.Application;
import Toybox.Graphics;
import Toybox.Lang;
import Toybox.WatchUi;

function texture(id as ResourceId) as Graphics.BufferedBitmap {
    return surface(id, 0, Graphics.ALPHA_BLENDING_FULL);
}

function tile(id as ResourceId) as Graphics.BufferedBitmap {
    return surface(id, 0, Graphics.ALPHA_BLENDING_PARTIAL);
}

function surface(id as ResourceId, size as Number, mode as Graphics.AlphaBlending) as Graphics.BufferedBitmap {
    var src = Application.loadResource(id) as WatchUi.BitmapResource;
    var w = size > 0 ? size : src.getWidth();
    var h = size > 0 ? size : src.getHeight();
    var buf = Graphics.createBufferedBitmap({:width => w, :height => h, :alphaBlending => mode}).get() as Graphics.BufferedBitmap;
    var dc = buf.getDc();
    dc.setColor(Graphics.COLOR_TRANSPARENT, Graphics.COLOR_TRANSPARENT);
    dc.clear();
    if (size > 0) { dc.drawScaledBitmap(0, 0, size, size, src); }
    else { dc.drawBitmap(0, 0, src); }
    return buf;
}

class Scene {
    var fired as Number = -5000;
    var targetX as Number = 233;
    var targetY as Number = 233;
    var strikes as Number = 0;

    function trigger(x as Number, y as Number, time as Number) as Void {
        targetX = x;
        targetY = y;
        fired = time;
        strikes++;
    }

    function draw(dc as Graphics.Dc, time as Number) as Void {}
}
