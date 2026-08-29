import argparse
import re
import socket
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

import yt_dlp

from yt_transcript.clipboard import copy_to_clipboard
from yt_transcript.parsing import resolve_url
from yt_transcript.selection import (
    CaptionSource,
    LanguageUnavailableError,
    NoCaptionsError,
    select_track,
)
from yt_transcript.spinner import Spinner
from yt_transcript.transcribe import TranscribeOptions, transcribe_audio
from yt_transcript.vtt import clean_vtt

# Per-attempt network timeout, and how many times to retry a timed-out or
# transiently-failed network call before giving up.
NETWORK_TIMEOUT = 15
MAX_RETRIES = 3
RETRY_BASE_DELAY = 2.0

# Exceptions that indicate a transient/network problem worth retrying, as
# opposed to e.g. a 404 or an invalid URL, which won't fix itself on retry.
_RETRYABLE_ERRORS = (
    socket.timeout,
    TimeoutError,
    urllib.error.URLError,
    yt_dlp.utils.DownloadError,
)


class IsPlaylistError(Exception):
    """Raised when the URL identifies a playlist rather than a single video."""


class NetworkError(Exception):
    """Raised after all retries on a network call are exhausted."""


# Patterns that indicate no working network connection at all, mapped to a
# single friendly message instead of the raw OS-level error text.
_DNS_FAILURE_RE = re.compile(
    r"Name or service not known|Temporary failure in name resolution"
    r"|getaddrinfo failed|nodename nor servname provided",
    re.IGNORECASE,
)


def _clean_error(e: Exception) -> str:
    """Reduce a yt-dlp/urllib exception to a short, user-facing message."""
    text = str(e)
    if _DNS_FAILURE_RE.search(text):
        return "no internet connection detected"
    if isinstance(e, (socket.timeout, TimeoutError)):
        return "the connection timed out"
    # yt-dlp errors look like "ERROR: [youtube] <id>: <message> (caused by ...)".
    text = re.sub(r"^ERROR:\s*(\[\w+\]\s*[\w-]+:\s*)?", "", text)
    text = re.sub(r"\s*\(caused by.*\)$", "", text)
    return text.strip()


class _QuietLogger:
    """Swallows yt-dlp's own stderr error/warning printing.

    We surface failures ourselves (via _with_retry / _clean_error), so
    letting yt-dlp print its raw, multi-line error text as well is just
    noise and duplication for the user.
    """

    def debug(self, msg):
        pass

    def warning(self, msg):
        pass

    def error(self, msg):
        pass


def _with_retry(func, description: str):
    """Run func() with exponential-backoff retries on transient network errors.

    Shows a spinner with elapsed time while each attempt is in flight, so a
    slow-but-not-yet-failed call still gives the user visible feedback.
    """
    last_clean = ""
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            with Spinner(description.capitalize() + "..."):
                return func()
        except _RETRYABLE_ERRORS as e:
            last_clean = _clean_error(e)
            if attempt == MAX_RETRIES:
                raise NetworkError(
                    f"{description} failed ({last_clean}) after {MAX_RETRIES} "
                    "attempts. Check your internet connection and try again."
                ) from e
            delay = RETRY_BASE_DELAY * (2 ** (attempt - 1))
            print(
                f"Warning: {description} failed ({last_clean}), "
                f"retrying in {delay:.0f}s (attempt {attempt}/{MAX_RETRIES})...",
                file=sys.stderr,
            )
            time.sleep(delay)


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
        "socket_timeout": NETWORK_TIMEOUT,
        "logger": _QuietLogger(),
    }

    def _do_extract():
        with yt_dlp.YoutubeDL(opts) as ydl:
            # Cheap preliminary probe (process=False): identifies whether the
            # URL is a playlist without yet resolving every entry in it,
            # which for a genuine playlist URL can be slow or unbounded.
            preliminary = ydl.extract_info(url, download=False, process=False)
            if preliminary.get("_type") == "playlist":
                raise IsPlaylistError()
            return ydl.process_ie_result(preliminary, download=False)

    return _with_retry(_do_extract, "fetching video info")


def _fetch_vtt(url: str) -> str:
    def _do_fetch():
        with urllib.request.urlopen(url, timeout=NETWORK_TIMEOUT) as response:
            return response.read().decode("utf-8")

    return _with_retry(_do_fetch, "fetching captions")


_PREVIEW_CHARS = 300


def _summarize(transcript: str, clipboard_ok: bool) -> str:
    chars = len(transcript)
    words = len(transcript.split())
    lines = transcript.count("\n") + 1 if transcript else 0
    preview = transcript[:_PREVIEW_CHARS].rstrip()
    truncated = "..." if chars > _PREVIEW_CHARS else ""
    clipboard_note = (
        "full transcript copied to clipboard"
        if clipboard_ok
        else "no clipboard tool found, run with --full or -o to get the full text"
    )
    return (
        f"{preview}{truncated}\n\n"
        f"[{chars} characters, {words} words, {lines} lines — {clipboard_note}]"
    )


def _write_transcript(
    transcript: str, output: str | None, full: bool = False
) -> None:
    clipboard_ok = copy_to_clipboard(transcript)

    if output:
        with open(output, "w") as f:
            f.write(transcript + "\n")
    elif full:
        print(transcript)
    else:
        print(_summarize(transcript, clipboard_ok))


def _download_progress_hook(d: dict) -> None:
    if d["status"] == "downloading":
        total = d.get("total_bytes") or d.get("total_bytes_estimate")
        downloaded = d.get("downloaded_bytes", 0)
        if total:
            pct = downloaded / total * 100
            print(f"\rDownloading audio... {pct:5.1f}%", end="", file=sys.stderr)
        else:
            mb = downloaded / (1024 * 1024)
            print(f"\rDownloading audio... {mb:.1f} MB", end="", file=sys.stderr)
    elif d["status"] == "finished":
        print("\rDownloading audio... done.", file=sys.stderr)


def _transcribe_remote(url: str, options: TranscribeOptions) -> str:
    with tempfile.TemporaryDirectory() as tmpdir:
        outtmpl = f"{tmpdir}/audio.%(ext)s"
        opts = {
            "format": "bestaudio/best",
            "outtmpl": outtmpl,
            "quiet": True,
            "no_warnings": True,
            "noplaylist": True,
            "socket_timeout": NETWORK_TIMEOUT,
            "progress_hooks": [_download_progress_hook],
            "logger": _QuietLogger(),
        }

        def _do_download():
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(url, download=True)
                return ydl.prepare_filename(info)

        audio_path = _with_retry(_do_download, "downloading audio")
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
        "--full",
        action="store_true",
        help="Print the full transcript to stdout instead of a preview + summary",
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
        _write_transcript(transcript, args.output, args.full)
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
    except NetworkError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    except yt_dlp.utils.YoutubeDLError as e:
        print(f"Error: could not fetch video info ({_clean_error(e)})", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        # yt-dlp's site-specific extractors sometimes raise raw exceptions
        # (not YoutubeDLError) when a platform's page layout changes.
        print(f"Error: could not fetch video info ({_clean_error(e)})", file=sys.stderr)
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
            try:
                transcript = _transcribe_remote(url, transcribe_options)
            except NetworkError as e:
                print(f"Error: {e}", file=sys.stderr)
                sys.exit(1)
            _write_transcript(transcript, args.output, args.full)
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

    try:
        raw_vtt = _fetch_vtt(track.url)
    except NetworkError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    transcript = clean_vtt(raw_vtt)

    _write_transcript(transcript, args.output, args.full)


if __name__ == "__main__":
    main()
