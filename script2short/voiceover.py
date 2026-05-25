"""
Script2Short - Step 1: Voiceover Generation via ElevenLabs

Generates natural-sounding speech from script text and captures word-level
timestamps for caption syncing.

Key features:
- Sends text to ElevenLabs Text-to-Speech API
- Saves MP3 audio file
- Captures word-level timing data (start/end times for each word)
- Falls back to local Whisper transcription for timing if the API
  doesn't return timestamps (ElevenLabs v1 API limitation)
- Caches results so repeated runs skip API calls
"""

import json
import os
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import requests

from .utils import (
    cache_path,
    file_hash,
    load_config,
    load_json,
    log,
    require_api_key,
    save_json,
)

# ── Constants ──────────────────────────────────────────────────────────────

ELEVENLABS_BASE_URL = "https://api.elevenlabs.io/v1"
DEFAULT_VOICE_ID = "21m00Tcm4TlvDq8ikWAM"  # Rachel
DEFAULT_MODEL_ID = "eleven_multilingual_v2"


# ── Core Functions ─────────────────────────────────────────────────────────


def generate(
    text: str,
    voice_id: Optional[str] = None,
    model_id: Optional[str] = None,
    stability: float = 0.5,
    similarity_boost: float = 0.75,
    force: bool = False,
) -> Dict[str, Any]:
    """
    Generate voiceover audio and timing data from text.

    Args:
        text: The script text to vocalize.
        voice_id: ElevenLabs voice ID (default from env or Rachel).
        model_id: ElevenLabs model ID (default from env or multilingual_v2).
        stability: Voice stability (0.0-1.0).
        similarity_boost: Voice similarity (0.0-1.0).
        force: Re-generate even if cached.

    Returns:
        Dict with keys:
            - audio_path: Path to the generated MP3 file.
            - timestamps: List of word-level timing dicts.
            - duration_sec: Total audio duration in seconds.
    """
    voice_id = voice_id or os.getenv("ELEVENLABS_VOICE_ID", DEFAULT_VOICE_ID)
    model_id = model_id or os.getenv("ELEVENLABS_MODEL_ID", DEFAULT_MODEL_ID)

    api_key = require_api_key("ELEVENLABS_API_KEY")

    # Check cache
    script_hash = file_hash(text)
    cache_dir = cache_path(script_hash)
    audio_path = os.path.join(cache_dir, "voiceover.mp3")
    timing_path = os.path.join(cache_dir, "timestamps.json")

    if not force and os.path.exists(audio_path) and os.path.exists(timing_path):
        cached_timing = load_json(timing_path)
        if cached_timing:
            log(f"  ✓ Using cached voiceover (hash: {script_hash})")
            return {
                "audio_path": audio_path,
                "timestamps": cached_timing.get("words", []),
                "duration_sec": cached_timing.get("duration_sec", 0),
                "cached": True,
            }

    log(f"  🎤 Generating voiceover via ElevenLabs ({model_id})...")

    # ── Step A: Generate the audio via ElevenLabs TTS ────────────────────
    tts_url = f"{ELEVENLABS_BASE_URL}/text-to-speech/{voice_id}"
    headers = {
        "Accept": "audio/mpeg",
        "Content-Type": "application/json",
        "xi-api-key": api_key,
    }
    payload = {
        "text": text,
        "model_id": model_id,
        "voice_settings": {
            "stability": stability,
            "similarity_boost": similarity_boost,
        },
    }

    response = requests.post(tts_url, json=payload, headers=headers, timeout=120)
    response.raise_for_status()

    # Save MP3
    Path(audio_path).parent.mkdir(parents=True, exist_ok=True)
    with open(audio_path, "wb") as f:
        f.write(response.content)
    log(f"  ✓ Audio saved: {audio_path}")

    # ── Step B: Get timestamps ──────────────────────────────────────────
    # We use the v1 text-to-speech-with-timestamps endpoint
    timing_data = _fetch_timestamps(text, voice_id, model_id, api_key, stability, similarity_boost)

    # Fallback: if the timestamps endpoint fails or returns empty,
    # compute timing locally using Whisper
    if not timing_data or not timing_data.get("words"):
        log("  ⚠ Timestamps endpoint returned no data; falling back to Whisper...")
        timing_data = _fallback_whisper_timing(audio_path, text)

    # Save timestamps
    save_json(timing_path, timing_data)

    duration = timing_data.get("duration_sec", 0)
    log(f"  ✓ Timing data captured ({len(timing_data.get('words', []))} words, {duration:.1f}s)")

    return {
        "audio_path": audio_path,
        "timestamps": timing_data.get("words", []),
        "duration_sec": duration,
        "cached": False,
    }


# ── Timestamp Retrieval ────────────────────────────────────────────────────


