import json

import ijson
import pytest

from lastfm_converter.importer import iter_scrobbles, parse_scrobble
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


def test_iter_scrobbles(tmp_path, record):
    path = tmp_path / "scrobbles.json"
    second_record = {**record, "name": "Reckoner"}
    data = [[record], [second_record]]
    path.write_text(json.dumps(data), encoding="utf-8")

    scrobbles = list(iter_scrobbles(path))

    assert len(scrobbles) == 2
    assert scrobbles[0].track.title == "Nude"
    assert scrobbles[1].track.title == "Reckoner"


def test_skip_invalid_record(tmp_path, record):
    path = tmp_path / "scrobbles.json"
    data = [[record, {}, record]]
    path.write_text(json.dumps(data), encoding="utf-8")

    scrobbles = list(iter_scrobbles(path))

    assert len(scrobbles) == 2


def test_log_invalid_record(tmp_path, record, caplog):
    path = tmp_path / "scrobbles.json"
    data = [[record, {}, record]]

    path.write_text(json.dumps(data), encoding="utf-8")

    list(iter_scrobbles(path))

    assert "Skipping invalid record 2: Invalid artist data" in caplog.text


def test_missing_file(tmp_path):
    path = tmp_path / "missing.json"
    with pytest.raises(FileNotFoundError):
        list(iter_scrobbles(path))


@pytest.mark.parametrize(
    "content, expected_exception",
    [
        ("[[{}]", ijson.JSONError),
        ("{}", ValueError),
        ("[{}]", ValueError),
        ("[[{}], {}]", ValueError),
    ],
    ids=["malformed", "object", "flat_array", "invalid_page"],
)
def test_invalid_json(tmp_path, content, expected_exception):
    path = tmp_path / "scrobbles.json"
    path.write_text(content, encoding="utf-8")

    with pytest.raises(expected_exception):
        list(iter_scrobbles(path))


@pytest.mark.parametrize(
    "data",
    [[], [[]], [[{}]]],
    ids=["empty_export", "empty_page", "all_invalid"],
)
def test_empty_export(tmp_path, data):
    path = tmp_path / "scrobbles.json"
    path.write_text(json.dumps(data), encoding="utf-8")

    with pytest.raises(ValueError, match="no valid scrobbles"):
        list(iter_scrobbles(path))
