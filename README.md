# Reddit Shorts Generator

Automatically generates short-form vertical videos from Reddit discussions. Reads post titles and comments, converts them to voiceover with captions, and assembles a complete video ready for publishing.

## Features

- **Multi-channel support** — run multiple themed channels with independent configs
- **Story modes** — read full posts (storymode) or top comments (comments mode)
- **Post image support** — auto-download Reddit images and create Ken Burns pan backgrounds
- **Multiple TTS engines** — TikTok TTS, Google Translate TTS, edge-tts, StreamlabsPolly, with auto-fallback
- **YouTube upload** — OAuth2 upload via YouTube Data API v3 (optional)
- **Scheduler** — autonomous 24/7 mode with per-channel schedules
- **Background assets** — downloads stock video/audio from free sources at setup

## Setup

```bash
# 1. Install dependencies
pip install -r requirements.txt
python -m spacy download en_core_web_sm
playwright install chromium

# 2. Configure channels
python setup_bot.py --reddit

# 3. Download background assets
python download_assets.py

# 4. Verify config
python check_config.py

# 5. Run
python auto_main.py channel_1
```

## Reddit API Access

This tool uses Reddit's official API (PRAW) to read public posts and comments. Before using, create a script app at:

https://www.reddit.com/prefs/apps

Fill in the credentials using `python setup_bot.py --reddit`.

## Structure

```
├── auto_main.py              # Headless pipeline
├── scheduler.py              # 24/7 autonomous mode
├── channel_manager.py        # Per-channel config management
├── setup_bot.py              # Interactive setup wizard
├── check_config.py           # Config validation
├── download_assets.py        # Background asset downloader
├── youtube_uploader.py       # YouTube Data API upload
├── channels/                 # Per-channel configs
├── video_creation/           # Pipeline stages (background, TTS, screenshots, final video)
├── utils/                    # Shared utilities
└── assets/                   # Title templates, fonts
```

## License

MIT
