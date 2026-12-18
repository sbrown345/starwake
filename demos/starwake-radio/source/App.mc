import Toybox.Application;
import Toybox.Communications;
import Toybox.Lang;
import Toybox.Media;
import Toybox.WatchUi;

class RadioApp extends Application.AudioContentProviderApp {
    function initialize() {
        AudioContentProviderApp.initialize();
    }

    function getProviderIconInfo() as Media.ProviderIconInfo? {
        return new Media.ProviderIconInfo(Rez.Drawables.Crest, 0xff693a);
    }

    function getPlaybackConfigurationView() as [Views] or [Views, InputDelegates] {
        var menu = new WatchUi.Menu2({:title => "Starwake Radio"});
        var tracks = cachedTracks();
        if (tracks.size() < TITLES.size()) {
            var status = tracks.size() + " of " + TITLES.size() + " offline";
            menu.addItem(new WatchUi.MenuItem("Sync album", status, :sync, null));
        }
        for (var i = 0; i < TITLES.size(); ++i) {
            var title = TITLES[i];
            if (tracks.hasKey(title)) {
                menu.addItem(new WatchUi.MenuItem(title, null, title, null));
            }
        }
        return [menu, new RadioMenu()];
    }

    function getSyncConfigurationView() as [Views] or [Views, InputDelegates] {
        return getPlaybackConfigurationView();
    }

    function getSyncDelegate() as Communications.SyncDelegate? {
        return new AlbumSync();
    }

    function getContentDelegate(args as PersistableType) as Media.ContentDelegate {
        return new RadioPlayback(args);
    }
}

class RadioMenu extends WatchUi.Menu2InputDelegate {
    function initialize() {
        Menu2InputDelegate.initialize();
    }

    function onSelect(item as WatchUi.MenuItem) as Void {
        var id = item.getId();
        if (id == :sync) {
            Communications.startSync();
        } else if (id instanceof String) {
            Media.startPlayback(id);
        }
    }
}

function cachedTracks() as Dictionary<String, Media.Content> {
    var tracks = {} as Dictionary<String, Media.Content>;
    var refs = Media.getContentRefIter({:contentType => Media.CONTENT_TYPE_AUDIO, :shuffle => false});
    var ref = refs.next();
    while (ref != null) {
        var song = Media.getCachedContentObj(ref);
        var title = song.getMetadata().title;
        if (TITLES.indexOf(title) >= 0) {
            tracks[title] = song;
        }
        ref = refs.next();
    }
    return tracks;
}
