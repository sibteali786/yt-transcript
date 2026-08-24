# yt-transcript

A local CLI that fetches a YouTube video's transcript as clean prose text.

## Glossary

**Transcript**
The clean prose text of a video's spoken content: markup, cue timestamps, and
duplicate rolling-caption lines all stripped out. This is the tool's output —
never the raw caption file.

**Manual captions**
Human-written captions uploaded by the video owner. Preferred source for a
Transcript when available.

**Auto-generated captions** (auto captions)
YouTube's speech-to-text captions, generated automatically. Used as the
fallback source when Manual captions don't exist for the requested language.

**Video identifier**
What the user passes on the command line to name a video: a full watch URL, a
short `youtu.be` URL, or a bare 11-character video ID. Playlist URLs are not
a supported Video identifier (out of scope for v1).

## Decisions

- Caption source preference: Manual captions first, Auto-generated captions
  as fallback, silently — noted on stderr, not stdout.
- Language is never silently substituted: if the requested `--lang` isn't
  available, the tool errors and lists the available language codes rather
  than returning a Transcript in the wrong language.
- Playlists, multiple videos, and timestamped output are explicitly out of
  scope for v1.
