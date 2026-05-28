import shutil
from pathlib import Path

import toml

BASE_DIR = Path("channels")

CHANNEL_DEFAULTS = {
    "channel_1": {
        "name": "Gym Stories",
        "type": "bodybuilding",
        "subreddits": ["bodybuilding", "naturalbodybuilding", "GettingShredded", "gym", "fitness"],
        "voice": "en_us_010",
        "tts_provider": "tiktok",
        "storymode": None,
        "max_comment_length": 500,
        "min_comment_length": 1,
        "background_video": "gym-workout",
        "background_audio": "workout-energy",
        "resolution_w": 1080,
        "resolution_h": 1920,
        "theme": "dark",
        "background_audio_volume": 0.12,
        "ai_keywords": "gains,transformation,muscle,shredded,bulk,cut,protein,workout,strength,gym,fitness,diet,abs,cardio,deadlift,bench,push,bodybuilding,natural,steroids,preworkout",
        "storymode_max_length": 2000,
        "upload_schedule_hours": 8,
        "description_tags": ["fitness", "gym", "bodybuilding", "workout", "muscle", "shorts"],
        "use_post_images": True,
    },
    "channel_2": {
        "name": "Reddit Stories",
        "type": "storytime",
        "subreddits": ["AskReddit", "TIFU", "ProRevenge", "MaliciousCompliance", "pettyrevenge"],
        "voice": "en_us_001",
        "tts_provider": "tiktok",
        "storymode": False,
        "max_comment_length": 500,
        "min_comment_length": 1,
        "background_video": None,
        "background_audio": "lofi",
        "resolution_w": 1080,
        "resolution_h": 1920,
        "theme": "dark",
        "background_audio_volume": 0.15,
        "ai_keywords": "story,storytime,scary,funny,weird,crazy,relationship,work,awkward,wrong,bad,good,worst,best,ever,mistake",
        "upload_schedule_hours": 6,
        "description_tags": ["reddit", "stories", "askreddit", "storytime", "shorts"],
        "use_post_images": False,
    },
    "channel_3": {
        "name": "Money Stories",
        "type": "finance",
        "subreddits": [
            "personalfinance",
            "povertyfinance",
            "FIRE",
            "sidehustle",
            "Entrepreneur",
            "wallstreetbets",
        ],
        "voice": "en_us_009",
        "tts_provider": "tiktok",
        "storymode": True,
        "storymodemethod": 1,
        "max_comment_length": 1000,
        "min_comment_length": 1,
        "background_video": "cityscape",
        "background_audio": "lofi",
        "resolution_w": 1080,
        "resolution_h": 1920,
        "theme": "dark",
        "background_audio_volume": 0.1,
        "ai_keywords": "debt,saved,invested,money mistake,FIRE,retirement,passive income,side hustle,six figures,financially,credit card,loan,net worth,dividend,budget,salary,stock,crypto,Dave Ramsey,wallstreet,options,trading,millionaire,broke",
        "storymode_max_length": 2500,
        "upload_schedule_hours": 8,
        "description_tags": ["personalfinance", "money", "investing", "wealth", "financialfreedom", "shorts"],
        "use_post_images": True,
    },
}


def get_channel_ids():
    return list(CHANNEL_DEFAULTS.keys())


def get_channel_config(channel_id: str):
    config_path = BASE_DIR / channel_id / "config.toml"
    if not config_path.exists():
        print(f"Config not found for {channel_id}. Run setup_channels() first.")
        return None
    return toml.load(str(config_path))


def get_channel_info(channel_id: str):
    config = get_channel_config(channel_id)
    if not config:
        return None
    return {
        "channel_id": channel_id,
        "name": config["channel"]["name"],
        "type": config["channel"]["type"],
        "subreddits": config["reddit"]["thread"]["subreddit"],
        "storymode": config["settings"].get("storymode"),
        "upload_schedule_hours": config["channel"].get("upload_schedule_hours", 8),
        "use_post_images": config["channel"].get("use_post_images", False),
    }


def setup_channels(reddit_creds: dict = None):
    for channel_id, defaults in CHANNEL_DEFAULTS.items():
        channel_dir = BASE_DIR / channel_id
        channel_dir.mkdir(parents=True, exist_ok=True)

        config_path = channel_dir / "config.toml"
        if config_path.exists():
            print(f"{channel_id} config already exists. Skipping.")
            continue

        videos_json = channel_dir / "videos.json"
        if not videos_json.exists():
            with open(videos_json, "w") as f:
                f.write("[]")

        config = {
            "content_provider": {
                "type": "reddit",
            },
            "channel": {
                "name": defaults["name"],
                "type": defaults["type"],
                "upload_schedule_hours": defaults["upload_schedule_hours"],
                "use_post_images": defaults["use_post_images"],
                "description_tags": ",".join(defaults["description_tags"]),
            },
            "reddit": {
                "creds": reddit_creds
                or {
                    "client_id": "",
                    "client_secret": "",
                    "username": "",
                    "password": "",
                    "2fa": False,
                },
                "thread": {
                    "subreddit": "+".join(defaults["subreddits"]),
                    "post_id": "",
                    "max_comment_length": defaults["max_comment_length"],
                    "min_comment_length": defaults["min_comment_length"],
                    "post_lang": "",
                    "blocked_words": "",
                    "min_comments": 10,
                },
            },
            "ai": {
                "ai_similarity_enabled": True,
                "ai_similarity_keywords": defaults["ai_keywords"],
            },
            "settings": {
                "allow_nsfw": False,
                "theme": defaults["theme"],
                "times_to_run": 1,
                "opacity": 0.85,
                "resolution_w": defaults["resolution_w"],
                "resolution_h": defaults["resolution_h"],
                "zoom": 1.0,
                "channel_name": defaults["name"],
                "storymode": defaults.get("storymode", False),
                "storymode_max_length": defaults.get("storymode_max_length", 2000),
                "background": {
                    "background_video": defaults["background_video"] or "",
                    "background_audio": defaults["background_audio"] or "lofi",
                    "background_audio_volume": defaults["background_audio_volume"],
                    "enable_extra_audio": False,
                    "background_thumbnail": False,
                },
                "tts": {
                    "voice_choice": defaults["tts_provider"],
                    "random_voice": False,
                    "tiktok_voice": defaults["voice"],
                    "tiktok_sessionid": "",
                    "streamlabs_polly_voice": "Matthew",
                    "python_voice": "1",
                    "py_voice_num": "2",
                    "silence_duration": 0.3,
                    "no_emojis": True,
                },
            },
        }

        if defaults.get("storymode"):
            config["settings"]["storymode"] = defaults["storymode"]
            if defaults.get("storymodemethod"):
                config["settings"]["storymodemethod"] = defaults["storymodemethod"]

        with open(config_path, "w", encoding="utf-8") as f:
            toml.dump(config, f)

        print(f"Created {channel_id} config at {config_path}")


def setup_reddit_credentials(channel_id: str, client_id: str, client_secret: str, username: str, password: str):
    config_path = BASE_DIR / channel_id / "config.toml"
    config = toml.load(str(config_path))
    config["reddit"]["creds"]["client_id"] = client_id
    config["reddit"]["creds"]["client_secret"] = client_secret
    config["reddit"]["creds"]["username"] = username
    config["reddit"]["creds"]["password"] = password
    with open(config_path, "w", encoding="utf-8") as f:
        toml.dump(config, f)
    print(f"Reddit credentials set for {channel_id}")


if __name__ == "__main__":
    setup_channels()
