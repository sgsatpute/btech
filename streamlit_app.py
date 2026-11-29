"""Streamlit web dashboard for the onboard-sensor UGV software simulation."""
from __future__ import annotations

import math
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
import numpy as np
import streamlit as st

from mapping import FREE, OCCUPIED, UNKNOWN
from simulator import CELL_M, HEIGHT, SCENARIOS, WIDTH, NavigationSimulation


st.set_page_config(page_title="FIELDLAB | UGV Mission Simulator", page_icon="🤖", layout="wide")
st.markdown("""
<style>
.stApp { background: #0a101b; color: #e7edf5; }
[data-testid="stMetric"] { background: #121c2b; border: 1px solid #25354a; padding: 12px 16px; border-radius: 8px; }
[data-testid="stSidebar"] { background: #101a29; }
.block-container { padding-top: 1.2rem; }
</style>
""", unsafe_allow_html=True)

PLANNERS = ("Dijkstra", "A*", "D* Lite", "D*LHACA-inspired")
GNSS_MODES = ("Nominal GPS", "Degraded GPS", "GPS outage")


def new_sim(scenario: str, seed: int) -> NavigationSimulation:
    sim = NavigationSimulation(scenario, seed)
    sim.planner_name = st.session_state.planner
    sim.gnss_mode = st.session_state.gnss
    sim.alpha = st.session_state.alpha
    sim.beta = st.session_state.beta
    sim.plan()
    return sim


def get_sim() -> NavigationSimulation:
    key = (st.session_state.scenario, int(st.session_state.seed))
    if "sim" not in st.session_state or st.session_state.sim_key != key:
        st.session_state.sim = new_sim(*key)
        st.session_state.sim_key = key
    sim = st.session_state.sim
    changed = (sim.planner_name != st.session_state.planner or
               sim.gnss_mode != st.session_state.gnss or
               sim.alpha != st.session_state.alpha or sim.beta != st.session_state.beta)
    sim.planner_name = st.session_state.planner
    sim.gnss_mode = st.session_state.gnss
    sim.alpha = st.session_state.alpha
    sim.beta = st.session_state.beta
    if changed:
        sim.plan()
    return sim


def draw_map(sim: NavigationSimulation, show_truth: bool):
    states = np.zeros((HEIGHT, WIDTH), dtype=int)
    terrain = np.zeros((HEIGHT, WIDTH), dtype=float)
    for y in range(HEIGHT):
        for x in range(WIDTH):
            cell = (x, y)
            state = sim.occupancy.state(cell)
            states[y, x] = 0 if state == UNKNOWN else (1 if state == FREE else 2)
            terrain[y, x] = sim.world.terrain.get(cell, 0.0)

    fig, ax = plt.subplots(figsize=(11, 7), facecolor="#0a101b")
    ax.set_facecolor("#0a101b")
    ax.imshow(states, origin="upper", cmap=ListedColormap(["#344255", "#326b59", "#e05d73"]),
              vmin=0, vmax=2, interpolation="nearest", extent=(-0.5, WIDTH - 0.5, HEIGHT - 0.5, -0.5))
    if np.any(terrain):
        ax.imshow(np.ma.masked_where(terrain <= 0, terrain), origin="upper", cmap="YlOrBr",
                  alpha=0.38, vmin=0, vmax=1, interpolation="nearest",
                  extent=(-0.5, WIDTH - 0.5, HEIGHT - 0.5, -0.5))
    ax.set_xticks(np.arange(-0.5, WIDTH, 1), minor=True)
    ax.set_yticks(np.arange(-0.5, HEIGHT, 1), minor=True)
    ax.grid(which="minor", color="#172437", linewidth=0.45)
    ax.tick_params(colors="#91a2b8")
    for spine in ax.spines.values():
        spine.set_color("#25354a")

    if sim.path:
        ax.plot([p[0] for p in sim.path], [p[1] for p in sim.path], color="#36c7d5",
                linewidth=2.6, alpha=0.95, label="Global route")
    if sim.rollout:
        ax.plot([p[0] for p in sim.rollout], [p[1] for p in sim.rollout], color="#ffd166",
                linewidth=2.2, linestyle="--", label="DWA rollout")
    ax.scatter([sim.goal[0]], [sim.goal[1]], marker="*", s=180, color="#8de0a8",
               edgecolor="#0a101b", linewidth=0.8, label="Goal", zorder=5)
    ax.scatter([sim.filter.x], [sim.filter.y], marker="^", s=110, color="#55a0ff",
               edgecolor="white", linewidth=0.7, label="Estimated UGV", zorder=6)
    if show_truth:
        ax.scatter([sim.truth.x], [sim.truth.y], marker="o", s=65, facecolors="none",
                   edgecolors="#ff9f43", linewidth=1.8, label="True pose (debug)", zorder=6)
        obstacles = list(sim.world.static | ({sim.world.dynamic} if sim.world.dynamic else set()))
        if obstacles:
            ax.scatter([p[0] for p in obstacles], [p[1] for p in obstacles], marker="s", s=24,
                       color="#ff9f43", alpha=0.65, label="Truth obstacles (debug)")
    ax.set_xlim(-0.5, WIDTH - 0.5)
    ax.set_ylim(HEIGHT - 0.5, -0.5)
    ax.set_aspect("equal")
    ax.set_title("Observed occupancy map and planned motion", color="#e7edf5", loc="left", pad=12, weight="bold")
    ax.legend(loc="upper left", facecolor="#121c2b", edgecolor="#25354a", labelcolor="#e7edf5", fontsize=8)
    fig.tight_layout()
    return fig


