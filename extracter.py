import sys

from config import ensure_dirs
from download_video import download_video
from frame_extraction import extract_frames
from pdf_merge import merge_pdf
from slide_detection import detect_slides


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: python extracter.py <youtube_url>")
        sys.exit(1)

    url = sys.argv[1]
    ensure_dirs()
    video = download_video(url)
    extract_frames(video)
    detect_slides()
    merge_pdf()


if __name__ == "__main__":
    main()
