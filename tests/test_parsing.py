import pytest

from yt_transcript.parsing import PlaylistNotSupportedError, extract_video_id


@pytest.mark.parametrize(
    "given,expected",
    [
        ("dQw4w9WgXcQ", "dQw4w9WgXcQ"),
        ("https://www.youtube.com/watch?v=dQw4w9WgXcQ", "dQw4w9WgXcQ"),
        ("https://youtube.com/watch?v=dQw4w9WgXcQ", "dQw4w9WgXcQ"),
        ("https://youtu.be/dQw4w9WgXcQ", "dQw4w9WgXcQ"),
        ("https://www.youtube.com/watch?v=dQw4w9WgXcQ&t=42s", "dQw4w9WgXcQ"),
        ("https://m.youtube.com/watch?v=dQw4w9WgXcQ", "dQw4w9WgXcQ"),
        ("https://www.youtube.com/shorts/dQw4w9WgXcQ", "dQw4w9WgXcQ"),
    ],
)
def test_extract_video_id_accepts_supported_forms(given, expected):
    assert extract_video_id(given) == expected


def test_extract_video_id_rejects_playlist_urls():
    with pytest.raises(PlaylistNotSupportedError):
        extract_video_id(
            "https://www.youtube.com/playlist?list=PLFsQleAmcuIiOMv4YDGjOsSNhCK3E0BuP"
        )


def test_extract_video_id_rejects_watch_url_with_playlist_param():
    with pytest.raises(PlaylistNotSupportedError):
        extract_video_id(
            "https://www.youtube.com/watch?v=dQw4w9WgXcQ&list=PLFsQleAmcuIiOMv4YDGjOsSNhCK3E0BuP"
        )


def test_extract_video_id_rejects_garbage():
    with pytest.raises(ValueError):
        extract_video_id("not a url or id")
