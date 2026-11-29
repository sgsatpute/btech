from __future__ import annotations

import csv
import math
import statistics
import unicodedata
from collections import defaultdict
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, PageBreak,
    Table, TableStyle, KeepTogether, Flowable, HRFlowable,
)


ROOT = Path(__file__).parent
OUT = ROOT.parent / "submission"
OUT.mkdir(exist_ok=True)
PDF = OUT / "UGV_Project_Report_Submission.pdf"
CSV = ROOT / "results" / "navigation_experiments.csv"

NAVY = colors.HexColor("#14263D")
TEAL = colors.HexColor("#0B827C")
PALE = colors.HexColor("#E8F0F4")
TEXT = colors.HexColor("#26384D")
MUTED = colors.HexColor("#64748B")
AMBER = colors.HexColor("#E7A93B")
RED = colors.HexColor("#A5493E")


def load_rows():
    if not CSV.exists():
        return []
    with CSV.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def mean(rows, key):
    values = [float(r[key]) for r in rows]
    return statistics.mean(values) if values else 0.0


class Architecture(Flowable):
    def __init__(self, width=165 * mm, height=61 * mm):
        super().__init__()
        self.width, self.height = width, height

    def draw(self):
        c = self.canv
        labels = [
            ("ONBOARD-STYLE\nSENSORS", "ToF + sonar\nIMU + encoders + GNSS"),
            ("POSE + LOCAL\nMAP", "Planar EKF\nLog-odds occupancy"),
            ("GLOBAL\nPLANNER", "Dijkstra / A*\nD* Lite / inspired"),
            ("LOCAL CONTROL\n+ WHEEL LOOP", "DWA\nPID + virtual plant"),
        ]
        gap = 7 * mm
        bw = (self.width - gap * 3) / 4
        bh = 36 * mm
        y = 14 * mm
        for i, (head, body) in enumerate(labels):
            x = i * (bw + gap)
            c.setFillColor(PALE if i else colors.HexColor("#DCEFED"))
            c.setStrokeColor(TEAL if i == 0 else colors.HexColor("#A6B4C5"))
            c.roundRect(x, y, bw, bh, 3 * mm, fill=1, stroke=1)
            c.setFillColor(NAVY)
            c.setFont("Helvetica-Bold", 8)
            c.drawCentredString(x + bw / 2, y + bh - 9 * mm, head.split("\n")[0])
            if "\n" in head:
                c.drawCentredString(x + bw / 2, y + bh - 13 * mm, head.split("\n")[1])
            c.setFillColor(TEXT)
            c.setFont("Helvetica", 7.5)
            for j, line in enumerate(body.split("\n")):
                c.drawCentredString(x + bw / 2, y + 10 * mm - j * 4 * mm, line)
            if i < 3:
                c.setFillColor(TEAL)
                c.setFont("Helvetica-Bold", 15)
                c.drawCentredString(x + bw + gap / 2, y + bh / 2, "->")
        c.setFillColor(MUTED)
        c.setFont("Helvetica-Oblique", 8)
        c.drawCentredString(self.width / 2, 3 * mm, "Each motion step produces new readings and closes the navigation loop")


class ReportDoc(BaseDocTemplate):
    def __init__(self, filename):
        super().__init__(str(filename), pagesize=A4,
                         leftMargin=23 * mm, rightMargin=23 * mm,
                         topMargin=21 * mm, bottomMargin=20 * mm,
                         title="Low-Cost Autonomous UGV Simulation Project Report",
                         author="B.Tech Project Submission")
        frame = Frame(self.leftMargin, self.bottomMargin, self.width, self.height, id="body")
        self.addPageTemplates(PageTemplate(id="main", frames=frame, onPage=self.decorate))

    def decorate(self, canvas, doc):
        canvas.saveState()
        if doc.page > 1:
            canvas.setStrokeColor(colors.HexColor("#DCE3EA"))
            canvas.setLineWidth(0.5)
            canvas.line(23 * mm, A4[1] - 14 * mm, A4[0] - 23 * mm, A4[1] - 14 * mm)
            canvas.setFont("Helvetica", 8)
            canvas.setFillColor(MUTED)
            canvas.drawString(23 * mm, A4[1] - 11 * mm, "LOW-COST AUTONOMOUS UGV | SOFTWARE SIMULATION")
            canvas.line(23 * mm, 14 * mm, A4[0] - 23 * mm, 14 * mm)
            canvas.drawString(23 * mm, 9 * mm, "B.Tech Project Submission | Simulation results only")
            canvas.drawRightString(A4[0] - 23 * mm, 9 * mm, str(doc.page))
        canvas.restoreState()


styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name="TitleCover", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=25, leading=31, textColor=NAVY, alignment=TA_CENTER, spaceAfter=10))
styles.add(ParagraphStyle(name="SubCover", parent=styles["Normal"], fontName="Helvetica", fontSize=13, leading=19, textColor=TEXT, alignment=TA_CENTER))
styles.add(ParagraphStyle(name="H1x", parent=styles["Heading1"], fontName="Helvetica-Bold", fontSize=17, leading=22, textColor=NAVY, spaceBefore=7, spaceAfter=9, keepWithNext=True))
styles.add(ParagraphStyle(name="H2x", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=11.5, leading=15, textColor=TEAL, spaceBefore=8, spaceAfter=5, keepWithNext=True))
styles.add(ParagraphStyle(name="Bodyx", parent=styles["BodyText"], fontName="Helvetica", fontSize=9.4, leading=14, textColor=TEXT, spaceAfter=6, alignment=TA_LEFT))
styles.add(ParagraphStyle(name="Smallx", parent=styles["BodyText"], fontName="Helvetica", fontSize=8, leading=11, textColor=TEXT, spaceAfter=4))
styles.add(ParagraphStyle(name="Captionx", parent=styles["BodyText"], fontName="Helvetica-Oblique", fontSize=8, leading=10, textColor=MUTED, alignment=TA_CENTER, spaceAfter=8))
styles.add(ParagraphStyle(name="Calloutx", parent=styles["BodyText"], fontName="Helvetica-Bold", fontSize=9.3, leading=13, textColor=RED, backColor=colors.HexColor("#FFF4EE"), borderColor=colors.HexColor("#E8C9BB"), borderWidth=0.7, borderPadding=7, spaceBefore=5, spaceAfter=8))


def P(text, style="Bodyx"):
    return Paragraph(ascii_clean(text), styles[style])


def ascii_clean(value):
    replacements = {"×": "x", "→": "->", "•": "-", "–": "-", "—": "-", "‑": "-", "α": "alpha", "β": "beta", "·": " | ", "≥": ">=", "≤": "<="}
    value = str(value)
    for old, new in replacements.items():
        value = value.replace(old, new)
    return unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode("ascii")


def bullets(items):
    return [P("• " + item) for item in items]


def table(data, widths=None, header=True, font=8):
    data = [[ascii_clean(cell) for cell in row] for row in data]
    t = Table(data, colWidths=widths, repeatRows=1 if header else 0, hAlign="LEFT")
    cmds = [
        ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), font),
        ("TEXTCOLOR", (0, 0), (-1, -1), TEXT),
        ("LEADING", (0, 0), (-1, -1), font + 2),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#CBD5E1")),
    ]
    if header:
        cmds += [("BACKGROUND", (0, 0), (-1, 0), NAVY), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white), ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold")]
        if len(data) > 1:
            cmds += [("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F3F6F9")])]
    t.setStyle(TableStyle(cmds))
    return t


