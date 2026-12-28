#!/usr/bin/env python3
"""Record nav_msgs/Odometry to a TUM trajectory."""
import argparse
from pathlib import Path

import rclpy
from nav_msgs.msg import Odometry
from rclpy.node import Node
from rclpy.utilities import remove_ros_args

from trajectory_io import tum_pose


class OdomRecorder(Node):
    def __init__(self, topic, stream):
        super().__init__("odom_recorder")
        self.stream = stream
        self.last_ns = -1
        self.count = 0
        self.subscription = self.create_subscription(Odometry, topic, self.callback, 100)

    def callback(self, msg):
        stamp = msg.header.stamp
        ns = stamp.sec * 1_000_000_000 + stamp.nanosec
        if ns <= self.last_ns:
            return
        p, q = msg.pose.pose.position, msg.pose.pose.orientation
        try:
            line = tum_pose(ns / 1_000_000_000, (p.x, p.y, p.z), (q.x, q.y, q.z, q.w))
        except ValueError as error:
            self.get_logger().warning(f"Skipping invalid pose: {error}")
            return
        self.stream.write(line + "\n")
        self.stream.flush()
        self.last_ns = ns
        self.count += 1
        if self.count % 100 == 0:
            self.get_logger().info(f"Saved {self.count} poses")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--topic", default="/odometry")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--overwrite", action="store_true")
    import sys
    args = parser.parse_args(remove_ros_args(args=sys.argv)[1:])
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w" if args.overwrite else "x", encoding="utf-8") as stream:
        rclpy.init()
        node = OdomRecorder(args.topic, stream)
        try:
            rclpy.spin(node)
        except KeyboardInterrupt:
            pass
        finally:
            node.get_logger().info(f"Saved {node.count} poses")
            node.destroy_node()
            if rclpy.ok():
                rclpy.shutdown()


if __name__ == "__main__":
    main()