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


def test_invalid_record():
    with pytest.raises(TypeError):
        parse_scrobble(None)


def test_missing_artist(record):
    del record["artist"]

    with pytest.raises(TypeError):
        parse_scrobble(record)


def test_empty_artist(record):
    record["artist"]["#text"] = "   "

    with pytest.raises(ValueError):
        parse_scrobble(record)


def test_empty_title(record):
    record["name"] = ""

    with pytest.raises(ValueError):
        parse_scrobble(record)


def test_missing_date(record):
    del record["date"]

    with pytest.raises(TypeError):
        parse_scrobble(record)


@pytest.mark.parametrize(
    "timestamp, expected_exception",
    [
        ("hello", ValueError),
        (True, TypeError),
        (12.5, TypeError),
    ],
    ids=["invalid_string", "boolean", "float"],
)
def test_invalid_timestamp(record, timestamp, expected_exception):
    record["date"]["uts"] = timestamp

    with pytest.raises(expected_exception):
        parse_scrobble(record)
