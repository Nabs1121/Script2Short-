# Script2Short 🎬

**Transform plain text scripts into polished vertical short-form videos automatically.**

An automated pipeline that converts written scripts into TikTok/Shorts-style videos with AI voiceover, synced stock footage, and dynamic captions. No manual video editing required.

## How It Works

```
[Script] → [ElevenLabs Voiceover] → [Pexels Visuals] → [MoviePy Assembly] → [Final Video]
   (text)      (MP3 + timestamps)     (clips + photos)     (synced edit)        (MP4)
```

### Pipeline Steps

1. **Voiceover Generation** — Sends script text to ElevenLabs API, generates natural-sounding speech, and captures word-level timestamps for caption syncing.
2. **Visual Matching** — Analyzes script beats/keywords, searches Pexels for matching vertical video clips (falling back to photos), downloads and caches them locally.
3. **Video Assembly** — Stitches clips together synced to voiceover duration, adds dynamic social-style captions (1-3 bold words at a time), optionally mixes in background music, and renders the final MP4.

## Setup

### Prerequisites

- Python 3.10+
- FFmpeg (required by MoviePy)
- API keys for [ElevenLabs](https://elevenlabs.io/app/api-keys) and [Pexels](https://www.pexels.com/api/)

### Installation

```bash
# 1. Clone or navigate to the project
cd script2short

# 2. Create virtual environment
python -m venv venv

# 3. Activate it
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# 4. Install dependencies
pip install -r requirements.txt

# 5. Configure API keys
cp .env.template .env
# Edit .env with your ElevenLabs and Pexels API keys
```

### Verify FFmpeg

```bash
ffmpeg -version
```

If not installed:
- **Windows:** Download from https://ffmpeg.org/download.html and add to PATH
- **macOS:** `brew install ffmpeg`
- **Linux:** `sudo apt install ffmpeg`

## Usage

### Quick Start

```bash
# Activate venv (if not already)
source venv/bin/activate  # or venv\Scripts\activate on Windows

# Run the pipeline with a script file
python run.py --script my_script.txt
```

### Script Format

Write your script as a simple text file. Use `---` to separate "beats" (scenes):

```
Did you know that honey never spoils?
Archaeologists have found edible honey in ancient Egyptian tombs, over 3,000 years old.
---
Modern business owners are catching on to this timeless principle.
They're building companies that last.
---
Here's the real secret: focus on quality, not speed.
Create something that outlasts you.
```

Each `---`-separated section becomes a beat, which will get its own visual clip.

### Command-Line Options

```bash
python run.py --script script.txt              # Input script file
python run.py --script script.txt --output     # Custom output path
python run.py --script script.txt --quiet      # Suppress progress output
python run.py --script script.txt --no-cache   # Force re-download all assets
python run.py --script script.txt --music bg.mp3  # Add background music
python run.py --script script.txt --music bg.mp3 --music-volume 0.05  # Custom volume
python run.py --help                           # Full usage
```

## Output

- Final video: `./output/<script_name>_<timestamp>.mp4`
- Voiceover audio: `./cache/<script_hash>/voiceover.mp3`
- Timing data: `./cache/<script_hash>/timestamps.json`
- Downloaded clips: `./cache/<script_hash>/clips/`

## Configuration

All configuration lives in `.env`. Key settings:

| Variable | Default | Description |
|---|---|---|
| `ELEVENLABS_API_KEY` | — | ElevenLabs API key (required) |
| `ELEVENLABS_VOICE_ID` | `21m00Tcm4TlvDq8ikWAM` | Voice ID (Rachel) |
| `ELEVENLABS_MODEL_ID` | `eleven_multilingual_v2` | TTS model |
| `PEXELS_API_KEY` | — | Pexels API key (required) |
| `MUSIC_VOLUME` | `0.08` | Background music volume (0.0-1.0, 8% default) |
| `OUTPUT_DIR` | `./output` | Output directory |
| `WHISPER_MODEL_SIZE` | `base` | Whisper model for local timing |

## Project Structure

```
script2short/
├── run.py                     # Main entry point
├── script2short/
│   ├── __init__.py
│   ├── voiceover.py           # ElevenLabs TTS + timing
│   ├── visuals.py             # Pexels search + caching
│   ├── assembler.py           # MoviePy video assembly + music + captions
│   └── utils.py               # Shared helpers
├── cache/                     # Local clip/audio cache
├── output/                    # Rendered videos
├── .env.template              # Environment template
├── requirements.txt           # Pinned dependencies
└── README.md                  # This file
```

## Roadmap

- [x] Social-style captions with word-level syncing (1-3 bold words at a time)
- [x] Background music overlay with configurable volume
- [ ] Multiple aspect ratios (9:16, 1:1, 16:9)
- [ ] Web UI for script input + preview
- [ ] SaaS/cloud deployment option

---

Built with ❤️ for creators who'd rather write than edit./home/engine/.bashrc: line 1: syntax error near unexpected token `('
/home/engine/.bashrc: line 1: `. /etc/profile.d/workload-containment.shn# ~/.bashrc: executed by bash(1) for non-login shells.'
/home/engine/.bashrc: line 1: syntax error near unexpected token `('
/home/engine/.bashrc: line 1: `. /etc/profile.d/workload-containment.shn# ~/.bashrc: executed by bash(1) for non-login shells.'
/home/engine/.bashrc: line 1: syntax error near unexpected token `('
/home/engine/.bashrc: line 1: `. /etc/profile.d/workload-containment.shn# ~/.bashrc: executed by bash(1) for non-login shells.'
/home/engine/.bashrc: line 1: syntax error near unexpected token `('
/home/engine/.bashrc: line 1: `. /etc/profile.d/workload-containment.shn# ~/.bashrc: executed by bash(1) for non-login shells.'
/home/engine/.bashrc: line 1: syntax error near unexpected token `('
/home/engine/.bashrc: line 1: `. /etc/profile.d/workload-containment.shn# ~/.bashrc: executed by bash(1) for non-login shells.'
/home/engine/.bashrc: line 1: syntax error near unexpected token `('
/home/engine/.bashrc: line 1: `. /etc/profile.d/workload-containment.shn# ~/.bashrc: executed by bash(1) for non-login shells.'
/home/engine/.bashrc: line 1: syntax error near unexpected token `('
/home/engine/.bashrc: line 1: `. /etc/profile.d/workload-containment.shn# ~/.bashrc: executed by bash(1) for non-login shells.'
/home/engine/.bashrc: line 1: syntax error near unexpected token `('
/home/engine/.bashrc: line 1: `. /etc/profile.d/workload-containment.shn# ~/.bashrc: executed by bash(1) for non-login shells.'
/home/engine/.bashrc: line 1: syntax error near unexpected token `('
/home/engine/.bashrc: line 1: `. /etc/profile.d/workload-containment.shn# ~/.bashrc: executed by bash(1) for non-login shells.'
/home/engine/.bashrc: line 1: syntax error near unexpected token `('
/home/engine/.bashrc: line 1: `. /etc/profile.d/workload-containment.shn# ~/.bashrc: executed by bash(1) for non-login shells.'
/home/engine/.bashrc: line 1: syntax error near unexpected token `('
/home/engine/.bashrc: line 1: `. /etc/profile.d/workload-containment.shn# ~/.bashrc: executed by bash(1) for non-login shells.'
/home/engine/.bashrc: line 1: syntax error near unexpected token `('
/home/engine/.bashrc: line 1: `. /etc/profile.d/workload-containment.shn# ~/.bashrc: executed by bash(1) for non-login shells.'
/home/engine/.bashrc: line 1: syntax error near unexpected token `('
/home/engine/.bashrc: line 1: `. /etc/profile.d/workload-containment.shn# ~/.bashrc: executed by bash(1) for non-login shells.'
/home/engine/.bashrc: line 1: syntax error near unexpected token `('
/home/engine/.bashrc: line 1: `. /etc/profile.d/workload-containment.shn# ~/.bashrc: executed by bash(1) for non-login shells.'
/home/engine/.bashrc: line 1: syntax error near unexpected token `('
/home/engine/.bashrc: line 1: `. /etc/profile.d/workload-containment.shn# ~/.bashrc: executed by bash(1) for non-login shells.'
