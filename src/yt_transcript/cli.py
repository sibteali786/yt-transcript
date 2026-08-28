import argparse
import sys
import tempfile
import urllib.request
from pathlib import Path

import yt_dlp

from yt_transcript.parsing import resolve_url
from yt_transcript.selection import (
    CaptionSource,
    LanguageUnavailableError,
    NoCaptionsError,
    select_track,
)
from yt_transcript.transcribe import TranscribeOptions, transcribe_audio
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


def _write_transcript(transcript: str, output: str | None) -> None:
    if output:
        with open(output, "w") as f:
            f.write(transcript + "\n")
    else:
        print(transcript)


def _transcribe_remote(url: str, options: TranscribeOptions) -> str:
    with tempfile.TemporaryDirectory() as tmpdir:
        outtmpl = f"{tmpdir}/audio.%(ext)s"
        opts = {
            "format": "bestaudio/best",
            "outtmpl": outtmpl,
            "quiet": True,
            "no_warnings": True,
            "noplaylist": True,
        }
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=True)
            audio_path = ydl.prepare_filename(info)
        return transcribe_audio(audio_path, options)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="yt-transcript",
        description="Fetch a video's transcript as plain text (YouTube, Vimeo, and any other site yt-dlp supports), or generate one via speech-to-text from a local file or URL.",
    )
    parser.add_argument(
        "url_or_id",
        help="Video URL, a bare YouTube video ID, or a path to a local video/audio file",
    )
    parser.add_argument(
        "--lang",
        default=None,
        help="Language code (default: 'en' for captions, auto-detect for speech-to-text)",
    )
    parser.add_argument(
        "--output", "-o", help="Write transcript to this file instead of stdout"
    )
    parser.add_argument(
        "--list-langs",
        action="store_true",
        help="List available caption languages for the video and exit",
    )
    parser.add_argument(
        "--transcribe",
        action="store_true",
        help="Fall back to speech-to-text if no captions are available for a remote video",
    )
    parser.add_argument(
        "--model",
        default="base",
        choices=["tiny", "base", "small", "medium", "large-v3"],
        help="Speech-to-text model size (default: base)",
    )
    parser.add_argument(
        "--device",
        default="auto",
        choices=["auto", "cpu", "cuda"],
        help="Device to run speech-to-text on (default: auto)",
    )
    return parser


def main() -> None:
    parser = _build_parser()
    args = parser.parse_args()
    transcribe_options = TranscribeOptions(
        language=args.lang, model_size=args.model, device=args.device
    )

    local_path = Path(args.url_or_id)
    if local_path.is_file():
        transcript = transcribe_audio(str(local_path), transcribe_options)
        _write_transcript(transcript, args.output)
        return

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

    caption_lang = args.lang or "en"

    try:
        track = select_track(subtitles, automatic_captions, caption_lang)
    except NoCaptionsError:
        if args.transcribe:
            transcript = _transcribe_remote(url, transcribe_options)
            _write_transcript(transcript, args.output)
            return
        print(
            "Error: no captions available for this video "
            "(pass --transcribe to generate one via speech-to-text)",
            file=sys.stderr,
        )
        sys.exit(1)
    except LanguageUnavailableError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    source_label = (
        "manual" if track.source == CaptionSource.MANUAL else "auto-generated"
    )
    print(f"Using {source_label} captions ({caption_lang})", file=sys.stderr)

    raw_vtt = _fetch_vtt(track.url)
    transcript = clean_vtt(raw_vtt)

    _write_transcript(transcript, args.output)


if __name__ == "__main__":
    main()
