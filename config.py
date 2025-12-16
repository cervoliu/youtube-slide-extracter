from pathlib import Path

TMP = Path("tmp")
FRAMES = TMP / "frames"
SLIDES = TMP / "slides"
VIDEO_BASE = TMP / "video"


def ensure_dirs() -> None:
    TMP.mkdir(exist_ok=True)
    FRAMES.mkdir(exist_ok=True)
    SLIDES.mkdir(exist_ok=True)
