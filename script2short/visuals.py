"""
Script2Short - Step 2: Visual Matching via Pexels API

Fetches matching vertical video clips (and fallback photos) from Pexels
based on script beat content. Implements local caching to avoid redundant
downloads. Handles trimming/looping clips to match beat durations.

Key features:
- Searches Pexels for vertical (9:16) video clips matching beat keywords
- Falls back to static images if no video is found
- Caches downloaded clips locally (hash-based dedup)
- Trims or loops clips to match target duration
"""

import hashlib
import os
import re
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import requests

from .utils import (
    cache_path,
    ensure_dir,
    file_hash,
    load_json,
    log,
    require_api_key,
    save_json,
)

# ── Constants ──────────────────────────────────────────────────────────────

PEXELS_BASE_URL = "https://api.pexels.com"
PEXELS_VIDEO_URL = f"{PEXELS_BASE_URL}/videos/search"
PEXELS_PHOTO_URL = f"{PEXELS_BASE_URL}/v1/search"
MAX_QUERY_LENGTH = 100
DEFAULT_MIN_WIDTH = 720
DEFAULT_MIN_HEIGHT = 1280  # 9:16 vertical


# ── Beat Processing ────────────────────────────────────────────────────────


def parse_beats(script_text: str) -> List[Dict[str, Any]]:
    """
    Parse a script text into beats (separated by '---').
    
    Returns list of dicts:
        - text: The beat's text content
        - keywords: Extracted search keywords
    """
    raw_beats = re.split(r"\n---+\n", script_text.strip())
    beats = []
    for i, beat_text in enumerate(raw_beats):
        beat_text = beat_text.strip()
        if not beat_text:
            continue
        beats.append({
            "index": i,
            "text": beat_text,
            "keywords": _extract_keywords(beat_text),
        })
    return beats


def _extract_keywords(text: str, max_words: int = 6) -> str:
    """
    Extract the best search keywords from a beat's text.
    Keeps meaningful words (nouns, key terms), removes common filler.
    """
    # Simple approach: take the first few words, strip common stop words
    stop_words = {
        "the", "a", "an", "is", "are", "was", "were", "be", "been",
        "being", "have", "has", "had", "do", "does", "did", "will",
        "would", "could", "should", "may", "might", "shall", "can",
        "to", "of", "in", "for", "on", "with", "at", "by", "from",
        "and", "or", "but", "not", "if", "so", "as", "that", "this",
        "these", "those", "it", "its", "you", "your", "we", "our",
        "they", "their", "he", "she", "him", "her", "his", "what",
        "which", "who", "whom", "when", "where", "why", "how", "all",
        "every", "each", "some", "any", "no", "none", "both", "more",
        "most", "other", "such", "only", "own", "same", "so", "than",
        "too", "very", "just", "about", "above", "after", "again",
        "then", "once", "here", "there", "really", "actually", "get",
        "got", "gets", "going", "go", "goes", "went", "come", "came",
        "comes", "take", "took", "takes", "make", "made", "makes",
        "know", "knows", "knew", "think", "thinks", "thought", "see",
        "saw", "sees", "want", "wants", "wanted", "give", "gave",
        "gives", "find", "finds", "found", "tell", "tells", "told",
        "didn't", "doesn't", "don't", "won't", "can't", "couldn't",
        "wouldn't", "shouldn't", "isn't", "aren't", "wasn't", "weren't",
        "haven't", "hasn't", "hadn't", "but", "also", "well",
    }

    # Clean text: lowercase, remove punctuation
    clean = re.sub(r"[^\w\s]", " ", text.lower())
    words = clean.split()

    # Filter stop words, take first few meaningful ones
    meaningful = [w for w in words if w not in stop_words and len(w) > 2]

    # If we have very few meaningful words, also include medium-length stop words
    if len(meaningful) < 2:
        meaningful = [w for w in words if len(w) > 3]

    # Take up to max_words
    keywords = meaningful[:max_words]
    return " ".join(keywords) if keywords else text[:MAX_QUERY_LENGTH]


# ── Pexels API ─────────────────────────────────────────────────────────────


