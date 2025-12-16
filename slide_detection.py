from pathlib import Path

import cv2
import numpy as np
from skimage.metrics import structural_similarity as ssim

from config import FRAMES, SLIDES


def compute_diffs(frame_paths: list[Path]) -> list[float]:
    """Compute SSIM + edge-based change scores between consecutive frames."""
    diffs: list[float] = []
    prev_gray = None
    prev_edges = None

    for p in frame_paths:
        img = cv2.imread(str(p))
        if img is None:
            continue
        # Frames are already cropped during extraction
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        gray = cv2.resize(gray, (320, 180))

        edges = cv2.Canny(gray, 50, 150)

        if prev_gray is not None:
            ssim_score = ssim(prev_gray, gray, data_range=255)
            edge_diff = float(np.mean(np.abs(edges.astype(float) - prev_edges) / 255.0))
            combined = (1.0 - ssim_score) * 100.0 + edge_diff * 50.0
            diffs.append(combined)

        prev_gray = gray
        prev_edges = edges

    return diffs


def detect_slides(
    thresh: float = 5.0,
    percentile: float = 75.0,
    minor_factor: float = 0.6,
) -> int:
    frame_paths = sorted(FRAMES.glob("*.png"))
    if not frame_paths:
        print("no frames found; run extraction first")
        return 0

    for p in SLIDES.glob("slide_*.png"):
        p.unlink(missing_ok=True)

    # Frames are already cropped to slide area during extraction
    print("processing pre-cropped frames...")

    diffs = compute_diffs(frame_paths)
    if not diffs:
        print("no frames to compare")
        return 0

    percentile_val = float(np.percentile(diffs, percentile))
    adaptive_thresh = max(thresh, percentile_val)
    minor_thresh = adaptive_thresh * minor_factor

    print(f"diff stats: min={min(diffs):.2f}, max={max(diffs):.2f}, p{percentile}={percentile_val:.2f}")
    print(f"using threshold: major={adaptive_thresh:.2f}, minor={minor_thresh:.2f}")

    prev_gray = None
    prev_edges = None
    prev_img = None
    sid = 0
    last_saved_idx = -1
    cumulative_minor = 0.0

    for idx, p in enumerate(frame_paths):
        img = cv2.imread(str(p))
        if img is None:
            continue

        # Frames are already cropped during extraction
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        gray = cv2.resize(gray, (320, 180))
        edges = cv2.Canny(gray, 50, 150)

        if prev_gray is None:
            diff = 0.0
        else:
            ssim_score = ssim(prev_gray, gray, data_range=255)
            edge_diff = float(np.mean(np.abs(edges.astype(float) - prev_edges) / 255.0))
            diff = (1.0 - ssim_score) * 100.0 + edge_diff * 50.0

        save_current = False

        if prev_gray is None:
            save_current = True
            cumulative_minor = 0.0
        elif diff >= adaptive_thresh:
            # Save the final state of the previous slide before a big change.
            if prev_img is not None and last_saved_idx != idx - 1:
                sid += 1
                cv2.imwrite(str(SLIDES / f"slide_{sid:03d}.png"), prev_img)
                last_saved_idx = idx - 1

            save_current = True
            cumulative_minor = 0.0
        else:
            cumulative_minor += diff
            if cumulative_minor >= minor_thresh:
                save_current = True
                cumulative_minor = 0.0

        if save_current and last_saved_idx != idx:
            sid += 1
            cv2.imwrite(str(SLIDES / f"slide_{sid:03d}.png"), img)
            last_saved_idx = idx

        prev_gray = gray
        prev_edges = edges
        prev_img = img

    # Ensure the final state of the slide deck is captured.
    if last_saved_idx != len(frame_paths) - 1 and prev_img is not None:
        sid += 1
        cv2.imwrite(str(SLIDES / f"slide_{sid:03d}.png"), prev_img)

    print(f"detected {sid} slides -> tmp/slides")
    return sid

if __name__ == "__main__":
    detect_slides()