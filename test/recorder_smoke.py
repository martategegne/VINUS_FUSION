"""ROS integration smoke test. Run with ROS Humble sourced in an unused domain."""
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time

os.environ.setdefault("ROS_DOMAIN_ID", "94")

import rclpy
from nav_msgs.msg import Odometry


def main():
    recorder = Path(__file__).resolve().parents[1] / "scripts" / "record_odom.py"
    with tempfile.TemporaryDirectory(prefix="vinus-smoke-") as directory:
        output = Path(directory) / "poses.txt"
        topic = f"/vinus_smoke_{os.getpid()}/odometry"
        process = subprocess.Popen([sys.executable, str(recorder), "--topic", topic, "--output", str(output)])
        rclpy.init()
        node = rclpy.create_node("vinus_smoke_publisher")
        publisher = node.create_publisher(Odometry, topic, 100)
        try:
            deadline = time.monotonic() + 15
            while publisher.get_subscription_count() < 1:
                if process.poll() is not None or time.monotonic() > deadline:
                    raise RuntimeError("Recorder did not subscribe")
                rclpy.spin_once(node, timeout_sec=0.1)
            for second in range(1, 6):
                msg = Odometry()
                msg.header.stamp.sec = second
                msg.pose.pose.orientation.w = 1.0
                publisher.publish(msg)
                time.sleep(0.15)
            deadline = time.monotonic() + 5
            while time.monotonic() < deadline:
                if output.exists() and len(output.read_text().splitlines()) == 5:
                    break
                time.sleep(0.1)
            else:
                raise RuntimeError("Recorder did not write all poses")
        finally:
            if process.poll() is None:
                process.send_signal(signal.SIGINT)
                process.wait(timeout=10)
            node.destroy_node()
            if rclpy.ok():
                rclpy.shutdown()
        rows = output.read_text().splitlines()
        assert len(rows) == 5 and rows[0].split()[-1] == "1.000000000"
        print("Recorder smoke test passed")


if __name__ == "__main__":
    main()