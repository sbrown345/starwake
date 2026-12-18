import Toybox.Application;
import Toybox.Graphics;
import Toybox.Lang;
import Toybox.Math;
import Toybox.WatchUi;

const FINISH_HOLD_MS = 2450;

class FinishShot {
    private const PASS_MS = 800;
    private var models as MachineViews;
    private var plates as Array<ResourceId> = finishPlates();
    private var lenses as Array<Array<Float>> = finishLenses();
    private var sky as Graphics.BufferedBitmap;
    private var jet as Graphics.BufferedBitmap;
    private var shade as Graphics.BufferedBitmap;
    private var spray as Graphics.BufferedBitmap;
    private var plasma as Graphics.BufferedBitmap;
    private var debris as Graphics.BufferedBitmap;
    private var shown as ResourceId?;
    private var current as WatchUi.BitmapResource?;
    private var xf as Graphics.AffineTransform = new Graphics.AffineTransform();
    private var opts as {:transform as Graphics.AffineTransform, :filterMode as Graphics.FilterMode};
    private var fragment as {:transform as Graphics.AffineTransform, :filterMode as Graphics.FilterMode,
        :bitmapX as Number, :bitmapY as Number, :bitmapWidth as Number, :bitmapHeight as Number};

    function initialize(views as MachineViews, city as Graphics.BufferedBitmap, exhaust as Graphics.BufferedBitmap,
        shadow as Graphics.BufferedBitmap, sparks as Graphics.BufferedBitmap) {
        models = views;
        sky = city;
        jet = exhaust;
        shade = shadow;
        spray = sparks;
        debris = tile(Rez.Drawables.FinishBreak);
        plasma = Graphics.createBufferedBitmap({:width => 48, :height => 48}).get() as Graphics.BufferedBitmap;
        var dc = plasma.getDc();
        dc.setColor(Graphics.COLOR_TRANSPARENT, Graphics.COLOR_TRANSPARENT);
        dc.clear();
        for (var i = 0; i < 23; i++) {
            dc.setFill(((8 + 9 * i) << 24) | 0xff0000 | ((10 + i * 11) << 8) | (i * i / 2));
            dc.fillCircle(24, 24, 23 - i);
        }
        opts = {:transform => xf, :filterMode => Graphics.FILTER_MODE_BILINEAR};
        fragment = {:transform => xf, :filterMode => Graphics.FILTER_MODE_BILINEAR,
            :bitmapX => 0, :bitmapY => 0, :bitmapWidth => 36, :bitmapHeight => 35};
    }

    private function scenery(dc as Graphics.Dc, pose as Number) as Void {
        var lens = lenses[pose];
        var bottom = lens[8] + lens[7]*3;
        if (lens[6] > 0) { bottom += lens[6] * 472 / lens[5]; }
        dc.setClip(0, 0, 466, bottom.toNumber());
        dc.drawScaledBitmap(lens[3].toNumber(), lens[4].toNumber(), 912, 423, sky);
        dc.clearClip();
        xf.setMatrix([lens[5], 0.0, -3.0, lens[6], lens[7], lens[8]]);
        dc.drawBitmap2(0, 0, Application.loadResource(plates[pose]) as WatchUi.BitmapResource, opts);
    }

    function release() as Void {
        current = null;
        shown = null;
    }

    private function frame(id as ResourceId) as WatchUi.BitmapResource {
        if (shown != id || current == null) {
            current = null;
            current = Application.loadResource(id) as WatchUi.BitmapResource;
            shown = id;
        }
        return current as WatchUi.BitmapResource;
    }

    function arrive(dc as Graphics.Dc, x as Float, y as Float, c as Float, s as Float,
        index as Number, sway as Float, title as Boolean) as Void {
        var idle = (sway.abs()*32+0.5).toNumber() - 1;
        var pose = idle >= 0 ? models.idleMounts[idle] : (title ? models.diveMounts[index] : models.startMounts[index]);
        var id = idle >= 0 ? models.idleViews[idle] : (title ? models.diveViews[index] : models.startViews[index]);
        var sign = idle >= 0 && sway < 0 ? -1 : 1;
        var k = pose[0];
        xf.setMatrix([sign*c*k, -s*k, x - sign*c*pose[1] + s*pose[2],
            sign*s*k, c*k, y - sign*s*pose[1] - c*pose[2]]);
        dc.drawBitmap2(0, 0, frame(id), opts);
    }

