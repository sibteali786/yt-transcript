from yt_transcript.transcribe import format_segments


def test_joins_and_strips_segments():
    assert format_segments(["  hello ", "world  "]) == "hello\nworld"


def test_drops_empty_segments():
    assert format_segments(["hello", "  ", "", "world"]) == "hello\nworld"


def test_empty_input_returns_empty_string():
    assert format_segments([]) == ""
