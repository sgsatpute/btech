"""Technical Streamlit mission-control dashboard for the UGV simulator."""
from __future__ import annotations

import csv
import io
import math

import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
import numpy as np
import streamlit as st

from mapping import FREE, OCCUPIED, UNKNOWN
from simulator import CELL_M, HEIGHT, SCENARIOS, WIDTH, NavigationSimulation


st.set_page_config(
    page_title="FIELDLAB | UGV Mission Control",
    page_icon="F",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=Manrope:wght@400;500;600;700;800&display=swap');
:root { --bg:#080d15; --panel:#101925; --panel2:#121e2c; --line:#223144; --muted:#8ea0b5; --text:#e7eef7; --teal:#43d6c5; --blue:#5ba8ff; --amber:#f5bd62; --red:#f0717e; }
.stApp { background:radial-gradient(ellipse at 54% -25%,#183149 0%,var(--bg) 48%); color:var(--text); font-family:'Manrope',sans-serif; }
.block-container { max-width:1680px; padding-top:1.05rem; padding-bottom:2rem; }
[data-testid="stSidebar"] { background:#0c1420; border-right:1px solid var(--line); }
[data-testid="stSidebar"] > div:first-child { padding-top:1.2rem; }
[data-testid="stMetric"] { background:linear-gradient(145deg,#121e2c,#0e1723); border:1px solid var(--line); border-radius:9px; padding:13px 15px; min-height:100px; }
[data-testid="stMetricLabel"] { color:var(--muted); font-size:.72rem; letter-spacing:.09em; text-transform:uppercase; }
[data-testid="stMetricValue"] { color:var(--text); font-family:'DM Mono',monospace; font-size:1.25rem; }
[data-testid="stMetricDelta"] { font-family:'DM Mono',monospace; font-size:.72rem; }
[data-baseweb="tab-list"] { gap:8px; border-bottom:1px solid var(--line); }
[data-baseweb="tab"] { color:#aab9c9; font-weight:700; padding:10px 16px; }
[aria-selected="true"][data-baseweb="tab"] { color:var(--teal)!important; }
button[kind="primary"] { background:#147e7e!important; border:1px solid #34c5b5!important; }
button[kind="secondary"] { background:#142131!important; border:1px solid #2a3c51!important; }
[data-testid="stDataFrame"] { border:1px solid var(--line); border-radius:8px; overflow:hidden; }
.hero { display:flex; justify-content:space-between; align-items:center; padding:15px 19px; margin:0 0 16px 0; background:linear-gradient(100deg,rgba(18,31,46,.98),rgba(13,22,34,.76)); border:1px solid var(--line); border-radius:10px; }
.brand { color:var(--teal); font-size:1.1rem; font-weight:800; letter-spacing:.14em; }
.hero-sub { color:#aab9c9; font-size:.78rem; margin-top:4px; letter-spacing:.03em; }
.eyebrow { color:#6f879e; font-family:'DM Mono',monospace; font-size:.67rem; letter-spacing:.15em; text-transform:uppercase; margin-bottom:6px; }
.status { border:1px solid #2b806e; color:#7ae0c2; background:rgba(34,126,105,.13); border-radius:99px; padding:7px 11px; font-family:'DM Mono',monospace; font-size:.72rem; white-space:nowrap; }
.panel { background:linear-gradient(150deg,rgba(17,28,42,.98),rgba(12,20,31,.98)); border:1px solid var(--line); border-radius:9px; padding:15px 17px; margin-bottom:12px; }
.panel-title { color:#dce7f3; font-size:.79rem; font-weight:800; text-transform:uppercase; letter-spacing:.1em; margin-bottom:12px; }
.kv { display:flex; justify-content:space-between; gap:10px; border-bottom:1px solid rgba(49,68,89,.48); padding:8px 0; font-size:.78rem; }
.kv:last-child { border-bottom:0; }
.kv span:first-child { color:var(--muted); }
.kv span:last-child { color:#e4edf7; font-family:'DM Mono',monospace; text-align:right; }
.note { color:#8ea0b5; font-size:.72rem; line-height:1.55; }
.section-head { margin:3px 0 12px 0; color:#7f96ad; font-family:'DM Mono',monospace; font-size:.69rem; letter-spacing:.13em; text-transform:uppercase; }
.pill { display:inline-block; padding:4px 8px; border-radius:5px; color:#b9c7d6; background:#172638; border:1px solid #2a3d52; font: .69rem 'DM Mono',monospace; margin:2px 4px 2px 0; }
footer { visibility:hidden; }
</style>
""", unsafe_allow_html=True)

PLANNERS = ("Dijkstra", "A*", "D* Lite", "D*LHACA-inspired")
GNSS_MODES = ("Nominal GPS", "Degraded GPS", "GPS outage")


def card(title: str, body: str) -> None:
    st.markdown(f'<div class="panel"><div class="panel-title">{title}</div>{body}</div>', unsafe_allow_html=True)


def kv(label: str, value: str) -> str:
    return f'<div class="kv"><span>{label}</span><span>{value}</span></div>'


def configure_sim(sim: NavigationSimulation) -> bool:
    changed = (
        sim.planner_name != st.session_state.planner
        or sim.gnss_mode != st.session_state.gnss
        or sim.alpha != st.session_state.alpha
        or sim.beta != st.session_state.beta
    )
    sim.planner_name = st.session_state.planner
    sim.gnss_mode = st.session_state.gnss
    sim.alpha = st.session_state.alpha
    sim.beta = st.session_state.beta
    return changed


def make_sim(scenario: str, seed: int) -> NavigationSimulation:
    sim = NavigationSimulation(scenario, seed)
    configure_sim(sim)
    sim.plan()
    return sim


def get_sim() -> NavigationSimulation:
    sim_key = (st.session_state.scenario, int(st.session_state.seed))
    if "sim" not in st.session_state or st.session_state.get("sim_key") != sim_key:
        st.session_state.sim = make_sim(*sim_key)
        st.session_state.sim_key = sim_key
        st.session_state.pop("planner_results", None)
    sim = st.session_state.sim
    if configure_sim(sim):
        sim.plan()
        st.session_state.pop("planner_results", None)
    return sim


def build_map(sim: NavigationSimulation, debug_truth: bool, show_rays: bool):
    state_grid = np.zeros((HEIGHT, WIDTH), dtype=int)
    terrain = np.zeros((HEIGHT, WIDTH), dtype=float)
    for y in range(HEIGHT):
        for x in range(WIDTH):
            state = sim.occupancy.state((x, y))
            state_grid[y, x] = 0 if state == UNKNOWN else (1 if state == FREE else 2)
            terrain[y, x] = sim.world.terrain.get((x, y), 0.0)

    fig, ax = plt.subplots(figsize=(10.2, 6.8), facecolor="#0c1420")
    ax.set_facecolor("#0c1420")
    cell_extent = (-0.5 * CELL_M, (WIDTH - 0.5) * CELL_M, (HEIGHT - 0.5) * CELL_M, -0.5 * CELL_M)
    ax.imshow(state_grid, origin="upper", cmap=ListedColormap(["#344255", "#326b59", "#e05d73"]),
              vmin=0, vmax=2, interpolation="nearest", extent=cell_extent)
    if np.any(terrain):
        ax.imshow(np.ma.masked_where(terrain <= 0, terrain), origin="upper", cmap="YlOrBr", alpha=.35,
                  vmin=0, vmax=1, interpolation="nearest", extent=cell_extent)
    ax.set_xticks(np.arange(0, WIDTH * CELL_M + .01, 1.0))
    ax.set_yticks(np.arange(0, HEIGHT * CELL_M + .01, 1.0))
    ax.set_xticks(np.arange(-.5, WIDTH, 1) * CELL_M, minor=True)
    ax.set_yticks(np.arange(-.5, HEIGHT, 1) * CELL_M, minor=True)
    ax.grid(which="minor", color="#142336", linewidth=.45)
    ax.tick_params(colors="#91a2b8", labelsize=8)
    for spine in ax.spines.values():
        spine.set_color("#26374b")

    def meters(path):
        return [p[0] * CELL_M for p in path], [p[1] * CELL_M for p in path]

    if sim.path:
        px, py = meters(sim.path)
        ax.plot(px, py, color="#35c9d5", linewidth=2.6, label="Global path", zorder=4)
    if sim.rollout:
        rx, ry = meters(sim.rollout)
        ax.plot(rx, ry, color="#ffd166", linewidth=2.0, linestyle="--", label="DWA candidate", zorder=5)
    ax.scatter(sim.goal[0] * CELL_M, sim.goal[1] * CELL_M, marker="*", s=190, color="#8de0a8",
               edgecolor="#101925", linewidth=.8, label="Goal", zorder=7)
    px, py = sim.filter.x * CELL_M, sim.filter.y * CELL_M
    ax.scatter(px, py, marker="o", s=78, color="#58a6ff", edgecolor="white", linewidth=.8,
               label="Estimated pose", zorder=8)
    ax.arrow(px, py, .42 * math.cos(sim.filter.yaw), -.42 * math.sin(sim.filter.yaw),
             width=.018, head_width=.14, head_length=.15, color="#a8d2ff", zorder=8, length_includes_head=True)
    if show_rays:
        for ret in sim.latest_rays[::8]:
            if not ret.valid:
                continue
            angle = sim.filter.yaw + ret.angle_offset
            end_x = (sim.filter.x + math.cos(angle) * ret.range_cells) * CELL_M
            end_y = (sim.filter.y - math.sin(angle) * ret.range_cells) * CELL_M
            ax.plot([px, end_x], [py, end_y], color="#61b7ff", alpha=.23, linewidth=.7, zorder=3)
    if debug_truth:
        ax.scatter(sim.truth.x * CELL_M, sim.truth.y * CELL_M, marker="o", s=115, facecolors="none",
                   edgecolors="#ff9f43", linewidth=1.8, label="Ground-truth pose", zorder=9)
        truth_obs = list(sim.world.static | ({sim.world.dynamic} if sim.world.dynamic else set()))
        if truth_obs:
            ax.scatter([p[0] * CELL_M for p in truth_obs], [p[1] * CELL_M for p in truth_obs],
                       marker="s", s=20, color="#ff9f43", alpha=.6, label="Truth obstacles", zorder=6)
    ax.set_xlim(-.15, WIDTH * CELL_M + .15)
    ax.set_ylim(HEIGHT * CELL_M + .15, -.15)
    ax.set_aspect("equal")
    ax.set_xlabel("East / map x (m)", color="#91a2b8", fontsize=8)
    ax.set_ylabel("North / map y (m)", color="#91a2b8", fontsize=8)
    ax.legend(loc="upper left", facecolor="#101925", edgecolor="#26374b", labelcolor="#dce7f3", fontsize=8,
              framealpha=.94, ncol=2)
    fig.tight_layout(pad=1.1)
    return fig


def sensor_heatmap(sim: NavigationSimulation):
    values = np.array([
        [sim.sensors.last_tof[y][x] * CELL_M if sim.sensors.last_tof_valid[y][x] else np.nan
         for x in range(8)] for y in range(8)
    ])
    fig, ax = plt.subplots(figsize=(6.6, 4.7), facecolor="#0c1420")
    ax.set_facecolor("#0c1420")
    image = ax.imshow(values, cmap="viridis", vmin=0, vmax=1.75)
    for y in range(8):
        for x in range(8):
            label = f"{values[y, x]:.2f}" if np.isfinite(values[y, x]) else "—"
            ax.text(x, y, label, ha="center", va="center", fontsize=7,
                    color="#f4f7fb" if np.isfinite(values[y, x]) else "#60738a")
    ax.set_xticks(range(8), labels=[f"Z{x+1}" for x in range(8)])
    ax.set_yticks(range(8), labels=[f"R{y+1}" for y in range(8)])
    ax.tick_params(colors="#9aacc0", labelsize=8)
    ax.set_title("Multizone range matrix · metres", color="#e7eef7", loc="left", fontsize=10, pad=10)
    cb = fig.colorbar(image, ax=ax, fraction=.046, pad=.04)
    cb.ax.tick_params(colors="#9aacc0", labelsize=8)
    cb.set_label("Range (m)", color="#9aacc0", fontsize=8)
    fig.tight_layout()
    return fig


def trajectory_figure(sim: NavigationSimulation, debug_truth: bool):
    fig, ax = plt.subplots(figsize=(8.5, 3.8), facecolor="#0c1420")
    ax.set_facecolor("#0c1420")
    if sim.log:
        ts = [r["simulation_time_s"] for r in sim.log]
        ax.plot([r["estimate_x_cell"] * CELL_M for r in sim.log],
                [r["estimate_y_cell"] * CELL_M for r in sim.log], color="#43d6c5", lw=1.7, label="EKF estimate")
        if debug_truth:
            ax.plot([r["truth_x_cell"] * CELL_M for r in sim.log],
                    [r["truth_y_cell"] * CELL_M for r in sim.log], color="#f5bd62", lw=1.2, alpha=.8, label="Ground truth")
    ax.scatter(sim.goal[0] * CELL_M, sim.goal[1] * CELL_M, marker="*", s=120, color="#8de0a8", label="Goal")
    ax.grid(color="#243449", linewidth=.6)
    ax.tick_params(colors="#91a2b8", labelsize=8)
    ax.set_xlabel("x (m)", color="#91a2b8", fontsize=8)
    ax.set_ylabel("y (m)", color="#91a2b8", fontsize=8)
    ax.set_title("Estimated trajectory" + (" and reference pose" if debug_truth else ""), color="#e7eef7", loc="left", fontsize=10)
    ax.legend(facecolor="#101925", edgecolor="#26374b", labelcolor="#dce7f3", fontsize=8)
    fig.tight_layout()
    return fig


def advance(sim: NavigationSimulation, ticks: int) -> bool:
    for _ in range(ticks):
        if sim.step():
            return True
    return False


with st.sidebar:
    st.markdown('<div class="brand">FIELDLAB</div><div class="hero-sub">AUTONOMOUS SYSTEMS RESEARCH</div>', unsafe_allow_html=True)
    st.markdown("<div style='height:18px'></div>", unsafe_allow_html=True)
    st.markdown('<div class="section-head">Mission configuration</div>', unsafe_allow_html=True)
    st.selectbox("Mission scenario", SCENARIOS, key="scenario")
    st.selectbox("Global planner", PLANNERS, key="planner")
    st.selectbox("GNSS condition", GNSS_MODES, key="gnss")
    st.number_input("Repeatable random seed", min_value=0, max_value=999999, value=17, step=1, key="seed")
    st.slider("Terrain cost weight · α", 0.0, 4.0, 1.0, .1, key="alpha")
    st.slider("Map uncertainty penalty · β", 0.0, 4.0, 1.0, .1, key="beta")
    st.markdown('<div class="section-head" style="margin-top:18px">Visualization</div>', unsafe_allow_html=True)
    debug_truth = st.checkbox("Ground-truth overlay (debug)", value=False)
    show_rays = st.checkbox("Show current range rays", value=False)
    st.markdown('<div class="section-head" style="margin-top:18px">Mission control</div>', unsafe_allow_html=True)
    tick_batch = st.select_slider("Advance by ticks", options=[1, 5, 10, 25, 50], value=10)
    step_clicked = st.button("Advance one control cycle", use_container_width=True)
    run_clicked = st.button(f"Run {tick_batch} cycles", type="primary", use_container_width=True)
    reset_clicked = st.button("Reset simulation", use_container_width=True)
    compare_clicked = st.button("Run planner comparison", use_container_width=True)
    st.markdown("<div class='note'>Control interval: 0.1 s · world: 32 × 24 cells · resolution: 0.25 m/cell</div>", unsafe_allow_html=True)

sim = get_sim()
if reset_clicked:
    sim = make_sim(st.session_state.scenario, int(st.session_state.seed))
    st.session_state.sim = sim
    st.session_state.sim_key = (st.session_state.scenario, int(st.session_state.seed))
    st.session_state.pop("notice", None)
    st.session_state.pop("planner_results", None)
if step_clicked:
    advance(sim, 1)
if run_clicked:
    finished = advance(sim, int(tick_batch))
    if finished:
        st.session_state.notice = "Run stopped because the goal was reached or the 600-second simulation cap was reached."

goal_reached = math.hypot(sim.truth.x - sim.goal[0], sim.truth.y - sim.goal[1]) < .65
status = "GOAL REACHED" if goal_reached else ("TIME LIMIT" if sim.tick_count >= 6000 else "MISSION ACTIVE")
status_color = "#7ae0c2" if goal_reached else ("#f5bd62" if status == "TIME LIMIT" else "#8db7ff")
st.markdown(f"""
<div class="hero">
  <div><div class="eyebrow">ONBOARD-SENSOR NAVIGATION · SIMULATION ENVIRONMENT</div>
       <div class="brand" style="color:#e7eef7;font-size:1.3rem;letter-spacing:.01em">UGV Mission Control</div>
       <div class="hero-sub">State estimation · occupancy mapping · risk-aware route planning · local motion control</div></div>
  <div class="status" style="color:{status_color};border-color:{status_color}55">● {status}</div>
</div>
""", unsafe_allow_html=True)
if "notice" in st.session_state:
    st.info(st.session_state.notice)

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Mission time", f"{sim.tick_count * .1:.1f} s", f"tick {sim.tick_count}")
k2.metric("Planned route", f"{len(sim.path) * CELL_M:.2f} m", f"{len(sim.path)} grid cells")
k3.metric("Pose RMSE", f"{sim.localization_rmse * CELL_M:.3f} m", "simulated reference")
k4.metric("Map observed", f"{sim.observed_fraction * 100:.1f}%", "of 768 cells")
k5.metric("Collision stops", str(sim.collisions), f"replans {sim.replans}")

tab_mission, tab_sensors, tab_planner, tab_log = st.tabs([
    "MISSION MAP", "SENSOR & LOCALIZATION", "PLANNER ANALYSIS", "MISSION LOG"
])

with tab_mission:
    map_col, telemetry_col = st.columns([1.85, 1])
    with map_col:
        st.pyplot(build_map(sim, debug_truth, show_rays), use_container_width=True)
        st.markdown("<span class='pill'>Unknown</span><span class='pill'>Observed free</span><span class='pill'>Occupied estimate</span><span class='pill'>Synthetic terrain prior</span><span class='pill'>Global route</span><span class='pill'>DWA rollout</span>", unsafe_allow_html=True)
    with telemetry_col:
        st.markdown('<div class="section-head">Vehicle state estimate</div>', unsafe_allow_html=True)
        card("Pose & motion", "".join([
            kv("X position", f"{sim.filter.x * CELL_M:.3f} m"),
            kv("Y position", f"{sim.filter.y * CELL_M:.3f} m"),
            kv("Heading", f"{math.degrees(sim.filter.yaw):.1f}°"),
            kv("Linear velocity", f"{sim.actual_v * CELL_M:.3f} m/s"),
            kv("Yaw rate", f"{math.degrees(sim.actual_omega):.2f}°/s"),
            kv("Position uncertainty", f"{sim.filter.position_sigma * CELL_M:.3f} m"),
        ]))
        st.markdown('<div class="section-head">Navigation status</div>', unsafe_allow_html=True)
        card("Planner / route", "".join([
            kv("Algorithm", sim.planner_name), kv("Route status", sim.last_plan),
            kv("Planner time", f"{sim.plan_ms:.3f} ms"), kv("Expanded nodes", str(sim.expanded)),
            kv("Distance travelled", f"{sim.travelled_cells * CELL_M:.2f} m"),
            kv("Minimum clearance", f"{sim.minimum_clearance * CELL_M:.2f} m" if math.isfinite(sim.minimum_clearance) else "n/a"),
        ]))
        st.markdown('<div class="section-head">Localization trace</div>', unsafe_allow_html=True)
        st.pyplot(trajectory_figure(sim, debug_truth), use_container_width=True)

with tab_sensors:
    st.markdown('<div class="section-head">Synthetic sensor instrumentation</div>', unsafe_allow_html=True)
    st.warning("All readings on this page are generated by the simulator. The displayed ToF matrix is a simplified 2-D proxy, not a physical VL53L5CX scan.")
    sensor_left, sensor_right = st.columns([1.2, 1])
    with sensor_left:
        st.pyplot(sensor_heatmap(sim), use_container_width=True)
    with sensor_right:
        st.markdown('<div class="section-head">Ultrasonic range returns</div>', unsafe_allow_html=True)
        sonar_cols = st.columns(3)
        for i, label in enumerate(("LEFT", "FRONT", "RIGHT")):
            valid = sim.sensors.last_sonar_valid[i]
            val = sim.sensors.last_sonar[i] * CELL_M if valid else None
            sonar_cols[i].metric(label, f"{val:.2f} m" if val is not None else "NO RETURN")
        st.markdown('<div class="section-head" style="margin-top:20px">Motion sensors & GNSS</div>', unsafe_allow_html=True)
        card("Latest sensor state", "".join([
            kv("Wheel odometry Δs", f"{sim.latest_encoder_distance_cells * CELL_M:.4f} m"),
            kv("IMU yaw increment", f"{math.degrees(sim.latest_gyro_yaw_delta_rad):.3f}°"),
            kv("GNSS mode", sim.gnss_mode),
            kv("GNSS fix", "VALID" if sim.latest_gnss else "NO FIX"),
            kv("Observed occupancy", f"{sim.observed_fraction * 100:.1f}%"),
            kv("Observed-map IoU", f"{sim.map_iou:.3f}"),
        ]))
        st.markdown('<div class="section-head">Sensor model notes</div>', unsafe_allow_html=True)
        st.markdown("""
<div class="panel note">
<b>VL53L5CX:</b> repeated-azimuth 8×8 range proxy, 7 m modeled maximum.<br><br>
<b>HC-SR04:</b> three simulated directional beams, left/front/right.<br><br>
<b>MPU6050 + encoders:</b> noisy yaw and distance increments feed the planar EKF.<br><br>
<b>NEO-6M:</b> periodic synthetic x/y fixes; outage mode suppresses fixes.<br><br>
Range noise and dropout values are configurable in <code>configs/sensors_default.json</code>.
</div>""", unsafe_allow_html=True)

with tab_planner:
    st.markdown('<div class="section-head">Comparative global search on the current estimated map</div>', unsafe_allow_html=True)
    st.markdown("Planner comparison uses the same observed occupancy snapshot, start estimate, goal, terrain cost (α) and uncertainty penalty (β). Timings depend on the host and are not hard real-time guarantees.")
    if compare_clicked:
        from planning import compare_planners
        with st.spinner("Running all four planners on the current map..."):
            results = compare_planners(
                sim.occupancy.to_planner_grid(terrain_layer=sim.world.terrain),
                sim._start(), sim.goal, sim.alpha, sim.beta,
            )
        st.session_state.planner_results = [{
            "Planner": r.name, "Route found": bool(r.path), "Route (cells)": len(r.path),
            "Distance cost": round(r.distance, 3), "Terrain cost": round(r.terrain_cost, 3),
            "Uncertainty cost": round(r.risk_cost, 3), "Expanded nodes": r.expanded,
            "Planning time (ms)": round(r.elapsed_ms, 3),
        } for r in results]
    if st.session_state.get("planner_results"):
        results = st.session_state.planner_results
        pleft, pright = st.columns([1.3, 1])
        with pleft:
            st.dataframe(results, use_container_width=True, hide_index=True)
        with pright:
            names = [r["Planner"] for r in results]
            times = [r["Planning time (ms)"] for r in results]
            fig, ax = plt.subplots(figsize=(6.2, 3.7), facecolor="#0c1420")
            ax.set_facecolor("#0c1420")
            ax.barh(names, times, color=["#5ba8ff", "#43d6c5", "#f5bd62", "#c68cff"])
            ax.tick_params(colors="#a7b7c8", labelsize=8)
            ax.set_xlabel("Elapsed planner time (ms)", color="#a7b7c8", fontsize=8)
            ax.set_title("Search time on this snapshot", color="#e7eef7", loc="left", fontsize=10)
            ax.grid(axis="x", color="#243449", linewidth=.6)
            for spine in ax.spines.values(): spine.set_color("#26374b")
            fig.tight_layout()
            st.pyplot(fig, use_container_width=True)
        if not any(r["Route found"] for r in results):
            st.error("No planner found a route on the current estimated map. Inspect mapping, start/goal accessibility and unknown-cell costs.")
    else:
        st.info("Select **Run planner comparison** in the mission-control panel to compute the comparison table and timing plot.")
    st.markdown("""
<div class="panel note"><b>Interpretation:</b> Dijkstra and A* are graph-search baselines. D* Lite reuses search state as costs change. D*LHACA is marked <i>inspired</i> because this implementation is an approximation, not a validated reproduction of the paper. A faster planner does not imply successful vehicle arrival; the local controller and map quality also affect mission outcome.</div>
""", unsafe_allow_html=True)

with tab_log:
    st.markdown('<div class="section-head">Per-cycle simulation log</div>', unsafe_allow_html=True)
    if sim.log:
        st.caption(f"{len(sim.log)} recorded control cycles · export contains pose, GNSS status, sensor data and navigation metrics")
        st.dataframe(sim.log[::-1], use_container_width=True, hide_index=True, height=440)
        csv_buffer = io.StringIO()
        writer = csv.DictWriter(csv_buffer, fieldnames=list(sim.log[0].keys()))
        writer.writeheader()
        writer.writerows(sim.log)
        st.download_button("Export full mission log · CSV", csv_buffer.getvalue(),
                           file_name="ugv_mission_log.csv", mime="text/csv", type="primary")
    else:
        st.info("No mission cycles have been recorded. Advance the simulation to populate the log.")

st.markdown("""
<div style="border-top:1px solid #223144;margin-top:20px;padding-top:12px;color:#73879c;font-size:.69rem;line-height:1.5">
RESEARCH SIMULATION ONLY · All sensor values and vehicle motion are synthetic. The dashboard is not connected to hardware and does not establish physical accuracy, autonomous field performance, or safety.
</div>
""", unsafe_allow_html=True)
