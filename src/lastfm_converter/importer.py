import logging
from collections.abc import Iterator
from pathlib import Path

import ijson

from lastfm_converter.models import Scrobble, Track

logger = logging.getLogger(__name__)


def _required_text(value: object, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string.")
    return value


def _optional_text(value: object, field: str) -> str | None:
    if value is not None and not isinstance(value, str):
        raise ValueError(f"{field} must be a string.")
    return value or None


def _parse_timestamp(date: object) -> int:
    if not isinstance(date, dict):
        raise TypeError("Invalid date data.")

    timestamp = date.get("uts")
    if isinstance(timestamp, bool) or not isinstance(timestamp, (str, int)):
        raise TypeError("Invalid timestamp type.")

    try:
        return int(timestamp)
    except ValueError:
        raise ValueError("Invalid timestamp value.") from None


def _parse_album(album: object) -> str | None:
    if album is not None and not isinstance(album, dict):
        raise ValueError("Invalid album data.")
    return _optional_text((album or {}).get("#text"), "Album")


def _validate_structure(events):
    for prefix, event, value in events:
        if prefix in ("", "item") and event not in ("start_array", "end_array"):
            raise ValueError("Expected an array of scrobble pages.")

        yield prefix, event, value


def parse_scrobble(record: dict) -> Scrobble | None:
    if not isinstance(record, dict):
        raise TypeError("Record must be of type dict.")

    attributes = record.get("@attr", {})
    if not isinstance(attributes, dict):
        raise TypeError("Invalid attribute data.")
    if attributes.get("nowplaying") == "true":
        return None

    artist_data = record.get("artist")
    if not isinstance(artist_data, dict):
        raise TypeError("Invalid artist data.")

    artist = _required_text(artist_data.get("#text"), "Artist")
    title = _required_text(record.get("name"), "Title")
    timestamp = _parse_timestamp(record.get("date"))
    mbid = _optional_text(record.get("mbid"), "MBID")
    album = _parse_album(record.get("album"))

    return Scrobble(Track(artist, title, mbid), timestamp, album)


def iter_scrobbles(path: Path) -> Iterator[Scrobble]:
    found_scrobble = False
    with path.open("rb") as file:
        events = _validate_structure(ijson.parse(file))
        items = ijson.items(events, "item.item")

        for index, item in enumerate(items, start=1):
            try:
                scrobble = parse_scrobble(item)
            except (TypeError, ValueError) as error:
                logger.warning("Skipping invalid record %d: %s", index, error)
                continue

            if scrobble is not None:
                found_scrobble = True
                yield scrobble

    if not found_scrobble:
        raise ValueError("Export contains no valid scrobbles.")
