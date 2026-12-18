import Toybox.Lang;
import Toybox.System;
import Toybox.WatchUi;

// On the fenix 9 Pro (firmware 7.22, MJ Touch) only a quick touch sends onTap.
// A longer one sends onRelease alone, and one longer still sends onHold first,
// so a touch that has done nothing by the time it lifts counts as a press.
// A touch that lands on a Selectable sends onSelectable and none of these three.
class TouchControls extends WatchUi.BehaviorDelegate {
    private const PRESS_SLIP = 30;
    private const STOP_TO_RELEASE_MS = 100;
    private var held as Boolean = false;
    private var dragUsed as Boolean = false;
    private var dragEnd as Number = -STOP_TO_RELEASE_MS;
    private var startX as Number = 0;
    private var startY as Number = 0;
    private var drags as Number = 0;

    function initialize() { BehaviorDelegate.initialize(); }

    function press(x as Number, y as Number) as Void {}

    // These two return true once they've acted, so lifting the finger does nothing more.
    function hold(x as Number, y as Number) as Boolean { return false; }
    function dragged(x as Number, y as Number, type as WatchUi.DragType) as Boolean { return false; }

    function lifted() as Void {}
    function trace() as String { return ""; }

    function onTap(event as WatchUi.ClickEvent) as Boolean {
        var at = event.getCoordinates();
        note("tap", at);
        held = false;
        lifted();
        press(at[0], at[1]);
        return true;
    }

    function onHold(event as WatchUi.ClickEvent) as Boolean {
        var at = event.getCoordinates();
        note("hold", at);
        held = hold(at[0], at[1]);
        return true;
    }

    function onDrag(event as WatchUi.DragEvent) as Boolean {
        var at = event.getCoordinates();
        var type = event.getType();
        drags++;
        if (type == WatchUi.DRAG_TYPE_START) {
            drags = 0;
            startX = at[0];
            startY = at[1];
            dragUsed = false;
        } else if ((at[0] - startX).abs() > PRESS_SLIP || (at[1] - startY).abs() > PRESS_SLIP) { dragUsed = true; }
        if (type != WatchUi.DRAG_TYPE_CONTINUE) { note(type == WatchUi.DRAG_TYPE_START ? "drag" : "stop", at); }
        if (dragged(at[0], at[1], type)) { dragUsed = true; }
        if (type == WatchUi.DRAG_TYPE_STOP) { dragEnd = System.getTimer(); }
        return true;
    }

    // A drag's release follows it at once. A swipe may send none.
    function onRelease(event as WatchUi.ClickEvent) as Boolean {
        var at = event.getCoordinates();
        note("release", at);
        var acted = held || (dragUsed && System.getTimer() - dragEnd < STOP_TO_RELEASE_MS);
        held = false;
        lifted();
        if (!acted) { press(at[0], at[1]); }
        return true;
    }

    protected function note(name as String, at as [Number, Number]) as Void {
        if (TOUCH_LOG) { System.println("#I " + System.getTimer() + " " + name + " " + at[0] + "," + at[1] + " n=" + drags + trace()); }
    }
}
