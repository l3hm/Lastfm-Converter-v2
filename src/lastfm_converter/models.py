from dataclasses import dataclass


@dataclass(frozen=True)
class Track:
    artist: str
    title: str
    mbid: str | None = None


@dataclass(frozen=True)
class Scrobble:
    track: Track
    timestamp: int
    album: str | None = None
