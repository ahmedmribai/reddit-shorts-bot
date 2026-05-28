import json
import os
import random
import re
from pathlib import Path
from random import randrange
from typing import Any, Dict, Tuple

import yt_dlp
from moviepy import AudioFileClip, VideoFileClip
from moviepy.video.io.ffmpeg_tools import ffmpeg_extract_subclip

from utils import settings
from utils.console import print_step, print_substep


def load_background_options():
    _background_options = {}
    # Load background videos
    with open("./utils/background_videos.json") as json_file:
        _background_options["video"] = json.load(json_file)

    # Load background audios
    with open("./utils/background_audios.json") as json_file:
        _background_options["audio"] = json.load(json_file)

    # Remove "__comment" from backgrounds
    del _background_options["video"]["__comment"]
    del _background_options["audio"]["__comment"]

    for name in list(_background_options["video"].keys()):
        pos = _background_options["video"][name][3]

        if pos != "center":
            _background_options["video"][name][3] = lambda t: ("center", pos + t)

    return _background_options


def get_start_and_end_times(video_length: int, length_of_clip: int) -> Tuple[int, int]:
    """Generates a random interval of time to be used as the background of the video.

    Args:
        video_length (int): Length of the video
        length_of_clip (int): Length of the video to be used as the background

    Returns:
        tuple[int,int]: Start and end time of the randomized interval
    """
    initialValue = 180
    # Issue #1649 - Ensures that will be a valid interval in the video
    while int(length_of_clip) <= int(video_length + initialValue):
        if initialValue == initialValue // 2:
            raise Exception("Your background is too short for this video length")
        else:
            initialValue //= 2  # Divides the initial value by 2 until reach 0
    random_time = randrange(initialValue, int(length_of_clip) - int(video_length))
    return random_time, random_time + video_length


def get_background_config(mode: str):
    """Fetch the background/s configuration"""
    try:
        choice = str(settings.config["settings"]["background"][f"background_{mode}"]).casefold()
    except AttributeError:
        print_substep("No background selected. Picking random background'")
        choice = None

    # Handle default / not supported background using default option.
    # Default : pick random from supported background.
    if not choice or choice not in background_options[mode]:
        choice = random.choice(list(background_options[mode].keys()))

    return background_options[mode][choice]