    function board(dc as Graphics.Dc, ms as Number, index as Number) as Void {
        var pose = models.boardMounts[index];
        var model = frame(models.boardViews[index]);
        var y = 220.5 + 2*(Math.sin(ms*0.009) as Float);
        var k = pose[0];
        var top = y - pose[2];
        xf.setMatrix([-k, 0.0, 233.0, 0.0, k, top]);
        dc.drawBitmap2(0, 0, model, opts);
        xf.setMatrix([k, 0.0, 233.0, 0.0, k, top]);
        dc.drawBitmap2(0, 0, model, opts);
    }

    function spin(dc as Graphics.Dc, ms as Number, x as Float, y as Float,
        zoom as Float, yaw as Float, roll as Float, shadow as Boolean,
        rear as Array<Graphics.BufferedBitmap>, side as Array<Graphics.BufferedBitmap>) as Void {
        var sign = yaw < 0 ? -1 : 1;
        yaw = yaw.abs();
        if (yaw >= 39) {
            var i = ((yaw-39)/6).toNumber();
            machine(dc, ms, x, y, zoom, roll, sign, side[i], models.spinMounts[i], shadow);
        } else {
            var i = yaw >= 36 ? 18 : (yaw*0.5+0.5).toNumber();
            machine(dc, ms, x, y, zoom, roll, sign, rear[i], models.chaseMounts[i], shadow);
        }
    }

    private function machine(dc as Graphics.Dc, ms as Number, x as Float, y as Float, zoom as Float,
        roll as Float, sign as Number, model as Graphics.BufferedBitmap or WatchUi.BitmapResource,
        pose as Array<Float>, shadow as Boolean) as Void {
        if (shadow) {
            dc.drawScaledBitmap((x - 99 * zoom).toNumber(), (y + 14 * zoom).toNumber(),
                (198 * zoom).toNumber(), (61 * zoom).toNumber(), shade);
        }
        var c = (Math.cos(roll) as Float) * zoom;
        var s = (Math.sin(roll) as Float) * zoom;
        var k = pose[0];
        var left = x - sign*c*pose[1] + s*pose[2];
        var top = y - sign*s*pose[1] - c*pose[2];
        var front = pose[8] < 0.14;
        if (!front) {
            xf.setMatrix([sign*c*k, -s*k, left, sign*s*k, c*k, top]);
            dc.drawBitmap2(0, 0, model, opts);
        }
        var fx = sign*c*pose[7] - s*pose[8];
        var fy = sign*s*pose[7] + c*pose[8];
        var width = 1.35;
        var length = 167 + (ms/7) % 35;
        var vx = width*fy;
        var vy = -width*fx;
        var dx = fx*length/96;
        var dy = fy*length/96;
        var tx = x - 22*vx - 14*dx;
        var ty = y - 22*vy - 14*dy;
        for (var i = 3; i < 7; i += 2) {
            var u = sign*pose[i];
            var v = pose[i+1];
            xf.setMatrix([vx, dx, tx+c*u-s*v, vy, dy, ty+s*u+c*v]);
            dc.drawBitmap2(0, 0, jet, opts);
        }
        if (front) {
            xf.setMatrix([sign*c*k, -s*k, left, sign*s*k, c*k, top]);
            dc.drawBitmap2(0, 0, model, opts);
        }
    }

    private const SCATTER = [
        [-153, -58, -3, 34], [-35, -127, 2, 17], [139, -79, -5, 29],
        [-138, 52, 4, 37], [50, 91, -4, 26], [163, 8, 5, 24]
    ];

    function impact(dc as Graphics.Dc, x as Float, y as Float, scale as Float, age as Number) as Void {
        var t = age / 510.0;
        if (scale > 0.72) {
            var kick = scale > 1.26 ? 1.0 : (scale - 0.72) / 0.54;
            y -= kick * (29 + t * (440 - 390*t));
            x += (x < 233 ? -92 : 92) * t * kick;
        }
        var radius = (34 + 98 * t) * (1 - t) * scale;
        var span = (radius * 2).toNumber() + 1;
        dc.drawScaledBitmap((x - radius).toNumber(), (y - radius).toNumber(), span, span, plasma);
        dc.drawScaledBitmap((x - radius*1.8).toNumber(), (y - radius*0.23).toNumber(),
            (3.6*radius).toNumber()+1, span/4+1, plasma);
        for (var i = 0; i < 3; i++) {
            var part = SCATTER[i];
            var radians = part[2] * t * 1.5;
            var c = Math.cos(radians).toFloat() * scale;
            var s = Math.sin(radians).toFloat() * scale;
            var px = x + part[0]*t*scale;
            var py = y + (part[1]*t + 143*t*t)*scale;
            var col = 36*i;
            fragment[:bitmapX] = col;
            fragment[:bitmapY] = 0;
            xf.setMatrix([c, -s, px - (col+18)*c + 17*s, s, c, py - (col+18)*s - 17*c]);
            dc.drawBitmap2(0, 0, debris, fragment);
        }
    }

