import Toybox.Application;
import Toybox.Lang;

class Ghost {
    private const VERSION = 3;
    var run as Array<Number> = [1024];
    var saved as Array<Number>?;
    var every as Number;
    var next as Number;
    var total as Number;
    var previous as Number = 0;
    var metres as Float = 0.0;
    var line as Float = 0.0;
    var lead as Number = 0;
    private var index as Number = 0;
    private var key as String;

    function initialize(road as Boolean, replay as Boolean) {
        total = road ? RUN_METRES : FINISH_METRES;
        every = (total + 319) / 320;
        next = every;
        key = road ? "ghost-road" : "ghost-gp";
        try {
            var source = Application.Storage.getValue(key);
            if (numbers(source, 5, 324)) {
                var a = source as Array<Number>;
                if (a[0] == VERSION && a[1] == total && a[2] > 0 && a.size() == 4 + (total + every-1) / every) {
                    var path = a.slice(3, a.size()) as Array<Number>;
                    if (valid(path) && path[path.size()-1] / 4096 == a[2] / 8) {
                        if (replay) { saved = path; }
                        previous = a[2];
                    }
                }
            }
        } catch (e) {}
    }

    function valid(path as Array<Number>) as Boolean {
        if (path.size() == 0 || path[0] != 1024) { return false; }
        var last = -1;
        for (var i = 0; i < path.size(); i++) {
            var t = path[i] / 4096;
            if (t <= last || t > 150000 || path[i] < 0 || (path[i] & 2048) != 0) { return false; }
            last = t;
        }
        return true;
    }

    function capture(r as Race, move as Float, dt as Number) as Void {
        var lane = ((r.line + 1) * 1023.5).toNumber();
        while (r.distance >= next && next <= total) {
            var time = next == total ? r.elapsed : r.elapsed - (dt * (r.distance - next) / move).toNumber();
            run.add((time / 8) * 4096 + lane);
            next += every;
        }
        if (saved != null) { split(); }
    }

    private function split() as Void {
        var i = run.size()-1;
        lead = ((saved as Array<Number>)[i] / 4096 - run[i] / 4096) * 8;
    }

    function resume(recorded as Array<Number>, r as Race) as Boolean {
        if (!valid(recorded) || recorded.size() > total / every ||
            recorded[recorded.size()-1] / 4096 > r.elapsed / 8 ||
            (recorded.size()-1) * every > r.distance + 0.002 || recorded.size() * every < r.distance - 0.002) {
            return false;
        }
        run = recorded;
        next = recorded.size() * every;
        if (saved != null) {
            split();
            playback(r.elapsed);
        }
        return true;
    }

    function playback(ms as Number) as Void {
        var path = saved;
        if (path == null) { return; }
        var t = ms / 8;
        var end = path.size() - 1;
        while (index < end && path[index+1] / 4096 <= t) { index++; }
        if (index == end) {
            metres = total.toFloat();
            line = (path[end] & 2047) / 1023.5 - 1;
            return;
        }
        var a = path[index];
        var b = path[index+1];
        var u = (t - a / 4096).toFloat() / (b / 4096 - a / 4096);
        metres = index * every + u * (index+1 == end ? total - index * every : every);
        var x = (a & 2047) / 1023.5 - 1;
        var step = ((b & 2047) - (a & 2047)) / 1023.5;
        if (step > 1) { step -= 2; }
        if (step < -1) { step += 2; }
        line = x + step * u;
        if (line > 1) { line -= 2; }
        if (line < -1) { line += 2; }
    }

    function commit(ms as Number) as Boolean {
        if (run.size() != 1 + (total + every-1) / every || !valid(run) || run[run.size()-1] / 4096 != ms / 8) { return false; }
        try {
            var a = [VERSION, total, ms] as Array<Number>;
            a.addAll(run);
            Application.Storage.setValue(key, a as Array<Application.Storage.ValueType>);
            return true;
        } catch (e) { return false; }
    }
}
