#!/usr/bin/env python3
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import time


def stop(process):
    if process.poll() is None:
        os.killpg(process.pid, signal.SIGINT)
        try:
            process.wait(timeout=15)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGTERM)
            process.wait(timeout=10)


def main():
    parser = argparse.ArgumentParser(description="Check whether VINS publishes on the handheld bag")
    parser.add_argument("--bag", type=Path, required=True)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    bag, config, output = args.bag.resolve(), args.config.resolve(), args.output.resolve()
    if not (bag / "metadata.yaml").is_file() or not config.is_file():
        parser.error("Bag metadata and configuration must exist")
    output.mkdir(parents=True, exist_ok=False)
    os.environ.setdefault("ROS_DOMAIN_ID", "92")
    import rclpy
    from nav_msgs.msg import Odometry

    local_config = output / config.name
    content = config.read_text()
    content = re.sub(r"^output_path:.*$", "output_path: " + json.dumps(str(output)),
                     content, flags=re.MULTILINE)
    local_config.write_text(content)
    shutil.copy2(config.parent / "a04s_cam0.yaml", output / "a04s_cam0.yaml")
    count = 0
    last_ns = -1
    rclpy.init()
    node = rclpy.create_node("part5_probe")
    processes = []
    with (output / "trajectory.tum").open("x") as trajectory, (output / "estimator.log").open("w") as log:
        def callback(msg):
            nonlocal count, last_ns
            ns = msg.header.stamp.sec * 1_000_000_000 + msg.header.stamp.nanosec
            if ns <= last_ns:
                return
            p, q = msg.pose.pose.position, msg.pose.pose.orientation
            sec, nano = divmod(ns, 1_000_000_000)
            trajectory.write(f"{sec}.{nano:09d} {p.x:.9f} {p.y:.9f} {p.z:.9f} "
                             f"{q.x:.9f} {q.y:.9f} {q.z:.9f} {q.w:.9f}\n")
            trajectory.flush()
            count += 1
            last_ns = ns

        sub = node.create_subscription(Odometry, "/odometry", callback, 100)
        try:
            estimator = subprocess.Popen(
                ["ros2", "run", "vins_fusion_ros2", "vins_fusion_ros2_node", "--ros-args",
                 "-p", f"config_file:={local_config}", "-p", "use_sim_time:=true"],
                stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
            processes.append(estimator)
            deadline = time.monotonic() + 30
            while node.count_subscribers("/cam0/image_raw") == 0:
                if estimator.poll() is not None or time.monotonic() > deadline:
                    raise RuntimeError("Estimator failed to subscribe; inspect estimator.log")
                rclpy.spin_once(node, timeout_sec=0.2)
            with (output / "playback.log").open("w") as playback_log:
                player = subprocess.Popen(["ros2", "bag", "play", str(bag), "--clock"],
                                          stdout=playback_log, stderr=subprocess.STDOUT,
                                          start_new_session=True)
                processes.append(player)
                deadline = time.monotonic() + 600
                while player.poll() is None:
                    if estimator.poll() is not None or time.monotonic() > deadline:
                        raise RuntimeError("Estimator exited or playback timed out")
                    rclpy.spin_once(node, timeout_sec=0.2)
                if player.returncode:
                    raise RuntimeError("Bag playback failed; inspect playback.log")
                end = time.monotonic() + 3
                while time.monotonic() < end:
                    rclpy.spin_once(node, timeout_sec=0.1)
        finally:
            for process in reversed(processes):
                stop(process)
            node.destroy_node()
            if rclpy.ok():
                rclpy.shutdown()
    result = {"recorded_odometry_poses": count, "metric_endpoint_error_m": None,
              "note": "No metric endpoint error is valid without a metric scale reference."}
    (output / "summary.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
