"""Selective speech policy plus local multilingual Piper TTS.

The module keeps the existing public functions used by the voice API:
- prepare_speech(text): returns a decision dictionary.
- sanitize_forced_speech(text): cleans text for an explicit read-aloud request.
- synthesize_speech(text): creates WAV audio with Piper.

It also exposes should_speak(response_text, metadata=None) for callers that
want a simple suitability decision.
"""
from __future__ import annotations

import asyncio
import io
import re
import threading
import wave
from pathlib import Path
from typing import Any, Mapping

from piper import PiperVoice

from app.core.config import (
    PIPER_VOICE_EN,
    PIPER_VOICE_HI,
    PIPER_VOICE_TE,
    TTS_MAX_CHARS,
    TTS_MAX_SENTENCES,
)

_voice_cache: dict[str, PiperVoice] = {}
_voice_lock = threading.Lock()

# Hard safety limit for explicit read-aloud requests. The normal response
# limit is still controlled by TTS_MAX_CHARS in app.core.config.
FORCED_TTS_MAX_CHARS = 2000
DEFAULT_SUMMARY_SENTENCES = 2

_FENCED_CODE_RE = re.compile(r"```[\w.+-]*\s*\n?[\s\S]*?```", re.MULTILINE)
_MARKDOWN_LINK_RE = re.compile(r"(?<!!)\[([^\]]+)\]\((?:https?://|mailto:)[^)]+\)")
_MARKDOWN_IMAGE_RE = re.compile(r"!\[([^\]]*)\]\([^)]+\)")
_URL_RE = re.compile(r"https?://\S+|www\.\S+", re.IGNORECASE)
_WINDOWS_PATH_RE = re.compile(r"\b[A-Za-z]:\\(?:[^\\\s]+\\?)+")
_UNIX_PATH_RE = re.compile(r"(?<!\w)/(?:[\w.-]+/)+[\w.-]*")
_INLINE_CODE_RE = re.compile(r"`{1,2}([^`\n]+)`{1,2}")
_TABLE_SEPARATOR_RE = re.compile(r"^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)+\|?\s*$")
_KEY_VALUE_RE = re.compile(r"^\s*[\w.-]{1,50}\s*:\s*(?:['\"{\[]|[\w.-])")
_BULLET_RE = re.compile(r"(?m)^\s*(?:[-*+]|\d+[.)])\s+")


def _config_limit(value: Any, fallback: int) -> int:
    try:
        parsed = int(value)
        return parsed if parsed > 0 else fallback
    except (TypeError, ValueError):
        return fallback


def _metadata_flag(metadata: Mapping[str, Any] | None, *keys: str) -> bool:
    if not metadata:
        return False
    return any(bool(metadata.get(key)) for key in keys)


def _looks_like_structured_dump(text: str) -> bool:
    """Detect standalone JSON-like and YAML/key-value payloads."""
    stripped = (text or "").strip()
    if not stripped:
        return False

    # Whole-response JSON/object/array payload.
    if (
        (stripped.startswith("{") and stripped.endswith("}"))
        or (stripped.startswith("[") and stripped.endswith("]"))
    ):
        return True

    lines = [line for line in stripped.splitlines() if line.strip()]
    if len(lines) >= 3:
        yaml_like = sum(1 for line in lines if _KEY_VALUE_RE.match(line))
        # Require repeated key/value structure; ordinary bullet lists and
        # prose with an occasional colon should remain eligible for speech.
        if yaml_like >= max(3, int(len(lines) * 0.65)):
            return True

    return False


def _replace_technical_symbols(text: str) -> str:
    """Turn common operators into words that sound natural when spoken."""
    replacements = (
        (r"<=>", " is equivalent to "),
        (r"<=", " is less than or equal to "),
        (r">=", " is greater than or equal to "),
        (r"!=", " is not equal to "),
        (r"==", " equals "),
        (r"=>", " leads to "),
        (r"->", " to "),
        (r"\\", " "),
        (r"&", " and "),
        (r"\+", " plus "),
        (r"(?<!\w)=", " equals "),
        (r"\*", " "),
        (r"\|", " "),
        (r"~", " approximately "),
    )
    result = text
    for pattern, replacement in replacements:
        result = re.sub(pattern, replacement, result)
    return result


