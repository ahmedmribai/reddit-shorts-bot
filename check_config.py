import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from channel_manager import get_channel_ids, get_channel_config


def check_creds(creds: dict) -> list:
    missing = []
    for field in ["client_id", "client_secret", "username", "password"]:
        if not creds.get(field, "").strip():
            missing.append(field)
    return missing


def check_channel(channel_id: str) -> bool:
    config = get_channel_config(channel_id)
    if not config:
        print(f"  \x1b[31mFAIL\x1b[0m  No config file")
        return False

    name = config["channel"]["name"]
    print(f"\n  Channel: {name} ({channel_id})")
    print(f"  {'-'*50}")

    ok = True

    provider_type = config.get("content_provider", {}).get("type", "reddit")
    print(f"  \x1b[32mOK\x1b[0m    Provider: {provider_type}")

    if provider_type == "hackernews":
        print(f"  \x1b[32mOK\x1b[0m    No Reddit credentials needed (Hacker News API is public)")
    else:
        missing = check_creds(config["reddit"]["creds"])
        if missing:
            print(f"  \x1b[33mWARN\x1b[0m  Missing Reddit credentials: {', '.join(missing)}")
        else:
            print(f"  \x1b[32mOK\x1b[0m    Reddit credentials set")

    # Check subreddit
    sub = config["reddit"]["thread"]["subreddit"]
    if sub:
        print(f"  \x1b[32mOK\x1b[0m    Subreddit: {sub}")
    else:
        print(f"  \x1b[31mFAIL\x1b[0m  No subreddit configured")
        ok = False

    # Check TTS
    tts = config["settings"]["tts"]["voice_choice"]
    tiktok_voice = config["settings"]["tts"]["tiktok_voice"]
    sessionid = config["settings"]["tts"]["tiktok_sessionid"]
    print(f"  \x1b[32mOK\x1b[0m    TTS: {tts} (voice: {tiktok_voice})")
    if tts == "tiktok" and not sessionid:
        print(f"  \x1b[33mWARN\x1b[0m  TikTok sessionid not set — TTS may fail")

    # Check storymode
    storymode = config["settings"].get("storymode", False)
    method = config["settings"].get("storymodemethod", 0)
    print(f"  \x1b[32mOK\x1b[0m    Storymode: {storymode}" + (f" (method {method})" if storymode else ""))

    # Check background config
    bg_video = config["settings"]["background"]["background_video"]
    bg_audio = config["settings"]["background"]["background_audio"]
    print(f"  \x1b[32mOK\x1b[0m    Background video: {bg_video or '(none — using solid color)'}")
    print(f"  \x1b[32mOK\x1b[0m    Background audio: {bg_audio or '(none)'}")

    # Check post images
    use_img = config["channel"].get("use_post_images", False)
    print(f"  \x1b[32mOK\x1b[0m    Post images: {'enabled' if use_img else 'disabled'}")

    # Schedule
    hours = config["channel"].get("upload_schedule_hours", 8)
    print(f"  \x1b[32mOK\x1b[0m    Upload every: {hours}h")

    # Check YouTube OAuth
    token_path = Path(f"credentials/token_{channel_id}.pickle")
    client_secret_path = Path("credentials/client_secret.json")
    if token_path.exists():
        print(f"  \x1b[32mOK\x1b[0m    YouTube auth token exists")
    elif client_secret_path.exists():
        print(f"  \x1b[33mWARN\x1b[0m  client_secret.json exists but auth not completed yet")
        print(f"         Run youtube_uploader.py to authenticate")
    else:
        print(f"  \x1b[33mWARN\x1b[0m  YouTube upload not configured (videos saved locally)")
        print(f"         Create credentials/client_secret.json from Google Cloud Console")

    # Background assets availability
    for asset_type, key in [("video", bg_video), ("audio", bg_audio)]:
        if not key:
            continue
        from video_creation.background import background_options
        if key in background_options[asset_type]:
            uri, filename, credit, *_ = background_options[asset_type][key]
            expected_file = f"assets/backgrounds/{asset_type}/{credit}-{filename}"
            if Path(expected_file).exists():
                print(f"  \x1b[32mOK\x1b[0m    Background {asset_type} file exists: {expected_file}")
            else:
                print(f"  \x1b[33mWARN\x1b[0m  Background {asset_type} not downloaded yet")
                print(f"         Will be downloaded on first run from: {uri}")
        else:
            print(f"  \x1b[31mFAIL\x1b[0m  Unknown background {asset_type} key: {key}")
            ok = False

    return ok


def main():
    print("=" * 56)
    print("  Reddit Shorts Generator — Config Checker")
    print("=" * 56)

    all_ok = True
    for channel_id in get_channel_ids():
        if not check_channel(channel_id):
            all_ok = False

    print(f"\n{'='*56}")
    if all_ok:
        print("  \x1b[32mAll channels ready to run!\x1b[0m")
        print("  Run: python auto_main.py channel_1")
        print("   or: python scheduler.py")
    else:
        print("  \x1b[33mFix the issues above, then re-run this check.\x1b[0m")
    print(f"{'='*56}")


if __name__ == "__main__":
    main()