    private function wreck(dc as Graphics.Dc, age as Number) as Void {
        var t = age.toFloat() / (FINISH_HOLD_MS - PASS_MS);
        var burst = age / (140.0 + age);
        scenery(dc, 70 + (burst * 35).toNumber());
        var x = 317 - 87 * burst;
        var y = 263 - burst * 66;
        var radius = 44 + 99 * burst - 66 * t;
        dc.setFill(0x760c0116);
        dc.fillRectangle(0, 0, 466, 466);
        var size = 1.3 + 2.2 * burst;
        var a = Math.cos(t * 0.84).toFloat() * size;
        var b = Math.sin(t * 0.84).toFloat() * size;
        xf.setMatrix([a, b, x - 56 * a - 14 * b, b, -a, y - 56 * b + 14 * a]);
        dc.drawBitmap2(0, 0, spray, opts);
        xf.setMatrix([-a, -b, x + 56 * a + 14 * b, -b, a, y + 56 * b - 14 * a]);
        dc.drawBitmap2(0, 0, spray, opts);
        for (var j = 0; j < 5; j++) {
            var phase = j * 2.4 + t * 3.8;
            var dx = Math.cos(phase).toFloat() * radius * 0.59;
            var dy = Math.sin(phase).toFloat() * radius * 0.46;
            var r = radius * (0.92 + 0.24 * Math.sin(phase * 3).toFloat());
            dc.drawScaledBitmap((x + dx - r).toNumber(), (y + dy - r).toNumber(),
                (2*r).toNumber(), (2*r).toNumber(), plasma);
        }
        dc.drawScaledBitmap((x - radius).toNumber(), (y - radius).toNumber(),
            (2*radius).toNumber(), (2*radius).toNumber(), plasma);
        dc.drawScaledBitmap((x - 2.8*radius).toNumber(), (y - radius*0.26).toNumber(),
            (5.6*radius).toNumber(), (radius*0.52).toNumber(), plasma);
        for (var i = 0; i < 6; i++) {
            var part = SCATTER[i];
            var angle = part[2] * (0.3 * burst + 0.7 * t);
            var scale = 3.7 + (part[3] * 0.1 - 3.7) * burst;
            var c = Math.cos(angle).toFloat() * scale;
            var s = Math.sin(angle).toFloat() * scale;
            var px = x + part[0] * (0.55 + 0.64 * burst);
            var py = y + part[1] * (0.42 + 0.75 * burst) + 78 * t * t;
            var col = (i % 3) * 36;
            var row = (i / 3) * 35;
            fragment[:bitmapX] = col;
            fragment[:bitmapY] = row;
            xf.setMatrix([c, -s, px - (col+18)*c + (row+17)*s, s, c, py - (col+18)*s - (row+17)*c]);
            dc.drawBitmap2(0, 0, debris, fragment);
        }
    }

    function draw(dc as Graphics.Dc, r as Race, ms as Number) as Void {
        var time = ms > FINISH_HOLD_MS ? FINISH_HOLD_MS : ms;
        var wrecked = r.mode == WRECK;
        if (wrecked && time >= PASS_MS) {
            wreck(dc, time - PASS_MS);
            return;
        }
        var pose = wrecked ? 45 + time/32 : (time+10)/20;
        var lens = lenses[pose];
        var x = lens[0];
        var y = lens[1];
        var zoom = lens[2];
        var roll = 0.0;
        scenery(dc, pose);
        if (!wrecked && r.kind == DEATH_RACE && time < 620) {
            var arc = time / 620.0;
            var side = r.field.blastLine < 0 ? -1 : 1;
            var centre = 224 + side * 42 - arc * 86;
            var size = (56 + 245 * arc * (1 - arc)).toNumber();
            dc.drawScaledBitmap(centre.toNumber() - size, (201 - size * 0.66).toNumber(), size * 2, size, spray);
            impact(dc, centre, 254.0, 1.24, (arc * 510).toNumber());
        }
        if (wrecked) {
            var size = (zoom * (105 + time % 23)).toNumber();
            dc.drawScaledBitmap((x - size * 0.96).toNumber(), (y - size * 0.1).toNumber(),
                size, size / 2, spray);
            roll += 0.085 * Math.sin(time * 0.035).toFloat();
        }
        machine(dc, time, x, y, zoom, roll, 1,
            frame(models.passViews[pose]), models.passMounts[pose], false);
    }
}
