"""
Script2Short - Shared Utilities

Common helpers used across the pipeline: config loading, file hashing,
directory management, and logging.
"""

import hashlib
import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, Optional

from dotenv import load_dotenv


# ── Configuration ──────────────────────────────────────────────────────────

def load_config() -> Dict[str, str]:
    """
    Load configuration from .env file (project root or current directory).
    Returns a dict with all environment variables.
    """
    # Try loading from project root (where run.py lives)
    project_root = Path(__file__).resolve().parent.parent
    dotenv_path = project_root / ".env"

    if dotenv_path.exists():
        load_dotenv(dotenv_path)
    else:
        load_dotenv()  # fallback to CWD

    return {k: v for k, v in os.environ.items() if k.startswith(("ELEVENLABS_", "PEXELS_", "OUTPUT_", "WHISPER_")) or k in ("ELEVENLABS_API_KEY", "PEXELS_API_KEY")}


def require_api_key(name: str) -> str:
    """Get a required API key or exit with an error."""
    value = os.getenv(name)
    if not value or value.startswith("your_") or value == "":
        print(f"❌ ERROR: {name} is not set in .env")
        print(f"   Copy .env.template to .env and fill in your API key.")
        sys.exit(1)
    return value


# ── File Helpers ───────────────────────────────────────────────────────────

def ensure_dir(path: str) -> str:
    """Create directory if it doesn't exist and return the path."""
    Path(path).mkdir(parents=True, exist_ok=True)
    return path


def file_hash(content: str) -> str:
    """Generate a stable hash (first 12 chars of SHA-256) for a string."""
    return hashlib.sha256(content.encode("utf-8")).hexdigest()[:12]


def cache_path(subdir: str = "") -> str:
    """Get cache directory path, creating it if needed."""
    base = os.getenv("CACHE_DIR", "./cache")
    path = Path(base) / subdir
    path.mkdir(parents=True, exist_ok=True)
    return str(path)


def output_path(filename: str = "") -> str:
    """Get output directory path."""
    base = os.getenv("OUTPUT_DIR", "./output")
    ensure_dir(base)
    return str(Path(base) / filename) if filename else base


def load_json(path: str) -> Optional[Dict[str, Any]]:
    """Load JSON file, returning None if missing or corrupt."""
    try:
        with open(path, "r") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return None


def save_json(path: str, data: Any) -> None:
    """Save data as pretty-printed JSON."""
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


# ── Logging ────────────────────────────────────────────────────────────────

QUIET = False


def log(msg: str, force: bool = False) -> None:
    """Print a log message unless QUIET mode is on (force overrides)."""
    if not QUIET or force:
        print(msg)


def set_quiet(val: bool = True) -> None:
    """Enable/disable quiet mode."""
    global QUIET
    QUIET = val