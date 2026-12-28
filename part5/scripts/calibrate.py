#!/usr/bin/env python3
import argparse
import json
from pathlib import Path

import cv2
import numpy as np

BOARD = (6, 5)
CRITERIA = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.001)


def calibrate(video, start_frame=0, end_frame=None):
    cap = cv2.VideoCapture(str(video))
    if not cap.isOpened():
        raise ValueError(f"Cannot open {video}")
    obj = np.zeros((BOARD[0] * BOARD[1], 3), np.float32)
    obj[:, :2] = np.mgrid[0:BOARD[0], 0:BOARD[1]].T.reshape(-1, 2)
    objects, images, frames = [], [], []
    shape = None
    if start_frame < 0 or (end_frame is not None and end_frame <= start_frame):
        raise ValueError("Invalid frame interval")
    cap.set(cv2.CAP_PROP_POS_FRAMES, start_frame)
    index = start_frame
    flags = cv2.CALIB_CB_EXHAUSTIVE | cv2.CALIB_CB_ACCURACY
    try:
        while cap.isOpened() and len(images) < 35 and (end_frame is None or index < end_frame):
            ok, frame = cap.read()
            if not ok:
                break
            if index % 5 == 0:
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                shape = gray.shape[::-1]
                found, corners = cv2.findChessboardCornersSB(gray, BOARD, flags)
                if not found:
                    found, corners = cv2.findChessboardCorners(
                        gray, BOARD, cv2.CALIB_CB_ADAPTIVE_THRESH | cv2.CALIB_CB_NORMALIZE_IMAGE)
                    if found:
                        corners = cv2.cornerSubPix(gray, corners, (11, 11), (-1, -1), CRITERIA)
                if found:
                    objects.append(obj.copy())
                    images.append(corners)
                    frames.append(index)
            index += 1
    finally:
        cap.release()
    if len(images) < 5:
        raise ValueError(f"Only {len(images)} usable frames; at least five are required")
    rms, matrix, distortion, rotations, translations = cv2.calibrateCamera(
        objects, images, shape, None, None)
    errors = []
    for obj, observed, rotation, translation in zip(objects, images, rotations, translations):
        projected, _ = cv2.projectPoints(obj, rotation, translation, matrix, distortion)
        errors.append(cv2.norm(observed, projected, cv2.NORM_L2) / len(projected))
    return {
        "image_width": shape[0], "image_height": shape[1],
        "inner_corners": list(BOARD), "frame_indices": frames,
        "opencv_rms_px": float(rms),
        "mean_view_l2_per_corner_px": float(np.mean(errors)),
        "camera_matrix": matrix.tolist(), "distortion": distortion.ravel().tolist(),
        "square_size": "unit grid; physical square size not supplied",
        "opencv_version": cv2.__version__,
    }


def main():
    parser = argparse.ArgumentParser(description="Calibrate from checkerboard video")
    parser.add_argument("--video", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--start-frame", type=int, default=0)
    parser.add_argument("--end-frame", type=int, default=None)
    args = parser.parse_args()
    result = calibrate(args.video, args.start_frame, args.end_frame)
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2)
        stream.write("\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
