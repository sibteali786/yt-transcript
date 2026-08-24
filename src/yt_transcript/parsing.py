import re
from urllib.parse import parse_qs, urlparse

_VIDEO_ID_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")


class PlaylistNotSupportedError(ValueError):
    """Raised when the given input identifies a playlist rather than a single video."""


def extract_video_id(url_or_id: str) -> str:
    """Resolve a video identifier (URL or bare ID) to an 11-character video ID.

    Raises PlaylistNotSupportedError for playlist URLs, ValueError otherwise.
    """
    if _VIDEO_ID_RE.match(url_or_id):
        return url_or_id

    parsed = urlparse(url_or_id)
    query = parse_qs(parsed.query)

    if parsed.hostname in {"youtu.be"}:
        video_id = parsed.path.lstrip("/")
        if _VIDEO_ID_RE.match(video_id):
            return video_id

    if parsed.hostname and "youtube.com" in parsed.hostname:
        if parsed.path == "/playlist":
            raise PlaylistNotSupportedError(
                "Playlist URLs are not supported; pass a single video URL or ID."
            )
        if "list" in query:
            raise PlaylistNotSupportedError(
                "Playlist URLs are not supported; pass a single video URL or ID."
            )
        if parsed.path == "/watch" and "v" in query:
            video_id = query["v"][0]
            if _VIDEO_ID_RE.match(video_id):
                return video_id
        if parsed.path.startswith("/shorts/"):
            video_id = parsed.path.removeprefix("/shorts/")
            if _VIDEO_ID_RE.match(video_id):
                return video_id

    raise ValueError(f"Could not extract a video ID from: {url_or_id!r}")
