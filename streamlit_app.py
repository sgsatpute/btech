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
.block-container{max-width:1780px;width:100%;min-width:0;box-sizing:border-box;padding:1rem 1.3rem 1.5rem}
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
.mission-banner{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;padding:10px 13px;margin:4px 0 10px;background:#102632;border:1px solid #24615f;border-left:4px solid #38d6c2;border-radius:5px;color:#d9f7f1;font:700 .78rem 'DM Mono',monospace}
.mission-banner.paused{background:#202333;border-color:#4b5269;border-left-color:#f5bd62;color:#f6eacb}
.mission-banner.ready{background:#121c2b;border-color:#25354a;border-left-color:#55a0ff;color:#c8d8ed}
.mission-banner.stopped{background:#2a1d27;border-color:#603842;border-left-color:#f0646e;color:#ffe1e3}
.st-key-live_map [data-testid="stImageContainer"]{display:flex;justify-content:center;width:100%}
.st-key-live_map [data-testid="stImageContainer"] img{display:block!important;width:min(100%,768px)!important;max-width:100%;height:auto;margin:0 auto;image-rendering:pixelated}
.block-container div[data-testid="stHorizontalBlock"],.block-container div[data-testid="column"]{min-width:0}
.footer{color:#708199;font-size:.63rem;font-weight:700;letter-spacing:.07em;border-top:1px solid var(--edge);padding-top:8px;margin-top:9px}
footer{visibility:hidden}
@media(max-width:950px){
 .block-container{padding:.8rem .75rem 1.2rem}
 .block-container div[data-testid="stHorizontalBlock"]{flex-direction:column!important;flex-wrap:nowrap!important;gap:.55rem!important}
 .block-container div[data-testid="column"]{width:100%!important;flex:1 1 100%!important}
 .mission-banner{align-items:flex-start;flex-direction:column;gap:3px}
}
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
        st.session_state.recovery_from = ""
        if sim.path:
            st.session_state.mission_stop_reason = ""
        st.session_state.no_route_streak = 0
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


def advance(sim: NavigationSimulation, ticks: int) -> str:
    for _ in range(ticks):
        if sim.step():
            return "goal_or_time_limit"
        if not sim.path:
            return "no_route"
    return ""


def recover_with_dstar(sim: NavigationSimulation) -> bool:
    """Restore live D* Lite supervision after a route loss."""
    selected = st.session_state.planner_selection
    if selected == "D* Lite":
        return False
    if sim.planner_name == "D* Lite" and st.session_state.get("recovery_from") == selected:
        return bool(sim.path)
    sim.planner_name = "D* Lite"
    sim.alpha, sim.beta = st.session_state.alpha, st.session_state.beta
    sim.plan()
    st.session_state.recovery_from = selected
    if sim.path:
        st.session_state.mission_stop_reason = ""
        st.session_state.no_route_streak = 0
        return True
    return False


def prepare_live_route(sim: NavigationSimulation) -> bool:
    """Prepare a robust incremental route for closed-loop mission movement."""
    selected = st.session_state.planner_selection
    if selected == "D* Lite":
        st.session_state.recovery_from = ""
        return bool(sim.path)
    sim.planner_name = "D* Lite"
    sim.alpha, sim.beta = st.session_state.alpha, st.session_state.beta
    sim.plan()
    st.session_state.recovery_from = selected
    return bool(sim.path)


with st.sidebar:
    st.markdown('<div class="side-brand">FIELDLAB</div><div class="side-sub">ONBOARD UGV NAVIGATION</div>', unsafe_allow_html=True)
    st.markdown('<div class="side-section">Mission setup</div>', unsafe_allow_html=True)
    st.selectbox("Scenario", SCENARIOS, key="scenario")
    st.selectbox("Planner to evaluate", PLANNERS, key="planner_selection",
                 help="Plan route and Compare planners evaluate this selection. Live movement uses D* Lite route supervision to replan as onboard sensor readings change.")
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
    st.caption("Live ToF and sonar readings refresh with the main dashboard.")

st.markdown('<div class="topline"><div><span class="brand">FIELDLAB</span><span style="color:#a9b8ca;font-size:.75rem;margin-left:12px">/ AUTONOMOUS SYSTEMS RESEARCH</span></div></div>', unsafe_allow_html=True)

st.markdown('<div class="side-section">Cost weights</div>', unsafe_allow_html=True)
weight_a, weight_b = st.columns(2)
with weight_a:
    st.slider("Terrain penalty · α", 0.0, 3.0, 1.0, .25, key="alpha")
with weight_b:
    st.slider("Uncertainty / risk penalty · β", 0.0, 3.0, 1.0, .25, key="beta")

# Keep file export outside the live fragment. Its download widget requires a
# normal Streamlit page render, while simulation telemetry is refreshed below.
export_slot = st.empty()
legend_slot = st.sidebar.empty()

sim = get_sim()
if st.session_state.get("mission_running", False) and not run_clicked:
    # Widget changes cause a full page rerun. Re-establish the live supervisor
    # before the timed fragment resumes movement.
    prepare_live_route(sim)
if reset_clicked:
    sim = make_sim(st.session_state.scenario, int(st.session_state.seed))
    st.session_state.sim = sim
    st.session_state.sim_key = (st.session_state.scenario, int(st.session_state.seed))
    st.session_state.trail = []
    st.session_state.mission_running = False
    st.session_state.live_accumulator = 0.0
    st.session_state.live_last_wall = None
    st.session_state.mission_stop_reason = ""
    st.session_state.no_route_streak = 0
    st.session_state.recovery_from = ""
    st.session_state.pop("comparison", None)
if plan_clicked:
    st.session_state.mission_running = False
    st.session_state.live_last_wall = None
    st.session_state.live_accumulator = 0.0
    sim.planner_name = st.session_state.planner_selection
    sim.alpha, sim.beta = st.session_state.alpha, st.session_state.beta
    sim.plan()
    st.session_state.mission_stop_reason = "" if sim.path else "no_route"
    st.session_state.no_route_streak = 0
    st.session_state.recovery_from = ""
if step_clicked:
    st.session_state.mission_running = False
    st.session_state.live_accumulator = 0.0
    st.session_state.live_last_wall = None
    st.session_state.mission_stop_reason = ""
    st.session_state.no_route_streak = 0
    prepare_live_route(sim)
    sim.gnss_mode = st.session_state.gnss
    sim.step()
if run_clicked:
    if st.session_state.get("mission_running", False):
        st.session_state.mission_running = False
        st.session_state.live_last_wall = None
        st.session_state.live_accumulator = 0.0
        st.session_state.mission_stop_reason = "paused"
        st.session_state.no_route_streak = 0
    else:
        if prepare_live_route(sim):
            st.session_state.mission_running = True
            sim.gnss_mode = st.session_state.gnss
            st.session_state.live_last_wall = time.monotonic()
            st.session_state.live_accumulator = 0.0
            st.session_state.mission_stop_reason = ""
            st.session_state.no_route_streak = 0
        else:
            st.session_state.mission_running = False
            st.session_state.mission_stop_reason = "no_route"
        st.session_state.no_route_streak = 0
if obstacle_clicked:
    x = round(sim.truth.x + 4 * math.cos(sim.truth.yaw))
    y = round(sim.truth.y - 4 * math.sin(sim.truth.yaw))
    if 1 < x < WIDTH-1 and 1 < y < HEIGHT-1:
        sim.world.static.add((x, y))
    sim.scan()
    sim.plan()
    if st.session_state.get("mission_running", False):
        prepare_live_route(sim)
    st.session_state.mission_stop_reason = "" if sim.path else "no_route"
    st.session_state.no_route_streak = 0
    if not st.session_state.get("mission_running", False):
        st.session_state.recovery_from = ""
if compare_clicked:
    results = compare_planners(sim.occupancy.to_planner_grid(terrain_layer=sim.world.terrain),
                               sim._start(), sim.goal, sim.alpha, sim.beta)
    st.session_state.comparison = [{
        "Planner": r.name, "Result": "Found" if r.path else "No path", "Path cells": len(r.path),
        "Terrain / unknown": round(r.terrain_cost, 2), "Risk cost": round(r.risk_cost, 2),
        "Expanded": r.expanded, "Time (ms)": round(r.elapsed_ms, 3),
    } for r in results]

# Sidebar legend remains static while live telemetry updates in the main panel.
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
        finish_reason = advance(live_sim, ticks_due) if ticks_due else ""
        st.session_state.trail = (st.session_state.get("trail", []) + [(live_sim.filter.x, live_sim.filter.y)])[-120:]
        if finish_reason == "no_route":
            recovered = recover_with_dstar(live_sim)
            if recovered:
                st.session_state.no_route_streak = 0
            else:
                st.session_state.no_route_streak = st.session_state.get("no_route_streak", 0) + 1
            if not live_sim.path and st.session_state.no_route_streak >= 50:
                st.session_state.mission_running = False
                st.session_state.live_last_wall = None
                st.session_state.live_accumulator = 0.0
                st.session_state.mission_stop_reason = "no_route"
                st.rerun()
        elif finish_reason:
            st.session_state.mission_running = False
            st.session_state.live_last_wall = None
            st.session_state.live_accumulator = 0.0
            st.session_state.mission_stop_reason = finish_reason
            st.rerun()
        else:
            st.session_state.no_route_streak = 0
    else:
        current = (live_sim.filter.x, live_sim.filter.y)
        trail = st.session_state.get("trail", [])
        if not trail or trail[-1] != current:
            st.session_state.trail = (trail + [current])[-120:]

    goal_reached = math.hypot(live_sim.truth.x-live_sim.goal[0], live_sim.truth.y-live_sim.goal[1]) < .65
    if goal_reached:
        status, status_class = "MISSION COMPLETE · GOAL REACHED", ""
    elif st.session_state.get("mission_running", False) and st.session_state.get("no_route_streak", 0):
        status, status_class = f"LIVE SIMULATION · D* LITE RECOVERY · WAITING {st.session_state.no_route_streak}/50", "paused"
    elif st.session_state.get("mission_running", False) and st.session_state.get("recovery_from"):
        status, status_class = f"LIVE SIMULATION · D* LITE SUPERVISING {st.session_state.recovery_from} · STEP {live_sim.tick_count}", ""
    elif st.session_state.get("mission_running", False):
        status, status_class = f"LIVE SIMULATION · RUNNING · STEP {live_sim.tick_count}", ""
    elif st.session_state.get("mission_stop_reason") == "no_route" or (not live_sim.path and live_sim.tick_count):
        status, status_class = "NO ROUTE · SELECT D* LITE OR REPLAN", "stopped"
    elif live_sim.tick_count >= 10 * 60:
        status, status_class = "MISSION STOPPED · TIME LIMIT", "stopped"
    elif st.session_state.get("mission_stop_reason") == "paused":
        status, status_class = f"MISSION PAUSED · STEP {live_sim.tick_count}", "paused"
    elif live_sim.tick_count:
        status, status_class = f"MISSION PAUSED · STEP {live_sim.tick_count}", "paused"
    else:
        status, status_class = "READY · PRESS START / PAUSE MISSION TO BEGIN", "ready"
    # Keep mission state prominent and left-aligned so it remains visible on
    # narrower Streamlit layouts.
    st.markdown(f'<div class="mission-banner {status_class}"><span>{status}</span><span>SIM TIME {live_sim.tick_count * live_sim.dwa.dt:.1f} s</span></div>', unsafe_allow_html=True)

    gps = live_sim.latest_gnss
    gps_text = f"GNSS fix {gps[0]*CELL_M:.2f}, {gps[1]*CELL_M:.2f} m" if gps else "GNSS: no fix this tick"
    with st.container(border=True):
        maphead, mapmeta = st.columns([1, 2])
        with maphead:
            st.markdown('<div class="map-head" style="padding-left:5px">LOCAL OCCUPANCY MAP</div>', unsafe_allow_html=True)
        with mapmeta:
            st.markdown('<div class="map-head" style="justify-content:flex-end"><span class="map-meta">32 × 24 CELLS · 0.25 m RESOLUTION · RANGE-BASED UPDATES</span></div>', unsafe_allow_html=True)
        with st.container(key="live_map"):
            st.image(map_image(live_sim, debug), use_container_width=True)

    pose_col, planner_col = st.columns(2)
    with pose_col:
        telemetry_card("POSE FUSION", f"x {live_sim.filter.x*CELL_M:.2f} m   y {live_sim.filter.y*CELL_M:.2f} m\nσxy {live_sim.filter.position_sigma*CELL_M:.2f} m · {live_sim.gnss_mode}\n{gps_text}")
        planner_label = (f"Live D* Lite · selected: {st.session_state.recovery_from}" if st.session_state.get("recovery_from") else live_sim.planner_name)
        telemetry_card("GLOBAL PLANNER", f"{planner_label} · α {live_sim.alpha:.2f} / β {live_sim.beta:.2f}\n{len(live_sim.path)} cells · {live_sim.plan_ms:.2f} ms\n{live_sim.expanded} nodes expanded")
    with planner_col:
        telemetry_card("LOCAL CONTROL", f"v {live_sim.actual_v:.2f} cells/s · ω {live_sim.actual_omega:.2f} rad/s\nDWA target {live_sim.target_v:.2f} · PID active\nEncoder Δ {live_sim.latest_encoder_distance_cells*CELL_M:.3f} m · gyro Δ {math.degrees(live_sim.latest_gyro_yaw_delta_rad):.2f}°")
        telemetry_card("MISSION HEALTH", f"Map {live_sim.observed_fraction*100:.0f}% observed · IoU {live_sim.map_iou:.2f}\n{live_sim.collisions} collision stops · {live_sim.replans} replans\nPose RMSE {live_sim.localization_rmse*CELL_M:.2f} m · step {live_sim.tick_count}")

    with st.expander("ONBOARD SENSOR READINGS · VL53L5CX proxy and ultrasonic", expanded=False):
        st.markdown('<div class="sensor-head">VL53L5CX proxy · ranges in metres</div>', unsafe_allow_html=True)
        st.markdown(sensor_grid_html(live_sim), unsafe_allow_html=True)
        sonar_values = [f"{live_sim.sensors.last_sonar[i]*CELL_M:.2f}" if live_sim.sensors.last_sonar_valid[i] else "—" for i in range(3)]
        st.markdown(f'<div class="sonar">Sonar m&nbsp;&nbsp; L {sonar_values[0]} &nbsp; F {sonar_values[1]} &nbsp; R {sonar_values[2]}</div>', unsafe_allow_html=True)

    if st.session_state.get("comparison"):
        with st.expander("Planner comparison · same estimated-map snapshot", expanded=True):
            st.caption("Fresh planner instances use the same start, goal, observed map and cost weights. Timing is local software time, not a hard real-time measurement.")
            st.dataframe(st.session_state.comparison, hide_index=True, use_container_width=True)

    if live_sim.log:
        st.markdown(f'<div class="footer">SYNTHETIC SOFTWARE SIMULATION · STEP {live_sim.tick_count} · SEED {live_sim.seed} · NOT CONNECTED TO A PHYSICAL UGV</div>', unsafe_allow_html=True)
    else:
        st.markdown(f'<div class="footer">SYNTHETIC SOFTWARE SIMULATION · SEED {live_sim.seed} · NOT CONNECTED TO A PHYSICAL UGV</div>', unsafe_allow_html=True)

render_dashboard()

