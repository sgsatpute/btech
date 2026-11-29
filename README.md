# FIELDLAB · Onboard UGV Navigation Simulation

This is a standalone software simulation for the latest project brief: a small differential-drive UGV that carries its own sensors. It replaces the earlier fixed-node WSN concept for this simulation. The code has no connection to a physical robot and its synthetic results must not be represented as hardware measurements.

## Run the Streamlit web dashboard

The cloud-compatible dashboard is `streamlit_app.py`. The original desktop Tkinter dashboard remains available as `app.py`, but Streamlit Community Cloud must use `streamlit_app.py` as its main file.

1. Install Python 3.10 or newer.
2. Install dependencies with `python -m pip install -r requirements.txt`.
3. Start locally with `streamlit run streamlit_app.py`.

To deploy on Streamlit Community Cloud, push this folder as the GitHub repository root, then create an app from that repository and select `streamlit_app.py` as the main file. No secrets or external services are needed. Public visitors can operate the browser session's simulated mission; no robot hardware is controlled.

## Run the dashboard

Requirements: Python 3.10+ with Tkinter. The simulation and experiment runner use only the Python standard library.

1. Extract the ZIP.
2. Open the `onboard_ugv_simulation` directory in VS Code.
3. Run `python app.py` in the terminal, or double-click `start.bat` on Windows.

The desktop dashboard includes scenario and GNSS condition selection, repeatable seed, mission stepping, automatic run/pause, obstacle insertion, planner comparison and CSV export.

For the detailed implementation walkthrough, including each module, sensor assumptions, data flow and CSV field meanings, read [`docs/IMPLEMENTATION_GUIDE.md`](docs/IMPLEMENTATION_GUIDE.md). For experiment setup and fair comparisons, read [`docs/EXPERIMENT_GUIDE.md`](docs/EXPERIMENT_GUIDE.md).

## Simulation workflow

```text
Synthetic ToF/ultrasonic returns ─► probabilistic local occupancy grid
                                                  │
Wheel encoder + IMU measurements ─► pose EKF ◄── GNSS fixes/dropouts
                                                  │
                          global grid planner ◄──┘
                                  │ route
                                  ▼
                    DWA dynamic-window controller
                                  │ wheel-speed targets
                                  ▼
                  simulated wheel PID + vehicle plant
                                  │
                           new sensor scan
```

The simulated truth world is used to generate range returns, GPS readings and collision outcomes. The mapping and planning stack receives sensor observations transformed using the EKF pose; it is not initialized from the truth map. The truth overlay is hidden by default and can be enabled for debugging.

Each control interval now advances moving obstacles, takes a fresh onboard-style scan, updates the observed map and repairs the route if needed, then selects and executes the next motion command. This keeps DWA from steering with an obstacle map that is already one full interval old. Range sensing still has configurable noise/dropout, so an obstacle can be missed and collision stops remain part of the simulation.

## Dashboard controls and displays

- **Scenario:** obstacle course, narrow passage, dynamic crossing, cluttered field, or rough terrain with an explicitly supplied synthetic terrain prior.
- **Planner to evaluate:** Dijkstra, A*, persistent D* Lite, or D*LHACA-inspired. **Plan route** and **Compare planners** use this selection. For reliable closed-loop motion, **Step** and **Start / Pause Mission** use D* Lite as the live route supervisor and show the selected planner beside it in the status card. This keeps the baseline planners available for evaluation while the moving-obstacle mission continues to replan incrementally.
- **Cost weights α / β:** tune terrain cost and map uncertainty/risk in both global route planning and DWA's short-horizon trajectory scoring.
- **GNSS condition:** nominal, degraded/noisy with dropouts, or outage.
- **Repeatable seed:** controls generated sensor noise and scenario repeatability.
- **Plan route:** calculate a route with the selected evaluation planner from the estimated current cell to the goal. Planning pauses a running mission so the selected route is visible.
- **Step / Start / Pause:** advance one 0.1-second interval or run continuously under D* Lite live supervision. The banner and planner card identify the active live planner.
- **Insert obstacle ahead:** add an obstacle to the truth world; range scans must observe it before mapping/planning respond.
- **Compare planners:** compare four global methods on the same observed-map snapshot. D* Lite instances are fresh for the side-by-side benchmark; the running mission planner retains its own search state.
- **Export run data (CSV):** save pose truth/estimate, covariance, speed, GNSS mode, planner timing, collisions and route metrics.
- **Show hidden world (debug):** reveal truth obstacles and the true vehicle location to compare against the estimated map/pose.