def build():
    rows = load_rows()
    story = []
    # Cover
    story += [Spacer(1, 24 * mm), P("B.TECH PROJECT REPORT", "Smallx"), Spacer(1, 7 * mm),
              P("LOW-COST AUTONOMOUS<br/>UNMANNED GROUND VEHICLE", "TitleCover"),
              P("Onboard sensing, localization, mapping, route planning and control<br/>A software simulation and evaluation study", "SubCover"),
              Spacer(1, 12 * mm), HRFlowable(width="58%", thickness=2, color=TEAL, hAlign="CENTER"), Spacer(1, 12 * mm)]
    cover = [
        ["Submitted by", "[Student full name]"],
        ["Roll / registration number", "[Enter roll number]"],
        ["Project guide", "[Guide name and designation]"],
        ["Department / institution", "[Department and college name]"],
        ["Academic year", "[Enter academic year]"],
    ]
    story.append(table(cover, [58 * mm, 90 * mm], header=False, font=9))
    story += [Spacer(1, 17 * mm), P("Submission copy · 25 November 2026", "Captionx"),
              P("This document reports a software-only simulation. It does not claim that a physical UGV has been built, integrated or field tested.", "Calloutx"), PageBreak()]

    # Front matter
    story += [P("Abstract", "H1x"), P("This project develops a Python desktop simulation for a low-cost differential-drive unmanned ground vehicle (UGV) that navigates using onboard-style sensing. The software models an 8×8 time-of-flight (ToF) range display, three ultrasonic beams, wheel-encoder and inertial measurement increments, and GNSS fixes with degradation and outage modes. A planar extended Kalman filter (EKF) estimates pose; a log-odds occupancy grid represents observed free, occupied and unknown space; Dijkstra, A*, D* Lite and a D*LHACA-inspired variant provide global routing; a Dynamic Window Approach (DWA) controller selects short-horizon motion; and two PID loops regulate a simulated differential-drive plant. A Tkinter dashboard displays sensor and navigation state and exports telemetry. A matched-seed benchmark was run across five synthetic scenarios, four planners, two GNSS modes and two seeds (80 cases), with a 250-step cap. All readings and outcomes are generated by the simulator. The work is therefore an integrated educational software prototype, not evidence of physical sensor accuracy or field navigation performance."),
              P("Keywords: UGV, onboard sensors, occupancy grid, EKF, D* Lite, DWA, simulation", "Smallx"),
              P("Abbreviations", "H1x")]
    abbrev = [["Term", "Meaning"], ["DWA", "Dynamic Window Approach"], ["EKF", "Extended Kalman Filter"], ["GNSS", "Global Navigation Satellite System"], ["IMU", "Inertial Measurement Unit"], ["PID", "Proportional–Integral–Derivative controller"], ["ToF", "Time of Flight"], ["UGV", "Unmanned Ground Vehicle"]]
    story.append(table(abbrev, [32 * mm, 116 * mm], font=8.5))
    story += [Spacer(1, 5 * mm), P("Contents", "H1x")]
    toc = [["Section", "Page"], ["1. Introduction and objectives", "3"], ["2. Related work and design basis", "4"], ["3. Requirements and system design", "5"], ["4. Methodology and models", "6-7"], ["5. Software implementation", "8"], ["6. Evaluation protocol", "9"], ["7. Results and discussion", "10"], ["8. Limitations and future work", "11"], ["9. Conclusion", "12"], ["References and appendix", "13"]]
    story.append(table(toc, [116 * mm, 32 * mm], font=8.5))
    story.append(PageBreak())

    story += [P("1. Introduction and objectives", "H1x"),
              P("Autonomous ground vehicles need to combine imperfect measurements, infer where they are, represent obstacles and uncertainty, choose a route, and control motion. This project studies that software chain for an affordable differential-drive UGV concept with onboard sensors. The design excludes external sensor nodes: the vehicle’s own range sensors, IMU, encoders and GNSS are the intended sources of measurements."),
              P("1.1 Problem statement", "H2x"),
              P("The target problem is navigation in changing and uncertain environments without an available LiDAR. The proposed hardware list includes a VL53L5CX multizone ToF sensor, two or three HC-SR04 ultrasonic sensors, an MPU6050 IMU, a NEO-6M GNSS receiver, wheel encoders, an ESP32, motor driver and DC motors, with an optional Raspberry Pi-class computer for high-level processing. The current deliverable is the simulation/software part; these devices are not connected to this application."),
              P("1.2 Objectives", "H2x")]
    story += bullets([
        "Model the onboard sensor-to-control data flow in a reproducible 2-D simulator.",
        "Demonstrate pose fusion, local occupancy mapping, global planning and local collision-aware motion.",
        "Compare four global planners across controlled synthetic scenarios and GNSS conditions.",
        "Expose measurements, state and outcomes in a desktop dashboard and CSV logs.",
        "Document limits and a credible path from simulation to physical testing.",
    ])
    story += [P("1.3 Scope boundary", "H2x"), P("The simulator produces synthetic sensor observations from a hidden virtual world and evaluates collisions and pose error against simulator truth. Navigation logic receives estimated pose and the observation-derived map. No hardware driver, physical sensor calibration, motor interface, safety certification or end-to-end ROS 2 deployment is included."), PageBreak()]

    story += [P("2. Related work and design basis", "H1x"),
              P("The project uses established algorithm families as design references while keeping implementation claims bounded."),
              P("2.1 Incremental global planning", "H2x"),
              P("D* Lite reuses search information when the start moves and map costs change, which motivates its use when new obstacle evidence updates the observed map [1]. The implementation includes a persistent D* Lite planner and a local key-bias variant labelled D*LHACA-inspired. The latter is an approximation; it has not been validated equation-by-equation against the paper [2] and is not claimed to reproduce the published method."),
              P("2.2 Local collision avoidance", "H2x"),
              P("The Dynamic Window Approach (DWA) searches velocity commands that are reachable under acceleration limits and scores short forward trajectories [3]. This simulation samples linear and angular velocities, checks the predicted footprint against the observed map, and scores route progress, clearance, speed, terrain prior and uncertainty."),
              P("2.3 Sensor and map representation", "H2x"),
              P("The VL53L5CX is an 8×8 multizone ToF sensor [4]; the project’s display is a simplified 2-D ray abstraction, not a manufacturer-accurate optical or firmware model. The occupancy/cost-map concept parallels common mobile-robot navigation stacks, which represent free, occupied, unknown and inflated-cost regions [5]."),
              P("2.4 Design interpretation", "H2x"),
              P("Published algorithms provide a foundation. The implemented simulator is a teaching and research prototype with simplified state, sensing, geometry and dynamics. Published performance does not transfer automatically to this code or to a future physical robot."),
              PageBreak()]

    story += [P("3. Requirements and system design", "H1x"),
              P("3.1 Functional requirements", "H2x")]
    reqs = [["ID", "Requirement", "Software realization"],
            ["R1", "Detect nearby obstacles", "Synthetic ToF/sonar rays update an observed local occupancy grid."],
            ["R2", "Estimate planar pose", "EKF fuses encoder/gyro-like increments with periodic GNSS x/y."],
            ["R3", "Plan and replan", "Global grid planner updates route when observed costs/start change."],
            ["R4", "Avoid local obstacles", "DWA checks short predicted paths against inflated observed occupancy."],
            ["R5", "Control wheel speeds", "Two PID loops drive a differential-drive virtual plant."],
            ["R6", "Record evidence", "Dashboard and batch runner export CSV and summary data."]]
    story.append(table(reqs, [12 * mm, 48 * mm, 88 * mm], font=7.5))
    story += [Spacer(1, 4 * mm), P("3.2 Processing architecture", "H2x"), Architecture(), P("Figure 1. Software flow. Every simulated motion step returns to sensing and updates the estimate/map before the next control choice.", "Captionx"),
              P("3.3 Grid and time conventions", "H2x"),
              P("The world is a 32×24 grid at 0.25 m per cell. The control interval is 0.1 s. Angles are in radians internally. Distance and most global search costs are represented in grid cells, while dashboard sensor distances and exported range measurements are in metres. The rough-terrain scenario injects synthetic cost patches as a prior."), PageBreak()]

    story += [P("4. Methodology and models", "H1x"), P("4.1 Sensor generation", "H2x"),
              P("The virtual environment and vehicle pose generate ray returns. The 8×8 ToF view repeats azimuth rays across rows with small noise variation. Three ultrasonic beams point left, forward and right. Gaussian noise and configurable dropouts can invalidate a measurement. Validity flags distinguish a missing return from a valid return at sensor maximum range. The configured maximum ranges and noise values are assumptions for simulation, not calibration data."),
              P("Motion increments are generated from virtual movement with noise: encoder-like travel distance and gyro-like yaw change with a small bias. GNSS provides periodic x/y fixes in nominal mode; degraded mode increases noise and adds dropouts; outage mode supplies no fixes. No raw accelerometer axes or electrical interface are modeled."),
              P("4.2 Planar EKF", "H2x"),
              P("The state is x, y and yaw. Prediction applies the encoder-like distance and IMU-like yaw increment. When GNSS provides a valid fix, the filter corrects x/y and covariance. During outages, prediction continues and uncertainty grows. The simulation truth is used only to calculate evaluation error; it is not an EKF observation."),
              P("The implementation omits bias-state estimation, timestamp synchronization, geographic projection, antenna/IMU lever arms and robust GNSS outlier rejection. It is an educational planar EKF rather than a production ESKF."),
              P("4.3 Occupancy mapping", "H2x"),
              P("Each valid range ray contributes free-space evidence to traversed cells and occupied evidence at a hit endpoint. Evidence is accumulated in log odds and clamped. Unobserved cells stay unknown. Planning blocks occupied cells, assigns explicit cost to uncertain/unknown cells, and applies an approximate clearance penalty near obstacles. The map is two dimensional and does not track object identities or future trajectories."),
              PageBreak()]

    story += [P("4. Methodology and models (continued)", "H1x"), P("4.4 Global route planning", "H2x")]
    planners = [["Planner", "Role in this project"],
                ["Dijkstra", "Nonnegative-cost baseline without heuristic guidance."],
                ["A*", "Grid search with Manhattan heuristic."],
                ["D* Lite", "Persistent search state with repair after observed cost changes."],
                ["D*LHACA-inspired", "D* Lite-based local key bias incorporating terrain/risk terms; approximate only."]]
    story.append(table(planners, [42 * mm, 106 * mm], font=8))
    story += [P("All planners share a four-connected grid objective. Terrain weight α and uncertainty/risk weight β contribute to route cost. The uncertain map and synthetic terrain prior are separate costs. D* Lite’s original reference is Koenig and Likhachev (2002); D*LHACA is based on the 2023 article cited in References."),
              P("4.5 DWA and wheel-level control", "H2x"),
              P("DWA samples a small set of linear/angular velocities within a dynamic window bounded by current speed and acceleration. It simulates short arcs, rejects trajectories that intersect mapped occupied/inflated cells or leave the map, and scores goal progress, global route progress, clearance, speed, terrain and uncertainty. α and β affect the global route and local trajectory score."),
              P("The chosen chassis command becomes left/right wheel targets. Two PID controllers use noisy simulated encoder feedback to follow those targets in a simple differential-drive plant. Collision checks use a circular footprint against truth-world obstacles. Tire slip, inertia, battery voltage, backlash, electrical motor dynamics, rigid chassis shape and real encoder quantization are omitted."),
              P("4.6 Closed-loop step", "H2x")]
    story += bullets([
        "Advance moving obstacles in the truth environment.",
        "Generate new ToF and sonar returns and update the observed map from estimated pose.",
        "Repair/recompute the global route if observed costs or start cell changed.",
        "Select a safe short-horizon command with DWA; track wheel targets through PID/plant.",
        "Generate encoder/gyro increments and optional GNSS fix; update EKF and log metrics.",
    ])
    story.append(PageBreak())

    story += [P("5. Software implementation", "H1x"),
              P("The desktop application is Python and Tkinter and uses the Python standard library for the simulator and experiment runner. The implementation description follows the project source and its internal guides [6]. The main modules are summarized below."),
              table([["File", "Responsibility"],
                     ["app.py", "Dashboard controls, map, telemetry display, planner comparison and mission CSV export."],
                     ["simulator.py", "Scenario worlds, truth state, orchestration, sensor/estimator/map/planner/controller wiring and metrics."],
                     ["sensors.py", "Synthetic ToF/sonar, motion increments and GNSS mode generation."],
                     ["estimation.py", "Planar EKF prediction and GNSS update."],
                     ["mapping.py", "Log-odds occupancy evidence, unknown cells and planning costs."],
                     ["planning.py", "Dijkstra, A*, D* Lite and D*LHACA-inspired global planning."],
                     ["control.py", "DWA, differential-drive wheel plant and PID loops."],
                     ["run_experiments.py", "Batch experiment execution and result CSV/summary/SVG generation."],
                     ["configs/sensors_default.json", "Editable synthetic sensor noise/dropout settings."],
                     ["calibration/", "Measurement template and utility for later real sensor characterization."],
                     ["ros2/", "Migration notes/scaffold only; not an installable integration."]], [50 * mm, 98 * mm], font=7.2),
              Spacer(1, 4 * mm), P("5.1 Dashboard and logs", "H2x"),
              P("The dashboard lets the operator select one of five scenarios, global planner, GNSS mode and random seed; step or run/pause the mission; insert an obstacle; compare planners on a shared observed-map snapshot; toggle hidden truth for debugging; and export telemetry. The 8×8 panel shows simulated ToF ranges in metres. Invalid values appear blank/dashed, while valid max-range observations remain numeric. Three sonar values are displayed separately."),
              P("The mission log includes truth and estimated pose for simulation analysis, covariance, motion increments, GNSS validity/position, 64 ToF ranges and validity flags, three sonar ranges and validity flags, planner choice/timing, map metrics, route size and collision data. Blank sensor fields indicate no valid measurement."), PageBreak()]

    story += [P("6. Evaluation protocol", "H1x"),
              P("6.1 Experiment matrix", "H2x"),
              P("A batch benchmark was run with five synthetic scenarios: obstacle course, narrow passage, dynamic crossing, cluttered field and rough terrain (simulated prior). Four planners were tested under nominal GPS and GPS outage, with two seeds per scenario/planner/GNSS combination and a 250-step cap. This produces 5 × 4 × 2 × 2 = 80 cases. α = 1 and β = 1 were held fixed. Each scenario/seed was matched across planners; planner comparisons therefore share the same scenario initialization and seed."),
              P("6.2 Metrics", "H2x")]
    metrics = [["Metric", "Definition / units"],
               ["Goal success", "Reached within 0.65 cells of goal before step cap; percentage across cases."],
               ["Travel distance", "Accumulated truth displacement, in cells; multiply by 0.25 for metres."],
               ["Collision stops", "Virtual chassis collision events in truth world; not a safety rating."],
               ["Minimum clearance", "Closest truth-world obstacle distance adjusted for circular footprint, cells."],
               ["Localization RMSE", "Root-mean-square EKF position error against hidden simulator truth, metres."],
               ["Observed map fraction / IoU", "Fraction classified observed; occupied-cell intersection-over-union versus truth."],
               ["Mean planning time", "Host software timing per planning call; not a real-time guarantee."]]
    story.append(table(metrics, [42 * mm, 106 * mm], font=7.5))
    story += [Spacer(1, 4 * mm), P("6.3 Reproducibility and fairness", "H2x"),
              P("The seed base is 20261125. For scenario index i and trial j, the runner uses seed = 20261125 + 10000×i + j, matching these seeds across planners and GNSS modes. All cases share the default synthetic sensor configuration, α = 1, β = 1 and the 250-step cap. GNSS conditions may change subsequent random draw sequences; matched seed means matched initial random seed, not necessarily perfectly paired measurement noise."),
              P("The batch runner evaluates closed-loop missions. Dashboard planner comparison is a separate snapshot comparison; its timing and outcome should not be mixed with these results."), PageBreak()]

    # Results from CSV
    story += [P("7. Results and discussion", "H1x")]
    if rows:
        success = 100 * sum(int(float(r["success"])) for r in rows) / len(rows)
        cap_hits = sum(int(r["ticks"]) >= 250 for r in rows)
        empty_routes = sum(int(r["final_route_cells"]) == 0 for r in rows)
        story += [P(f"The benchmark contains {len(rows)} simulation cases. Overall simulated goal success was {success:.1f}%: no run reached the goal, and {cap_hits}/{len(rows)} runs used the full 250-step cap. This is a failed goal-completion result for the tested configuration, not evidence of successful autonomous arrival. A final route was empty in {empty_routes}/{len(rows)} cases. Table 4 reports descriptive means by planner. The full case-level data are delivered with this report."),
                  P("Interpret the no-collision count cautiously: it means the virtual chassis did not collide in these capped runs, not that the controller is safe. The zero-success outcome and end-of-run route loss/stalling require investigation before a mission-completion claim.", "Calloutx")]
        pdata = [["Global planner", "Success", "Distance (cells)", "Collisions", "RMSE (m)", "Plan time (ms)"]]
        for p in ["Dijkstra", "A*", "D* Lite", "D*LHACA-inspired"]:
            g = [r for r in rows if r["planner"] == p]
            if g:
                pdata.append([p, f"{100*mean(g,'success'):.1f}%", f"{mean(g,'travel_cells'):.2f}", f"{mean(g,'collisions'):.2f}", f"{mean(g,'localization_rmse_m'):.3f}", f"{mean(g,'mean_plan_ms'):.3f}"])
        story += [table(pdata, [34 * mm, 20 * mm, 26 * mm, 21 * mm, 23 * mm, 24 * mm], font=7.3),
                  P("Table 4. Planner-level arithmetic means over the 80 generated cases; two seeds per scenario/configuration. Values are synthetic and descriptive.", "Captionx")]
        scenedata = [["Scenario", "Cases", "Success", "RMSE (m)", "Collisions"]]
        for scenario in ["Obstacle course", "Narrow passage", "Dynamic crossing", "Cluttered field", "Rough terrain (simulated prior)"]:
            g = [r for r in rows if r["scenario"] == scenario]
            if g:
                scenedata.append([scenario, str(len(g)), f"{100*mean(g,'success'):.1f}%", f"{mean(g,'localization_rmse_m'):.3f}", f"{mean(g,'collisions'):.2f}"])
        story += [P("7.1 Results by scenario", "H2x"), table(scenedata, [59 * mm, 17 * mm, 23 * mm, 24 * mm, 25 * mm], font=7.2),
                  P("Table 5. Scenario-level descriptive means across planners, GNSS modes and seeds.", "Captionx")]
    else:
        story.append(P("Benchmark CSV not found when this report was generated. Re-run run_experiments.py to generate the data.", "Calloutx"))
    story += [P("7.2 Interpretation", "H2x"),
              P("The strongest result is the failure to complete the goal in this benchmark. Although the vehicle moved 24–28 cells on average by planner, all cases reached the step cap. D* Lite and the inspired variant show lower mean planning time than the fresh-search baselines in this run, but this speed difference did not produce goal completion. Nominal-GPS pose RMSE averaged 0.109 m versus 0.513 m during GPS outage, reflecting this model's dependence on GNSS correction. The terrain experiment reflects a supplied map prior and cannot be interpreted as terrain perception. Means over two seeds are exploratory and do not establish statistical significance or planner superiority."),
              P("7.3 Evidence limitations", "H2x"),
              P("The timing values depend on this computer and Python runtime. The simplified world, synthetic sensors, limited run count and approximate D*LHACA-inspired method constrain the evidence. No value in this section is a measurement from physical equipment."), PageBreak()]

    story += [P("8. Limitations and future work", "H1x"), P("8.1 Current limitations", "H2x")]
    story += bullets([
        "VL53L5CX is represented by simplified top-down rays; no official driver, optical geometry or frame timing.",
        "Ultrasonic noise, cross-talk, multipath and mounting transforms are not physically characterized.",
        "The pose filter is planar and does not estimate IMU bias or align real sensor timestamps.",
        "Mapping is 2-D, with no elevation, slope, terrain classification or dynamic-object prediction.",
        "Rough-terrain costs are synthetic priors; listed sensors do not infer those costs in this build.",
        "Vehicle motion and footprint are simplified; motors, slip, electrical limits and emergency-stop hardware are absent.",
        "D*LHACA-inspired planner is not an exact verified reproduction; ROS 2/Gazebo are documentation scaffolds only.",
    ])
    story += [P("8.2 Future work", "H2x")]
    story += bullets([
        "Verify planner equations and test against reference implementations; report failures and multiple-seed distributions.",
        "Calibrate sensor range/noise, sensor mounting, wheel radius/track width, encoders and PID parameters on a bench.",
        "Add time synchronization, GNSS coordinate conversion, IMU bias estimation and sensor-health checks.",
        "Build a ROS 2 package with sensor drivers, odometry/fusion nodes, occupancy/costmap interfaces, planner and controller nodes.",
        "Integrate a Gazebo model and compare simulated sensor topics with the current abstraction.",
        "Move to supervised low-speed physical trials with an independent emergency stop, motor timeout and controlled test area.",
    ])
    story += [P("A real-world test must begin with safe motor interlocks and measured hardware parameters; software success in this simulator is not a safety case.", "Calloutx"), PageBreak()]

    story += [P("9. Conclusion", "H1x"),
              P("The project delivers a modular Python simulation of a low-cost onboard-sensor UGV navigation pipeline. It connects synthetic range and motion sensing, EKF pose estimation, observation-driven occupancy mapping, four global planners, DWA local control, PID wheel-speed loops, a Tkinter dashboard and batch experiment logging. The benchmark spans five scenarios, two GNSS conditions, four planners and two matched seeds, making the software behavior inspectable and repeatable."),
              P("The key result is an integrated software prototype that can be explained and extended. The current work does not demonstrate physical sensor performance, hardware safety, a finished ROS 2 stack or field-tested autonomy. The next stage is calibration and validation on progressively more realistic simulation and then supervised prototype testing."),
              P("Project status at submission", "H2x"),
              table([["Area", "Status"], ["Python simulation / dashboard", "Implemented"], ["Synthetic onboard sensor and GNSS models", "Implemented for software study"], ["EKF, map, global/local planning, PID wheel loop", "Implemented in simplified form"], ["Benchmark output", f"Generated: {len(rows)} cases" if rows else "Not generated"], ["Physical UGV integration", "Not completed"], ["ROS 2 / Gazebo integration", "Scaffold only"], ["Hardware calibration / field validation", "Future work"]], [75 * mm, 73 * mm], font=8),
              PageBreak(), P("References", "H1x")]
    refs = [
        "1. Koenig, S. and Likhachev, M. (2002). <i>D* Lite</i>. Proceedings of the AAAI Conference on Artificial Intelligence. https://idm-lab.org/bib/abstracts/Koen02e.html",
        "2. Ahn, J., Jung, S., Kim, H., Hwang, H.-J. and Jun, H.-B. (2023). D*LHACA path-planning method. <i>Journal of Computational Design and Engineering</i>, 10(6), 2251–2270. https://doi.org/10.1093/jcde/qwad099",
        "3. Fox, D., Burgard, W. and Thrun, S. (1997). The Dynamic Window Approach to Collision Avoidance. Proceedings of IEEE International Conference on Robotics and Automation. https://publications.ri.cmu.edu/the-dynamic-window-approach-to-collision-avoidance",
        "4. STMicroelectronics. VL53L5CX multizone ToF sensor product documentation. https://www.st.com/en/imaging-and-photonics-solutions/vl53l5cx.html",
        "5. Open Navigation. Nav2 documentation: Environmental representation. https://docs.nav2.org/jazzy/getting_started/navigation_concepts/environmental_representation/",
        "6. Project source code and internal documentation: README.md; IMPLEMENTATION_STATUS.md; docs/IMPLEMENTATION_GUIDE.md; docs/EXPERIMENT_GUIDE.md; run_experiments.py. Onboard UGV Simulation project, 2026.",
    ]
    for ref in refs:
        story.append(P(ref, "Bodyx"))
    story += [Spacer(1, 5 * mm), P("Appendix A. Running the software", "H1x"),
              P("1. Extract the project archive and open the onboard_ugv_simulation folder in VS Code. 2. Use Python 3.10 or newer with Tkinter. 3. Run <b>python app.py</b> from the project directory to open the dashboard. The simulation and experiment runner use only the Python standard library. 4. Run <b>python run_experiments.py --trials 1 --max-steps 150 --seed 2026</b> for a smaller repeatable benchmark. Larger runs take longer and overwrite the result CSV, summary and chart under results/."),
              P("Appendix B. Submission details to complete", "H1x"),
              P("Before submitting, replace the bracketed cover fields with the student name, roll/registration number, guide, department, institution and academic year. Verify the institution’s required format and attach any required approval/certificate pages."),
              P("Appendix C. Delivered evidence", "H1x"),
              P(f"The report was generated from project source files and the experiment output CSV. Benchmark base seed: 20261125; trials: 2; max steps: 250; alpha: 1.0; beta: 1.0; scenarios: 5; global planners: 4; GNSS modes: 2; total rows: {len(rows)}. The result archive includes the raw CSV, Markdown summary and SVG chart so the values in the report can be audited."),
              P("End of report", "Captionx")]

    doc = ReportDoc(PDF)
    doc.build(story)
    print(PDF)
    print(f"rows={len(rows)} pages=generated")


if __name__ == "__main__":
    build()