def advance(sim: NavigationSimulation, count: int):
    finished = False
    for _ in range(count):
        if sim.step():
            finished = True
            break
    return finished


st.title("FIELDLAB  /  UGV Mission Simulator")
st.caption("Onboard-sensor navigation research · Python simulation · synthetic sensor data")

with st.sidebar:
    st.subheader("Mission configuration")
    st.selectbox("Scenario", SCENARIOS, key="scenario")
    st.selectbox("Global planner", PLANNERS, key="planner")
    st.selectbox("GNSS condition", GNSS_MODES, key="gnss")
    st.number_input("Repeatable seed", min_value=0, max_value=999999, value=17, step=1, key="seed")
    st.slider("Terrain cost weight α", 0.0, 4.0, 1.0, 0.1, key="alpha")
    st.slider("Map uncertainty weight β", 0.0, 4.0, 1.0, 0.1, key="beta")
    show_truth = st.checkbox("Show hidden world (debug)", value=False)
    st.divider()
    st.subheader("Mission actions")
    tick_batch = st.select_slider("Ticks per action", options=[1, 5, 10, 25, 50], value=10)
    step_clicked = st.button("Step simulation", use_container_width=True)
    run_clicked = st.button("Run selected ticks", type="primary", use_container_width=True)
    reset_clicked = st.button("Reset mission", use_container_width=True)
    compare_clicked = st.button("Compare planners", use_container_width=True)
    st.caption("Each tick represents 0.1 simulated seconds. Sensors are simulated; no hardware is connected.")

if "scenario" not in st.session_state:
    # Streamlit widget keys are populated by the widgets above; these defaults
    # keep direct page loads deterministic across Streamlit versions.
    st.session_state.setdefault("scenario", SCENARIOS[0])
    st.session_state.setdefault("planner", "D* Lite")
    st.session_state.setdefault("gnss", "Nominal GPS")
    st.session_state.setdefault("seed", 17)
    st.session_state.setdefault("alpha", 1.0)
    st.session_state.setdefault("beta", 1.0)

sim = get_sim()
if reset_clicked:
    st.session_state.sim = new_sim(st.session_state.scenario, int(st.session_state.seed))
    st.session_state.sim_key = (st.session_state.scenario, int(st.session_state.seed))
    sim = st.session_state.sim
if step_clicked:
    advance(sim, 1)
if run_clicked:
    finished = advance(sim, int(tick_batch))
    if finished:
        st.session_state.notice = "Simulation stopped: goal reached or the 600-second simulation cap was reached."
if "notice" in st.session_state:
    st.info(st.session_state.notice)

status = "GOAL REACHED" if math.hypot(sim.truth.x - sim.goal[0], sim.truth.y - sim.goal[1]) < 0.65 else "RUNNING"
if sim.tick_count >= 6000 and status != "GOAL REACHED":
    status = "TIME LIMIT"
