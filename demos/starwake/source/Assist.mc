import Toybox.Lang;
import Toybox.Math;

enum AssistGoal { FLOW, FASTER, TECHNICAL, STUNTS, DANGER, SURPRISE }

class CourseAssist {
    private const BOOST_ROAD = 8;
    var goal as AssistGoal;
    var route as Array<Number>;
    var corners as Number = 0;
    var features as Array<Number> = [];

    function initialize(sketch as Array<Number>, choice as AssistGoal) {
        goal = choice;
        route = sketch.slice(0, sketch.size()) as Array<Number>;
        if (goal == FLOW || goal == FASTER || goal == TECHNICAL || goal == DANGER) {
            shapeCorners(sketch, goal == TECHNICAL || goal == DANGER);
        }
        if (goal == FLOW) { return; }

        var v = route;
        var first = v[1] == 3 ? 2 : 5;
        var count = (v.size() - first) / 3;
        var lengths = new [count] as Array<Number>;
        var turns = new [count + 1] as Array<Number>;
        var last = v.size() - 3;
        for (var j = 0; j < count; j++) {
            var i = first + 3*j;
            var prev = i == 2 ? last : i - 3;
            var dx = v[i] - v[prev];
            var dy = v[i+1] - v[prev+1];
            lengths[j] = Math.sqrt(dx*dx + dy*dy).toNumber();
            if (prev == 2 && first == 5) { turns[j] = 0; }
            else {
                var start = prev == 2 ? last : prev - 3;
                turns[j] = bend(v[prev] - v[start], v[prev+1] - v[start+1], dx, dy);
            }
        }
        turns[count] = turns[0];
        var picked = place(first, lengths, turns, -1);
        if (picked >= 0 && count >= 4 && (goal == STUNTS || goal == SURPRISE)) {
            place(first, lengths, turns, picked);
        }
    }

    private function bend(ax as Number, ay as Number, bx as Number, by as Number) as Number {
        return Math.toDegrees(Math.atan2(ax*by - ay*bx, ax*bx + ay*by)).toNumber().abs();
    }

    private function shapeCorners(v as Array<Number>, sharpen as Boolean) as Void {
        var result = route;
        var last = v.size() - 3;
        var target = sharpen ? 85 : 0;
        for (var i = 5; i < last; i += 3) {
            var ax = v[i] - v[i-3];
            var ay = v[i+1] - v[i-2];
            var bx = v[i+3] - v[i];
            var by = v[i+4] - v[i+1];
            var a = Math.sqrt(ax*ax + ay*ay).toFloat();
            var b = Math.sqrt(bx*bx + by*by).toFloat();
            var step = (a < b ? a : b) / 8;
            if (step > 10) { step = 10; }
            var dx = bx / b - ax / a;
            var dy = by / b - ay / a;
            if (sharpen) {
                if (ax*bx + ay*by < 0) { continue; }
                if (dx*dx + dy*dy < 0.04) {
                    dx = ay / a;
                    dy = -ax / a;
                    if (i % 2 == 0) { step = -step; }
                }
                step = -step;
            }
            var best = (target - bend(ax, ay, bx, by)).abs();
            for (var k = 1; k <= 3; k++) {
                var mx = (dx * step * k / 3).toNumber();
                var my = (dy * step * k / 3).toNumber();
                var x = v[i] + mx;
                var y = v[i+1] + my;
                if (x < 0 || x >= 466 || y < BUILDER_TOP || y >= BUILDER_BOTTOM) { break; }
                var error = (target - bend(ax + mx, ay + my, bx - mx, by - my)).abs();
                if (error < best) {
                    best = error;
                    result[i] = x;
                    result[i+1] = y;
                }
            }
            if (result[i] != v[i] || result[i+1] != v[i+1]) { corners++; }
        }
    }

    private function place(first as Number, lengths as Array<Number>, turns as Array<Number>, avoid as Number) as Number {
        var count = lengths.size();
        var mode = goal;
        var best = 0;
        var plain = false;
        var pick = -1;
        var kind = 0;
        for (var j = 0; j < count; j++) {
            var gap = (avoid - j).abs();
            if (avoid >= 0 && (gap <= 1 || (first == 2 && gap == count-1))) { continue; }
            var span = lengths[j];
            var entry = turns[j];
            var exit = turns[j+1];
            var score = span - entry - 2 * exit;
            var candidate = BOOST_ROAD;
            if (mode == TECHNICAL) {
                candidate = FORK;
                score = span + entry - (exit - 60).abs();
            } else if (mode == DANGER) {
                score = span + 3 * exit - entry;
                if (exit < 45) { candidate = HALF_PIPE; }
            } else if (mode == STUNTS) {
                candidate = span < 150 ? JUMP : (span < 180 ? CORKSCREW : LOOP);
                if (avoid >= 0 && candidate == features[0]) { candidate = candidate == JUMP ? CORKSCREW : JUMP; }
            } else if (mode == SURPRISE) {
                candidate = 1 + Math.rand() % 9;
                score = score / 2 + Math.rand() % 240;
            }
            var current = route[first + 3*j + 2];
            if (current == candidate) {
                if (mode != SURPRISE && mode != STUNTS) { continue; }
                candidate = current == JUMP ? CORKSCREW : JUMP;
            }
            if (plain && current != 0) { continue; }
            if (pick < 0 || (!plain && current == 0) || score > best) {
                plain = current == 0;
                best = score;
                pick = j;
                kind = candidate;
            }
        }
        if (pick >= 0) {
            route[first + 3*pick + 2] = kind;
            features.add(kind);
        }
        return pick;
    }
}
