from lastfm_converter.models import Scrobble, Track


def test_track_creation():
    track = Track("Godspeed You! Black Emperor", "The Dead Flag Blues")
    assert track.artist == "Godspeed You! Black Emperor"
    assert track.title == "The Dead Flag Blues"


def test_track_optional_mbid():
    track = Track("Godspeed You! Black Emperor", "The Dead Flag Blues")
    assert track.mbid is None


def test_scrobble_creation():
    scrobble = Scrobble(
        Track("Godspeed You! Black Emperor", "The Dead Flag Blues"), 1704067200
    )
    assert scrobble.track == Track("Godspeed You! Black Emperor", "The Dead Flag Blues")
    assert scrobble.timestamp == 1704067200


def test_scrobble_optional_album():
    scrobble = Scrobble(
        Track("Godspeed You! Black Emperor", "The Dead Flag Blues"), 1704067200
    )
    assert scrobble.album is None