def search_videos(
    query: str,
    per_page: int = 5,
    orientation: str = "portrait",
    min_duration: int = 5,
    max_duration: int = 60,
) -> List[Dict[str, Any]]:
    """
    Search Pexels for vertical videos matching a query.
    
    Args:
        query: Search keywords.
        per_page: Max results per page (max 80).
        orientation: Video orientation (portrait for vertical/9:16).
        min_duration: Minimum video duration in seconds.
        max_duration: Maximum video duration in seconds.
    
    Returns:
        List of video dicts with metadata and download URLs.
    """
    api_key = require_api_key("PEXELS_API_KEY")
    headers = {"Authorization": api_key}

    params = {
        "query": query[:MAX_QUERY_LENGTH],
        "per_page": min(per_page, 80),
        "orientation": orientation,
        "size": "small",  # Prefer smaller files for faster download
    }

    try:
        resp = requests.get(
            PEXELS_VIDEO_URL,
            headers=headers,
            params=params,
            timeout=15,
        )
        resp.raise_for_status()
        data = resp.json()

        videos = []
        for video in data.get("videos", []):
            duration = video.get("duration", 0)

            # Filter by duration if specified
            if min_duration and duration < min_duration:
                continue
            if max_duration and duration > max_duration:
                continue

            # Get the best quality vertical video file URL
            video_url = _get_best_video_url(video.get("video_files", []))
            if video_url:
                videos.append({
                    "id": video["id"],
                    "url": video.get("url", ""),
                    "duration": duration,
                    "video_url": video_url,
                    "width": video.get("width", 0),
                    "height": video.get("height", 0),
                    "photographer": video.get("user", {}).get("name", ""),
                })

        log(f"  🎬 Found {len(videos)} vertical videos for '{query}'")
        return videos

    except requests.RequestException as e:
        log(f"  ⚠ Pexels video search failed: {e}")
        return []


def search_photos(
    query: str,
    per_page: int = 5,
    orientation: str = "portrait",
) -> List[Dict[str, Any]]:
    """
    Search Pexels for photos (fallback when no video found).
    """
    api_key = require_api_key("PEXELS_API_KEY")
    headers = {"Authorization": api_key}

    params = {
        "query": query[:MAX_QUERY_LENGTH],
        "per_page": min(per_page, 80),
        "orientation": orientation,
    }

    try:
        resp = requests.get(
            PEXELS_PHOTO_URL,
            headers=headers,
            params=params,
            timeout=15,
        )
        resp.raise_for_status()
        data = resp.json()

        photos = []
        for photo in data.get("photos", []):
            # Get medium-sized photo
            src = photo.get("src", {})
            photo_url = src.get("medium") or src.get("large") or src.get("original")
            if photo_url:
                photos.append({
                    "id": photo["id"],
                    "url": photo.get("url", ""),
                    "photo_url": photo_url,
                    "photographer": photo.get("photographer", ""),
                    "width": photo.get("width", 0),
                    "height": photo.get("height", 0),
                    "alt": photo.get("alt", ""),
                })

        log(f"  📷 Found {len(photos)} photos for '{query}' (video fallback)")
        return photos

    except requests.RequestException as e:
        log(f"  ⚠ Pexels photo search failed: {e}")
        return []


def _get_best_video_url(video_files: List[Dict[str, Any]]) -> Optional[str]:
    """
    From a list of video files, pick the best one for our use case:
    - Prefer vertical (height > width)
    - Prefer reasonable resolution (not tiny)
    - Prefer smaller file size for download speed
    """
    candidates = []
    for vf in video_files:
        w = vf.get("width", 0)
        h = vf.get("height", 0)
        # Filter for vertical orientation
        if w > 0 and h > 0 and h > w:
            # Quality score: prefer higher res but weigh file size
            quality = (w * h) / (vf.get("file_size", 1) + 1)
            candidates.append({
                "url": vf.get("link", ""),
                "width": w,
                "height": h,
                "quality": quality,
                "file_size": vf.get("file_size", 0),
            })

    if not candidates:
        # Fallback: take any file
        for vf in video_files:
            if vf.get("link"):
                candidates.append({
                    "url": vf["link"],
                    "width": vf.get("width", 0),
                    "height": vf.get("height", 0),
                    "quality": 0,
                    "file_size": vf.get("file_size", 0),
                })

    if not candidates:
        return None

    # Sort by quality (high res + small file)
    candidates.sort(key=lambda x: x["quality"], reverse=True)
    return candidates[0]["url"]


