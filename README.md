# VINUS FUSION

ROS 2 visual-inertial odometry based on the upstream VINS-Fusion ROS 2 port.
This repository adds a reproducible EuRoC monocular-IMU workflow, trajectory
recording and conversion tools, and tests. See [NOTICE.md](NOTICE.md) for
upstream attribution and licensing.

## Supported environment

The intended environment is Ubuntu 22.04 with ROS 2 Humble, including Ubuntu
22.04 under WSL2. The estimator needs a camera stream and an IMU stream with
matching calibration and timestamps. The supplied EuRoC configuration uses
`/cam0/image_raw` and `/imu0`. Stereo and other sensor configurations are
available under `config/` and require their own calibration and topic names.

## Clone and build

Install ROS 2 Humble and its development tools first. In an Ubuntu terminal:

```bash
source /opt/ros/humble/setup.bash
sudo apt update
sudo apt install -y git build-essential cmake python3-colcon-common-extensions \
  python3-rosdep python3-yaml python3-venv \
  libgoogle-glog-dev libeigen3-dev libceres-dev libopencv-dev \
  ros-humble-cv-bridge ros-humble-image-transport ros-humble-message-filters \
  ros-humble-rviz2 ros-humble-rosbag2-storage-default-plugins

mkdir -p ~/vinus_ws/src
cd ~/vinus_ws/src
git clone https://github.com/martategegne/VINUS_FUSION.git
cd ~/vinus_ws
colcon build --packages-select vins_fusion_ros2 --executor sequential
source install/setup.bash
```

For dependency resolution on a fresh machine, initialize rosdep once with
`sudo rosdep init`, then run `rosdep update` and
`rosdep install --from-paths src --ignore-src -r -y` from the workspace.
If rosdep is already initialized, skip initialization. The apt command above
also lists the core libraries explicitly. C++ compilation can take several
minutes. On a memory-limited machine set `CMAKE_BUILD_PARALLEL_LEVEL=2` before
building. Source `/opt/ros/humble/setup.bash` and `~/vinus_ws/install/setup.bash`
in every ROS terminal.

## Prepare EuRoC V1_01_easy

