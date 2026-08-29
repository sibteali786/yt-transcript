"""Best-effort clipboard support with no third-party dependency."""

import shutil
import subprocess

# Each candidate is (command, args-that-read-stdin).
_CANDIDATES = [
    ("pbcopy", []),
    ("wl-copy", []),
    ("xclip", ["-selection", "clipboard"]),
    ("xsel", ["--clipboard", "--input"]),
    ("clip", []),
]


def copy_to_clipboard(text: str) -> bool:
    """Copy text to the system clipboard. Returns True on success, False if
    no supported clipboard tool is available or the copy failed."""
    for command, extra_args in _CANDIDATES:
        path = shutil.which(command)
        if not path:
            continue
        try:
            subprocess.run(
                [path, *extra_args],
                input=text.encode("utf-8"),
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            return True
        except (subprocess.CalledProcessError, OSError):
            continue
    return False
