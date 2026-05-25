"""
Script2Short - Step 3: Video Assembly & Audio Mixing
                  Step 4: Caption Generation & Overlay

Stitches together voiceover audio with matched visual clips, adds optional
background music, overlays social-style captions, and renders the final
vertical short-form video.

Key features:
- Syncs visual clips to voiceover duration (trim/loop as needed)
- Optional background music with configurable volume
- Social-style captions: 1-3 bold words at a time, high-contrast outline
- Renders 9:16 vertical video (1080×1920)
- Configurable output quality and frame rate
"""

import os
import re
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

from .utils import log, output_path, ensure_dir, load_config

# ── Constants ──────────────────────────────────────────────────────────────

OUTPUT_WIDTH = 1080
OUTPUT_HEIGHT = 1920
FPS = 30
BG_COLOR = (0, 0, 0)  # Black background for letterboxing

# Caption styling — social media style (1-3 bold words, centered, high contrast)
CAPTION_FONT_SIZE = 80
CAPTION_COLOR = "white"
CAPTION_STROKE_COLOR = "black"
CAPTION_STROKE_WIDTH = 4
CAPTION_Y_POS = 0.80  # 80% from top (lower third area)
CAPTION_FONT = "Arial-Bold"  # Bold font

# Background music defaults
MUSIC_VOLUME_DEFAULT = 0.08  # 8% volume — subtle background
MUSIC_FADE_DURATION = 2.0    # 2-second fade in/out


# ── Video Assembly ─────────────────────────────────────────────────────────


def assemble(
    audio_path: str,
    timestamps: List[Dict[str, Any]],
    beats: List[Dict[str, Any]],
    output_name: str = "output.mp4",
    fps: int = FPS,
    quiet: bool = False,
    music_path: Optional[str] = None,
    music_volume: Optional[float] = None,
) -> Dict[str, Any]:
    """
    Assemble the final video from voiceover audio and visual clips.

    Args:
        audio_path: Path to the voiceover MP3 file.
        timestamps: List of word timing dicts [{word, start, end}, ...].
        beats: List of beat dicts with 'visual_path', 'text', etc.
        output_name: Filename for the output video.
        fps: Output frames per second.
        quiet: Suppress progress output.
        music_path: Path to optional background music file.
        music_volume: Background music volume (0.0-1.0). Default from env or 0.08.

    Returns:
        Dict with keys: output_path, duration_sec, clip_count, beat_count.
    """
    from moviepy import (
        AudioFileClip,
        AudioLoop,
        CompositeAudioClip,
        ImageClip,
        VideoFileClip,
        VideoClip,
        TextClip,
        CompositeVideoClip,
        concatenate_videoclips,
    )

    output_dir = ensure_dir(output_path())
    output_file = os.path.join(output_dir, output_name)

    log(f"  🎬 Assembling video ({OUTPUT_WIDTH}x{OUTPUT_HEIGHT} @ {fps}fps)...")

    # ── Load voiceover audio ────────────────────────────────────────────
    log("  Loading voiceover audio...")
    audio = AudioFileClip(audio_path)
    total_duration = audio.duration
    log(f"  Voiceover duration: {total_duration:.1f}s")

    # ── Optional background music ───────────────────────────────────────
    final_audio = audio
    if music_path and os.path.exists(music_path):
        log(f"  Adding background music: {music_path}")
        try:
            music = AudioFileClip(music_path)
            vol = music_volume if music_volume is not None else float(os.getenv("MUSIC_VOLUME", str(MUSIC_VOLUME_DEFAULT)))

            # Loop music if shorter than voiceover
            if music.duration < total_duration:
                n_loops = int(np.ceil(total_duration / music.duration))
                music = music.loop(duration=total_duration)

            # Trim to voiceover duration
            music = music.subclipped(0, total_duration)

            # Fade in/out
            fade = min(MUSIC_FADE_DURATION, total_duration * 0.1)
            music = music.with_effects([
                ("AudioFadeIn", {"duration": fade}),
                ("AudioFadeOut", {"duration": fade}),
            ])

            # Reduce volume
            music = music.with_volume_scaled(vol)

            # Mix voiceover + music
            final_audio = CompositeAudioClip([audio, music])
            log(f"  Music volume: {vol:.0%}")
        except Exception as e:
            log(f"  ⚠ Failed to add background music: {e}")
            final_audio = audio
    else:
        log("  No background music configured")

    # ── Prepare visual clips for each beat ──────────────────────────────
    beat_durations = _calculate_beat_durations(beats, timestamps)

    visual_clips = []
    clip_count = 0
    for i, beat in enumerate(beats):
        duration = beat_durations[i]
        clip = _load_visual_clip(beat.get("visual_path"), duration, fps)
        if clip is None:
            log(f"  ⚠ Beat {i}: no visual, using fallback")
            clip = _create_fallback_clip(duration, i)
        else:
            clip_count += 1
        visual_clips.append(clip)

    # ── Concatenate visuals ─────────────────────────────────────────────
    log("  Stitching visual clips...")
    log(f"  Clips used: {clip_count}/{len(beats)} beats")
    video = concatenate_videoclips(visual_clips, method="compose")
    video = video.with_duration(total_duration)
    video = video.with_audio(final_audio)

    # ── Add social-style captions ───────────────────────────────────────
    log("  Adding social-style captions (1-3 words at a time)...")
    caption_clips = _create_social_captions(timestamps, total_duration)
    if caption_clips:
        video = CompositeVideoClip([video, *caption_clips], size=(OUTPUT_WIDTH, OUTPUT_HEIGHT))
        log(f"  Caption frames: {len(caption_clips)}")

    # ── Render ──────────────────────────────────────────────────────────
    log(f"  Rendering to {output_file}...")
    start_time = time.time()

    video.write_videofile(
        output_file,
        fps=fps,
        codec="libx264",
        audio_codec="aac",
        preset="medium",
        bitrate="5000k",
        threads=2,
        logger=None if quiet else None,
    )

    elapsed = time.time() - start_time
    log(f"  ✓ Rendered in {elapsed:.1f}s")
    log(f"  📁 Output: {output_file}")
    log(f"  📏 Size: {os.path.getsize(output_file) / 1_000_000:.1f} MB")

    # Cleanup
    audio.close()
    if music_path and os.path.exists(music_path):
        try:
            music.close()
        except Exception:
            pass
    video.close()

    return {
        "output_path": output_file,
        "duration_sec": total_duration,
        "clip_count": clip_count,
        "beat_count": len(beats),
    }


