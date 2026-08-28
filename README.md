# yt-transcript

A local CLI that fetches a video's transcript as clean, plain-text prose — no browser, no web UI, just your shell.

Works with YouTube and any other site [yt-dlp](https://github.com/yt-dlp/yt-dlp) supports (Vimeo, Dailymotion, Twitter/X, Instagram, TikTok, and more) — though transcript availability depends entirely on whether the platform/video actually has captions.

## Features

- Prefers manual (human-written) captions, silently falls back to auto-generated ones
- Strips all VTT markup, timestamps, and duplicate rolling-caption lines — output is clean prose
- Generates a transcript via local speech-to-text (`faster-whisper`) for local files, or for remote videos with no captions (with `--transcribe`) — no cloud API, no API key
- Prints to stdout (pipeable) or writes to a file
- Lists available caption languages for a video
- Clear errors for missing captions, unavailable languages, or playlist URLs

## Installation

Requires [`uv`](https://docs.astral.sh/uv/) (a fast Python package/tool manager) and Python 3.11+ (required by the `faster-whisper` speech-to-text dependency).

### macOS

```bash
# install uv if you don't have it
curl -LsSf https://astral.sh/uv/install.sh | sh

git clone https://github.com/sibteali786/yt-transcript.git
cd yt-transcript
uv tool install --editable .
```

### Linux

Same as macOS:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh

git clone https://github.com/sibteali786/yt-transcript.git
cd yt-transcript
uv tool install --editable .
```

### Windows

Using PowerShell:

```powershell
# install uv if you don't have it
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"

git clone https://github.com/sibteali786/yt-transcript.git
cd yt-transcript
uv tool install --editable .
```

After any of the above, restart your shell (or re-source your profile) so the `yt-transcript` command is on your `PATH`. `uv tool install` puts it in a user-level bin directory (`~/.local/bin` on Linux/macOS, `%APPDATA%\uv\tools` equivalent on Windows) that `uv` adds to your `PATH` automatically — if it's not found, run `uv tool update-shell` and restart your shell again.

### Verify it worked

```bash
yt-transcript --help
```

### Updating later

Since it's installed with `--editable`, pulling the latest code is enough:

```bash
cd yt-transcript
git pull
```

To upgrade the `yt-dlp` dependency itself (recommended periodically, since YouTube/other sites change often):

```bash
uv tool upgrade yt-transcript
```

## Usage

```bash
yt-transcript <url-or-video-id-or-local-file> [--lang LANG] [--output FILE] [--list-langs] [--transcribe] [--model MODEL] [--device DEVICE]
```

### Examples

```bash
# Print a transcript to stdout
yt-transcript https://www.youtube.com/watch?v=dQw4w9WgXcQ

# Bare YouTube video ID also works
yt-transcript dQw4w9WgXcQ

# Request a specific language
yt-transcript dQw4w9WgXcQ --lang es

# Save to a file instead of printing
yt-transcript dQw4w9WgXcQ --output transcript.txt

# See what languages are available before picking one
yt-transcript dQw4w9WgXcQ --list-langs

# Any yt-dlp-supported site works the same way
yt-transcript https://vimeo.com/76979871
```

### Generating a transcript when none exists

Some videos have no caption track at all (common on non-YouTube platforms), and local files never have one in the caption-track sense. For these, generate a transcript via local speech-to-text instead:

```bash
# A local video/audio file is always transcribed via speech-to-text
yt-transcript ./my-video.mp4

# A remote video with no captions: opt in explicitly with --transcribe
yt-transcript https://www.instagram.com/reel/XXXXXXXXXXX/ --transcribe

# Without --transcribe, a caption-less remote video still just errors
yt-transcript https://www.instagram.com/reel/XXXXXXXXXXX/
# Error: no captions available for this video (pass --transcribe to generate one via speech-to-text)

# Pick a model size (bigger = more accurate, slower, larger download)
yt-transcript ./my-video.mp4 --model small

# Force CPU or CUDA instead of auto-detecting
yt-transcript ./my-video.mp4 --device cuda

# Force a language instead of auto-detecting
yt-transcript ./my-video.mp4 --lang es
```

Speech-to-text runs entirely locally via [`faster-whisper`](https://github.com/SYSTRAN/faster-whisper) — no cloud API, no API key. The first time you use a given `--model` size, its weights are downloaded and cached (tens of MB for `tiny`/`base`, up to ~3GB for `large-v3`); a stderr line notes this so it doesn't look like a hang. While transcribing, a progress bar (based on audio duration covered so far) is drawn on stderr. Downloaded audio used for the `--transcribe` remote fallback is discarded afterward, not kept.

### Full `--help` output

```
$ yt-transcript --help
usage: yt-transcript [-h] [--lang LANG] [--output OUTPUT] [--list-langs]
                     [--transcribe]
                     [--model {tiny,base,small,medium,large-v3}]
                     [--device {auto,cpu,cuda}]
                     url_or_id

Fetch a video's transcript as plain text (YouTube, Vimeo, and any other site
yt-dlp supports), or generate one via speech-to-text from a local file or URL.

positional arguments:
  url_or_id             Video URL, a bare YouTube video ID, or a path to a
                        local video/audio file

options:
  -h, --help            show this help message and exit
  --lang LANG           Language code (default: 'en' for captions, auto-detect
                        for speech-to-text)
  --output OUTPUT, -o OUTPUT
                        Write transcript to this file instead of stdout
  --list-langs          List available caption languages for the video and
                        exit
  --transcribe          Fall back to speech-to-text if no captions are
                        available for a remote video
  --model {tiny,base,small,medium,large-v3}
                        Speech-to-text model size (default: base)
  --device {auto,cpu,cuda}
                        Device to run speech-to-text on (default: auto)
```

## Notes & limitations

- **Playlists are not supported.** Pass a single video URL/ID.
- **Not every video has captions.** Especially on non-YouTube platforms — e.g. Instagram rarely exposes a real subtitle track, even for videos you can watch and hear fine. Use `--transcribe` (or a local file) to generate one instead.
- **Local files are always transcribed via speech-to-text**, never via embedded/sidecar subtitles, even if the file happens to carry one.
- **Some platforms require login** (Vimeo in particular, for many videos). This tool doesn't do authentication — if `yt-dlp` reports it needs cookies, that video is out of reach for now.
- The status line ("Using manual captions (en)" / "Using auto-generated captions (en)" / "Using speech-to-text (base model)...") is printed to **stderr**, so it won't pollute piped stdout output.

## Development

```bash
uv sync
uv run pytest
```

See `CONTEXT.md` for the project's domain glossary and design decisions.