Map colors: blue triangle = EKF pose; green = observed free; red = occupied probability above the map threshold; slate = unknown; amber = synthetic terrain prior; cyan = global route; yellow = selected DWA rollout; orange outline = hidden truth in debug mode. The left 8×8 panel visualizes simulated ToF range zones in metres; invalid readings show as dashes, while a valid maximum-range reading shows its distance. The three sonar values are also in metres. The pose card reports whether a GNSS fix was received on the latest tick; the local-control card shows simulated encoder distance and gyro yaw increments. Exported mission CSVs include the 64 ToF ranges and validity flags, three sonar ranges and validity flags, encoder/gyro increments, GNSS fix status and position, and navigation metrics.

## Models and methods

### Onboard sensing

- **VL53L5CX abstraction:** 8×8 range display represented in a 2-D top-down ray model. Rows repeat azimuth bins with small range-noise differences; this is not the physical sensor's vertical/horizontal optical geometry or a validated driver model.
- **HC-SR04 abstraction:** three sequential left/front/right beams with configured maximum range, Gaussian noise and dropout.
- **IMU/encoder abstraction:** noisy distance and yaw increments include noise and a small gyro yaw bias.
- **GNSS abstraction:** fixes arrive periodically. Degraded mode adds larger position noise and dropouts; outage mode supplies no fixes.
- `configs/sensors_default.json` contains editable synthetic noise/dropout parameters. Change these to explore sensitivities; do not treat defaults as calibration data.

### Pose fusion

`estimation.py` implements a small planar EKF with state `[x, y, yaw]`. Wheel distance and IMU yaw change drive prediction; GNSS x/y observations update position and covariance. It is an educational filter, not the production ROS `robot_localization` package, and it omits bias states, full sensor timing, lever arms, geographic projection and robust GNSS outlier rejection.

### Probabilistic local map

`mapping.py` updates log odds along sensor rays: cells before a hit receive free evidence, the endpoint receives occupied evidence, and untouched cells stay unknown. Log odds are clamped; the dashboard classifies cells using a simple threshold. The planner treats unknown space with an explicit cost and adds clearance/risk costs around occupied cells. This is a simplified 2-D occupancy grid, not a validated Bayesian map or dynamic-object tracker.

### Global planning

- **Dijkstra:** nonnegative-cost reference without a heuristic.
- **A\*:** heuristic grid-search baseline.
- **D* Lite:** maintains its search structure across changed map costs and start-cell movement; newly observed cost changes update affected vertices.
- **D*LHACA-inspired:** the supplied D* Lite-based local key-bias variant. It is explicitly a research-inspired approximation; no claim of exact reproduction or inherited theoretical guarantees is made before equation-by-equation validation against Ahn et al.

All share a 4-connected grid objective. Unknown-cell traversal, obstacle inflation, terrain prior and uncertainty are separate cost contributions. The rough-terrain scenario provides generated map costs to study planner trade-offs; those costs are not inferred from the listed sensors and must not be described as sensed real terrain.

### Local control and vehicle

`control.py` samples linear/angular velocities in a dynamic window bounded by current speed and acceleration, forward-simulates short arcs, rejects paths colliding with the observed footprint-inflated map, and scores route progress, clearance, speed, terrain-prior exposure and occupancy uncertainty. The α and β controls affect both this local scoring and the global route cost. A differential-drive wheel plant then uses two PID controllers with simulated encoder feedback to follow wheel-speed targets. The model uses calibrated-looking grid units for teaching convenience, not measured chassis parameters; body shape, tire slip, inertia, battery voltage, motor saturation, mechanical backlash and real encoder quantization are not fully modeled.

## Repeatable experiments

From this directory:

```powershell
python run_experiments.py --trials 1 --max-steps 150 --seed 2026
```

