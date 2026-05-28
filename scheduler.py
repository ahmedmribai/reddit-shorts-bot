import json
import logging
import sys
import time
from datetime import datetime
from pathlib import Path

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler("scheduler.log"),
        logging.StreamHandler(sys.stdout),
    ],
)
log = logging.getLogger(__name__)

sys.path.insert(0, str(Path(__file__).parent))

LAST_RUN_FILE = "scheduler_state.json"


def load_state():
    if Path(LAST_RUN_FILE).exists():
        return json.loads(Path(LAST_RUN_FILE).read_text())
    return {}


def save_state(state: dict):
    Path(LAST_RUN_FILE).write_text(json.dumps(state, indent=2))


def should_run(channel_id: str, schedule_hours: int, state: dict) -> bool:
    last_run = state.get(channel_id, {}).get("last_run")
    if last_run is None:
        return True
    elapsed = time.time() - last_run
    return elapsed >= schedule_hours * 3600


def mark_run(channel_id: str, state: dict, success: bool):
    if channel_id not in state:
        state[channel_id] = {}
    state[channel_id]["last_run"] = time.time()
    state[channel_id]["last_status"] = "success" if success else "failed"
    state[channel_id]["last_run_time"] = datetime.now().isoformat()
    save_state(state)


def run_pipeline(channel_id: str) -> bool:
    log.info(f"Starting pipeline for {channel_id}")
    try:
        from auto_main import run_channel

        video_path = run_channel(channel_id)
        if video_path and Path(video_path).exists():
            log.info(f"Video generated: {video_path}")

            from channel_manager import get_channel_config
            config = get_channel_config(channel_id)
            if config and Path("credentials/token_" + channel_id + ".pickle").exists():
                try:
                    from youtube_uploader import get_authenticated_service, upload_shorts_vertical, generate_description

                    channel_name = config["channel"]["name"]
                    channel_type = config["channel"]["type"]
                    tags = config["channel"].get("description_tags", "").split(",")

                    youtube = get_authenticated_service(channel_id)
                    if youtube:
                        title = Path(video_path).stem.replace("_", " ").replace("-", " ")[:100]
                        subreddit = config["reddit"]["thread"]["subreddit"]
                        desc = generate_description(title, subreddit, channel_type, channel_name, tags)
                        upload_shorts_vertical(youtube, video_path, title, desc, tags=tags)
                        log.info(f"Uploaded {video_path}")
                except Exception as e:
                    log.warning(f"Upload skipped (not configured or error): {e}")
            else:
                log.info("YouTube not configured yet — video saved locally only.")

            return True
        else:
            log.error(f"No video file produced for {channel_id}")
            return False
    except Exception as e:
        log.exception(f"Pipeline failed for {channel_id}")
        return False


def main_loop():
    from channel_manager import get_channel_ids, get_channel_config

    log.info("=== Scheduler Started ===")
    log.info("Channels: channel_1 (Gym), channel_2 (Stories), channel_3 (Money)")

    state = load_state()

    while True:
        for channel_id in get_channel_ids():
            config = get_channel_config(channel_id)
            if not config:
                log.warning(f"Config not found for {channel_id}, skipping")
                continue

            schedule_hours = config["channel"].get("upload_schedule_hours", 8)

            if should_run(channel_id, schedule_hours, state):
                log.info(f"Time to run {channel_id} (last run: {state.get(channel_id, {}).get('last_run_time', 'never')})")
                success = run_pipeline(channel_id)
                mark_run(channel_id, state, success)
                log.info(f"{channel_id} completed {'successfully' if success else 'with errors'}")
            else:
                next_run = schedule_hours * 3600 - (time.time() - state.get(channel_id, {}).get("last_run", 0))
                h = int(next_run // 3600)
                m = int((next_run % 3600) // 60)
                if h % 2 == 0:
                    log.debug(f"{channel_id}: next run in ~{h}h{m}m")

        time.sleep(60)


if __name__ == "__main__":
    try:
        main_loop()
    except KeyboardInterrupt:
        log.info("Scheduler stopped by user.")
