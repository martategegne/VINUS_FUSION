#!/usr/bin/env python3
import argparse
from pathlib import Path

import cv2


def convert(video, output):
    import rosbag2_py
    from builtin_interfaces.msg import Time
    from cv_bridge import CvBridge
    from rclpy.serialization import serialize_message

    if output.exists():
        raise FileExistsError(f"Output already exists: {output}")
    cap = cv2.VideoCapture(str(video))
    if not cap.isOpened():
        raise ValueError(f"Cannot open {video}")
    fps = cap.get(cv2.CAP_PROP_FPS)
    if fps <= 0:
        cap.release()
        raise ValueError("Video has no valid frame rate")
    writer = rosbag2_py.SequentialWriter()
    writer.open(rosbag2_py.StorageOptions(uri=str(output), storage_id="sqlite3"),
                rosbag2_py.ConverterOptions("", ""))
    writer.create_topic(rosbag2_py.TopicMetadata(
        name="/cam0/image_raw", type="sensor_msgs/msg/Image", serialization_format="cdr"))
    bridge = CvBridge()
    count = 0
    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            if frame.shape[:2] != (1280, 720):
                raise ValueError("Expected 720x1280; calibrate at the actual image size")
            msg = bridge.cv2_to_imgmsg(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), encoding="mono8")
            stamp = round(count * 1_000_000_000 / fps)
            msg.header.stamp = Time(sec=stamp // 1_000_000_000, nanosec=stamp % 1_000_000_000)
            msg.header.frame_id = "camera"
            writer.write("/cam0/image_raw", serialize_message(msg), stamp)
            count += 1
    finally:
        cap.release()
        del writer
    return count, fps


def main():
    parser = argparse.ArgumentParser(description="Convert a portrait video to a ROS 2 image bag")
    parser.add_argument("--video", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    count, fps = convert(args.video, args.output)
    print(f"Wrote {count} frames at {fps:.3f} FPS to {args.output}")


if __name__ == "__main__":
    main()
