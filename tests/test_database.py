from pathlib import Path

import pytest

from lastfm_converter.database import (
    get_connection,
    get_or_create_track,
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
