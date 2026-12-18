import Toybox.Lang;
import Toybox.WatchUi;

class PursuitFilm extends WatchUi.View {
    private var layer as WatchUi.AnimationLayer?;

    function initialize() {
        View.initialize();
    }

    function supported() as Boolean {
        return (WatchUi has :AnimationLayer) && (self has :addLayer);
    }

    function startFilm() as Boolean {
        var film = new WatchUi.AnimationLayer(Rez.Drawables.PursuitIntro, null);
        addLayer(film);
        layer = film;
        return film.play(null);
    }

    function stopFilm() as Void {
        var film = layer;
        if (film != null) {
            layer = null;
            film.stop();
            removeLayer(film);
        }
    }
}
