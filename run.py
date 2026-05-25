#!/usr/bin/env python3
"""
Script2Short - Main Entry Point

Transforms a plain-text script into a polished vertical short-form video.

Pipeline:
  1. Parse the script into beats (--- separated sections)
  2. Generate voiceover audio with word-level timestamps (ElevenLabs)
  3. Search for matching visuals for each beat (Pexels)
  4. Assemble the final video with:
     - Optional background music
     - Social-style captions (1-3 bold words at a time)
     - 9:16 vertical format (1080×1920)

Usage:
  python run.py --script myscript.txt
  python run.py --script myscript.txt --output myvideo.mp4
  python run.py --script myscript.txt --quiet
  python run.py --script myscript.txt --music background.mp3

See README.md for full documentation.
"""

import argparse
import os
import sys
import time
from pathlib import Path

# Ensure the package is importable
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from script2short import __version__
from script2short.utils import (
    cache_path,
    ensure_dir,
    file_hash,
    load_config,
    load_json,
    log,
    output_path,
    save_json,
    set_quiet,
)
from script2short.voiceover import generate as generate_voiceover
from script2short.visuals import parse_beats, assign_visuals
from script2short.assembler import assemble


# ── Argument Parsing ───────────────────────────────────────────────────────


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        description="Script2Short — Transform text scripts into short-form videos.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python run.py --script script.txt
  python run.py --script script.txt --output custom_name.mp4
  python run.py --script script.txt --quiet
  python run.py --script script.txt --no-cache
  python run.py --script script.txt --music background.mp3
        """,
    )

    parser.add_argument(
        "--script",
        type=str,
        required=True,
        help="Path to script text file",
    )
    parser.add_argument(
        "--output",
        type=str,
        default=None,
        help="Output filename (default: <script_name>_<timestamp>.mp4)",
    )
    parser.add_argument(
        "--music",
        type=str,
        default=None,
        help="Path to background music MP3 file (optional, low volume auto-mixed)",
    )
    parser.add_argument(
        "--music-volume",
        type=float,
        default=None,
        help="Background music volume 0.0-1.0 (default: 0.08, can also set MUSIC_VOLUME in .env)",
    )
    parser.add_argument(
        "--no-cache",
        action="store_true",
        help="Force re-download and re-generate (bypass cache)",
    )
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="Suppress progress output",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"Script2Short v{__version__}",
    )

    return parser.parse_args(argv)


# ── Main Pipeline ──────────────────────────────────────────────────────────


def run_pipeline(
    script_path: str,
    output_name: str = None,
    force: bool = False,
    music_path: str = None,
    music_volume: float = None,
):
    """
    Execute the full Script2Short pipeline.

    Args:
        script_path: Path to the script text file.
        output_name: Custom output filename (optional).
        force: Bypass cache and re-generate everything.
        music_path: Optional background music file path.
        music_volume: Background music volume (0.0-1.0).

    Returns:
        Path to the rendered MP4 video file.
    """
    # ── Load script ────────────────────────────────────────────────────
    if not os.path.exists(script_path):
        print(f"❌ Script file not found: {script_path}")
        sys.exit(1)

    with open(script_path, "r") as f:
        script_text = f.read().strip()

    if not script_text:
        print("❌ Script file is empty.")
        sys.exit(1)

    script_name = Path(script_path).stem
    log(f"\n{'='*60}")
    log(f"📝 Script2Short v{__version__}")
    log(f"{'='*60}")
    log(f"Script: {script_path} ({len(script_text)} chars)")

    # ── Step 1: Parse beats ────────────────────────────────────────────
    log(f"\n{'─'*40}")
    log("【Step 1/4】 Parsing script into beats...")
    beats = parse_beats(script_text)
    log(f"  Found {len(beats)} beat(s)")
    for i, b in enumerate(beats):
        log(f"    Beat {i}: \"{b['text'][:60]}...\" → keywords: \"{b['keywords']}\"")

    # ── Step 2: Generate voiceover ─────────────────────────────────────
    log(f"\n{'─'*40}")
    log("【Step 2/4】 Generating voiceover...")
    voiceover_result = generate_voiceover(
        text=script_text,
        force=force,
    )
    audio_path = voiceover_result["audio_path"]
    timestamps = voiceover_result["timestamps"]
    log(f"  Duration: {voiceover_result['duration_sec']:.1f}s")
    log(f"  Words: {len(timestamps)}")

    # ── Step 3: Fetch visuals ──────────────────────────────────────────
    script_hash = file_hash(script_text)
    log(f"\n{'─'*40}")
    log("【Step 3/4】 Fetching matching visuals from Pexels...")
    beats = assign_visuals(
        beats=beats,
        script_hash=script_hash,
        videos_per_beat=3,
        use_photos=True,
    )

    visuals_found = sum(1 for b in beats if b.get("visual_path"))
    log(f"  Visuals assigned: {visuals_found}/{len(beats)} beats")

    # ── Step 4: Assemble video ─────────────────────────────────────────
    log(f"\n{'─'*40}")
    log("【Step 4/4】 Assembling final video...")
    if music_path:
        log(f"  Background music: {music_path}")
    if music_volume is not None:
        log(f"  Music volume: {music_volume:.0%}")

    if output_name is None:
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        output_name = f"{script_name}_{timestamp}.mp4"

    result = assemble(
        audio_path=audio_path,
        timestamps=timestamps,
        beats=beats,
        output_name=output_name,
        music_path=music_path,
        music_volume=music_volume,
    )

    # ── Summary ────────────────────────────────────────────────────────
    log(f"\n{'='*60}")
    log(f"✅ Pipeline complete!")
    log(f"{'='*60}")
    log(f"  📄 Input:    {script_path}")
    log(f"  ⏱  Duration: {result['duration_sec']:.1f}s")
    log(f"  🎨 Beats:    {result['beat_count']}")
    log(f"  🎬 Clips:    {result['clip_count']}/{result['beat_count']} beats with footage")
    log(f"  📁 Output:   {result['output_path']}")
    log(f"  💾 Size:     {os.path.getsize(result['output_path']) / 1_000_000:.1f} MB")
    log(f"{'='*60}\n")

    return result["output_path"]


# ── Entry Point ────────────────────────────────────────────────────────────


def main():
    args = parse_args()

    if args.quiet:
        set_quiet(True)

    # Load config (validates .env exists)
    load_config()

    run_pipeline(
        script_path=args.script,
        output_name=args.output,
        force=args.no_cache,
        music_path=args.music,
        music_volume=args.music_volume,
    )


if __name__ == "__main__":
    main()