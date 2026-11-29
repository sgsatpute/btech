# Implementation and evidence status

## Implemented in software

- Separate hidden truth world and sensor-derived local map.
- Five scenarios, moving obstacles, repeatable pseudo-random seeds, and an explicit synthetic rough-terrain cost prior.
- Synthetic 8×8 ToF range-zone abstraction and three ultrasonic beams with configurable noise/dropout.
- Noisy encoder/IMU increments and nominal/degraded/lost GNSS model.
- Planar pose EKF prediction, nominal/degraded/outage GNSS correction, covariance and truth-relative RMSE display.
- Log-odds occupancy updates, unknown cells, map confidence, obstacle inflation and dynamic uncertainty costs.
- Dijkstra and A* fresh global search; persistent D* Lite repair for mission map changes.
- D*LHACA-inspired D* Lite key-cost bias, clearly marked as not yet paper-verified.
- Acceleration-bounded dynamic-window velocity sampling, short-horizon footprint checks, global/local terrain and uncertainty weighting, differential-drive wheel plant and two PID wheel-speed controllers using noisy simulated encoder feedback.
- Dashboard sensor display, hidden-world debug toggle, planner comparison, obstacle insertion, CSV mission logging.
- Sensor display and mission CSV identify invalid range returns separately from valid max-range returns; telemetry export includes all 64 simulated ToF zones, three sonars, encoder/gyro increments, GNSS fix status and navigation metrics.
- Control loop advances moving obstacles, senses the updated scene and repairs the observed-map route before DWA selects the next motion command, avoiding a full-tick stale obstacle map.
- Reproducible scenario/planner/GNSS experiment runner and CSV/SVG/Markdown output generation; results are generated when the runner is used.
- Range-calibration measurement template and summary utility.
- ROS 2/Gazebo interface and migration scaffold.

## Still not implemented / not validated

- Manufacturer-accurate VL53L5CX optical/firmware model, official driver, real ToF frame timing or measured sensor calibration.
- Measured HC-SR04 cross-talk/multipath/material model or physical sensor mounting transforms.
- Full inertial bias-state ESKF, GNSS geodetic projection, timestamp synchronization, antenna/IMU lever arms or robust innovation gating.
- 3-D mapping, camera/LiDAR, terrain classification, slope sensing or physical traversability estimates. Terrain cost is a synthetic prior and is not inferred from onboard sensors.
- Dynamic-object tracking/prediction beyond the moving-obstacle simulation and occupancy evidence updates.
- Full rigid-body physics, chassis polygon collision, tire slip calibration, motor driver electrical model, battery/voltage effects, emergency-stop hardware.
- Exact D*LHACA reproduction, paper-derived proof guarantees or independent benchmark validation.
- Installable ROS 2 package, Nav2 global/local plugins, Gazebo world/robot plugins, RViz launch, ESP32 ROS bridge or hardware driver. See `ros2/README.md` for the scaffold.
- Physical validation, safety certification, or evidence that simulated rates/accuracy transfer to a real UGV.

## Correct interpretation

The software demonstrates a more complete onboard sensing → occupancy mapping → pose-estimation → global planning → local control → wheel-loop simulation than the earlier WSN dashboard. It is still a student research prototype. Experiment values are synthetic and must be reported as simulation results only. The dated, measured BOM and real sensor/chassis calibration are external project tasks.