# ── Beat Duration Calculation ──────────────────────────────────────────────


def _calculate_beat_durations(
    beats: List[Dict[str, Any]],
    timestamps: List[Dict[str, Any]],
) -> List[float]:
    """
    Calculate the time duration for each beat based on word timestamps.
    """
    beat_texts = [beat["text"] for beat in beats]
    total_words_in_beats = sum(len(re.findall(r"\S+", bt)) for bt in beat_texts)

    if total_words_in_beats == 0:
        avg = (timestamps[-1]["end"] if timestamps else 5.0) / max(len(beats), 1)
        return [avg] * len(beats)

    durations = []
    word_idx = 0
    for bt in beat_texts:
        beat_word_count = len(re.findall(r"\S+", bt))
        if beat_word_count == 0 or word_idx >= len(timestamps):
            durations.append(3.0)
            continue

        end_idx = min(word_idx + beat_word_count, len(timestamps))
        if word_idx < len(timestamps) and end_idx > word_idx:
            beat_start = timestamps[word_idx]["start"]
            beat_end = timestamps[end_idx - 1]["end"]
            durations.append(max(beat_end - beat_start, 2.0))
        else:
            durations.append(3.0)

        word_idx = end_idx

    return durations


# ── Visual Clip Loading ────────────────────────────────────────────────────


