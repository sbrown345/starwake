import Toybox.Lang;
import Toybox.Math;

function validRoute(data as Object?) as Boolean {
    if (!(data instanceof Array)) { return false; }
    var n = data.size();
    if (n < 8 || n > 146 || n % 3 != 2) { return false; }
    for (var j = 0; j < n; j++) {
        if (!(data[j] instanceof Number)) { return false; }
    }
    var v = data as Array<Number>;
    if (v[0] != 1 || (v[1] != 1 && v[1] != 3) || (v[1] == 1 && v[4] != 0) || (v[1] == 3 && n < 11)) { return false; }
    for (var i = 2; i < n; i += 3) {
        if (v[i] < 0 || v[i] >= 466 || v[i+1] < 0 || v[i+1] >= 466 || v[i+2] < 0 || v[i+2] > 9) { return false; }
        if (i > 2 && v[i] == v[i-3] && v[i+1] == v[i-2]) { return false; }
    }
    return true;
}

class RouteEdge {
    var start as Number;
    var length as Number;
    var kind as Number;
    var heading as Float;
    var narrow as Boolean = false;
    var portal as Number = -1;
    var entryBend as Float = 0.0;
    var exitBend as Float = 0.0;

    function initialize(s as Number, k as Number, x as Number, y as Number) {
        kind = k;
        start = s;
        heading = Math.atan2(y, x).toFloat();
        var minimum = [128, 768, 896, 576, 1152, 1536, 960, 896, 448, 448];
        length = ((Math.sqrt(x*x + y*y) * 5 + 32).toNumber() / 64) * 64;
        if (length < minimum[k]) { length = minimum[k]; }
    }

    function join(next as RouteEdge) as Void {
        var turn = next.heading - heading;
        if (turn > 3.141593) { turn -= 6.283185; }
        if (turn < -3.141593) { turn += 6.283185; }
        turn *= 0.67;
        exitBend = turn > 1.0 ? 1.0 : (turn < -1.0 ? -1.0 : turn);
        next.entryBend = exitBend;
    }
}

class DrawnRoute {
    var data as Array<Number>;
    var slot as Number;
    var metres as Number = 0;
    private var padTypes as Array<Number> = [];
    private var edges as Array<RouteEdge> = [];

    function initialize(v as Array<Number>, id as Number) {
        data = v;
        slot = id;
        var closed = v[1] == 3;
        var count = (v.size() - 2) / 3;
        for (var i = 1; i < count + (closed ? 1 : 0); i++) {
            var prev = 2 + (i-1)*3;
            var pos = 2 + (i % count)*3;
            var x = v[pos] - v[prev];
            var y = v[pos+1] - v[prev+1];
            if (x == 0 && y == 0) { continue; }
            var piece = new RouteEdge(metres, v[pos+2], x, y);
            if (piece.kind == 3 && v[4 + (i+1) % count * 3] == 9) {
                piece.narrow = true;
                if (piece.length < 1088) { piece.length = 1088; }
            }
            if (edges.size() > 0) { edges[edges.size()-1].join(piece); }
            edges.add(piece);
            metres += piece.length;
        }
        if (closed) { edges[edges.size()-1].join(edges[0]); }
        var cursor = 0;
        for (var pad = 310; pad < metres * v[1]; pad += PAD_SPACING) {
            var at = pad % metres;
            if (at < edges[cursor].start) { cursor = 0; }
            while (cursor + 1 < edges.size() && at >= edges[cursor+1].start) { cursor++; }
            padTypes.add(edges[cursor].kind);
        }
        var next = -1;
        for (var j = edges.size() - 1; j >= 0; j--) {
            var segment = edges[j];
            if (segment.kind == 4 || segment.kind == 5) { next = j; }
            segment.portal = next;
        }
    }

    function padKind(index as Number) as Number {
        return index < padTypes.size() ? padTypes[index] : 0;
    }

    function locate(c as Course, d as Float) as Void {
        var edge = c.edge;
        if (d < edges[edge].start) { edge = 0; }
        while (edge + 1 < edges.size() && d >= edges[edge+1].start) { edge++; }
        var e = edges[edge];
        var along = d - e.start;
        var t = along / e.length;
        var corner = t < 0.5 ? e.entryBend : e.exitBend;
        var weight = 2 * t - 1;
        c.edge = edge;
        c.bend = corner * weight * weight;
        c.section = d.toNumber() / 32;
        c.entry = c.section + 100;
        c.exit = c.entry + 100;
        c.cityAt = c.exit + 100;
        c.sky = 1 + (edge & 1);
        c.tubeEnd = 0;
        var portal = e.portal;
        if (portal == edge && c.section > (e.start + e.length) / 32 - 12) {
            c.cityAt = (e.start + e.length) / 32;
            portal = edge + 1 < edges.size() ? edges[edge+1].portal : -1;
        }
        var offset = 0;
        if (portal < 0 && data[1] == 3 && edges[0].portal >= 0) {
            portal = edges[0].portal;
            offset = metres;
        }
        if (portal >= 0) {
            var tunnel = edges[portal];
            c.entry = (offset + tunnel.start) / 32 + 3;
            c.exit = (offset + tunnel.start + tunnel.length) / 32 - 12;
            if (c.cityAt > c.exit) { c.cityAt = c.exit + 12; }
            if (tunnel.kind == 5) {
                c.tubeEnd = c.exit;
                if (c.section >= c.entry && c.section < c.exit) { c.tube(d); }
            }
        }
        var feature = e;
        if (e.kind != HALF_PIPE && e.kind != FORK && edge + 1 < edges.size() && along >= e.length - 320) {
            feature = edges[edge + 1];
        }
        if (feature.kind == HALF_PIPE || feature.kind == FORK) {
            c.channel = feature.kind;
            c.channelGap = feature.start + 128 - d;
            c.channelMetres = feature.length - 256;
            if (along >= 0 && feature == e) {
                c.stunt = e.kind as Stunt;
                c.phase = t;
                return;
            }
        }
        var jump = e;
        if (e.kind != 3 && edge + 1 < edges.size() && d >= e.start + e.length - 256) {
            jump = edges[edge + 1];
        }
        if (jump.kind == 3) {
            c.narrow = jump.narrow;
            var length = jump.length > 1088 ? 896 : jump.length - 192;
            c.jump(jump.start + (jump.length - length) * 0.5 - d, length);
        }
        if (e.kind == 1 || e.kind == 2) {
            var stretch = e.length - 224;
            if (along < 160 + stretch) {
                c.invert(e.kind as Stunt, along - 160, stretch, e.exitBend < 0 ? -1 : 1);
            }
        }
    }
}
