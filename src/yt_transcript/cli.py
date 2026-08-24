import argparse
import sys
import urllib.request

import yt_dlp

from yt_transcript.parsing import PlaylistNotSupportedError, extract_video_id
from yt_transcript.selection import (
    CaptionSource,
    LanguageUnavailableError,
    NoCaptionsError,
    select_track,
)
from yt_transcript.vtt import clean_vtt


def _extract_info(video_id: str) -> dict:
    opts = {
        "skip_download": True,
        "writesubtitles": True,
        "writeautomaticsub": True,
        "quiet": True,
        "no_warnings": True,
    }
    with yt_dlp.YoutubeDL(opts) as ydl:
        return ydl.extract_info(f"https://www.youtube.com/watch?v={video_id}", download=False)


def _fetch_vtt(url: str) -> str:
    with urllib.request.urlopen(url) as response:
        return response.read().decode("utf-8")


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="yt-transcript", description="Fetch a YouTube video's transcript as plain text."
    )
    parser.add_argument("url_or_id", help="YouTube video URL or bare video ID")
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

    try:
        video_id = extract_video_id(args.url_or_id)
    except (PlaylistNotSupportedError, ValueError) as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    try:
        info = _extract_info(video_id)
    except yt_dlp.utils.DownloadError as e:
        print(f"Error: could not fetch video info: {e}", file=sys.stderr)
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
