import re

_CUE_TIMING_RE = re.compile(r"^\d{2}:\d{2}:\d{2}\.\d{3}\s*-->\s*\d{2}:\d{2}:\d{2}\.\d{3}")
_TAG_RE = re.compile(r"<[^>]*>")


def clean_vtt(raw: str) -> str:
    """Convert raw WEBVTT caption text into clean prose: no headers, timestamps,
    inline markup, or consecutive duplicate lines."""
    lines = []
    for line in raw.splitlines():
        line = line.strip()
        if not line:
            continue
        if line.startswith("WEBVTT") or line.startswith("Kind:") or line.startswith("Language:"):
            continue
        if _CUE_TIMING_RE.match(line):
            continue
        if line.isdigit():
            continue
        text = re.sub(r"\s+", " ", _TAG_RE.sub("", line)).strip()
        if not text:
            continue
        if lines and lines[-1] == text:
            continue
        lines.append(text)

    return "\n".join(lines)
