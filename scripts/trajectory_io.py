"""Trajectory formatting and EuRoC ground-truth conversion helpers."""
import csv
import math


def tum_pose(timestamp, position, quaternion):
    """Format a pose as seconds, xyz, quaternion xyzw."""
    values = (timestamp, *position, *quaternion)
    if len(values) != 8 or not all(math.isfinite(v) for v in values):
        raise ValueError("Expected eight finite TUM values")
    if sum(v * v for v in quaternion) < 1e-12:
        raise ValueError("Zero quaternion")
    return f"{timestamp:.9f} " + " ".join(f"{v:.9f}" for v in values[1:])


def tum_pose_ns(timestamp_ns, position, quaternion):
    """Format a ROS timestamp without converting nanoseconds to float."""
    seconds, nanos = divmod(timestamp_ns, 1_000_000_000)
    pose = tum_pose(0, position, quaternion)
    return f"{seconds}.{nanos:09d} " + pose.split(" ", 1)[1]


def euroc_to_tum(source, destination):
    """Convert EuRoC state_groundtruth_estimate0 CSV to TUM text."""
    previous = -1
    count = 0
    for row in csv.reader(source):
        if not row or row[0].lstrip().startswith("#"):
            continue
        if len(row) < 8:
            raise ValueError("EuRoC row requires timestamp, position and quaternion")
        ns = int(row[0])
        if ns <= previous:
            raise ValueError("Timestamps must be strictly increasing")
        seconds, nanos = divmod(ns, 1_000_000_000)
        position = tuple(map(float, row[1:4]))
        qw, qx, qy, qz = map(float, row[4:8])
        values = (*position, qx, qy, qz, qw)
        if not all(math.isfinite(v) for v in values):
            raise ValueError("Non-finite pose")
        norm = math.sqrt(qx*qx + qy*qy + qz*qz + qw*qw)
        if norm < 1e-6:
            raise ValueError("Zero quaternion")
        values = (*position, qx/norm, qy/norm, qz/norm, qw/norm)
        destination.write(f"{seconds}.{nanos:09d} " + " ".join(f"{v:.9f}" for v in values) + "\n")
        previous = ns
        count += 1
    if not count:
        raise ValueError("No poses found")
    return count