def _fetch_timestamps(
    text: str,
    voice_id: str,
    model_id: str,
    api_key: str,
    stability: float = 0.5,
    similarity_boost: float = 0.75,
) -> Dict[str, Any]:
    """
    Fetch word-level timestamps from ElevenLabs v1 endpoint.
    Returns dict with 'words' (list of {word, start, end}) and 'duration_sec'.
    """
    url = f"{ELEVENLABS_BASE_URL}/text-to-speech/{voice_id}/with-timestamps"
    headers = {
        "Accept": "application/json",
        "Content-Type": "application/json",
        "xi-api-key": api_key,
    }
    payload = {
        "text": text,
        "model_id": model_id,
        "voice_settings": {
            "stability": stability,
            "similarity_boost": similarity_boost,
        },
    }

    try:
        resp = requests.post(url, json=payload, headers=headers, timeout=120)
        resp.raise_for_status()
        data = resp.json()

        words = []
        alignment = data.get("alignment", {})
        char_indices = alignment.get("char_start_times_seconds", [])
        characters = alignment.get("characters", [])

        # ElevenLabs returns character-level alignment; group into words
        if characters and char_indices:
            words = _chars_to_words(characters, char_indices)

        duration = data.get("audio", {}).get("duration_sec", 0)

        # Calculate duration from timestamps if not provided
        if not duration and words:
            duration = words[-1]["end"]

        return {
            "words": words,
            "duration_sec": duration,
            "source": "elevenlabs_with_timestamps",
        }

    except requests.RequestException as e:
        log(f"  ⚠ ElevenLabs timestamps request failed: {e}")
        return {"words": [], "duration_sec": 0, "source": "failed"}


def _chars_to_words(
    characters: List[str], char_times: List[float]
) -> List[Dict[str, Any]]:
    """
    Group character-level timestamps into words.
    Returns list of {word, start, end}.
    """
    words = []
    current_word = ""
    word_start = None

    for i, (ch, t) in enumerate(zip(characters, char_times)):
        if ch == " " or ch == "\n":
            if current_word:
                words.append({
                    "word": current_word,
                    "start": word_start,
                    "end": char_times[i - 1] if i > 0 else t,
                })
                current_word = ""
                word_start = None
        else:
            if word_start is None:
                word_start = t
            current_word += ch

    # Last word
    if current_word:
        words.append({
            "word": current_word,
            "start": word_start,
            "end": char_times[-1] if char_times else 0,
        })

    return words


# ── Local Whisper Fallback ─────────────────────────────────────────────────


def _fallback_whisper_timing(
    audio_path: str, original_text: str
) -> Dict[str, Any]:
    """
    Use local Whisper model to transcribe audio for word-level timing.
    This is a fallback when the ElevenLabs timestamps endpoint fails.
    """
    try:
        import whisper

        model_size = os.getenv("WHISPER_MODEL_SIZE", "base")
        log(f"  Loading Whisper model ({model_size})...")
        model = whisper.load_model(model_size)

        result = model.transcribe(audio_path, word_timestamps=True)

        words = []
        for segment in result.get("segments", []):
            for word_info in segment.get("words", []):
                words.append({
                    "word": word_info["word"].strip(),
                    "start": word_info["start"],
                    "end": word_info["end"],
                })

        duration = result.get("segments", [{}])[-1].get("end", 0) if result.get("segments") else 0

        return {
            "words": words,
            "duration_sec": duration,
            "source": "whisper_fallback",
        }

    except ImportError:
        log("  ⚠ Whisper not installed; skipping timing fallback.")
        # Estimate timing: ~4 words per second average
        words = original_text.split()
        avg_duration = len(words) / 4.0
        per_word = avg_duration / len(words) if words else 0
        estimated = [
            {"word": w, "start": i * per_word, "end": (i + 1) * per_word}
            for i, w in enumerate(words)
        ]
        return {
            "words": estimated,
            "duration_sec": avg_duration,
            "source": "estimated",
        }

    except Exception as e:
        log(f"  ⚠ Whisper transcription failed: {e}")
        return {"words": [], "duration_sec": 0, "source": "failed"}


# ── CLI / Standalone Test ──────────────────────────────────────────────────


def main():
    """Standalone test: generate voiceover from a text argument or file."""
    import argparse

    parser = argparse.ArgumentParser(description="Generate voiceover from text")
    parser.add_argument("--text", type=str, help="Text to speak")
    parser.add_argument("--file", type=str, help="File containing text")
    args = parser.parse_args()

    if args.file:
        with open(args.file, "r") as f:
            text = f.read().strip()
    elif args.text:
        text = args.text
    else:
        text = "This is a test of the Script2Short voiceover pipeline. " * 3

    result = generate(text)
    print(f"\n✅ Done!")
    print(f"   Audio: {result['audio_path']}")
    print(f"   Duration: {result['duration_sec']:.1f}s")
    print(f"   Words: {len(result['timestamps'])}")
    if result['timestamps'][:3]:
        print(f"   First words: {[w['word'] for w in result['timestamps'][:5]]}")


if __name__ == "__main__":
    main()