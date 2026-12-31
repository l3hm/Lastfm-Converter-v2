import pytest

from lastfm_converter.importer import parse_scrobble
from lastfm_converter.models import Scrobble, Track


@pytest.fixture
def record():
    return {
        "artist": {"#text": "Radiohead"},
        "name": "Nude",
        "album": {"#text": "In Rainbows"},
        "mbid": "example-id",
        "date": {"uts": "1704067200"},
    }


def test_parse_scrobble(record):
    scrobble = parse_scrobble(record)
    assert scrobble == Scrobble(
        Track("Radiohead", "Nude", "example-id"), 1704067200, "In Rainbows"
    )


def test_empty_optional_fields(record):
    record["album"]["#text"] = ""
    record["mbid"] = ""
    scrobble = parse_scrobble(record)
    assert scrobble.album is None
    assert scrobble.track.mbid is None


def test_missing_album(record):
    del record["album"]
    scrobble = parse_scrobble(record)
    assert scrobble.album is None


def test_null_album(record):
    record["album"] = None
    scrobble = parse_scrobble(record)
    assert scrobble.album is None


def test_skip_now_playing(record):
    record["@attr"] = {"nowplaying": "true"}
    del record["date"]
    scrobble = parse_scrobble(record)
    assert scrobble is None
