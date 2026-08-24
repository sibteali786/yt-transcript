import pytest

from yt_transcript.parsing import resolve_url


@pytest.mark.parametrize(
    "given,expected",
    [
        ("dQw4w9WgXcQ", "https://www.youtube.com/watch?v=dQw4w9WgXcQ"),
        (
            "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
            "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
        ),
        ("https://youtu.be/dQw4w9WgXcQ", "https://youtu.be/dQw4w9WgXcQ"),
        ("https://vimeo.com/76979871", "https://vimeo.com/76979871"),
        (
            "https://www.youtube.com/playlist?list=PLFsQleAmcuIiOMv4YDGjOsSNhCK3E0BuP",
            "https://www.youtube.com/playlist?list=PLFsQleAmcuIiOMv4YDGjOsSNhCK3E0BuP",
        ),
    ],
)
def test_resolve_url_expands_bare_youtube_ids_and_passes_urls_through(given, expected):
    assert resolve_url(given) == expected