def _clean_markdown(text: str, *, code_placeholder: str) -> tuple[str, int]:
    """Remove formatting while preserving useful natural-language content."""
    raw = text or ""
    code_blocks = list(_FENCED_CODE_RE.finditer(raw))
    if code_blocks:
        raw = _FENCED_CODE_RE.sub(f" {code_placeholder} ", raw)

    raw = _MARKDOWN_IMAGE_RE.sub(r"\1", raw)
    raw = _MARKDOWN_LINK_RE.sub(r"\1", raw)
    raw = _URL_RE.sub("", raw)
    raw = _INLINE_CODE_RE.sub(r"\1", raw)

    # Remove table rows and Markdown table separator rows.
    kept_lines: list[str] = []
    table_line_count = 0
    for line in raw.splitlines():
        if _TABLE_SEPARATOR_RE.match(line):
            table_line_count += 1
            continue
        if line.count("|") >= 2:
            table_line_count += 1
            continue
        kept_lines.append(line)

    raw = "\n".join(kept_lines)

    # Remove heading/list/quote markers, emphasis markers and HTML tags.
    raw = re.sub(r"(?m)^\s*#{1,6}\s*", "", raw)
    raw = _BULLET_RE.sub("", raw)
    raw = re.sub(r"(?m)^\s*>\s?", "", raw)
    raw = re.sub(r"[*_~]", "", raw)
    raw = re.sub(r"</?[^>]+>", " ", raw)

    # Paths and long file locations are rarely useful when read aloud.
    raw = _WINDOWS_PATH_RE.sub(" ", raw)
    raw = _UNIX_PATH_RE.sub(" ", raw)

    raw = _replace_technical_symbols(raw)
    raw = re.sub(r"\s+", " ", raw).strip()
    return raw, table_line_count


def _split_sentences(text: str) -> list[str]:
    if not text:
        return []
    return [
        part.strip()
        for part in re.split(r"(?<=[.!?])\s+", text)
        if part.strip()
    ]


