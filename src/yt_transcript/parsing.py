import re

_YOUTUBE_ID_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")


def resolve_url(url_or_id: str) -> str:
    """Resolve a CLI argument into the URL to hand to yt-dlp.

    A bare 11-character YouTube video ID is expanded to a full watch URL, as a
    convenience for the common case; anything else (a URL for YouTube or any
    other site yt-dlp supports) is passed through unchanged.
    """
    if _YOUTUBE_ID_RE.match(url_or_id):
        return f"https://www.youtube.com/watch?v={url_or_id}"
    return url_or_id
