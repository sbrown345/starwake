import Toybox.Graphics;
import Toybox.Lang;
import Toybox.Math;

class NoseCam {
    const ADVANCE = 68.0;
    private var bonnet as Graphics.BufferedBitmap;
    private var ahead as Course = new Course();
    private var longRun as Boolean = false;
    private var xf as Graphics.AffineTransform = new Graphics.AffineTransform();
    private var paint as {:transform as Graphics.AffineTransform, :filterMode as Graphics.FilterMode};

    function initialize() {
        bonnet = tile(Rez.Drawables.Bonnet);
        paint = {:transform => xf, :filterMode => Graphics.FILTER_MODE_BILINEAR};
    }

    function sample(r as Race) as Course {
        var path = r.course.route;
        if (longRun != r.longRun || path != ahead.route) {
            ahead = new Course();
            ahead.route = path;
            longRun = r.longRun;
        }
        var distance = r.distance + ADVANCE;
        var lap = longRun ? 1 : 1 + distance.toNumber() / r.lapMetres;
        ahead.locate(distance, longRun, lap);
        return ahead;
    }

    function draw(dc as Graphics.Dc, r as Race, age as Number, boost as Float) as Void {
        var spin = r.attack == 2 ? (Math.sin(r.attackMs * 0.00997331) as Float) : 0.0;
        var turn = r.bank * 0.09 + r.drift * 0.15 + spin * 0.23;
        var x = 233 - r.bank * 18 - r.drift * 22 - spin*34;
        var y = 298 + boost * 12 + r.trim * r.course.air * -29 + 2*(Math.sin(age*0.009) as Float);
        if (r.damageMs > 620) { x += 9*(Math.sin(age*0.1) as Float); }
        turn *= 1.25;
        if (r.course.stunt == TUBE) {
            var a = 3.141593 * r.line;
            var c = Math.cos(a) as Float;
            var s = Math.sin(a) as Float;
            var left = x - 233 - 272.8;
            var top = y - 233 - 88*turn;
            var u = 3.1*c + turn*s;
            var v = turn*c - 3.1*s;
            xf.setMatrix([u, -v, 233+c*left+s*top, v, u, 233+c*top-s*left]);
        } else {
            xf.setMatrix([3.1, -turn, x - 272.8, turn, 3.1, y - 88*turn]);
        }
        dc.drawBitmap2(0, 0, bonnet, paint);
    }
}
