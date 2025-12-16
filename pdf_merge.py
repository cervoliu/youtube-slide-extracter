import glob
from pathlib import Path

from PIL import Image

from config import SLIDES

import sys


def merge_pdf(output: Path = Path("slides.pdf")) -> None:
    slide_paths = sorted(glob.glob(str(SLIDES / "slide_*.png")))
    if not slide_paths:
        print("no slides to merge")
        return

    imgs = [Image.open(p).convert("RGB") for p in slide_paths]
    imgs[0].save(output, save_all=True, append_images=imgs[1:])
    print(f"merged {len(imgs)} slides -> {output}")

if __name__ == "__main__":
    output_path = Path("slides.pdf")
    if len(sys.argv) > 1:
        output_path = Path(sys.argv[1])

    merge_pdf(output_path)