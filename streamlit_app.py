"""Streamlit adaptation of the FIELDLAB Tkinter dashboard, using the same simulator."""
from __future__ import annotations

import csv
import io
import math
import time

from PIL import Image, ImageDraw
import streamlit as st

from mapping import OCCUPIED, UNKNOWN
from planning import compare_planners
from simulator import CELL_M, HEIGHT, SCENARIOS, WIDTH, NavigationSimulation


st.set_page_config(page_title="FIELDLAB | Onboard UGV Navigation", page_icon="F", layout="wide")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=Manrope:wght@400;500;600;700;800&display=swap');
:root{--bg:#0a101b;--panel:#121c2b;--edge:#25354a;--text:#e7edf5;--muted:#91a2b8;--teal:#38d6c2;--blue:#55a0ff;--cyan:#36c7d5;--yellow:#ffd166;--red:#f0646e;}
.stApp{background:var(--bg);color:var(--text);font-family:'Manrope',sans-serif}
.block-container{max-width:1780px;padding:1rem 1.3rem 1.5rem}
[data-testid="stSidebar"]{background:var(--panel);border-right:1px solid var(--edge)}
[data-testid="stSidebar"]>div:first-child{padding-top:1rem}
[data-testid="stMetric"]{background:var(--panel);border:1px solid var(--edge);border-radius:5px;padding:9px 12px;min-height:86px}
[data-testid="stMetricLabel"]{color:var(--muted);font-size:.68rem;font-weight:800;letter-spacing:.1em;text-transform:uppercase}
[data-testid="stMetricValue"]{color:var(--text);font-family:'DM Mono',monospace;font-size:1.05rem}
[data-testid="stMetricDelta"]{font-family:'DM Mono',monospace;font-size:.68rem}
[data-testid="stVerticalBlock"]>div:has(>div>.map-shell){background:var(--panel);border:1px solid var(--edge);border-radius:5px}
[data-testid="stDataFrame"]{border:1px solid var(--edge);border-radius:5px}
button[kind="primary"]{background:#126f70!important;border:1px solid #38d6c2!important}
button[kind="secondary"]{background:#1a283a!important;border:1px solid #31465e!important}
.topline{display:flex;align-items:center;justify-content:space-between;border-bottom:1px solid var(--edge);padding:0 2px 11px;margin-bottom:11px}
.brand{color:var(--teal);font-weight:800;font-size:1.13rem;letter-spacing:.08em}
.brand span{color:#9aabc0;font-size:.76rem;font-weight:600;letter-spacing:.06em;margin-left:12px}
.ready{color:#68d6a4;font:700 .7rem 'DM Mono',monospace;letter-spacing:.06em}
.side-brand{font-size:1.14rem;font-weight:800;letter-spacing:.1em;color:var(--teal)}
.side-sub{color:#899db4;font-size:.65rem;letter-spacing:.12em;margin-top:2px}
.side-section{color:var(--teal);font-weight:800;font-size:.68rem;letter-spacing:.1em;text-transform:uppercase;margin:13px 0 5px}
.map-head{display:flex;justify-content:space-between;align-items:center;padding:10px 12px 0;color:#e7edf5;font-size:.76rem;font-weight:800;letter-spacing:.07em}
.map-meta{color:#8195ad;font-size:.62rem;font-weight:700;letter-spacing:.06em}
.sensor-head{font-size:.68rem;color:#e7edf5;font-weight:700;margin:8px 0 5px}
.tof-grid{display:grid;grid-template-columns:repeat(8,minmax(0,1fr));gap:2px;max-width:248px;background:#0c1420;padding:5px;border-radius:4px}
.tof-cell{display:flex;align-items:center;justify-content:center;height:24px;border:1px solid #26354a;border-radius:2px;color:white;font:500 .48rem 'DM Mono',monospace}
.sonar{color:#c5d1df;font:.64rem 'DM Mono',monospace;margin-top:5px}
.legend{color:#c5d1df;font-size:.68rem;line-height:1.75;white-space:pre-line}
.map-shell{padding:0 5px 4px}
.statusline{color:#68d6a4;font:700 .68rem 'DM Mono',monospace;letter-spacing:.04em}
.footer{color:#708199;font-size:.63rem;font-weight:700;letter-spacing:.07em;border-top:1px solid var(--edge);padding-top:8px;margin-top:9px}
footer{visibility:hidden}
</style>
""", unsafe_allow_html=True)

PLANNERS = ("D* Lite", "Dijkstra", "A*", "D*LHACA-inspired")
GNSS_MODES = ("Nominal GPS", "Degraded GPS", "GPS outage")


def configure_sim(sim: NavigationSimulation) -> bool:
    changed = (sim.planner_name != st.session_state.planner_selection or
               sim.gnss_mode != st.session_state.gnss or
               sim.alpha != st.session_state.alpha or sim.beta != st.session_state.beta)
    sim.planner_name = st.session_state.planner_selection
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
    key = (st.session_state.scenario, int(st.session_state.seed))
    if "sim" not in st.session_state or st.session_state.get("sim_key") != key:
        st.session_state.sim = make_sim(*key)
        st.session_state.sim_key = key
        st.session_state.pop("comparison", None)
    sim = st.session_state.sim
    if configure_sim(sim):
        sim.plan()
        st.session_state.pop("comparison", None)
    return sim


def map_image(sim: NavigationSimulation, debug: bool) -> Image.Image:
    cell_px = 24
    image = Image.new("RGB", (WIDTH * cell_px, HEIGHT * cell_px), "#080d15")
    draw = ImageDraw.Draw(image)
    for y in range(HEIGHT):
        for x in range(WIDTH):
            cell = (x, y)
            state = sim.occupancy.state(cell)
            p = sim.occupancy.probability(cell)
            terrain = sim.world.terrain.get(cell, 0.0)
            if state == UNKNOWN:
                color = (24, 35, 51)
            elif state == OCCUPIED:
                color = (207, 82, 96)
            else:
                shade = max(0.0, min(1.0, p))
                color = (int(24 + 105 * terrain), int(69 - 18 * shade + 35 * terrain), int(61 - 8 * shade))
            left, top = x * cell_px, y * cell_px
            draw.rectangle((left, top, left + cell_px - 1, top + cell_px - 1),
                           fill=color, outline="#263448", width=1)

    if debug:
        for ox, oy in sim.world.static | ({sim.world.dynamic} if sim.world.dynamic else set()):
            left, top = ox * cell_px + 3, oy * cell_px + 3
            right, bottom = (ox + 1) * cell_px - 4, (oy + 1) * cell_px - 4
            for px in range(left, right, 7):
                draw.line((px, top, min(px + 3, right), top), fill="#ff9f6e", width=1)
                draw.line((px, bottom, min(px + 3, right), bottom), fill="#ff9f6e", width=1)
            for py in range(top, bottom, 7):
                draw.line((left, py, left, min(py + 3, bottom)), fill="#ff9f6e", width=1)
                draw.line((right, py, right, min(py + 3, bottom)), fill="#ff9f6e", width=1)
    if sim.path:
        for x, y in sim.path:
            cx, cy = int((x + .5) * cell_px), int((y + .5) * cell_px)
            radius = max(2, cell_px // 7)
            draw.ellipse((cx-radius, cy-radius, cx+radius, cy+radius), fill="#36c7d5")
    if sim.rollout:
        points = [(int((x + .5) * cell_px), int((y + .5) * cell_px)) for x, y in sim.rollout]
        if len(points) > 1:
            draw.line(points, fill="#ffd166", width=3, joint="curve")
    gx, gy = sim.goal
    inset = cell_px // 5
    draw.rectangle((gx*cell_px+inset, gy*cell_px+inset,
                    (gx+1)*cell_px-inset-1, (gy+1)*cell_px-inset-1),
                   fill="#75d895", outline="white", width=1)
    trail = st.session_state.get("trail", [])
    if len(trail) > 1:
        points = [(int((x + .5) * cell_px), int((y + .5) * cell_px)) for x, y in trail]
        draw.line(points, fill="#8296ad", width=2, joint="curve")
    x, y, yaw = sim.filter.x, sim.filter.y, sim.filter.yaw
    points = []
    for angle, radius in ((yaw, .48), (yaw + 2.45, .32), (yaw - 2.45, .32)):
        points.append((int((x + .5 + math.cos(angle) * radius) * cell_px),
                       int((y + .5 - math.sin(angle) * radius) * cell_px)))
    draw.polygon(points, fill="#55a0ff", outline="white")
    if debug:
        tx = int((sim.truth.x + .5) * cell_px)
        ty = int((sim.truth.y + .5) * cell_px)
        radius = max(4, cell_px // 5)
        draw.ellipse((tx-radius, ty-radius, tx+radius, ty+radius), outline="#ff9f6e", width=2)
    return image


def sensor_grid_html(sim: NavigationSimulation) -> str:
    cells = []
    for row in range(8):
        for col in range(8):
            valid = sim.sensors.last_tof_valid[row][col]
            distance = sim.sensors.last_tof[row][col]
            frac = max(0.0, min(1.0, distance / sim.sensors.max_range))
            red = int(45 + 30 * (1-frac))
            green = int(105 + 90 * frac)
            blue = int(125 + 95 * frac)
            color = f"#{red:02x}{green:02x}{blue:02x}" if valid else "#303946"
            text = f"{distance * CELL_M:.1f}" if valid else "—"
            cells.append(f'<div class="tof-cell" style="background:{color}">{text}</div>')
    return '<div class="tof-grid">' + ''.join(cells) + '</div>'


def telemetry_card(label: str, value: str) -> None:
    with st.container(border=True):
        st.markdown(f'<div style="color:#91a2b8;font-size:.66rem;font-weight:800;letter-spacing:.1em">{label}</div>', unsafe_allow_html=True)
        st.markdown(f'<div style="color:#e7edf5;font:700 .83rem Manrope,sans-serif;white-space:pre-line;line-height:1.55;margin-top:5px">{value}</div>', unsafe_allow_html=True)


def advance(sim: NavigationSimulation, ticks: int) -> bool:
    for _ in range(ticks):
        if sim.step():
            return True
    return False


with st.sidebar:
    st.markdown('<div class="side-brand">FIELDLAB</div><div class="side-sub">ONBOARD UGV NAVIGATION</div>', unsafe_allow_html=True)
    st.markdown('<div class="side-section">Mission setup</div>', unsafe_allow_html=True)
    st.selectbox("Scenario", SCENARIOS, key="scenario")
    st.selectbox("Global planner", PLANNERS, key="planner_selection")
    st.selectbox("GNSS condition", GNSS_MODES, key="gnss")
    st.number_input("Repeatable seed", 0, 999999, 17, 1, key="seed")
    st.markdown('<div class="side-section">Mission actions</div>', unsafe_allow_html=True)
    plan_clicked = st.button("Plan route", use_container_width=True)
    step_clicked = st.button("Step", use_container_width=True)
    run_clicked = st.button("Start / Pause Mission", type="primary", use_container_width=True)
    obstacle_clicked = st.button("Insert obstacle ahead", use_container_width=True)
    compare_clicked = st.button("Compare planners", use_container_width=True)
    reset_clicked = st.button("Reset scenario", use_container_width=True)
    debug = st.checkbox("Show hidden world (debug)", value=False)
    st.markdown('<div class="side-section">Sensor telemetry</div>', unsafe_allow_html=True)
    st.markdown('<div class="sensor-head">VL53L5CX proxy · ranges in metres</div>', unsafe_allow_html=True)

st.markdown('<div class="topline"><div><span class="brand">FIELDLAB</span><span style="color:#a9b8ca;font-size:.75rem;margin-left:12px">/ AUTONOMOUS SYSTEMS RESEARCH</span></div></div>', unsafe_allow_html=True)

st.markdown('<div class="side-section">Cost weights</div>', unsafe_allow_html=True)
weight_a, weight_b, _ = st.columns([1.2, 1.2, 2.6])
with weight_a:
    st.slider("Terrain penalty · α", 0.0, 3.0, 1.0, .25, key="alpha")
with weight_b:
    st.slider("Uncertainty / risk penalty · β", 0.0, 3.0, 1.0, .25, key="beta")

# Fragments write into these stable slots so sensor readings and the map are
# rendered from the same simulation tick without rerunning the static controls.
sensor_slot = st.sidebar.empty()
dashboard_slot = st.empty()
export_slot = st.empty()
legend_slot = st.sidebar.empty()

sim = get_sim()
if reset_clicked:
    sim = make_sim(st.session_state.scenario, int(st.session_state.seed))
    st.session_state.sim = sim
    st.session_state.sim_key = (st.session_state.scenario, int(st.session_state.seed))
    st.session_state.trail = []
    st.session_state.mission_running = False
    st.session_state.live_accumulator = 0.0
    st.session_state.live_last_wall = None
    st.session_state.pop("comparison", None)
if plan_clicked:
    sim.planner_name = st.session_state.planner_selection
    sim.alpha, sim.beta = st.session_state.alpha, st.session_state.beta
    sim.plan()
if step_clicked:
    st.session_state.mission_running = False
    st.session_state.live_accumulator = 0.0
    st.session_state.live_last_wall = None
    sim.gnss_mode = st.session_state.gnss
    sim.step()
if run_clicked:
    st.session_state.mission_running = not st.session_state.get("mission_running", False)
    if st.session_state.mission_running:
        sim.gnss_mode = st.session_state.gnss
        st.session_state.live_last_wall = time.monotonic()
        st.session_state.live_accumulator = 0.0
    else:
        st.session_state.live_last_wall = None
        st.session_state.live_accumulator = 0.0
if obstacle_clicked:
    x = round(sim.truth.x + 4 * math.cos(sim.truth.yaw))
    y = round(sim.truth.y - 4 * math.sin(sim.truth.yaw))
    if 1 < x < WIDTH-1 and 1 < y < HEIGHT-1:
        sim.world.static.add((x, y))
    sim.scan()
    sim.plan()
if compare_clicked:
    results = compare_planners(sim.occupancy.to_planner_grid(terrain_layer=sim.world.terrain),
                               sim._start(), sim.goal, sim.alpha, sim.beta)
    st.session_state.comparison = [{
        "Planner": r.name, "Result": "Found" if r.path else "No path", "Path cells": len(r.path),
        "Terrain / unknown": round(r.terrain_cost, 2), "Risk cost": round(r.risk_cost, 2),
        "Expanded": r.expanded, "Time (ms)": round(r.elapsed_ms, 3),
    } for r in results]

# Sidebar items are written in a stable order before the periodic fragment
# updates the sensor placeholder.
legend_slot.markdown('<div class="side-section">Map legend</div><div class="legend">Blue triangle  fused pose<br>Gray trail  estimated history<br>Green  observed free<br>Red  occupied estimate<br>Slate  unknown<br>Amber  terrain prior<br>Cyan  global route<br>Yellow  DWA rollout<br>Orange outline  truth debug</div>', unsafe_allow_html=True)
if sim.log:
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(sim.log[0].keys()))
    writer.writeheader()
    writer.writerows(sim.log)
    export_slot.download_button("Export run data (CSV)", buffer.getvalue(), "ugv_navigation_run.csv", "text/csv", use_container_width=True)
else:
    export_slot.empty()

@st.fragment(run_every=.25 if st.session_state.get("mission_running", False) else None)
def render_dashboard():
    live_sim = st.session_state.sim
    if st.session_state.get("mission_running", False):
        live_sim.gnss_mode = st.session_state.gnss
        now = time.monotonic()
        previous = st.session_state.get("live_last_wall") or now
        elapsed = min(max(0.0, now - previous), 0.5)
        st.session_state.live_last_wall = now
        accumulator = st.session_state.get("live_accumulator", 0.0) + elapsed
        tick_period = live_sim.dwa.dt
        ticks_due = min(5, int(accumulator / tick_period))
        st.session_state.live_accumulator = accumulator - ticks_due * tick_period
        finished = advance(live_sim, ticks_due) if ticks_due else False
        st.session_state.trail = (st.session_state.get("trail", []) + [(live_sim.filter.x, live_sim.filter.y)])[-120:]
        if finished:
            st.session_state.mission_running = False
            st.session_state.live_last_wall = None
            st.session_state.live_accumulator = 0.0
            st.rerun()
    else:
        current = (live_sim.filter.x, live_sim.filter.y)
        trail = st.session_state.get("trail", [])
        if not trail or trail[-1] != current:
            st.session_state.trail = (trail + [current])[-120:]

    goal_reached = math.hypot(live_sim.truth.x-live_sim.goal[0], live_sim.truth.y-live_sim.goal[1]) < .65
    if goal_reached:
        status, status_color = "GOAL REACHED", "#68d6a4"
    elif st.session_state.get("mission_running", False):
        status, status_color = "MISSION RUNNING", "#68d6a4"
    elif live_sim.tick_count >= 10 * 60:
        status, status_color = "TIME LIMIT REACHED", "#f5bd62"
    else:
        status, status_color = (live_sim.last_plan.upper(), "#68d6a4" if live_sim.path else "#f0646e")
    # Build all changing content from this single simulation snapshot. The
    # sidebar sensor panel and main dashboard are updated together below.
    with st.sidebar:
        with sensor_slot.container():
            st.markdown(sensor_grid_html(live_sim), unsafe_allow_html=True)
            sonar_values = [f"{live_sim.sensors.last_sonar[i]*CELL_M:.2f}" if live_sim.sensors.last_sonar_valid[i] else "—" for i in range(3)]
            st.markdown(f'<div class="sonar">Sonar m&nbsp;&nbsp; L {sonar_values[0]} &nbsp; F {sonar_values[1]} &nbsp; R {sonar_values[2]}</div>', unsafe_allow_html=True)

    with dashboard_slot.container():
        st.markdown(f'<div class="statusline" style="text-align:right;color:{status_color};padding:0 4px 7px">● {status}</div>', unsafe_allow_html=True)

        gps = live_sim.latest_gnss
        gps_text = f"GNSS fix {gps[0]*CELL_M:.2f}, {gps[1]*CELL_M:.2f} m" if gps else "GNSS: no fix this tick"
        card1, card2, card3, card4 = st.columns(4)
        with card1:
            telemetry_card("POSE FUSION", f"x {live_sim.filter.x*CELL_M:.2f} m   y {live_sim.filter.y*CELL_M:.2f} m\nσxy {live_sim.filter.position_sigma*CELL_M:.2f} m · {live_sim.gnss_mode}\n{gps_text}")
        with card2:
            telemetry_card("GLOBAL PLANNER", f"{live_sim.planner_name} · α {live_sim.alpha:.2f} / β {live_sim.beta:.2f}\n{len(live_sim.path)} cells · {live_sim.plan_ms:.2f} ms\n{live_sim.expanded} nodes expanded")
        with card3:
            telemetry_card("LOCAL CONTROL", f"v {live_sim.actual_v:.2f} cells/s · ω {live_sim.actual_omega:.2f} rad/s\nDWA target {live_sim.target_v:.2f} · PID active\nEncoder Δ {live_sim.latest_encoder_distance_cells*CELL_M:.3f} m · gyro Δ {math.degrees(live_sim.latest_gyro_yaw_delta_rad):.2f}°")
        with card4:
            telemetry_card("MISSION HEALTH", f"Map {live_sim.observed_fraction*100:.0f}% observed · IoU {live_sim.map_iou:.2f}\n{live_sim.collisions} collision stops · {live_sim.replans} replans\nPose RMSE {live_sim.localization_rmse*CELL_M:.2f} m · step {live_sim.tick_count}")

        with st.container(border=True):
            maphead, mapmeta = st.columns([1, 2])
            with maphead:
                st.markdown('<div class="map-head" style="padding-left:5px">LOCAL OCCUPANCY MAP</div>', unsafe_allow_html=True)
            with mapmeta:
                st.markdown('<div class="map-head" style="justify-content:flex-end"><span class="map-meta">32 × 24 CELLS · 0.25 m RESOLUTION · RANGE-BASED UPDATES</span></div>', unsafe_allow_html=True)
            st.image(map_image(live_sim, debug), use_container_width=True)

        if st.session_state.get("comparison"):
            with st.expander("Planner comparison · same estimated-map snapshot", expanded=True):
                st.caption("Fresh planner instances use the same start, goal, observed map and cost weights. Timing is local software time, not a hard real-time measurement.")
                st.dataframe(st.session_state.comparison, hide_index=True, use_container_width=True)

        if live_sim.log:
            st.markdown(f'<div class="footer">SYNTHETIC SOFTWARE SIMULATION · STEP {live_sim.tick_count} · SEED {live_sim.seed} · NOT CONNECTED TO A PHYSICAL UGV</div>', unsafe_allow_html=True)
        else:
            st.markdown(f'<div class="footer">SYNTHETIC SOFTWARE SIMULATION · SEED {live_sim.seed} · NOT CONNECTED TO A PHYSICAL UGV</div>', unsafe_allow_html=True)

        if st.session_state.get("mission_running", False):
            st.markdown("<div style='color:#91a2b8;font: .68rem DM Mono,monospace;margin-top:6px'>LIVE SIMULATION · press Start / Pause Mission to pause</div>", unsafe_allow_html=True)

render_dashboard()

render_dashboard()

