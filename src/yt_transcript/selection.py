from dataclasses import dataclass
from enum import Enum


class CaptionSource(Enum):
    MANUAL = "manual"
    AUTOMATIC = "automatic"


@dataclass(frozen=True)
class Track:
    url: str
    source: CaptionSource


class NoCaptionsError(Exception):
    """Raised when a video has no captions in any language or kind."""


class LanguageUnavailableError(Exception):
    """Raised when the requested language isn't available, manual or automatic."""

    def __init__(self, requested_lang: str, available_languages: list[str]):
        self.requested_lang = requested_lang
        self.available_languages = available_languages
        super().__init__(
            f"No captions available in '{requested_lang}'. "
            f"Available languages: {', '.join(sorted(available_languages))}"
        )


def _best_format(tracks: list[dict]) -> dict:
    # Some videos offer both a direct .vtt file and a segmented m3u8 playlist
    # of .vtt chunks (protocol "m3u8_native"). We want the direct file: a
    # single request that returns the actual captions, not a manifest.
    direct_vtt = [t for t in tracks if t.get("ext") == "vtt" and t.get("protocol") != "m3u8_native"]
    if direct_vtt:
        return direct_vtt[0]

    any_vtt = [t for t in tracks if t.get("ext") == "vtt"]
    if any_vtt:
        return any_vtt[0]

    return tracks[0]


def select_track(subtitles: dict, automatic_captions: dict, lang: str) -> Track:
    """Pick the caption track to use: manual preferred, automatic as fallback,
    for the given language. Raises LanguageUnavailableError or NoCaptionsError."""
    if lang in subtitles and subtitles[lang]:
        return Track(url=_best_format(subtitles[lang])["url"], source=CaptionSource.MANUAL)

    if lang in automatic_captions and automatic_captions[lang]:
        return Track(
            url=_best_format(automatic_captions[lang])["url"], source=CaptionSource.AUTOMATIC
        )

    available = set(subtitles.keys()) | set(automatic_captions.keys())
    if not available:
        raise NoCaptionsError("No captions available for this video.")

    raise LanguageUnavailableError(lang, sorted(available))
