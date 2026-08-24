from yt_transcript.vtt import clean_vtt


def test_strips_header_and_timestamps():
    raw = """WEBVTT
Kind: captions
Language: en

00:00:00.000 --> 00:00:02.000
Hello there

00:00:02.000 --> 00:00:04.000
General Kenobi
"""
    assert clean_vtt(raw) == "Hello there\nGeneral Kenobi"


def test_strips_inline_markup_tags():
    raw = """WEBVTT

00:00:00.000 --> 00:00:02.000
<c>Hello</c> <00:00:00.500><c> there</c>
"""
    assert clean_vtt(raw) == "Hello there"


def test_dedupes_consecutive_repeated_lines():
    raw = """WEBVTT

00:00:00.000 --> 00:00:02.000
Hello there

00:00:02.000 --> 00:00:04.000
Hello there

00:00:04.000 --> 00:00:06.000
General Kenobi
"""
    assert clean_vtt(raw) == "Hello there\nGeneral Kenobi"


def test_ignores_position_and_alignment_cue_settings():
    raw = """WEBVTT

00:00:00.000 --> 00:00:02.000 position:50% align:middle
Hello there
"""
    assert clean_vtt(raw) == "Hello there"


def test_empty_input_yields_empty_output():
    assert clean_vtt("WEBVTT\n") == ""
