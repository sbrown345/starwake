import Toybox.Application;
import Toybox.Lang;
import Toybox.WatchUi;

class StarwakeApp extends Application.AppBase {
    function initialize() {
        AppBase.initialize();
    }

    function getInitialView() as [WatchUi.Views] or [WatchUi.Views, WatchUi.InputDelegates] {
        var intro = new PursuitView(true);
        if (intro.supported()) { return [intro, new PursuitControls(intro)]; }
        var view = new RaceView();
        return [view, new RaceControls(view)];
    }
}
