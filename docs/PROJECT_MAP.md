# Project map

```text
onboard_ugv_simulation/
├── app.py                         Tkinter dashboard and mission CSV export
├── simulator.py                   World, mission-step orchestration and metrics
├── sensors.py                     Synthetic ToF, sonar, odometry/gyro and GNSS
├── estimation.py                  Planar pose EKF
├── mapping.py                     Log-odds occupancy grid and traversal risk
├── planning.py                    Dijkstra, A*, D* Lite, inspired variant
├── control.py                     DWA, differential-drive plant and wheel PID
├── run_experiments.py              Repeatable batch experiment runner
├── start.bat                       Windows launcher
├── requirements.txt                Runtime requirements (standard library only)
├── configs/
│   └── sensors_default.json         Synthetic sensor noise/dropout parameters
├── calibration/
│   ├── range_calibration_template.csv
│   └── analyze_range_calibration.py  Summarize collected physical range data
├── docs/
│   ├── IMPLEMENTATION_GUIDE.md      Detailed data flow, models and telemetry fields
│   ├── EXPERIMENT_GUIDE.md          Experiment setup and evaluation definitions
│   └── PROJECT_MAP.md               This directory map
├── results/
│   └── README.md                    Explains generated experiment artifacts
├── ros2/
│   └── README.md                    Future ROS 2/Gazebo integration scaffold
├── README.md                        Quick start and dashboard overview
└── IMPLEMENTATION_STATUS.md         Implemented, missing and unvalidated features
```

Keep the simulation modules at the project root when running `python app.py` or `python run_experiments.py`; these scripts import each other as sibling modules.
