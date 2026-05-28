from abc import ABC, abstractmethod
from typing import Any


class ContentProvider(ABC):
    def __init__(self, config: dict):
        self.config = config

    @abstractmethod
    def get_content(self, done_videos: list) -> dict | None:
        """Fetch and return a standardized content dict.

        Returns None if no content is available (all posts used, errors, etc.)

        Expected return format:
        {
            "thread_url": str,
            "thread_title": str,
            "thread_id": str,
            "is_nsfw": bool,
            "thread_post": list[str] | None,   # for storymode method 1
            "comments": list[dict],            # comments mode
        }
        """
        pass
