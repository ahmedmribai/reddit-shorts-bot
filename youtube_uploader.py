import os
import pickle
import re
from pathlib import Path

from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

SCOPES = ["https://www.googleapis.com/auth/youtube.upload", "https://www.googleapis.com/auth/youtube"]

CLIENT_SECRET_FILE = "credentials/client_secret.json"
TOKEN_DIR = "credentials"


def get_authenticated_service(channel_name: str):
    token_file = Path(TOKEN_DIR) / f"token_{channel_name}.pickle"
    credentials = None

    if token_file.exists():
        with open(token_file, "rb") as f:
            credentials = pickle.load(f)

    if not credentials or not credentials.valid:
        if credentials and credentials.expired and credentials.refresh_token:
            credentials.refresh(Request())
        else:
            if not Path(CLIENT_SECRET_FILE).exists():
                print(
                    "YouTube client_secret.json not found in credentials/ folder.\n"
                    "To set up:\n"
                    "1. Go to https://console.cloud.google.com/apis/credentials\n"
                    "2. Create OAuth 2.0 Client ID (Desktop app)\n"
                    "3. Download JSON and save as credentials/client_secret.json\n"
                    "4. Run this script again to authorize"
                )
                return None
            flow = InstalledAppFlow.from_client_secrets_file(CLIENT_SECRET_FILE, SCOPES)
            credentials = flow.run_local_server(port=0)
        token_file.parent.mkdir(parents=True, exist_ok=True)
        with open(token_file, "wb") as f:
            pickle.dump(credentials, f)

    return build("youtube", "v3", credentials=credentials)


def generate_description(
    title: str,
    subreddit: str,
    channel_type: str,
    channel_name: str,
    tags: list = None,
):
    tag_str = " ".join(f"#{t}" for t in (tags or []))
    return (
        f"{title}\n\n"
        f"{'💪' if channel_type == 'bodybuilding' else '💰' if channel_type == 'finance' else '📖'} "
        f"Subscribe for more {channel_type.replace('_', ' ')} content!\n\n"
        f"Source: r/{subreddit}\n\n"
        f"{tag_str}\n\n"
        f"#shorts #youtubeshorts"
    )


def upload_video(
    youtube,
    video_path: str,
    title: str,
    description: str,
    tags: list = None,
    category_id: str = "24",  # Entertainment
    privacy_status: str = "public",
):
    body = {
        "snippet": {
            "title": title[:100],
            "description": description[:5000],
            "tags": (tags or [])[:500],
            "categoryId": category_id,
        },
        "status": {
            "privacyStatus": privacy_status,
            "selfDeclaredMadeForKids": False,
        },
    }

    media = MediaFileUpload(video_path, chunksize=-1, resumable=True)

    request = youtube.videos().insert(
        part="snippet,status",
        body=body,
        media_body=media,
    )

    print(f"Uploading: {title}")
    response = request.execute()
    video_id = response["id"]
    print(f"Uploaded! https://youtu.be/{video_id}")
    return video_id


def upload_shorts_vertical(
    youtube,
    video_path: str,
    title: str,
    description: str,
    tags: list = None,
    category_id: str = "24",
    privacy_status: str = "public",
):
    return upload_video(
        youtube,
        video_path,
        title,
        description,
        tags=tags,
        category_id=category_id,
        privacy_status=privacy_status,
    )


if __name__ == "__main__":
    service = get_authenticated_service("test_channel")
    if service:
        print("YouTube auth successful!")
