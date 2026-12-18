import Toybox.Activity;
import Toybox.Lang;
import Toybox.Math;
import Toybox.System;

// Turning the watch like a wheel steers by the compass, which the fenix 9 Pro
// (firmware 7.22, MJ Finger) reads about 25 times a second at 1.1 ms a read.
class Wrist {
    private const FULL_TURN = 0.175;
    private const LOG_MS = 250;
    private var straight as Float?;
    private var loggedAt as Number = 0;

    // The next reading becomes the spot the car is heading for now.
    function settle() as Void { straight = null; }

    // Across the road, -1 to 1. Turning past the edge moves the centre along,
    // so turning back answers at once.
    function read(spot as Float) as Float? {
        var info = Activity.getActivityInfo() as Activity.Info or Null;
        if (info == null) { return null; }
        var heading = info.currentHeading;
        if (heading == null) { return null; }
        var centre = straight;
        if (centre == null) { centre = heading - spot * FULL_TURN; }
        var turned = heading - centre;
        while (turned > Math.PI) { turned -= 2 * Math.PI; }
        while (turned < -Math.PI) { turned += 2 * Math.PI; }
        if (turned > FULL_TURN) { centre += turned - FULL_TURN; turned = FULL_TURN; }
        else if (turned < -FULL_TURN) { centre += turned + FULL_TURN; turned = -FULL_TURN; }
        straight = centre.toFloat();
        var now = System.getTimer();
        if (TOUCH_LOG && now - loggedAt >= LOG_MS) {
            loggedAt = now;
            System.println("#W " + now + " h=" + heading.format("%.3f") + " x=" + (turned / FULL_TURN).format("%.2f"));
        }
        return (turned / FULL_TURN).toFloat();
    }
}
