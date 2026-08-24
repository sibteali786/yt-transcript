import argparse
import sys
import urllib.request

import yt_dlp

from yt_transcript.parsing import resolve_url
from yt_transcript.selection import (
    CaptionSource,
    LanguageUnavailableError,
    NoCaptionsError,
    select_track,
)
from yt_transcript.vtt import clean_vtt


class IsPlaylistError(Exception):
    """Raised when the URL identifies a playlist rather than a single video."""


def _extract_info(url: str) -> dict:
    opts = {
        "skip_download": True,
        "writesubtitles": True,
        "writeautomaticsub": True,
        "quiet": True,
        "no_warnings": True,
        # A "watch?v=X&list=Y" URL names one video, not a playlist request;
        # without this yt-dlp resolves the whole (sometimes huge/endless) list.
        "noplaylist": True,
    }
    with yt_dlp.YoutubeDL(opts) as ydl:
        # Cheap preliminary probe (process=False): identifies whether the URL
        # is a playlist without yet resolving every entry in it, which for a
        # genuine playlist URL can be slow or unbounded.
        preliminary = ydl.extract_info(url, download=False, process=False)
        if preliminary.get("_type") == "playlist":
            raise IsPlaylistError()
        return ydl.process_ie_result(preliminary, download=False)


def _fetch_vtt(url: str) -> str:
    with urllib.request.urlopen(url) as response:
        return response.read().decode("utf-8")


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="yt-transcript",
        description="Fetch a video's transcript as plain text (YouTube, Vimeo, and any other site yt-dlp supports).",
    )
    parser.add_argument("url_or_id", help="Video URL, or a bare YouTube video ID")
    parser.add_argument("--lang", default="en", help="Caption language code (default: en)")
    parser.add_argument("--output", "-o", help="Write transcript to this file instead of stdout")
    parser.add_argument(
        "--list-langs",
        action="store_true",
        help="List available caption languages for the video and exit",
    )
    return parser


def main() -> None:
    parser = _build_parser()
    args = parser.parse_args()

    url = resolve_url(args.url_or_id)

    try:
        info = _extract_info(url)
    except IsPlaylistError:
        print(
            "Error: this looks like a playlist URL; pass a single video URL instead.",
            file=sys.stderr,
        )
        sys.exit(1)
    except yt_dlp.utils.YoutubeDLError as e:
        print(f"Error: could not fetch video info: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        # yt-dlp's site-specific extractors sometimes raise raw exceptions
        # (not YoutubeDLError) when a platform's page layout changes.
        print(f"Error: could not fetch video info ({e})", file=sys.stderr)
        sys.exit(1)

    subtitles = info.get("subtitles") or {}
    automatic_captions = info.get("automatic_captions") or {}

    if args.list_langs:
        available = sorted(set(subtitles.keys()) | set(automatic_captions.keys()))
        if not available:
            print("Error: no captions available for this video", file=sys.stderr)
            sys.exit(1)
        for lang in available:
            print(lang)
        return

    try:
        track = select_track(subtitles, automatic_captions, args.lang)
    except NoCaptionsError:
        print("Error: no captions available for this video", file=sys.stderr)
        sys.exit(1)
    except LanguageUnavailableError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    source_label = "manual" if track.source == CaptionSource.MANUAL else "auto-generated"
    print(f"Using {source_label} captions ({args.lang})", file=sys.stderr)

    raw_vtt = _fetch_vtt(track.url)
    transcript = clean_vtt(raw_vtt)

    if args.output:
        with open(args.output, "w") as f:
            f.write(transcript + "\n")
    else:
        print(transcript)


if __name__ == "__main__":
    main()
