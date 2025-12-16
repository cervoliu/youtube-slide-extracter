from pathlib import Path

FRAMES = Path("tmp/frames")

for i in range(1236, 15000):
    frame_file = FRAMES / f"{i:05d}.png"
    if frame_file.exists():
        frame_file.unlink()