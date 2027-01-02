import sqlite3
from pathlib import Path

from lastfm_converter.importer import iter_scrobbles
from lastfm_converter.models import Scrobble, Track


def get_connection(path: Path) -> sqlite3.Connection:
    connection = sqlite3.connect(path)
    connection.execute("PRAGMA foreign_keys = ON")

    return connection


def initialize_database(connection: sqlite3.Connection) -> None:

    connection.executescript("""
        CREATE TABLE IF NOT EXISTS tracks (
            id INTEGER PRIMARY KEY, 
            artist TEXT NOT NULL,
            title TEXT NOT NULL,
            mbid TEXT,
            UNIQUE (artist, title)
        );

        CREATE TABLE IF NOT EXISTS scrobbles (
            id INTEGER PRIMARY KEY,
            track_id INTEGER NOT NULL,
            timestamp INTEGER NOT NULL,
            album TEXT,
            FOREIGN KEY (track_id) REFERENCES tracks(id)
        );

        CREATE INDEX IF NOT EXISTS idx_scrobbles_timestamp ON scrobbles(timestamp);

        CREATE INDEX IF NOT EXISTS idx_scrobbles_track_id ON scrobbles(track_id);
    """)


def get_or_create_track(connection: sqlite3.Connection, track: Track) -> int:

    # creates track
    connection.execute(
        "INSERT INTO tracks (artist, title, mbid) VALUES (?, ?, ?) ON CONFLICT (artist, title) DO NOTHING",
        (track.artist, track.title, track.mbid),
    )

    row = connection.execute(
        "SELECT id FROM tracks WHERE artist = ? AND title = ?",
        (track.artist, track.title),
    ).fetchone()

    return row[0]


def insert_scrobble(connection: sqlite3.Connection, scrobble: Scrobble) -> None:

    track_id = get_or_create_track(connection, scrobble.track)

    connection.execute(
        "INSERT INTO scrobbles (track_id, timestamp, album) VALUES (?, ?, ?)",
        (track_id, scrobble.timestamp, scrobble.album),
    )


# returns number of successful imports
def import_history(connection: sqlite3.Connection, path: Path) -> int:

    counter = 0

    with connection:
        connection.execute("DELETE FROM scrobbles")
        for scrobble in iter_scrobbles(path):
            insert_scrobble(connection, scrobble)
            counter += 1

    return counter
