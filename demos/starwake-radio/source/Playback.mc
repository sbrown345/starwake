import Toybox.Application;
import Toybox.Lang;
import Toybox.Media;

class RadioPlayback extends Media.ContentDelegate {
    private var playlist as Playlist;

    function initialize(start as PersistableType) {
        ContentDelegate.initialize();
        playlist = new Playlist(start);
    }

    function getContentIterator() as Media.ContentIterator? {
        return playlist.get() == null ? null : playlist;
    }
}

class Playlist extends Media.ContentIterator {
    private var songs as Array<Media.Content> = [];
    private var index as Number = 0;

    function initialize(start as PersistableType) {
        ContentIterator.initialize();
        var tracks = cachedTracks();
        for (var i = 0; i < TITLES.size(); ++i) {
            var title = TITLES[i];
            var song = tracks[title];
            if (song != null) {
                if (title.equals(start)) {
                    index = songs.size();
                }
                songs.add(song);
            }
        }
    }

    function canSkip() as Boolean {
        return songs.size() > 1;
    }

    function shuffling() as Boolean {
        return false;
    }

    function getPlaybackProfile() as Media.PlaybackProfile? {
        var profile = new Media.PlaybackProfile();
        profile.playbackControls = [
            Media.PLAYBACK_CONTROL_PLAYBACK,
            Media.PLAYBACK_CONTROL_PREVIOUS,
            Media.PLAYBACK_CONTROL_NEXT
        ];
        profile.requirePlaybackNotification = false;
        profile.skipPreviousThreshold = 5;
        return profile;
    }

    private function selectSong(offset as Number, advance as Boolean) as Media.Content? {
        var count = songs.size();
        if (count == 0) {
            return null;
        }
        var selected = (index + offset + count) % count;
        if (advance) {
            index = selected;
        }
        return songs[selected];
    }

    function get() as Media.Content? {
        return selectSong(0, false);
    }

    function peekNext() as Media.Content? {
        return selectSong(1, false);
    }

    function peekPrevious() as Media.Content? {
        return selectSong(-1, false);
    }

    function next() as Media.Content? {
        return selectSong(1, true);
    }

    function previous() as Media.Content? {
        return selectSong(-1, true);
    }
}
