# Experiment and evaluation guide

## Start with a small run

Open a terminal in this project folder. Begin with a single scenario, a baseline planner and a short run:

```powershell
python run_experiments.py --trials 1 --max-steps 100 --scenarios "Dynamic crossing" --planners "A*" --gnss "Nominal GPS"
```

The runner writes files under `results/`:

- `navigation_experiments.csv` — one summary row per experiment case;
- `EXPERIMENT_SUMMARY.md` — selected configuration and mean values by planner;
- `localization_rmse_by_planner.svg` — a simple synthetic localization comparison chart.

The default sweep covers five scenarios × four planners × three GNSS modes. Start with a subset because the full sweep may take several minutes on a laptop. `--alpha-values` and `--beta-values` allow cost-weight sweeps; `--seed` sets the seed base and trials receive repeatable derived seeds.

## Metrics recorded

- **Success:** vehicle reached within 0.65 grid cells of the goal before the step cap.
- **Travel distance:** accumulated truth displacement, in cells (multiply by 0.25 for metres).
- **Collision stops:** truth-world footprint collision events that stop the virtual chassis. Not a hardware safety guarantee.
- **Minimum clearance:** closest measured distance from the truth pose to an obstacle, adjusted by the circular footprint approximation.
- **Localization RMSE:** root-mean-square EKF position error against hidden truth, in metres.
- **Observed-map fraction:** fraction of map cells classified as observed rather than unknown.
- **Observed-map IoU:** intersection-over-union of predicted occupied cells against truth for cells included in the score. Moving obstacles make this time-dependent.
- **Mean planning time:** local host software time per call; it is not a real-time hardware performance claim.

## Fair comparison checklist

For a report, hold scenario, start/goal, sensor configuration, GNSS mode, α/β, step cap and seed set constant across planners. Use multiple independent seeds and report mean plus spread (standard deviation or interquartile range), including failed runs and collisions. Avoid comparing a planner's best run to another planner's average. Keep the generated CSV and configuration JSON with the report.

Planner comparison in the dashboard is a single observed-map snapshot and uses fresh search instances. The batch runner evaluates closed-loop missions. These answer different questions and their timing/success figures should not be mixed.

## Limits on claims

All values are simulated. The sensor abstractions, terrain prior, wheel PID, chassis footprint, GNSS noise, noise distributions and runtime environment have not been calibrated against the intended prototype. The project is useful for algorithm-flow demonstrations and controlled software experiments; it does not establish field safety, real sensor accuracy, or physical navigation performance.
