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
