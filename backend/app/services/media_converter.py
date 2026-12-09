"""Video/audio file and URL to MP3 conversion service using bundled ffmpeg and yt-dlp."""

from __future__ import annotations

import ipaddress
import logging
import os
import shutil
import socket
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Dict, Optional
from urllib.parse import urlparse

logger = logging.getLogger(__name__)

MEDIA_TO_MP3_FORMATS = {"mp4", "mkv", "mov", "avi", "webm", "flv", "m4v", "wmv", "wav", "m4a", "aac", "ogg", "flac"}
VALID_BITRATES = {"128k", "192k", "256k", "320k"}


def get_ffmpeg_binary() -> str:
    """Locate ffmpeg from system PATH or bundled imageio-ffmpeg wheel."""
    sys_ffmpeg = shutil.which("ffmpeg")
    if sys_ffmpeg:
        return sys_ffmpeg
    try:
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception as exc:
        raise RuntimeError(f"ffmpeg is unavailable: {exc}") from exc


def validate_public_media_url(raw_url: str) -> str:
    """Validate that URL is http(s) and does not resolve to loopback/private/link-local addresses."""
    url = (raw_url or "").strip()
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError("Please provide a valid http:// or https:// video URL")

    hostname = parsed.hostname
    if not hostname:
        raise ValueError("URL hostname is missing")
    if hostname.lower() in ("localhost", "127.0.0.1", "::1", "0.0.0.0"):
        raise ValueError("Localhost and internal URLs are not allowed")

    try:
        infos = socket.getaddrinfo(hostname, None)
        for info in infos:
            ip_str = info[4][0].split("%")[0]
            ip_obj = ipaddress.ip_address(ip_str)
            if (
                ip_obj.is_private
                or ip_obj.is_loopback
                or ip_obj.is_link_local
                or ip_obj.is_multicast
                or ip_obj.is_reserved
            ):
                raise ValueError("Private or internal network URLs are not allowed")
    except socket.gaierror as exc:
        raise ValueError(f"Could not resolve URL host '{hostname}': {exc}") from exc

    return url


def convert_media_file_to_mp3(
    input_path: str,
    output_path: str,
    bitrate: str = "192k",
    timeout: int = 180,
) -> None:
    """Extract and encode MP3 audio from any local video or audio file via ffmpeg."""
    safe_bitrate = bitrate if bitrate in VALID_BITRATES else "192k"
    ffmpeg = get_ffmpeg_binary()

    cmd = [
        ffmpeg,
        "-y",
        "-i",
        os.path.abspath(input_path),
        "-vn",
        "-acodec",
        "libmp3lame",
        "-b:a",
        safe_bitrate,
        "-f",
        "mp3",
        os.path.abspath(output_path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, check=False)
    if proc.returncode != 0 or not os.path.isfile(output_path) or os.path.getsize(output_path) == 0:
        err_tail = (proc.stderr or proc.stdout or "Unknown ffmpeg error").strip().splitlines()[-1:] or ["ffmpeg failed"]
        raise RuntimeError(f"Audio extraction failed: {err_tail[0]}")


def convert_url_to_mp3(
    video_url: str,
    output_path: str,
    bitrate: str = "192k",
) -> Dict[str, Any]:
    """Download and extract MP3 audio from a video/media URL using yt-dlp + bundled ffmpeg."""
    safe_url = validate_public_media_url(video_url)
    safe_bitrate = (bitrate if bitrate in VALID_BITRATES else "192k").rstrip("k")
    ffmpeg = get_ffmpeg_binary()

    try:
        import yt_dlp
    except ImportError as exc:
        raise RuntimeError("yt-dlp is not installed on the server") from exc

    with tempfile.TemporaryDirectory(prefix="ytdlp_mp3_") as tmp_dir:
        out_tmpl = str(Path(tmp_dir) / "%(title).80B.%(ext)s")
        ydl_opts: Dict[str, Any] = {
            "format": "bestaudio/best",
            "outtmpl": out_tmpl,
            "noplaylist": True,
            "quiet": True,
            "no_warnings": True,
            "ffmpeg_location": ffmpeg,
            "max_filesize": 150 * 1024 * 1024,
            "postprocessors": [
                {
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": "mp3",
                    "preferredquality": safe_bitrate,
                }
            ],
        }
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(safe_url, download=True)

        mp3_files = list(Path(tmp_dir).glob("*.mp3"))
        if not mp3_files:
            raise RuntimeError("Could not extract MP3 audio from the provided link")

        shutil.move(str(mp3_files[0]), os.path.abspath(output_path))
        return {
            "title": (info or {}).get("title") or mp3_files[0].stem,
            "duration": (info or {}).get("duration"),
            "extractor": (info or {}).get("extractor_key") or "Direct",
        }