st.markdown(f"**Mission status:** `{status}`")

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Scenario", sim.scenario)
c2.metric("Planner", sim.planner_name)
c3.metric("Route length", f"{len(sim.path)} cells")
c4.metric("Pose RMSE", f"{sim.localization_rmse * CELL_M:.3f} m")
c5.metric("Observed map", f"{sim.observed_fraction * 100:.1f}%")

left, right = st.columns([1.8, 1])
with left:
    st.pyplot(draw_map(sim, show_truth), use_container_width=True)
with right:
    st.subheader("Mission telemetry")
    st.write(f"**Tick:** {sim.tick_count}  ·  **Time:** {sim.tick_count * 0.1:.1f} s")
    st.write(f"**Pose estimate:** x={sim.filter.x:.2f}, y={sim.filter.y:.2f}, heading={math.degrees(sim.filter.yaw):.1f}°")
    if show_truth:
        st.write(f"**True pose (debug):** x={sim.truth.x:.2f}, y={sim.truth.y:.2f}")
    st.write(f"**GNSS:** {sim.gnss_mode} · latest fix {'received' if sim.latest_gnss else 'not received'}")
    st.write(f"**Replans:** {sim.replans}  ·  **Planning time:** {sim.plan_ms:.3f} ms")
    st.write(f"**Distance travelled:** {sim.travelled_cells * CELL_M:.2f} m  ·  **Collisions:** {sim.collisions}")
    st.write(f"**Route state:** {sim.last_plan}  ·  **Expanded nodes:** {sim.expanded}")
    st.caption("True pose is shown as simulation telemetry only. The estimator and planner consume synthetic sensor observations and the estimated pose.")

st.subheader("Synthetic sensor readings")
sensor_col, sonar_col = st.columns([1.2, 1])
with sensor_col:
    tof = np.array([[sim.sensors.last_tof[y][x] * CELL_M if sim.sensors.last_tof_valid[y][x] else np.nan
                     for x in range(8)] for y in range(8)])
    st.caption("VL53L5CX 8×8 display proxy · values in metres · blank cells are invalid samples")
    st.dataframe(tof, use_container_width=True, height=300)
with sonar_col:
    st.caption("Ultrasonic proxy ranges (metres)")
    labels = ("Left", "Front", "Right")
    cols = st.columns(3)
    for i, label in enumerate(labels):
        value = sim.sensors.last_sonar[i] * CELL_M if sim.sensors.last_sonar_valid[i] else None
        cols[i].metric(label, f"{value:.2f} m" if value is not None else "No return")
    st.caption(f"Encoder increment: {sim.latest_encoder_distance_cells * CELL_M:.3f} m · IMU yaw increment: {math.degrees(sim.latest_gyro_yaw_delta_rad):.2f}°")

if compare_clicked:
    with st.spinner("Comparing planners on the current observed map..."):
        from planning import compare_planners
        results = compare_planners(sim.occupancy.to_planner_grid(terrain_layer=sim.world.terrain), sim._start(), sim.goal, sim.alpha, sim.beta)
    st.subheader("Planner comparison")
    st.dataframe([{"Planner": r.name, "Route cells": len(r.path), "Distance cost": round(r.distance, 2),
                   "Terrain cost": round(r.terrain_cost, 2), "Risk cost": round(r.risk_cost, 2),
                   "Planning time (ms)": round(r.elapsed_ms, 3), "Status": "Route found" if r.path else "No route"}
                  for r in results], use_container_width=True, hide_index=True)

if sim.log:
    st.subheader("Recent simulation log")
    st.dataframe(sim.log[-20:][::-1], use_container_width=True, hide_index=True)
    import csv
    import io
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(sim.log[0].keys()))
    writer.writeheader()
    writer.writerows(sim.log)
    st.download_button("Download mission log (CSV)", buffer.getvalue(), file_name="ugv_mission_log.csv", mime="text/csv")

st.divider()
st.caption("Research prototype in simulation only. VL53L5CX and ultrasonic readings are simplified synthetic proxies; planner and controller performance does not establish physical UGV safety or accuracy.")
