import subprocess
from pathlib import Path

from config import TMP, VIDEO_BASE, ensure_dirs
import sys

def find_downloaded_video() -> Path | None:
    """Return the first existing video file matching video.*"""
    for p in sorted(TMP.glob("video.*")):
        if p.is_file():
            return p
    return None


def download_video(url: str) -> Path:
    ensure_dirs()

    existing = find_downloaded_video()
    if existing:
        print(f"video already exists: {existing}")
        return existing

    out_tpl = f"{VIDEO_BASE}.%(ext)s"
    subprocess.run([
        "yt-dlp",
        "-f",
        "bv*+ba/b",
        "-o",
        out_tpl,
        url,
    ], check=True)

    downloaded = find_downloaded_video()
    if not downloaded:
        raise FileNotFoundError("Download completed but video file not found")
    print(f"downloaded video: {downloaded}")
    return downloaded


if __name__ == "__main__":

    if len(sys.argv) < 2:
        print("Usage: python download_video.py <youtube_url>")
        sys.exit(1)

    video_url = sys.argv[1]
    download_video(video_url)