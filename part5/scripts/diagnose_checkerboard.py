#!/usr/bin/env python3
import argparse
from pathlib import Path

import cv2


def main():
    parser = argparse.ArgumentParser(description="Test candidate checkerboard sizes")
    parser.add_argument("--video", type=Path, required=True)
    args = parser.parse_args()
    cap = cv2.VideoCapture(str(args.video))
    if not cap.isOpened():
        raise SystemExit("Cannot open video")
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    print(f"Video: {int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))}x"
          f"{int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))}, "
          f"{cap.get(cv2.CAP_PROP_FPS):.1f} FPS, {total} frames")
    sizes = [(9, 6), (8, 6), (8, 5), (7, 6), (7, 5), (7, 4), (6, 5),
             (6, 4), (5, 4), (10, 7), (11, 8), (6, 9)]
    try:
        for size in sizes:
            hits = 0
            for fraction in (0.15, 0.3, 0.5, 0.7, 0.85):
                cap.set(cv2.CAP_PROP_POS_FRAMES, int(total * fraction))
                ok, frame = cap.read()
                if not ok:
                    continue
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                found, _ = cv2.findChessboardCornersSB(
                    gray, size, cv2.CALIB_CB_EXHAUSTIVE | cv2.CALIB_CB_ACCURACY)
                if not found:
                    found, _ = cv2.findChessboardCorners(gray, size)
                hits += int(found)
            if hits:
                print(f"Candidate {size}: {hits}/5 sampled frames")
    finally:
        cap.release()


if __name__ == "__main__":
    main()