def _load_visual_clip(
    path: Optional[str],
    target_duration: float,
    fps: int,
) -> Optional[Any]:
    """
    Load a video or image clip and adjust it to the target duration.
    Videos are trimmed or looped. Images use Ken Burns effect.
    """
    if not path or not os.path.exists(path):
        return None

    from moviepy import ImageClip, VideoFileClip

    ext = Path(path).suffix.lower()

    try:
        if ext in (".mp4", ".mov", ".webm"):
            clip = VideoFileClip(path)
            clip = clip.resized(height=OUTPUT_HEIGHT)

            if clip.w > OUTPUT_WIDTH:
                clip = clip.cropped(x_center=clip.w / 2, width=OUTPUT_WIDTH)

            if clip.duration >= target_duration:
                clip = clip.subclipped(0, target_duration)
            else:
                clip = clip.loop(duration=target_duration)

            return clip

        elif ext in (".jpg", ".jpeg", ".png", ".webp"):
            clip = ImageClip(path)
            clip = clip.resized(height=OUTPUT_HEIGHT)

            if clip.w > OUTPUT_WIDTH:
                clip = clip.cropped(x_center=clip.w / 2, width=OUTPUT_WIDTH)

            clip = _ken_burns_effect(clip, target_duration)
            return clip

    except Exception as e:
        log(f"  ⚠ Failed to load clip {path}: {e}")
        return None

    return None


def _ken_burns_effect(clip, duration: float, zoom_scale: float = 0.05):
    """Apply a subtle Ken Burns zoom effect to a static image."""
    from moviepy import VideoClip
    from PIL import Image

    def make_frame(t):
        progress = t / duration if duration > 0 else 0
        zoom = 1.0 + zoom_scale * progress
        w, h = clip.w, clip.h
        new_w = int(w / zoom)
        new_h = int(h / zoom)
        x1 = (w - new_w) // 2
        y1 = (h - new_h) // 2
        x2 = x1 + new_w
        y2 = y1 + new_h

        frame = clip.get_frame(0)
        frame = frame[y1:y2, x1:x2]

        pil_img = Image.fromarray(frame)
        pil_img = pil_img.resize((OUTPUT_WIDTH, OUTPUT_HEIGHT), Image.LANCZOS)
        return np.array(pil_img)

    return VideoClip(make_frame, duration=duration).with_fps(30)


def _create_fallback_clip(duration: float, beat_index: int) -> Any:
    """Create a fallback visual clip (pulsing gradient)."""
    from moviepy import VideoClip

    colors = [
        (25, 25, 50), (40, 20, 60), (30, 40, 30),
        (50, 30, 20), (20, 30, 50),
    ]
    base_color = colors[beat_index % len(colors)]

    def make_frame(t):
        progress = t / duration if duration > 0 else 0
        brightness = 1.0 + 0.05 * np.sin(progress * 2 * np.pi * 0.5)
        r = min(255, int(base_color[0] * brightness))
        g = min(255, int(base_color[1] * brightness))
        b = min(255, int(base_color[2] * brightness))
        frame = np.zeros((OUTPUT_HEIGHT, OUTPUT_WIDTH, 3), dtype=np.uint8)
        frame[:, :] = [r, g, b]
        return frame

    return VideoClip(make_frame, duration=duration).with_fps(30)


# ── Social-Style Caption Generation ────────────────────────────────────────
# Task 4 spec: 1-3 words at a time, large bold text, high-contrast outline,
# centered on screen. This is the TikTok/Shorts caption style.


def _create_social_captions(
    timestamps: List[Dict[str, Any]],
    total_duration: float,
    words_per_chunk: int = 3,
) -> List[Any]:
    """
    Create social-media style captions: 1-3 bold words at a time,
    centered, with high-contrast outline.

    Each "chunk" is a group of 1-3 words that appear and disappear
    as they're spoken, mimicking TikTok/Reels caption style.

    Args:
        timestamps: Word-level timing data [{word, start, end}, ...].
        total_duration: Total video duration for safety.
        words_per_chunk: Max words per caption chunk (default: 3).

    Returns:
        List of TextClip objects positioned on screen.
    """
    from moviepy import TextClip

    if not timestamps:
        return []

    # Group words into chunks of 1-3 words
    chunks = _group_words_into_chunks(timestamps, words_per_chunk)

    if not chunks:
        return []

    caption_clips = []

    for chunk in chunks:
        words = chunk["words"]
        start = chunk["start"]
        end = chunk["end"]

        display_text = " ".join(words)

        # Dynamic font size: fewer words = bigger text
        word_count = len(words)
        if word_count <= 1:
            font_size = 96
        elif word_count <= 2:
            font_size = 80
        else:
            font_size = 64

        try:
            clip = TextClip(
                text=display_text.upper(),  # ALL CAPS for emphasis
                font=CAPTION_FONT,
                font_size=font_size,
                color=CAPTION_COLOR,
                stroke_color=CAPTION_STROKE_COLOR,
                stroke_width=CAPTION_STROKE_WIDTH,
                text_align="center",
                horizontal_align="center",
                vertical_align="center",
                method="label",
            )

            # Scale if text is too wide
            max_width = OUTPUT_WIDTH * 0.88
            if clip.w > max_width:
                clip = clip.resized(width=int(max_width))

            # Position in lower center area
            clip = clip.with_position(
                ("center", int(OUTPUT_HEIGHT * CAPTION_Y_POS))
            )

            # Add subtle background bar for readability
            # (Composite with bar is handled at assembly level)

            clip = clip.with_start(start)
            clip = clip.with_duration(end - start)

            # Subtle scale-up animation on appearance
            clip = clip.with_effects([
                ("FadeIn", {"duration": min(0.1, (end - start) * 0.15)}),
            ])

            caption_clips.append(clip)

        except Exception as e:
            log(f"  ⚠ Caption chunk failed: {e}")
            continue

    return caption_clips


