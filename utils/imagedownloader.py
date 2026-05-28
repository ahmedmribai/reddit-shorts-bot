import re
from pathlib import Path

import requests

IMAGE_EXTENSIONS = (".jpg", ".jpeg", ".png", ".gif", ".webp")


def is_image_url(url: str) -> bool:
    if not url:
        return False
    return any(url.lower().endswith(ext) for ext in IMAGE_EXTENSIONS)


def extract_image_url(submission) -> str | None:
    if submission.is_self:
        return None
    url = submission.url
    if is_image_url(url):
        return url
    try:
        preview = submission.preview
        if preview and "images" in preview:
            source = preview["images"][0]["source"]
            return source["url"].replace("&amp;", "&")
    except (AttributeError, KeyError, IndexError):
        pass
    return None


def download_image(url: str, output_path: str | Path) -> Path | None:
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }
        resp = requests.get(url, headers=headers, timeout=30)
        resp.raise_for_status()
        output_path.write_bytes(resp.content)
        return output_path
    except Exception as e:
        print(f"Failed to download image {url}: {e}")
        return None
