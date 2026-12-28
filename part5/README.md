# Part 5 — Handheld camera closed-loop experiment

Marta Tegegne · UDR/4457/16 · Combination 24

## Purpose

This experiment examines how a camera calibration and a walking video can be prepared for a visual odometry replay. The intended route is a closed loop. If the start and end are the same physical point, the estimated displacement between them can be used to assess closure. A metric error requires a trajectory with a known metric scale and a verified return to the start.

The supplied recordings are `choraboard.mp4` (checkerboard) and `walk.mp4` (walking). The recorded format was 720 × 1280 at 30 FPS. Raw videos and ROS bags are intentionally excluded from Git. Obtain the original recordings from the experiment owner and place them in `~/vins_part5/`, or substitute your own paths below.

## Files and tools

| Path | Purpose |
| --- | --- |
| `part5/scripts/diagnose_checkerboard.py` | Tests candidate inner-corner grids on sampled frames using OpenCV. |
| `part5/scripts/calibrate.py` | Fits camera intrinsics and distortion and writes a JSON result. |
| `part5/config/a04s_cam0.yaml` | Camera intrinsics used by the original experiment. |
| `part5/config/a04s_mono_config.yaml` | Camera-only VINS configuration for the replay probe. |
| `part5/scripts/video_to_bag.py` | Converts a portrait video to a ROS 2 SQLite bag of mono8 images. |
| `part5/scripts/probe_vins.py` | Starts VINS and bag playback, records odometry if published, and reports the pose count. |
| `part5/results/calibration_reported.json` | Values transcribed from the original calibration session. |
| `part5/results/checkerboard_sample.jpg` | Sample frame supplied with the calibration work. |

## Environment

The original work used Ubuntu 22.04 under WSL2 and ROS 2 Humble. For the scripts, install Python 3, NumPy, OpenCV, ROS 2 Humble, `rclpy`, `cv_bridge`, `rosbag2_py`, the SQLite storage plugin, and the standard image and odometry messages. The replay also requires a built and sourced `vins_fusion_ros2` workspace. Use the repository's main README for its C++ dependencies and build instructions. The system Python used by ROS must be able to import OpenCV and NumPy.

From the repository root, start with

```bash
source /opt/ros/humble/setup.bash
source ~/ros2_ws/install/setup.bash
python3 -c 'import cv2, numpy, rclpy, cv_bridge, rosbag2_py'
ros2 pkg executables vins_fusion_ros2
```

Use a fresh output path for each run. The scripts do not overwrite existing results or delete existing bags. Keep raw data and large outputs outside the repository.

## 1. Inspect the checkerboard

```bash
python3 part5/scripts/diagnose_checkerboard.py \
  --video ~/vins_part5/choraboard.mp4
```

The original session initially tried a 9 × 6 grid without a successful detection. The selected grid was 6 × 5 inner corners. Count inner corners, not squares, and verify the board visually. Detection can be slow on high-resolution video.

## 2. Calibrate

```bash
python3 part5/scripts/calibrate.py \
  --video ~/vins_part5/choraboard.mp4 \
  --output /tmp/part5-calibration-new.json
```

The script samples every fifth frame, detects and refines corners, then calls OpenCV camera calibration. At least five valid views are required. The original session accepted 20 views and reported a mean per-view L2 norm divided by the number of corners of 0.0544 px. This quantity differs from OpenCV's RMS reprojection error, which the new script also reports. The original session used a unit grid; physical square size was not provided. Intrinsics are in pixels and do not establish metric motion scale.

| Original reported parameter | Value |
| --- | --- |
| fx, fy | 1010.328355, 1014.623037 px |
| cx, cy | 363.398169, 638.446532 px |
| k1, k2 | 0.181418, −0.592495 |
| p1, p2 | 0.004555, −0.000873 |

The session did not print k3 or OpenCV RMS. Results may vary with the OpenCV version and detected views. Review the JSON before updating the camera YAML manually. The committed YAML preserves the original experiment's values.

## 3. Convert the walking video

```bash
python3 part5/scripts/video_to_bag.py \
  --video ~/vins_part5/walk.mp4 \
  --output ~/vins_part5/walk_ros2_new
ros2 bag info ~/vins_part5/walk_ros2_new
```

The converter writes grayscale images on `/cam0/image_raw` with timestamps derived from the video frame rate. The original bag contained 2,861 images over 95.3303208 s. It contained no IMU or second-camera stream. The original bag was approximately 2.64 GB, so bags are not tracked.

## 4. Probe the estimator

```bash
ROS_DOMAIN_ID=92 python3 part5/scripts/probe_vins.py \
  --bag ~/vins_part5/walk_ros2_new \
  --config part5/config/a04s_mono_config.yaml \
  --output ~/vins_part5/probe-new
```

The probe waits for the image subscriber, plays the bag with a simulated clock, and writes an estimator log, playback log, TUM trajectory and JSON summary. The output directory must not exist. Use a different ROS domain if 92 is already in use.

The current VINS initialization supports monocular plus IMU or stereo configurations. The walking bag has only one camera, and the configuration disables the IMU. The identity camera-to-body transform is a placeholder, not a measured extrinsic. This combination cannot initialize the estimator. An empty trajectory is not a zero-error trajectory. A metric endpoint error cannot be reported from this input.

## 5. Interpret and reproduce the experiment

The intended closure measure is `||p_end − p_start||` in metres after obtaining a valid metric trajectory and verifying the physical return to the start. No handheld metric endpoint measurement or RViz trajectory was available in the supplied material. Do not substitute the EuRoC benchmark ATE for this measurement. To complete metric evaluation, record synchronized IMU data with calibrated extrinsics or use a suitable stereo setup, then verify the start and end location and inspect the resulting trajectory in RViz.

The original commands were `python3 diagnose_cb.py`, `python3 calibrate.py` and `python3 video_to_bag.py` in the original Part 5 folder. The scripts here provide explicit paths and protect existing outputs. The original scripts and raw recordings remain in the owner's workspace.

## Recorded replay check

The replay on WSL2 / ROS 2 Humble used the installed VINS workspace at `0cdd0224b210ec40fdd951eca8a1973c18a7dc26`. The estimator started with IMU and stereo disabled. The probe recorded 0 odometry poses. Playback reported queue starvation warnings, so wall-clock playback was slower than the nominal recording. The result is in `part5/results/vins_probe.json`. The probe checks publication, not trajectory accuracy.

## Calibration rerun

A focused rerun used the documented checkerboard interval, frames 780–949. It detected 20 views and reproduced the original parameters. The mean per-view L2/N was 0.0543502 px and OpenCV RMS was 0.3064894 px. OpenCV 4.11.0 also returned k3 = 0.0654160. The full result is in `part5/results/calibration_rerun.json`. To repeat this focused check:

```bash
python3 part5/scripts/calibrate.py \
  --video ~/vins_part5/choraboard.mp4 --start-frame 780 --end-frame 950 \
  --output /tmp/part5-calibration-focused-new.json
```

The initial full-video scan was stopped because exhaustive detection was slow. The focused interval is a reproducibility check using the supplied recording.
