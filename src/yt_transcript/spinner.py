"""A minimal stderr spinner for blocking calls with no incremental progress."""

import sys
import threading
import time

_FRAMES = "|/-\\"
_INTERVAL = 0.1


class Spinner:
    """Shows a spinner with elapsed time on stderr while a block runs.

    Only actually spins if stderr is a TTY; otherwise it's a no-op (so piped
    output and log files don't get filled with carriage-return junk).
    """

    def __init__(self, message: str):
        self.message = message
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._active = sys.stderr.isatty()

    def _spin(self) -> None:
        start = time.monotonic()
        i = 0
        while not self._stop.is_set():
            elapsed = time.monotonic() - start
            frame = _FRAMES[i % len(_FRAMES)]
            print(
                f"\r{frame} {self.message} ({elapsed:.0f}s)",
                end="",
                file=sys.stderr,
                flush=True,
            )
            i += 1
            self._stop.wait(_INTERVAL)

    def __enter__(self) -> "Spinner":
        if self._active:
            self._thread = threading.Thread(target=self._spin, daemon=True)
            self._thread.start()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        if self._active and self._thread is not None:
            self._stop.set()
            self._thread.join()
            # Clear the spinner line.
            print("\r" + " " * (len(self.message) + 12) + "\r", end="", file=sys.stderr)
