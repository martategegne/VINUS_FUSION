# Implementation record

Changes are based on the supplied chat and inspection of the WSL project.
The three pasted histories contained the same conversation. Commands in the
history are evidence of the previous workflow and were reviewed before reuse.

## Source import

- Imported the ROS 2 port from upstream revision
  `0cdd0224b210ec40fdd951eca8a1973c18a7dc26`.
- Files include `src/`, `include/`, `vins/`, `config/` and `launch/`.
- Tools were Git archive and Git. Attribution is in `NOTICE.md`.

## Launch and output paths

- `launch/vins_fusion_ros2.launch.py` exposes the config path and simulated
  clock as launch arguments.
- `vins/include/vins/estimator/parameters.h` expands a leading home directory
  in the output path, reports write failures and preserves existing CSV files.
- Tools were ROS launch, CMake and the Humble C++ compiler.

## Trajectories

- `scripts/record_odom.py` records the odometry topic to TUM format.
- `scripts/euroc_to_tum.py` and `scripts/trajectory_io.py` convert EuRoC CSV,
  preserve nanosecond timestamps and normalize ground-truth quaternions.
- Tests are in `test/test_trajectory_io.py` and `test/recorder_smoke.py`.
- Tools were Python unittest and rclpy.

## Bag compatibility

- `scripts/humble_metadata.py` validates the specific version 9 sqlite3
  empty-QoS case, backs up the original and supports explicit application.
- `test/test_humble_metadata.py` covers conversion and rejected inputs.
- Tools were PyYAML and unittest.

## Build and replay

- `CMakeLists.txt` installs the scripts and registers unit tests.
- `package.xml` declares ROS and system dependencies.
- `test/euroc_smoke.py` runs an isolated replay and retains logs.
- `.github/workflows/humble.yml` builds and tests on Humble.
- Ubuntu 22.04 validation passed the C++ build, CTest, recorder smoke test
  and a V1_01_easy replay. evo evaluated the trajectory as documented in
  `README.md`. GitHub Actions execution has not yet been verified.

## Documentation

- `README.md` covers installation, dataset preparation, launch, recording,
  evaluation, troubleshooting, results and file locations.
- `.gitattributes` and `.gitignore` keep source line endings predictable and
  exclude generated datasets and build outputs.