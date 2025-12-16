import subprocess
from pathlib import Path
import tempfile
import shutil

import cv2
import numpy as np

from config import FRAMES
import sys


def detect_slide_bbox_and_temporal_range(
    video_path: Path, sample_n: int = 20
) -> tuple[tuple[int, int, int, int] | None, tuple[float, float]]:
    """Detect slide bounding box and temporal range (start_time, end_time) in seconds."""
    # Create temporary directory for sample frames
    temp_dir = Path(tempfile.mkdtemp())
    
    try:
        # Get video duration
        result = subprocess.run(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "format=duration",
                "-of",
                "default=noprint_wrappers=1:nokey=1",
                str(video_path),
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        duration = float(result.stdout.strip())
        
        # Extract sample frames across the video
        sample_times = np.linspace(0, duration, sample_n)
        frame_paths = []
        
        for i, t in enumerate(sample_times):
            frame_path = temp_dir / f"sample_{i:03d}.png"
            subprocess.run(
                [
                    "ffmpeg",
                    "-ss",
                    str(t),
                    "-i",
                    str(video_path),
                    "-frames:v",
                    "1",
                    "-q:v",
                    "2",
                    str(frame_path),
                ],
                capture_output=True,
                check=True,
            )
            if frame_path.exists():
                frame_paths.append((t, frame_path))
        
        if not frame_paths:
            return None, (0, duration)
        
        # Detect spatial bbox using variance across frames
        first_img = cv2.imread(str(frame_paths[0][1]))
        if first_img is None:
            return None, (0, duration)
        
        h0, w0, _ = first_img.shape
        target_w = 640
        scale = target_w / w0 if w0 > target_w else 1.0
        
        var_stack = []
        edge_scores = []
        
        for _, fp in frame_paths:
            img = cv2.imread(str(fp))
            if img is None:
                continue
            if scale != 1.0:
                img = cv2.resize(img, (int(w0 * scale), int(h0 * scale)))
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            var_stack.append(gray.astype(np.float32))
            
            # Compute edge density for temporal detection
            edges = cv2.Canny(gray, 50, 150)
            edge_scores.append(np.mean(edges > 0))
        
        # Spatial bbox detection
        bbox = None
        if var_stack:
            var_map = np.var(np.stack(var_stack, axis=0), axis=0)
            cutoff = np.percentile(var_map, 80)
            mask = (var_map > cutoff).astype(np.uint8) * 255
            mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
            
            contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            if contours:
                x, y, w, h = cv2.boundingRect(max(contours, key=cv2.contourArea))
                inv_scale = 1.0 / scale if scale != 0 else 1.0
                bbox = (
                    int(round(x * inv_scale)),
                    int(round(y * inv_scale)),
                    int(round(w * inv_scale)),
                    int(round(h * inv_scale)),
                )
        
        # Temporal range detection based on edge density
        if len(edge_scores) > 2:
            edge_threshold = np.percentile(edge_scores, 25)
            valid_indices = [i for i, score in enumerate(edge_scores) if score > edge_threshold]
            
            if valid_indices:
                start_idx = valid_indices[0]
                end_idx = valid_indices[-1]
                start_time = sample_times[start_idx]
                end_time = sample_times[end_idx]
            else:
                start_time, end_time = 0, duration
        else:
            start_time, end_time = 0, duration
        
        return bbox, (start_time, end_time)
    
    finally:
        # Clean up temp directory
        shutil.rmtree(temp_dir, ignore_errors=True)


def extract_frames(video_path: Path) -> None:
    # Ensure frames directory exists
    FRAMES.mkdir(parents=True, exist_ok=True)
    
    if any(FRAMES.glob("*.png")):
        print("frames already extracted, skipping")
        return

    print("detecting slide area and temporal range...")
    bbox, (start_time, end_time) = detect_slide_bbox_and_temporal_range(video_path)
    
    if bbox:
        x, y, w, h = bbox
        print(f"detected slide bbox: x={x}, y={y}, w={w}, h={h}")
        crop_filter = f"crop={w}:{h}:{x}:{y}"
    else:
        print("no specific bbox detected, using top 85% of frame")
        crop_filter = "crop=iw:ih*0.85:0:0"
    
    print(f"detected temporal range: {start_time:.1f}s to {end_time:.1f}s")
    
    # Extract frames only from the detected temporal range with cropping
    vf_filter = f"{crop_filter},fps=1"
    
    subprocess.run([
        "ffmpeg",
        "-ss", str(start_time),
        "-to", str(end_time),
        "-i",
        str(video_path),
        "-vf",
        vf_filter,
        str(FRAMES / "%05d.png"),
    ], check=True)
    print(f"extracted frames -> tmp/frames (from {start_time:.1f}s to {end_time:.1f}s, cropped to slide area)")

if __name__ == "__main__":

    if len(sys.argv) < 2:
        print("Usage: python frame_extraction.py <video_path>")
        sys.exit(1)

    video_file_path = Path(sys.argv[1])
    extract_frames(video_file_path)
