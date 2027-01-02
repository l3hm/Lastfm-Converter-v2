import json
from pathlib import Path

import ijson
import pytest

from lastfm_converter.database import (
    get_connection,
    get_or_create_track,
    import_history,
    initialize_database,
    insert_scrobble,
)
from lastfm_converter.models import Scrobble, Track


@pytest.fixture
def connection():
    conn = get_connection(Path(":memory:"))
    try:
        initialize_database(conn)
        yield conn
    finally:
        conn.close()


def test_create_track(connection):
    track = Track("Radiohead", "Nude", "example-id")
    track_id = get_or_create_track(connection, track)
    assert isinstance(track_id, int)


def test_duplicate_track(connection):
    track1 = Track("Radiohead", "Nude", "example-id")
    track2 = Track("Radiohead", "Nude", "example-id")
    track_id1 = get_or_create_track(connection, track1)
    track_id2 = get_or_create_track(connection, track2)

    assert track_id1 == track_id2


def test_different_tracks(connection):
    track1 = Track("Radiohead", "Nude", "example-id")
    track2 = Track("Radiohead", "Reckoner", "example-id")
    track_id1 = get_or_create_track(connection, track1)
    track_id2 = get_or_create_track(connection, track2)

    assert track_id1 != track_id2


def test_insert_scrobble(connection):
    track = Track("Radiohead", "Nude", "example-id")
    scrobble = Scrobble(track, 1704067200, "In Rainbows")
    insert_scrobble(connection, scrobble)

    row = connection.execute("SELECT COUNT(*) FROM scrobbles").fetchone()

    count = row[0]

    assert count == 1


def test_multiple_scrobbles_same_track(connection):
    track = Track("Radiohead", "Nude", "example-id")
    scrobble1 = Scrobble(track, 1704067200, "In Rainbows")
    scrobble2 = Scrobble(track, 1704067210, "Compilation")

    insert_scrobble(connection, scrobble1)
    insert_scrobble(connection, scrobble2)

    track_count = connection.execute("SELECT COUNT(*) FROM tracks").fetchone()[0]

    scrobble_count = connection.execute("SELECT COUNT(*) FROM scrobbles").fetchone()[0]

    assert track_count == 1
    assert scrobble_count == 2


@pytest.fixture
def record():
    return {
        "artist": {"#text": "Radiohead"},
        "name": "Nude",
        "date": {"uts": "1704067200"},
    }


def test_reimport_history(connection, tmp_path, record):
    path = tmp_path / "scrobbles.json"
    second_play = record.copy()
    second_play["date"] = {"uts": "1704067210"}

    data = [[record, second_play]]
    path.write_text(json.dumps(data), encoding="utf-8")

    first_count = import_history(connection, path)
    second_count = import_history(connection, path)

    rows = connection.execute("SELECT timestamp FROM scrobbles ORDER BY timestamp")
    timestamps = rows.fetchall()

    assert first_count == 2
    assert second_count == 2
    assert len(timestamps) == 2
    assert timestamps[0][0] == 1704067200
    assert timestamps[1][0] == 1704067210


def test_reimport_preserves_track_ids(connection, tmp_path, record):
    path = tmp_path / "scrobbles.json"
    second_track = record.copy()
    second_track["name"] = "Reckoner"

    data = [[record, second_track]]
    path.write_text(json.dumps(data), encoding="utf-8")
    import_history(connection, path)

    query = "SELECT track_id FROM scrobbles ORDER BY id"
    original_ids = connection.execute(query).fetchall()

    data = [[second_track, record]]
    path.write_text(json.dumps(data), encoding="utf-8")
    import_history(connection, path)

    new_ids = connection.execute(query).fetchall()

    assert len(original_ids) == 2
    assert len(new_ids) == 2
    assert original_ids[0] != original_ids[1]
    assert new_ids[0] == original_ids[1]
    assert new_ids[1] == original_ids[0]


def test_import_rollback(connection, tmp_path, record):
    path = tmp_path / "scrobbles.json"
    data = [[record]]
    path.write_text(json.dumps(data), encoding="utf-8")
    import_history(connection, path)

    original_tracks = connection.execute("SELECT * FROM tracks").fetchall()
    original_scrobbles = connection.execute("SELECT * FROM scrobbles").fetchall()

    record["name"] = "Reckoner"
    incomplete_json = "[" + json.dumps([record])
    path.write_text(incomplete_json, encoding="utf-8")

    with pytest.raises(ijson.JSONError):
        import_history(connection, path)

    tracks = connection.execute("SELECT * FROM tracks").fetchall()
    scrobbles = connection.execute("SELECT * FROM scrobbles").fetchall()

    assert tracks == original_tracks
    assert scrobbles == original_scrobbles
