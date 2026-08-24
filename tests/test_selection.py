import pytest

from yt_transcript.selection import CaptionSource, NoCaptionsError, LanguageUnavailableError, select_track


def test_prefers_manual_over_automatic():
    subtitles = {"en": [{"ext": "vtt", "url": "manual-en"}]}
    automatic_captions = {"en": [{"ext": "vtt", "url": "auto-en"}]}
    track = select_track(subtitles, automatic_captions, "en")
    assert track.url == "manual-en"
    assert track.source == CaptionSource.MANUAL


def test_falls_back_to_automatic_when_manual_missing():
    subtitles = {}
    automatic_captions = {"en": [{"ext": "vtt", "url": "auto-en"}]}
    track = select_track(subtitles, automatic_captions, "en")
    assert track.url == "auto-en"
    assert track.source == CaptionSource.AUTOMATIC


def test_prefers_vtt_ext_when_multiple_formats_offered():
    subtitles = {"en": [{"ext": "srv3", "url": "srv3-en"}, {"ext": "vtt", "url": "vtt-en"}]}
    track = select_track(subtitles, {}, "en")
    assert track.url == "vtt-en"


def test_prefers_direct_vtt_over_segmented_m3u8_vtt():
    subtitles = {
        "en": [
            {"ext": "vtt", "protocol": "m3u8_native", "url": "m3u8-playlist"},
            {"ext": "json3", "url": "json3-en"},
            {"ext": "vtt", "url": "direct-vtt-en"},
        ]
    }
    track = select_track(subtitles, {}, "en")
    assert track.url == "direct-vtt-en"


def test_raises_language_unavailable_listing_available_languages():
    subtitles = {"es": [{"ext": "vtt", "url": "manual-es"}]}
    automatic_captions = {"fr": [{"ext": "vtt", "url": "auto-fr"}]}
    with pytest.raises(LanguageUnavailableError) as exc_info:
        select_track(subtitles, automatic_captions, "en")
    assert set(exc_info.value.available_languages) == {"es", "fr"}


def test_raises_no_captions_error_when_nothing_exists():
    with pytest.raises(NoCaptionsError):
        select_track({}, {}, "en")