Obtain the EuRoC MAV dataset from the [ETH Zurich dataset index](https://projects.asl.ethz.ch/datasets/) and respect its
terms. The dataset is not included in this repository. The examples assume
`~/datasets/V1_01_easy.bag` and the extracted ASL directory
`~/datasets/V1_01_easy_asl`. Adjust paths to your files. The ZIP contains
`mav0/state_groundtruth_estimate0/data.csv`.

Use a separate Python virtual environment for conversion and evaluation:

```bash
python3 -m venv ~/venvs/vinus-tools
source ~/venvs/vinus-tools/bin/activate
python -m pip install --upgrade pip
python -m pip install rosbags evo "numpy<1.25" "matplotlib==3.7.5"
mkdir -p ~/datasets
rosbags-convert --src ~/datasets/V1_01_easy.bag --dst ~/datasets/V1_01_easy_ros2
deactivate
```

The destination must not already exist. Check that it contains `metadata.yaml`
and a `.db3` file. Do not convert again if you already have a usable ROS 2
bag. For a version 9 sqlite3 metadata file with empty QoS lists, Humble may
report “yaml-cpp: bad conversion”. Validate the narrow conversion first:

```bash
cd ~/vinus_ws
source /opt/ros/humble/setup.bash
source install/setup.bash
ros2 run vins_fusion_ros2 humble_metadata.py ~/datasets/V1_01_easy_ros2/metadata.yaml
ros2 run vins_fusion_ros2 humble_metadata.py ~/datasets/V1_01_easy_ros2/metadata.yaml --apply
```

The second command writes a `.bak` copy and updates metadata only after
validation. It refuses nonempty QoS profiles and other versions. Use it only
for the described incompatibility. Restore the backup if playback fails.

## Run and record

Create the output directory before launch because the default VINS
configuration uses `~/output/`. A leading `~` in `output_path` is expanded
using `HOME`. The recorder creates its own parent directory and refuses to
overwrite an existing trajectory unless `--overwrite` is supplied.

Terminal 1 starts the estimator.

```bash
mkdir -p ~/output/pose_graph
source /opt/ros/humble/setup.bash
source ~/vinus_ws/install/setup.bash
ros2 launch vins_fusion_ros2 vins_fusion_ros2.launch.py
```

Terminal 2 records `/odometry` in TUM format. Leave it running until playback
finishes, then press Ctrl+C. A recorder that waits for messages is expected.

```bash
source /opt/ros/humble/setup.bash
source ~/vinus_ws/install/setup.bash
ros2 run vins_fusion_ros2 record_odom.py --output ~/output/vins_tum.txt
```

Terminal 3 optionally opens RViz.

```bash
source /opt/ros/humble/setup.bash
source ~/vinus_ws/install/setup.bash
rviz2 -d ~/vinus_ws/src/VINUS_FUSION/config/vins_rviz_config.rviz
```

Terminal 4 plays the bag with the ROS clock and only the required topics.

```bash
source /opt/ros/humble/setup.bash
source ~/vinus_ws/install/setup.bash
ros2 bag play ~/datasets/V1_01_easy_ros2 --clock --topics /cam0/image_raw /imu0
```

Check `ros2 topic hz /odometry` while playing. Initialization requires motion
and sufficient tracked features. Stop the recorder after playback and check
`wc -l ~/output/vins_tum.txt` and `head -n 3 ~/output/vins_tum.txt`.
Each line contains timestamp, position xyz and quaternion xyzw. The native
`vio.csv` may be empty in this port, so use the odometry recorder for evaluation.
To use a different OpenCV YAML file, pass
`config_file:=/absolute/path/to/config.yaml` to the launch command. Calibration
file names are resolved relative to that YAML file. For live sensors set
`use_sim_time:=false` and configure topics and calibration appropriately.

## Evaluate against ground truth

Convert the EuRoC CSV to TUM. The converter preserves integer nanosecond
timestamps, normalizes quaternions and changes their order from wxyz to xyzw.

```bash
source /opt/ros/humble/setup.bash
source ~/vinus_ws/install/setup.bash
ros2 run vins_fusion_ros2 euroc_to_tum.py \
  ~/datasets/V1_01_easy_asl/mav0/state_groundtruth_estimate0/data.csv \
  ~/output/data.tum
```

Activate the evaluation environment in a separate terminal. Use SE(3)
alignment and report the association tolerance, number of matched poses,
trajectory duration and units with the metrics.

```bash
source ~/venvs/vinus-tools/bin/activate
cd ~/output
evo_ape tum data.tum vins_tum.txt -va --plot_mode xy \
  --save_plot ape_plot.png --save_results ape_results.zip
evo_traj tum vins_tum.txt --ref=data.tum -a --plot_mode xyz \
  --save_plot traj_overlay.png
evo_rpe tum data.tum vins_tum.txt -va --delta 1 --delta_unit m \
  --save_plot rpe_plot.png --save_results rpe_results.zip
deactivate
```

RPE here uses a one-meter interval. The evo CLI accepts meters, frames,
degrees and radians for delta units in the version used in the original run.
Avoid `-p` when saving plots headlessly. Use a new output name or directory
for each run to preserve previous results.

## Previous run and limitations

The supplied chat history reports a V1_01_easy monocular-IMU run with 1,251
recorded poses, 1,232 associated poses and translational APE RMSE 0.077222 m
after SE(3) alignment. It reports 61.550 s and 29.177 m for the estimated
trajectory. These are historical figures from the chat, not a guarantee or
a newly measured result. The full dataset and video are not included here.
The reported run covers VINS-Fusion only. Kimera-VIO and a comparison against
its paper require a separate implementation or clearly attributed published
results, according to the assignment requirements.

## Isolated integration test

With the workspace built and sourced, run the following from the repository
root. Choose an unused ROS domain and a new output directory. The test copies
the EuRoC configuration, starts the estimator and recorder, plays the bag,
and retains logs and the trajectory.

```bash
source /opt/ros/humble/setup.bash
source ~/vinus_ws/install/setup.bash
ROS_DOMAIN_ID=93 /usr/bin/python3 test/recorder_smoke.py
ROS_DOMAIN_ID=93 /usr/bin/python3 test/euroc_smoke.py \
  ~/datasets/V1_01_easy_ros2 ~/output/euroc_test_01
```

The replay requires the dataset and can take several minutes. Inspect
`estimator.log`, `recorder.log` and `playback.log` in the output directory.
The smoke test checks that poses were recorded, and does not impose an accuracy
threshold. Evaluate the resulting trajectory separately.

One isolated Ubuntu 22.04 / Humble replay produced 1,959 recorded poses.
evo associated 1,940 poses within 0.01 s and reported translation APE RMSE
0.072220 m and 1 m interval RPE RMSE 0.094684 m. The associated trajectory
covered 138.45 s and 58.309 m. The estimator logged abnormal IMU timestamp
jumps near shutdown. These figures describe this run only. Machine load and
playback scheduling can change the result. The run artifacts remain outside
the repository.

## File and task guide

| Task | Files | Tools and purpose |
| --- | --- | --- |
| ROS 2 estimator | `src/`, `include/`, `vins/` | C++, Ceres, Eigen, OpenCV and ROS 2 |
| Bag launch | `launch/vins_fusion_ros2.launch.py` | ROS launch arguments for config and clock |
| EuRoC settings | `config/euroc/euroc_mono_imu_config.yaml` | OpenCV YAML calibration, topics and output |
| Output path handling | `vins/include/vins/estimator/parameters.h` | Expand HOME and check output writability |
| Record odometry | `scripts/record_odom.py` | rclpy subscriber and TUM output |
| Convert ground truth | `scripts/euroc_to_tum.py`, `scripts/trajectory_io.py` | Python CSV parsing and pose validation |
| Adapt bag metadata | `scripts/humble_metadata.py` | PyYAML, validation and backup |
| Integration tests | `test/recorder_smoke.py`, `test/euroc_smoke.py` | ROS publisher and isolated bag replay |
| CI | `.github/workflows/humble.yml` | Humble build and test workflow |
| Build and tests | `CMakeLists.txt`, `package.xml`, `test/` | ament, colcon, unittest and CTest |

## Verification

```bash
cd ~/vinus_ws
source /opt/ros/humble/setup.bash
colcon test --packages-select vins_fusion_ros2 --event-handlers console_direct+
colcon test-result --verbose
```

For Python-only checks from the repository root, run
`python3 -m unittest discover -s test -v` with PyYAML installed.
Unit tests cover timestamp and quaternion ordering, invalid trajectories,
metadata conversion and refusal of unsupported metadata. A successful build
and unit tests do not establish dataset accuracy. Run the bag and evaluate
the resulting trajectory to verify an end-to-end experiment.

## Troubleshooting

- **Empty configuration filename** — use the launch command or provide the
  `config_file` ROS parameter explicitly. Running the executable alone does
  not supply the default configuration.
- **No odometry** — check bag topic names and timestamps, clock playback,
  calibration, image encoding and IMU rate. Wait for initialization.
- **Missing asctec_hl_comm** — play only the camera and IMU topics as shown.
- **NumPy/SciPy binary mismatch or Matplotlib import error** — use the isolated
  evaluation virtual environment. Avoid mixing user pip packages with system
  Python packages.
- **No plots** — confirm the evaluation environment is active and use
  `--save_plot` without an interactive plot flag.
- **Permission or output error** — create `~/output` and check ownership.
  Keep datasets and generated results outside the source tree.
  
  ##   links to demo video

  .  https://youtu.be/tFrVSTY6olU                to vinus fusion both presentation and demo video

  .https://youtu.be/ZGcIyASd4pM                to part 5 bonus work presentation and demo

  .https://youtube.com/shorts/4nAqIV6z7Ak       orignal checkboard video record by using samsung galaxy A04s

  .https://youtube.com/shorts/wOzh79VKsmI       orignal walk video record by using samsung galaxy A04s
