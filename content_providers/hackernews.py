import re
import html
import time
from typing import Any
from pathlib import Path

import requests

from content_providers.base import ContentProvider
from utils.console import print_step, print_substep
from utils.subreddit import _contains_blocked_words
from utils.voice import sanitize_text


HN_API_BASE = "https://hacker-news.firebaseio.com/v0"


def _strip_html(text: str) -> str:
    """Strip HTML tags from HN text content and decode entities."""
    text = re.sub(r"<[^>]+>", " ", text)
    text = html.unescape(text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def _fetch_item(item_id: int) -> dict | None:
    try:
        r = requests.get(f"{HN_API_BASE}/item/{item_id}.json", timeout=15)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        print_substep(f"HN API error fetching {item_id}: {e}", style="red")
        return None


class HNProvider(ContentProvider):
    def get_content(self, done_videos: list) -> dict | None:
        print_step("Fetching Ask HN stories...")

        try:
            r = requests.get(f"{HN_API_BASE}/askstories.json", timeout=15)
            r.raise_for_status()
            story_ids = r.json()
        except Exception as e:
            print_substep(f"Failed to fetch askstories: {e}", style="red")
            return None

        if not story_ids:
            print_substep("No Ask HN stories found", style="yellow")
            return None

        done_ids = {v["id"] for v in done_videos}

        # Filter out already-done posts
        story_ids = [sid for sid in story_ids if str(sid) not in done_ids]

        if not story_ids:
            print_substep("All Ask HN stories have been used", style="yellow")
            return None

        blocked_words = self.config.get("reddit", {}).get("thread", {}).get("blocked_words", "").split(",")

        is_storymode = self.config.get("settings", {}).get("storymode", False)
        storymode_max_length = self.config.get("settings", {}).get("storymode_max_length", 2000)
        min_comments = self.config.get("reddit", {}).get("thread", {}).get("min_comments", 5)

        for sid in story_ids:
            item = _fetch_item(sid)
            if item is None:
                continue
            if item.get("type") != "story":
                continue
            if item.get("deleted") or item.get("dead"):
                continue

            title = item.get("title", "")
            text = item.get("text", "") or ""
            title_clean = _strip_html(title)
            text_clean = _strip_html(text)

            if _contains_blocked_words(title_clean + " " + text_clean):
                continue

            total_comments = item.get("descendants", 0)
            kids = item.get("kids", [])

            if not is_storymode and len(kids) < min_comments:
                continue
            if is_storymode and not text_clean:
                continue
            if is_storymode and len(text_clean) > storymode_max_length:
                continue
            if is_storymode and len(text_clean) < 30:
                continue

            result = self._build_content(item, is_storymode)
            if result:
                return result

        print_substep("No suitable Ask HN posts found after filtering", style="yellow")
        return None

    def _build_content(self, item: dict, is_storymode: bool) -> dict | None:
        story_id = item["id"]
        title = _strip_html(item.get("title", ""))
        text = _strip_html(item.get("text", ""))

        content = {
            "thread_url": f"https://news.ycombinator.com/item?id={story_id}",
            "thread_title": title,
            "thread_id": str(story_id),
            "is_nsfw": False,
        }

        if is_storymode:
            method = self.config.get("settings", {}).get("storymodemethod", 0)
            if method == 1:
                from utils.posttextparser import posttextparser
                content["thread_post"] = posttextparser(text)
            else:
                content["thread_post"] = text
            content["comments"] = []
        else:
            content["thread_post"] = None
            content["comments"] = self._fetch_comments(item)

        return content

    def _fetch_comments(self, item: dict) -> list:
        comments = []
        kid_ids = item.get("kids", [])

        max_len = self.config.get("reddit", {}).get("thread", {}).get("max_comment_length", 500)
        min_len = self.config.get("reddit", {}).get("thread", {}).get("min_comment_length", 1)

        for kid_id in kid_ids:
            if len(comments) >= 50:
                break
            comment = _fetch_item(kid_id)
            if comment is None:
                continue
            if comment.get("type") != "comment":
                continue
            if comment.get("deleted") or comment.get("dead"):
                continue

            body = _strip_html(comment.get("text", ""))
            sanitised = sanitize_text(body)
            if not sanitised or sanitised == " ":
                continue
            if len(body) > max_len:
                continue
            if len(body) < min_len:
                continue
            if _contains_blocked_words(body):
                continue

            comments.append({
                "comment_body": body,
                "comment_url": f"https://news.ycombinator.com/item?id={comment['id']}",
                "comment_id": str(comment["id"]),
            })

        return comments
