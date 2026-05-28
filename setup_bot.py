import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))


def main():
    print("=" * 60)
    print("Reddit Shorts Generator - Setup")
    print("=" * 60)

    from channel_manager import setup_channels

    print("\n[1/4] Creating channel configs...")
    setup_channels()

    creds_dir = Path("channels")
    print(f"  Configs created in: {creds_dir.resolve()}")

    print("\n[2/4] Creating credentials directory...")
    Path("credentials").mkdir(exist_ok=True)
    print("  Directory created at: credentials/")

    print("\n[3/4] Creating results directories...")
    for channel_id in ["channel_1", "channel_2", "channel_3"]:
        name = {
            "channel_1": "Gym Stories",
            "channel_2": "Reddit Stories",
            "channel_3": "Money Stories",
        }[channel_id]
        result_dir = Path(f"results/{name}")
        result_dir.mkdir(parents=True, exist_ok=True)
        print(f"  Created: results/{name}")

    print("\n[4/4] Setup Summary")
    print("-" * 60)
    print("Next steps:")
    print("1. Edit channel configs in channels/channel_*/config.toml")
    print("   - Add your Reddit API credentials (client_id, client_secret, username, password)")
    print("   - Set TikTok sessionid if using TikTok TTS")
    print()
    print("2. YouTube upload setup (optional):")
    print("   - Go to https://console.cloud.google.com/apis/credentials")
    print("   - Create OAuth 2.0 Client ID (Desktop app)")
    print("   - Download JSON and save as credentials/client_secret.json")
    print()
    print("3. Run channels:")
    print("   Single run: python auto_main.py channel_1")
    print("   Scheduler:  python scheduler.py")
    print()
    print("4. To set Reddit credentials quickly:")
    print("   python setup_bot.py --reddit")
    print("=" * 60)

    if len(sys.argv) > 1 and sys.argv[1] == "--reddit":
        print("\nSet Reddit credentials for all channels:")
        client_id = input("Client ID: ").strip()
        client_secret = input("Client Secret: ").strip()
        username = input("Username: ").strip()
        password = input("Password: ").strip()

        for channel_id in ["channel_1", "channel_2", "channel_3"]:
            from channel_manager import setup_reddit_credentials

            setup_reddit_credentials(channel_id, client_id, client_secret, username, password)

        print("Reddit credentials set for all channels!")


if __name__ == "__main__":
    main()