The runner sweeps the five scenarios, four global planners and three GNSS conditions. It writes `results/navigation_experiments.csv`, `results/EXPERIMENT_SUMMARY.md`, and an SVG localization-RMSE chart. Use `--trials`, `--max-steps`, `--scenarios`, `--planners`, `--gnss`, `--alpha-values`, `--beta-values`, and `--sensor-config` to adjust a run. For example, add `--alpha-values 0.5 1 2 --beta-values 0.5 1 2` for a terrain/risk-weight sweep. Large sweeps may take time.

Metrics include goal success, travel distance, replans, collision stops, minimum clearance, pose RMSE, observed-map coverage/IoU, and average planning time. A one-trial run is a smoke/demo dataset, not publishable evidence. For reporting, increase trials, preserve seeds/configuration, summarize distributions and failures, and rerun on an independently validated implementation.

## Sensor calibration workflow

Fill `calibration/range_calibration_template.csv` with repeated measured ranges against measured ground-truth distances. Then run:

```powershell
python calibration/analyze_range_calibration.py calibration/range_calibration_template.csv
```

It reports sample count, bias, error standard deviation and RMSE per sensor label. Collect data across range, material, angle and lighting. This utility summarizes measurements; it does not automatically certify the sensor or generate an optimal model.

## Project structure

- `app.py` — professional Tk dashboard and visualization.
- `simulator.py` — scenarios, truth vehicle, EKF coordination, sensor/map update loop, persistent planner and metrics.
- `sensors.py` — configurable synthetic ToF, sonar, IMU, encoder and GNSS measurement models.
- `estimation.py` — planar pose EKF.
- `mapping.py` — log-odds occupancy grid and cost layers.
- `control.py` — dynamic-window trajectory selection, differential-drive plant and wheel PID loops.
- `planning.py` — Dijkstra, A*, D* Lite and inspired planner variant.
- `run_experiments.py` — reproducible simulation sweeps and outputs.
- `configs/sensors_default.json` — synthetic model parameters.
- `calibration/analyze_range_calibration.py` — summarizes measured range bias and dispersion.
- `calibration/` — range calibration data template and summary tool.
- `ros2/README.md` — version-aware ROS 2/Gazebo integration scaffold; not a launch-ready package.
- `IMPLEMENTATION_STATUS.md` — feature/evidence boundaries and remaining hardware integration.
- `docs/IMPLEMENTATION_GUIDE.md` — detailed system workflow, module descriptions, sensor assumptions and telemetry schema.
- `docs/EXPERIMENT_GUIDE.md` — run instructions, metric definitions, fair-comparison protocol and claim limits.
- `docs/PROJECT_MAP.md` — directory tree and purpose of each file/folder.

## ROS 2, Gazebo and physical prototype

`ros2/README.md` maps the simulator interfaces to ROS topics, TF frames, Nav2, `robot_localization`, Gazebo and ros_gz. It is a migration plan only; the current project does not contain an installable ROS package, Nav2 plugins or Gazebo world. The suggested Ubuntu 24.04 pairing is ROS 2 Jazzy and Gazebo Harmonic; confirm official installation support for the actual host/WSL setup before installing. RViz visualizes ROS data; Gazebo supplies simulated physics/sensors.

For hardware, calibrate wheel radius/track and sensor extrinsics, verify module voltage and timing, add an independent emergency stop, and test at low speed under supervision. HC-SR04 echo is commonly 5 V while ESP32 GPIO is 3.3 V; use an appropriate divider/level shifter. Never treat this simulator or its software stop logic as a safety-rated controller.

## Research traceability

The following references motivate methods; none validates this exact integrated system:

- Ahn et al. (2023), D*LHACA: https://academic.oup.com/jcde/article/10/6/2251/7395013
- Koenig & Likhachev, D* Lite: https://idm-lab.org/bib/abstracts/Koen02e.html
- Gao et al. (2024), D* Lite + DWA: https://www.mdpi.com/2075-1702/12/8/525
- VL53L5CX characterization (2026): https://www.mdpi.com/1424-8220/26/5/1639
- ROS 2 Jazzy installation: https://docs.ros.org/en/jazzy/Installation/Ubuntu-Install-Debs.html
- Nav2 docs: https://docs.nav2.org/jazzy/
- Nav2 localization setup: https://docs.nav2.org/jazzy/configuration_and_development/first_time_robot_setup_guide/
- Gazebo/ros2_control compatibility: https://github.com/ros-controls/gz_ros2_control#compatibility-matrix

