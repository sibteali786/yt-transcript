import sys
from dataclasses import dataclass

from faster_whisper import WhisperModel
from faster_whisper.utils import _MODELS
from huggingface_hub import try_to_load_from_cache

_loaded_models: dict[tuple[str, str], WhisperModel] = {}

_BAR_WIDTH = 30


@dataclass(frozen=True)
class TranscribeOptions:
    """The knobs that travel together for a single speech-to-text run."""

    language: str | None
    model_size: str
    device: str = "auto"


def format_segments(texts: list[str]) -> str:
    """Join raw whisper segment texts into clean prose"""
    cleaned = [t.strip() for t in texts]
    cleaned = [t for t in cleaned if t]
    return "\n".join(cleaned)


def _is_model_cached(model_size: str) -> bool:
    repo_id = _MODELS.get(model_size)
    if repo_id is None:
        return False
    cached = try_to_load_from_cache(repo_id, filename="model.bin")
    return isinstance(cached, str)


def _get_model(model_size: str, device: str) -> WhisperModel:
    key = (model_size, device)
    if key not in _loaded_models:
        if not _is_model_cached(model_size):
            print(
                f"Downloading speech-to-text model '{model_size}' "
                "(first use, cached afterward)...",
                file=sys.stderr,
            )
        compute_type = "int8" if device == "cpu" else "default"
        _loaded_models[key] = WhisperModel(
            model_size, device=device, compute_type=compute_type
        )
    return _loaded_models[key]


def _print_progress(current: float, total: float) -> None:
    fraction = min(current / total, 1.0) if total > 0 else 0.0
    filled = int(_BAR_WIDTH * fraction)
    bar = "#" * filled + "-" * (_BAR_WIDTH - filled)
    print(f"\r[{bar}] {fraction * 100:5.1f}%", end="", file=sys.stderr, flush=True)


def transcribe_audio(path: str, options: TranscribeOptions) -> str:
    print(f"Using speech-to-text ({options.model_size} model)...", file=sys.stderr)
    model = _get_model(options.model_size, options.device)
    segments, info = model.transcribe(path, language=options.language)

    texts = []
    for segment in segments:
        texts.append(segment.text)
        _print_progress(segment.end, info.duration)
    print(file=sys.stderr)  # newline after the progress bar

    return format_segments(texts)
