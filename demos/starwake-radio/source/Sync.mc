import Toybox.Communications;
import Toybox.Lang;
import Toybox.Media;

class AlbumSync extends Communications.SyncDelegate {
    private var pending as String?;

    function initialize() {
        SyncDelegate.initialize();
    }

    function isSyncNeeded() as Boolean {
        return cachedTracks().size() < TITLES.size();
    }

    function onStartSync() as Void {
        pending = null;
        downloadNext();
    }

    private function downloadNext() as Void {
        var tracks = cachedTracks();
        if (pending != null && !tracks.hasKey(pending)) {
            Communications.notifySyncComplete("Missing track: " + pending);
            return;
        }
        Communications.notifySyncProgress(100 * tracks.size() / TITLES.size());
        for (var i = 0; i < TITLES.size(); ++i) {
            var title = TITLES[i];
            if (!tracks.hasKey(title)) {
                pending = title;
                Communications.makeWebRequest(BASE_URL + FILES[i], null, {
                    :method => Communications.HTTP_REQUEST_METHOD_GET,
                    :responseType => Communications.HTTP_RESPONSE_CONTENT_TYPE_AUDIO,
                    :mediaEncoding => Media.ENCODING_MP3
                }, method(:downloaded));
                return;
            }
        }
        pending = null;
        Communications.notifySyncComplete(null);
    }

    function downloaded(code as Number, data as Communications.ContentType?) as Void {
        if (pending == null) {
            return;
        }
        if (code != 200) {
            Communications.notifySyncComplete(pending + " failed (" + code + ")");
            return;
        }
        downloadNext();
    }

    function onStopSync() as Void {
        pending = null;
        Communications.cancelAllRequests();
        Communications.notifySyncComplete(null);
    }
}
