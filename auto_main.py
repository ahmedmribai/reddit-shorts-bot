import math
import re
import sys
import time
from pathlib import Path

import praw
from praw.models import MoreComments

from utils import settings
from utils.ai_methods import sort_by_similarity
from utils.cleanup import cleanup
from utils.console import print_step, print_substep
from utils.id import extract_id
from utils.imagedownloader import download_image, extract_image_url
from utils.posttextparser import posttextparser
from utils.subreddit import already_done, _contains_blocked_words
from utils.videos import save_data, check_done
from utils.voice import sanitize_text
from video_creation.background import (
    chop_background,
    download_background_audio,
    download_background_video,
    get_background_config,
    background_options,
)
from video_creation.final_video import make_final_video
from video_creation.screenshot_downloader import get_screenshots_of_reddit_posts
from video_creation.voices import save_text_to_mp3

sys.path.insert(0, str(Path(__file__).parent))


def _get_undone_submission_auto(
    reddit: praw.Reddit,
    subreddit_name: str,
    done_videos: list,
    config: dict,
    max_attempts: int = 30,
):
    subreddit = reddit.subreddit(subreddit_name)
    ai_enabled = config.get("ai", {}).get("ai_similarity_enabled", False)
    ai_keywords = config.get("ai", {}).get("ai_similarity_keywords", "")

    for attempt in range(max_attempts):
        threads = list(subreddit.hot(limit=50))
        if not threads:
            threads = list(subreddit.top(limit=50))

        if ai_enabled and ai_keywords:
            keywords = [k.strip() for k in ai_keywords.split(",")]
            threads, scores = sort_by_similarity(threads, keywords)

        for submission in threads:
            if already_done(done_videos, submission):
                continue
            if submission.over_18 and not config.get("settings", {}).get("allow_nsfw", False):
                continue
            if submission.stickied:
                continue
            if _contains_blocked_words(submission.title + " " + (submission.selftext or "")):
                continue
            is_storymode = config.get("settings", {}).get("storymode", False)
            if not is_storymode and submission.num_comments <= config.get("reddit", {}).get("thread", {}).get("min_comments", 10):
                continue
            if is_storymode and not submission.selftext:
                continue
            if is_storymode and len(submission.selftext) > config.get("settings", {}).get("storymode_max_length", 2000):
                continue
            if is_storymode and len(submission.selftext) < 30:
                continue

            return submission

        print_step(f"No valid post found on attempt {attempt + 1}/{max_attempts}. Trying different filter...")
        time.sleep(2)

    return None


def _build_reddit_object(submission, config: dict):
    content = {}
    content["thread_url"] = f"https://new.reddit.com/{submission.permalink}"
    content["thread_title"] = submission.title
    content["thread_id"] = submission.id
    content["is_nsfw"] = submission.over_18

    is_storymode = config.get("settings", {}).get("storymode", False)

    if is_storymode:
        method = config.get("settings", {}).get("storymodemethod", 0)
        if method == 1:
            content["thread_post"] = posttextparser(submission.selftext)
        else:
            content["thread_post"] = submission.selftext
        content["comments"] = []
    else:
        content["comments"] = []
        max_len = config.get("reddit", {}).get("thread", {}).get("max_comment_length", 500)
        min_len = config.get("reddit", {}).get("thread", {}).get("min_comment_length", 1)

        for top_level_comment in submission.comments:
            if isinstance(top_level_comment, MoreComments):
                continue
            if top_level_comment.body in ["[removed]", "[deleted]"]:
                continue
            if _contains_blocked_words(top_level_comment.body):
                continue
            if top_level_comment.stickied:
                continue
            sanitised = sanitize_text(top_level_comment.body)
            if not sanitised or sanitised == " ":
                continue
            if len(top_level_comment.body) > max_len:
                continue
            if len(top_level_comment.body) < min_len:
                continue
            if top_level_comment.author is None:
                continue

            content["comments"].append({
                "comment_body": top_level_comment.body,
                "comment_url": top_level_comment.permalink,
                "comment_id": top_level_comment.id,
            })

    return content