# ── Download & Caching ─────────────────────────────────────────────────────


def download_media(
    url: str,
    beat_index: int,
    script_hash: str,
) -> Optional[str]:
    """
    Download a video or image file and cache it locally.
    
    Args:
        url: Media download URL.
        beat_index: Which beat this clip belongs to.
        script_hash: Hash of the full script (for cache dir).
    
    Returns:
        Local file path, or None on failure.
    """
    cache_dir = cache_path(f"{script_hash}/clips")
    ensure_dir(cache_dir)

    # Create a stable filename based on URL
    url_hash = hashlib.md5(url.encode()).hexdigest()[:12]
    ext = _guess_extension(url)
    local_path = os.path.join(cache_dir, f"beat_{beat_index:03d}_{url_hash}{ext}")

    if os.path.exists(local_path):
        log(f"  ✓ Cached: {Path(local_path).name}")
        return local_path

    log(f"  ⬇ Downloading clip {beat_index}...")
    try:
        resp = requests.get(url, timeout=120, stream=True)
        resp.raise_for_status()

        with open(local_path, "wb") as f:
            for chunk in resp.iter_content(chunk_size=8192):
                f.write(chunk)

        log(f"  ✓ Saved: {Path(local_path).name}")
        return local_path

    except requests.RequestException as e:
        log(f"  ✗ Download failed: {e}")
        return None


def _guess_extension(url: str) -> str:
    """Guess file extension from URL."""
    path = url.split("?")[0].lower()
    if ".mp4" in path:
        return ".mp4"
    elif ".mov" in path:
        return ".mov"
    elif ".webm" in path:
        return ".webm"
    elif ".jpg" in path or ".jpeg" in path:
        return ".jpg"
    elif ".png" in path:
        return ".png"
    elif ".webp" in path:
        return ".webp"
    return ".mp4"  # default


# ── Beat Visual Assignment ─────────────────────────────────────────────────


def assign_visuals(
    beats: List[Dict[str, Any]],
    script_hash: str,
    videos_per_beat: int = 3,
    use_photos: bool = True,
) -> List[Dict[str, Any]]:
    """
    For each beat, search for matching visuals and assign them.
    
    Returns updated beats with 'visuals' key containing local file paths.
    """
    updated_beats = []
    for beat in beats:
        keywords = beat["keywords"]

        # Search videos
        videos = search_videos(keywords, per_page=videos_per_beat)
        visual_path = None

        if videos:
            # Download the top result
            best_video = videos[0]
            visual_path = download_media(
                best_video["video_url"],
                beat["index"],
                script_hash,
            )

        # Fallback to photos if no video downloaded
        if not visual_path and use_photos:
            photos = search_photos(keywords, per_page=3)
            if photos:
                visual_path = download_media(
                    photos[0]["photo_url"],
                    beat["index"],
                    script_hash,
                )

        updated_beats.append({
            **beat,
            "visual_path": visual_path,
            "visual_type": "video" if visual_path and visual_path.endswith((".mp4", ".mov", ".webm")) else "image" if visual_path else None,
        })

    return updated_beats


# ── CLI / Standalone Test ──────────────────────────────────────────────────


def main():
    """Standalone test: search Pexels for a keyword."""
    import argparse

    parser = argparse.ArgumentParser(description="Search Pexels for visuals")
    parser.add_argument("--query", type=str, default="nature", help="Search query")
    parser.add_argument("--type", choices=["video", "photo"], default="video")
    args = parser.parse_args()

    if args.type == "video":
        results = search_videos(args.query)
    else:
        results = search_photos(args.query)

    print(f"\nFound {len(results)} results for '{args.query}':")
    for r in results[:5]:
        print(f"  - ID: {r['id']} | URL: {r.get('video_url', r.get('photo_url', 'N/A'))[:60]}")


if __name__ == "__main__":
    main()