def _group_words_into_chunks(
    timestamps: List[Dict[str, Any]],
    max_words: int = 3,
) -> List[Dict[str, Any]]:
    """
    Group consecutive word timestamps into caption chunks of max_words each.

    Natural grouping: splits on longer pauses (>0.3s gap) or punctuation,
    with a max of max_words per chunk.

    Returns list of dicts: {words: [str], start: float, end: float}.
    """
    if not timestamps:
        return []

    chunks = []
    current_chunk_words = []
    current_chunk_start = None

    for i, word_data in enumerate(timestamps):
        word = word_data.get("word", "")
        start = word_data.get("start", 0)
        end = word_data.get("end", start + 0.2)

        if not word:
            continue

        # Start a new chunk if:
        # 1. No current chunk
        # 2. Current chunk has max_words
        # 3. There's a significant pause (gap > 0.3s)
        gap = start - timestamps[i - 1]["end"] if i > 0 else 0

        if current_chunk_start is None:
            current_chunk_words = [word]
            current_chunk_start = start
            current_chunk_end = end
        elif len(current_chunk_words) >= max_words or gap > 0.3:
            # Save current chunk
            chunks.append({
                "words": list(current_chunk_words),
                "start": current_chunk_start,
                "end": current_chunk_end,
            })
            # Start new chunk
            current_chunk_words = [word]
            current_chunk_start = start
            current_chunk_end = end
        else:
            # Add to current chunk
            current_chunk_words.append(word)
            current_chunk_end = end

    # Don't forget the last chunk
    if current_chunk_words:
        chunks.append({
            "words": list(current_chunk_words),
            "start": current_chunk_start,
            "end": current_chunk_end,
        })

    return chunks


# ── CLI / Standalone Test ──────────────────────────────────────────────────


def main():
    """Standalone test: assemble a test video."""
    import argparse

    parser = argparse.ArgumentParser(description="Assemble a test video")
    parser.add_argument("--audio", default=None, help="Path to voiceover MP3")
    parser.add_argument("--music", default=None, help="Path to background music")
    args = parser.parse_args()

    from .utils import load_json, cache_path

    cache_dir = cache_path()
    hashes = [d for d in os.listdir(cache_dir) if os.path.isdir(os.path.join(cache_dir, d))]
    if hashes:
        latest = sorted(hashes)[-1]
        ts_path = os.path.join(cache_dir, latest, "timestamps.json")
        audio_path = os.path.join(cache_dir, latest, "voiceover.mp3")
        ts = load_json(ts_path)

        if ts and ts.get("words"):
            print(f"Found cached data: {latest}")
            print(f"  Words: {len(ts['words'])}")
            print(f"  Duration: {ts.get('duration_sec', 0):.1f}s")

            if os.path.exists(audio_path) or args.audio:
                audio = args.audio or audio_path
                beats = [{"index": 0, "text": "Test beat.", "keywords": "test", "visual_path": None}]

                result = assemble(
                    audio_path=audio,
                    timestamps=ts["words"],
                    beats=beats,
                    output_name="test_output.mp4",
                    music_path=args.music,
                )
                print(f"\n✅ Test video: {result['output_path']}")
                return

    print("No cached data found. Run voiceover generation first.")


if __name__ == "__main__":
    main()