def run_channel(channel_id: str) -> str | None:
    from channel_manager import get_channel_config

    config = get_channel_config(channel_id)
    if not config:
        print(f"ERROR: No config for {channel_id}")
        return None

    settings.config = config

    print_step(f"=== Running {channel_id}: {config['channel']['name']} ===")

    videos_json_path = Path(f"channels/{channel_id}/videos.json")
    import json
    if videos_json_path.exists():
        done_videos = json.loads(videos_json_path.read_text(encoding="utf-8"))
    else:
        done_videos = []

    provider_type = config.get("content_provider", {}).get("type", "reddit")

    if provider_type == "hackernews":
        from content_providers.hackernews import HNProvider
        provider = HNProvider(config)
        reddit_object = provider.get_content(done_videos)
        if reddit_object is None:
            print("ERROR: Could not find a valid post from Hacker News.")
            return None
        reddit_id = reddit_object["thread_id"]
        print_step(f"Selected: {reddit_object['thread_title']}")
        print_step(f"URL: {reddit_object['thread_url']}")
        print_substep(f"Thread ID: {reddit_id}")
        is_storymode = config.get("settings", {}).get("storymode", False)
        use_post_images = False
    else:
        from reddit.subreddit import get_subreddit_threads
        config.setdefault("reddit", {}).setdefault("thread", {}).setdefault("subreddit", "AskReddit")
        subreddit_name = config["reddit"]["thread"]["subreddit"]

        creds = config["reddit"]["creds"]
        reddit = praw.Reddit(
            client_id=creds["client_id"],
            client_secret=creds["client_secret"],
            user_agent="Accessing Reddit threads",
            username=creds["username"],
            password=creds["password"],
            check_for_async=False,
        )

        submission = _get_undone_submission_auto(reddit, subreddit_name, done_videos, config)
        if submission is None:
            print("ERROR: Could not find a valid undone post after maximum attempts.")
            return None

        print_step(f"Selected: {submission.title}")
        print_step(f"URL: https://reddit.com{submission.permalink}")

        reddit_object = _build_reddit_object(submission, config)
        reddit_id = extract_id(reddit_object)
        print_substep(f"Thread ID: {reddit_id}")

        is_storymode = config.get("settings", {}).get("storymode", False)
        use_post_images = config["channel"].get("use_post_images", False)

        if is_storymode:
            use_post_images = False

        if use_post_images and not is_storymode:
            image_url = extract_image_url(submission)
            if image_url:
                img_path = f"assets/temp/{reddit_id}/post_image.png"
                result = download_image(image_url, img_path)
                if result:
                    reddit_object["post_image"] = str(result)
                    print_substep(f"Downloaded post image: {image_url}")
                    config["settings"]["background"]["background_video"] = "post_image"
                else:
                    config["settings"]["background"]["background_video"] = config.get("settings", {}).get("background", {}).get("background_video", "")
            else:
                config["settings"]["background"]["background_video"] = config.get("settings", {}).get("background", {}).get("background_video", "")

    try:
        tts_config = config["settings"]["tts"]
        if tts_config["voice_choice"] == "tiktok" and not tts_config.get("tiktok_sessionid", "").strip():
            print_substep("TikTok TTS selected but no sessionid set — falling back to Google Translate TTS", style="yellow")
            tts_config["voice_choice"] = "googletranslate"
        length, number_of_comments = save_text_to_mp3(reddit_object)
        length = math.ceil(length)

        get_screenshots_of_reddit_posts(reddit_object, number_of_comments)

        bg_video_key = config.get("settings", {}).get("background", {}).get("background_video", "")
        bg_audio_key = config.get("settings", {}).get("background", {}).get("background_audio", "")

        if bg_video_key and bg_video_key != "post_image":
            bg_video = get_background_config("video") if bg_video_key else None
            if bg_video:
                download_background_video(bg_video)
        else:
            bg_video = None

        bg_audio = get_background_config("audio") if bg_audio_key else None
        if bg_audio:
            download_background_audio(bg_audio)

        bg_config = {"video": bg_video, "audio": bg_audio}

        chop_background(bg_config, length, reddit_object)

        # Override subreddit to channel name so final_video saves in the right place
        channel_name = config["channel"]["name"]
        config["reddit"]["thread"]["subreddit"] = channel_name

        make_final_video(number_of_comments, length, reddit_object, bg_config)

        result_dir = Path(f"results/{channel_name}")
        result_dir.mkdir(parents=True, exist_ok=True)
        output_path = result_dir / f"{re.sub(r'[?\\\\\"%*:|<>]', '', reddit_object['thread_title'])[:251]}.mp4"
        if not output_path.exists():
            candidates = sorted(result_dir.glob("*.mp4"), key=lambda p: p.stat().st_mtime, reverse=True)
            if candidates:
                output_path = candidates[0]

        print_step(f"Video saved: {output_path}")
        return str(output_path)

    except Exception as e:
        print_step(f"ERROR during video creation: {e}")
        raise e
    finally:
        cleanup(reddit_id)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python auto_main.py <channel_id>")
        print("Channels: channel_1, channel_2, channel_3")
        sys.exit(1)

    result = run_channel(sys.argv[1])
    if result:
        print(f"SUCCESS: {result}")
    else:
        print("FAILED")
        sys.exit(1)
