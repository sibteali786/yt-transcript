# yt-transcript

A local CLI that fetches a video's transcript as clean, plain-text prose — no browser, no web UI, just your shell.

Works with YouTube and any other site [yt-dlp](https://github.com/yt-dlp/yt-dlp) supports (Vimeo, Dailymotion, Twitter/X, Instagram, TikTok, and more) — though transcript availability depends entirely on whether the platform/video actually has captions.

## Features

- Prefers manual (human-written) captions, silently falls back to auto-generated ones
- Strips all VTT markup, timestamps, and duplicate rolling-caption lines — output is clean prose
- Prints to stdout (pipeable) or writes to a file
- Lists available caption languages for a video
- Clear errors for missing captions, unavailable languages, or playlist URLs

## Installation

Requires [`uv`](https://docs.astral.sh/uv/) (a fast Python package/tool manager) and Python 3.10+.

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
yt-transcript <url-or-video-id> [--lang LANG] [--output FILE] [--list-langs]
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

### Full `--help` output

```
$ yt-transcript --help
usage: yt-transcript [-h] [--lang LANG] [--output OUTPUT] [--list-langs]
                     url_or_id

Fetch a video's transcript as plain text (YouTube, Vimeo, and any other site
yt-dlp supports).

positional arguments:
  url_or_id            Video URL, or a bare YouTube video ID

options:
  -h, --help           show this help message and exit
  --lang LANG          Caption language code (default: en)
  --output, -o OUTPUT  Write transcript to this file instead of stdout
  --list-langs         List available caption languages for the video and exit
```

## Notes & limitations

- **Playlists are not supported.** Pass a single video URL/ID.
- **Not every video has captions.** Especially on non-YouTube platforms — e.g. Instagram rarely exposes a real subtitle track, even for videos you can watch and hear fine.
- **Some platforms require login** (Vimeo in particular, for many videos). This tool doesn't do authentication — if `yt-dlp` reports it needs cookies, that video is out of reach for now.
- The status line ("Using manual captions (en)" / "Using auto-generated captions (en)") is printed to **stderr**, so it won't pollute piped stdout output.

## Development

```bash
uv sync
uv run pytest
```

See `CONTEXT.md` for the project's domain glossary and design decisions.