def download_background_video(background_config: Tuple[str, str, str, Any]):
    """Downloads the background/s video from YouTube."""
    Path("./assets/backgrounds/video/").mkdir(parents=True, exist_ok=True)
    # note: make sure the file name doesn't include an - in it
    uri, filename, credit, _ = background_config
    if Path(f"assets/backgrounds/video/{credit}-{filename}").is_file():
        return
    print_step(
        "We need to download the backgrounds videos. they are fairly large but it's only done once. 😎"
    )
    print_substep("Downloading the backgrounds videos... please be patient 🙏 ")
    print_substep(f"Downloading {filename} from {uri}")
    ydl_opts = {
        "format": "bestvideo[height<=1080][ext=mp4]",
        "outtmpl": f"assets/backgrounds/video/{credit}-{filename}",
        "retries": 10,
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        ydl.download(uri)
    print_substep("Background video downloaded successfully! 🎉", style="bold green")


def download_background_audio(background_config: Tuple[str, str, str]):
    """Downloads the background/s audio from YouTube."""
    Path("./assets/backgrounds/audio/").mkdir(parents=True, exist_ok=True)
    # note: make sure the file name doesn't include an - in it
    uri, filename, credit = background_config
    if Path(f"assets/backgrounds/audio/{credit}-{filename}").is_file():
        return
    print_step(
        "We need to download the backgrounds audio. they are fairly large but it's only done once. 😎"
    )
    print_substep("Downloading the backgrounds audio... please be patient 🙏 ")
    print_substep(f"Downloading {filename} from {uri}")
    ydl_opts = {
        "outtmpl": f"./assets/backgrounds/audio/{credit}-{filename}",
        "format": "bestaudio/best",
        "extract_audio": True,
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        ydl.download([uri])

    print_substep("Background audio downloaded successfully! 🎉", style="bold green")


def chop_background(background_config: Dict[str, Tuple], video_length: int, reddit_object: dict):
    """Generates the background audio and footage to be used in the video and writes it to assets/temp/background.mp3 and assets/temp/background.mp4

    Args:
        reddit_object (Dict[str,str]) : Reddit object
        background_config (Dict[str,Tuple]]) : Current background configuration
        video_length (int): Length of the clip where the background footage is to be taken out of
    """
    thread_id = re.sub(r"[^\w\s-]", "", reddit_object["thread_id"])
    Path(f"assets/temp/{thread_id}").mkdir(parents=True, exist_ok=True)

    audio_config = background_config.get("audio")
    if audio_config and settings.config["settings"]["background"].get("background_audio_volume", 0) > 0:
        print_step("Finding a spot in the backgrounds audio to chop...✂️")
        try:
            audio_choice = f"{audio_config[2]}-{audio_config[1]}"
            background_audio = AudioFileClip(f"assets/backgrounds/audio/{audio_choice}")
            start_time_audio, end_time_audio = get_start_and_end_times(
                video_length, background_audio.duration
            )
            background_audio = background_audio.subclipped(start_time_audio, end_time_audio)
            background_audio.write_audiofile(f"assets/temp/{thread_id}/background.mp3")
        except Exception as e:
            print_substep(f"Background audio skipped: {e}")
    else:
        print_step("Volume was set to 0 or no audio config. Skipping background audio creation.")

    post_image = reddit_object.get("post_image")
    if post_image and Path(post_image).exists():
        print_step("Using post image as background (with Ken Burns zoom)...")
        import ffmpeg
        output_path = f"assets/temp/{thread_id}/background.mp4"
        try:
            W = settings.config["settings"]["resolution_w"]
            H = settings.config["settings"]["resolution_h"]
            (
                ffmpeg
                .input(post_image, loop=1, framerate=30, t=video_length)
                .filter("zoompan", z="min(zoom+0.0015,1.1):d=" + str(video_length * 30) + ":fps=30")
                .filter("scale", W, H, force_original_aspect_ratio="increase")
                .filter("crop", W, H)
                .output(output_path, vcodec="libx264", pix_fmt="yuv420p")
                .overwrite_output()
                .run(quiet=True)
            )
            print_substep("Post image background created successfully!", style="bold green")
            return "post_image"
        except Exception as e:
            print_substep(f"Image background failed ({e}), falling back to solid color.", style="yellow")
            (
                ffmpeg
                .input("color=c=black:s=" + str(settings.config["settings"]["resolution_w"]) + "x" + str(settings.config["settings"]["resolution_h"]) + ":d=" + str(video_length), f="lavfi")
                .output(output_path, vcodec="libx264", pix_fmt="yuv420p")
                .overwrite_output()
                .run(quiet=True)
            )
            return "fallback"

    video_config = background_config.get("video")
    if video_config is None:
        print_step("No background video configured. Using solid color.")
        import ffmpeg
        W = settings.config["settings"]["resolution_w"]
        H = settings.config["settings"]["resolution_h"]
        output_path = f"assets/temp/{thread_id}/background.mp4"
        (
            ffmpeg
            .input(f"color=c=black:s={W}x{H}:d={video_length}", f="lavfi")
            .output(output_path, vcodec="libx264", pix_fmt="yuv420p")
            .overwrite_output()
            .run(quiet=True)
        )
        return "fallback"

    print_step("Finding a spot in the backgrounds video to chop...✂️")
    video_choice = f"{video_config[2]}-{video_config[1]}"
    background_video = VideoFileClip(f"assets/backgrounds/video/{video_choice}")
    start_time_video, end_time_video = get_start_and_end_times(
        video_length, background_video.duration
    )
    # Extract video subclip
    try:
        with VideoFileClip(f"assets/backgrounds/video/{video_choice}") as video:
            new = video.subclipped(start_time_video, end_time_video)
            new.write_videofile(f"assets/temp/{thread_id}/background.mp4")

    except (OSError, IOError):  # ffmpeg issue see #348
        print_substep("FFMPEG issue. Trying again...")
        ffmpeg_extract_subclip(
            f"assets/backgrounds/video/{video_choice}",
            start_time_video,
            end_time_video,
            outputfile=f"assets/temp/{thread_id}/background.mp4",
        )
    print_substep("Background video chopped successfully!", style="bold green")
    return video_config[2]


# Create a tuple for downloads background (background_audio_options, background_video_options)
background_options = load_background_options()
