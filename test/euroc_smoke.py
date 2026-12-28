"""Run a VINS EuRoC integration experiment in a separate ROS domain."""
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
    if process.poll() is not None:
        return
    os.killpg(process.pid, signal.SIGINT)
    try:
        process.wait(timeout=20)
    except subprocess.TimeoutExpired:
        os.killpg(process.pid, signal.SIGTERM)
        process.wait(timeout=10)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bag", type=Path)
    parser.add_argument("output", type=Path, help="New output directory")
    args = parser.parse_args()
    bag = args.bag.resolve(strict=True)
    output = args.output.resolve()
    if not (bag / "metadata.yaml").is_file():
        parser.error("Bag must contain metadata.yaml")
    output.mkdir(parents=True, exist_ok=False)
    os.environ.setdefault("ROS_DOMAIN_ID", "93")

    import rclpy
    from ament_index_python.packages import get_package_share_directory

    share = Path(get_package_share_directory("vins_fusion_ros2"))
    config_dir = output / "config"
    shutil.copytree(share / "config" / "euroc", config_dir)
    config = config_dir / "euroc_mono_imu_config.yaml"
    content = config.read_text()
    content, count = re.subn(r"^output_path:.*$",
                             "output_path: " + json.dumps(str(output)),
                             content, flags=re.MULTILINE)
    if count != 1:
        raise RuntimeError("Expected one output_path setting")
    config.write_text(content)
    processes = []
    streams = []
    rclpy.init()
    node = rclpy.create_node("vinus_euroc_smoke")
    try:
        for name, command in (
            ("estimator", ["ros2", "launch", "vins_fusion_ros2",
                           "vins_fusion_ros2.launch.py", f"config_file:={config}"]),
            ("recorder", ["ros2", "run", "vins_fusion_ros2", "record_odom.py",
                          "--output", str(output / "vins_tum.txt")]),
        ):
            stream = (output / f"{name}.log").open("w")
            streams.append(stream)
            processes.append(subprocess.Popen(command, stdout=stream,
                                               stderr=subprocess.STDOUT,
                                               start_new_session=True))
        deadline = time.monotonic() + 45
        while True:
            if any(p.poll() is not None for p in processes):
                raise RuntimeError("A process exited before playback; inspect logs")
            rclpy.spin_once(node, timeout_sec=0.2)
            ready = all(node.count_subscribers(topic) > 0
                        for topic in ("/cam0/image_raw", "/imu0", "/odometry"))
            if ready:
                break
            if time.monotonic() > deadline:
                raise RuntimeError("Timed out waiting for subscribers")
        with (output / "playback.log").open("w") as stream:
            subprocess.run(["ros2", "bag", "play", str(bag), "--clock",
                            "--topics", "/cam0/image_raw", "/imu0"],
                           stdout=stream, stderr=subprocess.STDOUT, check=True,
                           timeout=900)
        time.sleep(2)
    finally:
        for process in reversed(processes):
            stop(process)
        for stream in streams:
            stream.close()
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()
    trajectory = output / "vins_tum.txt"
    if not trajectory.exists() or not trajectory.read_text().strip():
        raise RuntimeError("No poses recorded; inspect estimator.log")
    print(f"Experiment completed. Results in {output}")


if __name__ == "__main__":
    main()