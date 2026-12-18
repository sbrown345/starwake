import Toybox.Lang;
import Toybox.Math;

enum Stunt { LEVEL, CORKSCREW, LOOP, JUMP, TUBE, HALF_PIPE = 6, FORK }

class Course {
    private const TUBES = [[36, 63, 87], [119, 155, 180], [207, 228, 255],
        [294, 335, 360], [392, 423, 457], [481, 499, 522], [549, 580, 601]];
    private const RUN = [
        [224, 896, LOOP, 1], [2816, 3424, CORKSCREW, -1], [5760, 6420, LOOP, 1],
        [8320, 9120, CORKSCREW, 1], [11648, 12352, LOOP, 1],
        [14624, 15200, CORKSCREW, -1], [16704, 17376, LOOP, 1]
    ];
    private const CIRCUIT = [[64, 640, CORKSCREW, 1], [2496, 3168, LOOP, 1]];
    var edge as Number = 0;
    var bend as Float = 0.0;
    var channel as Number = 0;
    var channelGap as Float = 0.0;
    var channelMetres as Number = 0;
    var jumpSpan as Number = 0;
    var narrow as Boolean = false;
    var launchGap as Float = 10000.0;
    var route as DrawnRoute?;
    var entry as Number = 28;
    var exit as Number = 53;
    var tubeEnd as Number = 0;
    var cityAt as Number = 78;
    var sky as Number = 1;
    var section as Number = 0;
    var stunt as Stunt = LEVEL;
    var phase as Float = 0.0;
    var span as Number = 1;
    var hand as Number = 1;
    var air as Float = 0.0;
    var pitch as Float = 0.0;
    var spin as Float = 0.0;

    function locate(distance as Float, longRun as Boolean, lap as Number) as Void {
        var custom = route;
        if (stunt == TUBE && custom == null) {
            var along = longRun ? distance : distance - (lap-1)*LAP_METRES;
            var part = along.toNumber()/32;
            if (part >= entry && part < tubeEnd && (longRun || lap == sky)) {
                section = part;
                phase = (along - entry * 32)/span;
                launchGap = part < exit - 10 ? 10000.0 : exit * 32 + 32 - along;
                return;
            }
        }
        launchGap = 10000.0;
        if (stunt != LEVEL) {
            pitch = 0.0;
            spin = 0.0;
            air = 0.0;
            stunt = LEVEL;
        }
        if (custom != null) {
            channel = 0;
            custom.locate(self, distance - (lap - 1) * custom.metres);
            return;
        }
        var metres = distance;
        var stage = 0;
        if (longRun) {
            section = distance.toNumber() / 32;
            while (stage < 6 && section >= TUBES[stage][2]) { stage++; }
            var tube = TUBES[stage];
            entry = tube[0];
            exit = tube[1];
            cityAt = tube[2];
            sky = 1 + (stage & 1);
        } else {
            metres -= (distance.toNumber() / LAP_METRES) * LAP_METRES;
            section = metres.toNumber() / 32;
            stage = metres >= 2000 ? 1 : 0;
            sky = lap;
        }
        tubeEnd = (longRun ? (stage & 1) == 0 : lap != 1) ? exit - 2 : 0;
        if (section >= entry && section < cityAt) {
            var length = longRun ? 480 + (stage % 3) * 64 : 416;
            if (section < tubeEnd) {
                jumpSpan = length;
                if (section >= exit - 10) { launchGap = exit * 32 + 32 - metres; }
                tube(metres);
                return;
            }
            if (section >= exit - 10) { jump(exit * 32 + 32 - metres, length); }
        }
        if (launchGap < 10000) { return; }
        if (section >= entry && section < cityAt - 10) { return; }
        var shape = longRun ? RUN[stage] : CIRCUIT[stage];
        if (metres >= shape[0] - 320 && metres < shape[1]) {
            invert(shape[2] as Stunt, metres - shape[0], shape[1] - shape[0], !longRun && lap == 2 ? -1 : shape[3]);
        }
    }

    function tube(metres as Float) as Void {
        stunt = TUBE;
        span = (tubeEnd - entry) * 32;
        phase = (metres - entry * 32) / span;
    }

    function jump(gap as Float, length as Number) as Void {
        if (gap < -length - 36 || gap > 352) { return; }
        launchGap = gap;
        jumpSpan = length;
        phase = -gap / length;
        if (phase >= 0 && phase < 1) {
            stunt = JUMP;
            air = 4 * phase * (1 - phase);
        }
    }

    function invert(kind as Stunt, along as Float, length as Number, direction as Number) as Void {
        span = length;
        phase = along / span;
        stunt = kind;
        hand = direction;
        if (phase > 0) {
            if (stunt == LOOP) { pitch = phase * 6.283185; }
            else { spin = hand * phase * phase * (3 - 2 * phase) * 6.283185; }
        }
    }
}