def _truncate_at_word(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    clipped = text[:limit].rsplit(" ", 1)[0].strip()
    if not clipped:
        clipped = text[:limit].strip()
    return clipped.rstrip(" ,;:-") + "."


def _make_brief_summary(text: str, max_chars: int, max_sentences: int) -> str:
    """Create a short extractive spoken summary from the answer's prose."""
    sentences = _split_sentences(text)
    if not sentences:
        return ""

    selected = " ".join(sentences[:max(1, min(DEFAULT_SUMMARY_SENTENCES, max_sentences))])
    return _truncate_at_word(selected, max_chars)


def sanitize_forced_speech(text: str) -> str:
    """Clean text for an explicit user-requested read-aloud action.

    Code contents, table rows, URLs and Markdown syntax are not read verbatim.
    The final hard limit prevents accidental synthesis of huge responses.
    """
    cleaned, table_count = _clean_markdown(
        text,
        code_placeholder="The answer includes a code example.",
    )
    if table_count:
        cleaned = f"{cleaned} The detailed table is available in the chat.".strip()
    return _truncate_at_word(cleaned, FORCED_TTS_MAX_CHARS)


def prepare_speech(
    text: str,
    metadata: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Decide whether and what part of an assistant response should be spoken.

    Optional metadata:
      input_mode: "voice" or "text"; text input is always text-only.
      voice_mode / enabled: disable speech when explicitly false.
      force / read_aloud: explicit user request to read the answer.
      max_chars / max_sentences: per-request overrides for normal speech.
    """
    raw = (text or "").strip()

    if not raw:
        return {
            "should_speak": False,
            "reason": "empty_response",
            "speech_text": "",
        }

    input_mode = str((metadata or {}).get("input_mode", "")).lower()
    if input_mode in {"text", "typed", "keyboard"}:
        return {
            "should_speak": False,
            "reason": "text_input",
            "speech_text": "",
        }

    if metadata is not None:
        if metadata.get("voice_mode") is False or metadata.get("enabled") is False:
            return {
                "should_speak": False,
                "reason": "voice_output_disabled_by_user",
                "speech_text": "",
            }

    force = _metadata_flag(metadata, "force", "read_aloud", "explicit_read_aloud")
    if force:
        forced_text = sanitize_forced_speech(raw)
        return {
            "should_speak": bool(forced_text),
            "reason": "user_requested",
            "speech_text": forced_text,
        }

    if _looks_like_structured_dump(raw):
        return {
            "should_speak": False,
            "reason": "structured_payload",
            "speech_text": "",
        }

    max_chars = _config_limit(
        (metadata or {}).get("max_chars", TTS_MAX_CHARS),
        _config_limit(TTS_MAX_CHARS, 1200),
    )
    max_sentences = _config_limit(
        (metadata or {}).get("max_sentences", TTS_MAX_SENTENCES),
        _config_limit(TTS_MAX_SENTENCES, 5),
    )

    cleaned, table_line_count = _clean_markdown(
        raw,
        code_placeholder="The answer also includes a code example on screen.",
    )

    has_large_table = table_line_count >= 3
    if has_large_table:
        if len(cleaned) < 45:
            cleaned = (
                "The answer contains a detailed table. "
                "Please review the table in the chat."
            )
        else:
            cleaned = (
                f"{cleaned} "
                "The detailed table is available in the chat."
            ).strip()

    if not cleaned:
        return {
            "should_speak": False,
            "reason": "no_speakable_text",
            "speech_text": "",
        }

    sentences = _split_sentences(cleaned)
    is_long = len(cleaned) > max_chars or len(sentences) > max_sentences

    if is_long or has_large_table:
        summary = _make_brief_summary(
            cleaned,
            max_chars=max_chars,
            max_sentences=min(max_sentences, DEFAULT_SUMMARY_SENTENCES),
        )
        if not summary:
            summary = "The answer is lengthy. Please review the full response in the chat."
        return {
            "should_speak": True,
            "reason": "spoken_summary",
            "speech_text": summary,
        }

    return {
        "should_speak": True,
        "reason": "eligible",
        "speech_text": cleaned,
    }


def should_speak(
    response_text: str,
    metadata: Mapping[str, Any] | None = None,
) -> bool:
    """Return only the suitability decision for callers that need a bool."""
    return bool(prepare_speech(response_text, metadata)["should_speak"])


def _detect_piper_voice(text: str) -> tuple[str, str]:
    """Choose Hindi or Telugu by script; otherwise use English."""
    telugu_count = sum(
        "\u0c00" <= char <= "\u0c7f"
        for char in text
    )

    devanagari_count = sum(
        "\u0900" <= char <= "\u097f"
        for char in text
    )

    latin_count = sum(
        char.isascii() and char.isalpha()
        for char in text
    )

    if telugu_count > 0 and telugu_count >= devanagari_count:
        return PIPER_VOICE_TE, "te"

    if devanagari_count > 0:
        return PIPER_VOICE_HI, "hi"

    if latin_count > 0:
        return PIPER_VOICE_EN, "en"

    return PIPER_VOICE_EN, "en_fallback"


def _load_voice(model_path: str) -> PiperVoice:
    path = Path(model_path)

    if not path.is_file():
        raise RuntimeError(
            f"Piper voice model not found: {path}. "
            "Download the required .onnx and matching .onnx.json "
            "files using the voice download instructions."
        )

    key = str(path.resolve())

    if key not in _voice_cache:
        with _voice_lock:
            if key not in _voice_cache:
                _voice_cache[key] = PiperVoice.load(key)

    return _voice_cache[key]


def _synthesize_sync(text: str) -> tuple[bytes, str]:
    model_path, language = _detect_piper_voice(text)
    voice = _load_voice(model_path)
    output = io.BytesIO()

    with wave.open(output, "wb") as wav_file:
        voice.synthesize_wav(text, wav_file)

    return output.getvalue(), language


async def synthesize_speech(text: str) -> bytes:
    if not text or not text.strip():
        raise ValueError("There is no text to synthesize.")

    try:
        audio_bytes, _language = await asyncio.to_thread(
            _synthesize_sync,
            text.strip(),
        )
        return audio_bytes
    except Exception as exc:
        raise RuntimeError(
            "Local Piper speech synthesis failed: "
            f"{type(exc).__name__}: {str(exc)[:400]}"
        ) from exc
