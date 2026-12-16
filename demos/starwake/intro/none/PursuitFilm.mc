import Toybox.Lang;
import Toybox.WatchUi;

class PursuitFilm extends WatchUi.View {
    function initialize() { View.initialize(); }
    function supported() as Boolean { return false; }
    function startFilm() as Boolean { return false; }
    function stopFilm() as Void {}
    function delayFilm(ms as Number) as Void {}
    function filmStarted() as Void {}
}
