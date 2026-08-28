# yt-transcript

A local CLI that fetches a video's transcript as clean prose text, for
YouTube and any other site `yt-dlp` supports (Vimeo, Twitter/X, etc.).

## Glossary

**Transcript**
The clean prose text of a video's spoken content: markup, cue timestamps, and
duplicate rolling-caption lines all stripped out. This is the tool's output —
never the raw caption file.

**Manual captions**
Human-written captions uploaded by the video owner. Preferred source for a
Transcript when available.

**Auto-generated captions** (auto captions)
Speech-to-text captions generated automatically by the source platform. Used
as the fallback source when Manual captions don't exist for the requested
language.

**Video identifier**
What the user passes on the command line to name a video: a URL for any site
`yt-dlp` supports, or (as a YouTube-specific convenience) a bare
11-character YouTube video ID. Playlist URLs are not a supported Video
identifier (out of scope for v1) — detected generically from yt-dlp's
result shape, not by matching platform-specific URL patterns.

## Decisions

- Caption source preference: Manual captions first, Auto-generated captions
  as fallback, silently — noted on stderr, not stdout.
- Language is never silently substituted: if the requested `--lang` isn't
  available, the tool errors and lists the available language codes rather
  than returning a Transcript in the wrong language.
- Playlists, multiple videos, and timestamped output are explicitly out of
  scope for v1.
- Local files (a path that resolves via `Path.is_file()`) are always
  transcribed via speech-to-text — never via embedded/sidecar subtitle
  extraction, even if the file has one. Reading embedded/sidecar subtitles
  is a possible future feature, not v1.
- Speech-to-text model downloads (first use per model size) print an
  explicit heads-up to stderr before starting, since these can be large
  (tens of MB to ~3GB) and a silent multi-minute pause would look like a
  hang.
- A Transcript is a Transcript regardless of source (captions vs.
  speech-to-text) — no separate vocabulary. Only the stderr status line
  distinguishes how it was produced (e.g. "manual captions" / "auto-generated
  captions" / "speech-to-text").
- Downloaded audio (for the `--transcribe` remote fallback) is temp-and-
  discard only: written to a temp dir, used, then removed. No option to
  keep it in v1.
- `--model` choices are not pre-validated against hardware; CPU inference
  works for every size, just slower for larger ones. Whatever
  `faster-whisper` raises is what surfaces.
- `--lang` has no default: unset means auto-detect for speech-to-text, but
  the caption-selection path explicitly substitutes `en` when `--lang` is
  unset, preserving the caption path's original behavior.
- `--device` (`auto`/`cpu`/`cuda`, default `auto`) lets the user pick the
  inference device for speech-to-text, since CUDA is meaningfully faster
  than CPU when available. Not pre-validated either — if CUDA is requested
  but unavailable, whatever `faster-whisper`/CTranslate2 raises surfaces.

## Future considerations

- Reading embedded/sidecar subtitles from local files (e.g. an `.mp4` with
  an embedded track, or a sidecar `.srt`/`.vtt`) instead of always running
  speech-to-text on local input.
- `--keep-audio` (or similar) to retain the audio downloaded during the
  `--transcribe` remote fallback instead of discarding it.
- Revisiting OpenAI's Whisper API as an alternative engine to
  `faster-whisper` if local inference speed becomes a real pain point.
