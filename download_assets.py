import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

ASSETS_DIR = Path("assets/backgrounds")


def download_file(url: str, dest: Path, desc: str = ""):
    import requests

    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        print(f"  [OK] {desc} already exists ({dest.name})")
        return True

    print(f"  Downloading {desc}...")
    try:
        r = requests.get(url, timeout=120, stream=True)
        r.raise_for_status()
        total = int(r.headers.get("content-length", 0))
        downloaded = 0
        with open(dest, "wb") as f:
            for chunk in r.iter_content(chunk_size=8192):
                f.write(chunk)
                downloaded += len(chunk)
        size_mb = downloaded / (1024 * 1024)
        print(f"    OK ({size_mb:.1f} MB)")
        return True
    except Exception as e:
        print(f"    FAILED: {e}")
        return False


def download_videos():
    """Downloads background videos from reliable free stock sites."""
    videos = {
        # Gym workout compilation from Mixkit (free, no copyright)
        "gym-workout": {
            "url": "https://assets.mixkit.co/videos/44237/44237-720.mp4",
            "local": ASSETS_DIR / "video" / "NoCopyrightFootage-gym-workout.mp4",
        },
        # City night skyline from Mixkit
        "cityscape": {
            "url": "https://assets.mixkit.co/videos/41086/41086-720.mp4",
            "local": ASSETS_DIR / "video" / "FreeCityVideos-cityscape.mp4",
        },
    }

    print("Background videos:")
    for key, cfg in videos.items():
        ok = download_file(cfg["url"], cfg["local"], desc=key)
        if not ok and not cfg["local"].exists():
            print(f"    [!] Will fall back to solid color")


def download_audio():
    """Downloads background audio from reliable free sources."""
    audios = {
        "lofi": {
            "url": "https://www.soundhelix.com/examples/mp3/SoundHelix-Song-1.mp3",
            "local": ASSETS_DIR / "audio" / "Super Lofi World-lofi.mp3",
        },
        "workout-energy": {
            "url": "https://www.soundhelix.com/examples/mp3/SoundHelix-Song-2.mp3",
            "local": ASSETS_DIR / "audio" / "NoCopyrightWorkoutMusic-workout-energy.mp3",
        },
    }

    print("\nBackground audio:")
    for key, cfg in audios.items():
        ok = download_file(cfg["url"], cfg["local"], desc=key)
        if not ok:
            print(f"    [!] Audio '{key}' unavailable")


def main():
    print("=" * 50)
    print("  Asset Downloader")
    print("=" * 50)

    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    download_videos()
    download_audio()

    print("\n" + "=" * 50)
    print("  Done. Run check_config.py to verify.")
    print("=" * 50)


if __name__ == "__main__":
    main()
