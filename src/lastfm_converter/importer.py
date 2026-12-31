from lastfm_converter.models import Scrobble, Track


def parse_scrobble(record: dict) -> Scrobble | None:

    if record.get("@attr", {}).get("nowplaying") == "true":
        return None

    artist = record["artist"]["#text"]
    title = record["name"]
    mbid = record.get("mbid") or None
    timestamp = int(record["date"]["uts"])
    album = (record.get("album") or {}).get("#text") or None

    track = Track(artist, title, mbid)
    scrobble = Scrobble(track, timestamp, album)

    return scrobble
