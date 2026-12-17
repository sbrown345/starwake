import Toybox.Lang;
import Toybox.WatchUi;

class StarwakeDelegate extends TouchControls {
    private var view as StarwakeView;

    function initialize(v as StarwakeView) {
        TouchControls.initialize();
        view = v;
    }

    function onKeyPressed(event as WatchUi.KeyEvent) as Boolean {
        var key = event.getKey();
        if (key == WatchUi.KEY_ENTER) {
            view.action();
        } else if (key == WatchUi.KEY_UP) {
            view.move(-1);
        } else if (key == WatchUi.KEY_DOWN) {
            view.move(1);
        } else {
            return false;
        }
        return true;
    }

    function press(x as Number, y as Number) as Void { view.tap(x, y); }

    function onSwipe(event as WatchUi.SwipeEvent) as Boolean {
        var dir = event.getDirection();
        if (dir == WatchUi.SWIPE_LEFT) { view.move(-1); }
        else if (dir == WatchUi.SWIPE_RIGHT) { view.move(1); }
        else { return false; }
        return true;
    }

    function onMenu() as Boolean {
        view.openMenu();
        return true;
    }

    function onBack() as Boolean {
        return view.back();
    }
}
