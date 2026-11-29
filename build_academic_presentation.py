"""Create an editable, formal B.Tech project viva deck from report data."""
from __future__ import annotations

import csv
from pathlib import Path
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt

ROOT=Path(__file__).parent
SUB=ROOT.parent/"submission"
DATA=ROOT/"results"/"navigation_experiments.csv"
FIG=SUB/"figures"
OUT=SUB/"UGV_BTech_Project_Presentation_Final.pptx"

NAVY=RGBColor(20,38,61); TEAL=RGBColor(11,130,124); TEXT=RGBColor(38,56,77)
MUTED=RGBColor(100,116,139); PALE=RGBColor(244,247,250); PALE_TEAL=RGBColor(220,239,237)
WHITE=RGBColor(255,255,255); RED=RGBColor(154,73,61); AMBER=RGBColor(217,149,37)
LINE=RGBColor(207,217,226); BLUE=RGBColor(50,116,161)


def read_rows():
    with DATA.open(newline="",encoding="utf-8") as f: return list(csv.DictReader(f))


def set_fill(shape,color):
    shape.fill.solid(); shape.fill.fore_color.rgb=color
    shape.line.fill.background()


def add_box(slide,x,y,w,h,fill=WHITE,line=LINE,radius=True):
    shape=slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    set_fill(shape,fill)
    if line:
        shape.line.color.rgb=line; shape.line.width=Pt(1)
    return shape


def add_text(slide,x,y,w,h,text,size=16,color=TEXT,bold=False,align=PP_ALIGN.LEFT,valign=MSO_ANCHOR.TOP,
             font="Arial",margin=.04,italic=False):
    shape=slide.shapes.add_textbox(Inches(x),Inches(y),Inches(w),Inches(h))
    tf=shape.text_frame; tf.clear(); tf.word_wrap=True
    tf.margin_left=Inches(margin); tf.margin_right=Inches(margin); tf.margin_top=Inches(margin); tf.margin_bottom=Inches(margin)
    tf.vertical_anchor=valign
    p=tf.paragraphs[0]; p.alignment=align
    p.text=text
    p.font.name=font; p.font.size=Pt(size); p.font.bold=bold; p.font.italic=italic; p.font.color.rgb=color
    return shape


def add_bullets(slide,x,y,w,h,items,size=16,color=TEXT,spacing=8):
    shape=slide.shapes.add_textbox(Inches(x),Inches(y),Inches(w),Inches(h))
    tf=shape.text_frame; tf.clear(); tf.word_wrap=True
    tf.margin_left=Inches(.06);tf.margin_right=Inches(.06);tf.margin_top=Inches(.04);tf.margin_bottom=Inches(.02)
    for i,item in enumerate(items):
        p=tf.paragraphs[0] if i==0 else tf.add_paragraph()
        p.text=item; p.level=0; p.font.name="Arial"; p.font.size=Pt(size); p.font.color.rgb=color
        p.space_after=Pt(spacing); p.bullet=True
    return shape


def add_title(slide,title,chapter=None):
    add_text(slide,.55,.28,12.2,.55,title,28,NAVY,True,valign=MSO_ANCHOR.MIDDLE,margin=0)
    rule=slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(.55), Inches(.98), Inches(12.2), Inches(.045))
    set_fill(rule,TEAL)
    if chapter: add_text(slide,10.65,.42,2.1,.24,chapter.upper(),9,TEAL,True,align=PP_ALIGN.RIGHT,margin=0)


def add_footer(slide,num,source=None):
    line=slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(.55), Inches(7.12), Inches(12.2), Inches(.012))
    set_fill(line,LINE)
    add_text(slide,.58,7.18,7.8,.18,"B.Tech Project | UGV software simulation study",8,MUTED,margin=0)
    if source: add_text(slide,7.8,7.18,4.4,.18,source,7,MUTED,align=PP_ALIGN.RIGHT,margin=0)
    add_text(slide,12.15,7.16,.55,.2,f"{num:02d}",9,NAVY,True,align=PP_ALIGN.RIGHT,margin=0)


def new_slide(prs,title=None,chapter=None,source=None):
    slide=prs.slides.add_slide(prs.slide_layouts[6])
    slide.background.fill.solid();slide.background.fill.fore_color.rgb=PALE
    if title: add_title(slide,title,chapter)
    add_footer(slide,len(prs.slides),source)
    return slide


def add_label(slide,x,y,w,text,color=TEAL): add_text(slide,x,y,w,.28,text.upper(),11,color,True,margin=0)


def add_table(slide,x,y,w,h,data,widths=None,font=11,header=True):
    rows=len(data);cols=len(data[0]); table=slide.shapes.add_table(rows,cols,Inches(x),Inches(y),Inches(w),Inches(h)).table
    if widths:
        for i,frac in enumerate(widths): table.columns[i].width=Inches(w*frac)
    for r,row in enumerate(data):
        for c,value in enumerate(row):
            cell=table.cell(r,c); cell.text=str(value)
            cell.margin_left=Inches(.07);cell.margin_right=Inches(.07);cell.margin_top=Inches(.035);cell.margin_bottom=Inches(.025)
            cell.vertical_anchor=MSO_ANCHOR.MIDDLE
            cell.fill.solid();cell.fill.fore_color.rgb=NAVY if header and r==0 else (WHITE if r%2 else RGBColor(242,246,249))
            for p in cell.text_frame.paragraphs:
                p.font.name="Arial";p.font.size=Pt(font);p.font.bold=(header and r==0);p.font.color.rgb=WHITE if header and r==0 else TEXT
                p.alignment=PP_ALIGN.LEFT
    return table


def add_arrow(slide,x1,y1,x2,y2,color=TEAL):
    line=slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT,Inches(x1),Inches(y1),Inches(x2),Inches(y2))
    line.line.color.rgb=color;line.line.width=Pt(2);line.line.end_arrowhead=True
    return line


def build():
    rows=read_rows(); prs=Presentation();prs.slide_width=Inches(13.333);prs.slide_height=Inches(7.5)
    prs.core_properties.title="Design and Simulation of an Onboard-Sensor Navigation System for a Low-Cost UGV"
    prs.core_properties.subject="B.Tech project viva presentation"
    prs.core_properties.author="[Student name]"

    # 1 Cover
    s=prs.slides.add_slide(prs.slide_layouts[6]);s.background.fill.solid();s.background.fill.fore_color.rgb=PALE
    add_text(s,.8,.55,11.8,.3,"[UNIVERSITY / INSTITUTE]  |  [DEPARTMENT]",12,TEAL,True,align=PP_ALIGN.CENTER,margin=0)
    add_text(s,1.0,1.32,11.3,1.55,"DESIGN AND SIMULATION OF AN\nONBOARD-SENSOR NAVIGATION SYSTEM\nFOR A LOW-COST UGV",30,NAVY,True,align=PP_ALIGN.CENTER,valign=MSO_ANCHOR.MIDDLE,margin=.02)
    add_text(s,1.4,3.1,10.5,.72,"Sensor modelling | state estimation | occupancy mapping\nglobal and local planning | closed-loop control",17,TEXT,align=PP_ALIGN.CENTER,valign=MSO_ANCHOR.MIDDLE,margin=.02)
    add_box(s,2.0,4.45,9.3,1.45,WHITE,LINE)
    add_text(s,2.3,4.65,4.25,.98,"Submitted by\n[Student name and roll number]\n[Programme / Branch]",13,TEXT,margin=.02)
    add_text(s,6.7,4.65,4.2,.98,"Project guide\n[Guide name and designation]\n[Academic year]",13,TEXT,margin=.02)
    add_text(s,1.4,6.35,10.5,.35,"B.TECH PROJECT SUBMISSION  |  SOFTWARE SIMULATION STUDY",11,TEAL,True,align=PP_ALIGN.CENTER,margin=0)
    add_text(s,1.25,6.73,10.8,.35,"No physical UGV integration or field test is claimed.",10,RED,True,align=PP_ALIGN.CENTER,margin=0)

    # 2 executive abstract
    s=new_slide(prs,"Project abstract and principal finding","Introduction")
    add_label(s,.7,1.25,5.5,"Purpose")
    add_text(s,.7,1.62,5.6,2.2,"A Python simulation of onboard-style sensing, pose estimation, occupancy mapping, global planning, local motion selection and wheel-speed control for a low-cost differential-drive UGV.",19,TEXT)
    add_label(s,6.85,1.25,5.6,"Evaluation")
    add_text(s,6.85,1.62,5.55,2.2,"80 closed-loop runs: 5 scenarios × 4 planners × 2 GNSS modes × 2 matched seeds. Each run was capped at 250 ticks (25 simulated seconds).",18,TEXT)
    add_box(s,.7,4.35,11.95,1.65,RGBColor(255,244,239),RGBColor(229,194,182))
    add_text(s,1.0,4.62,11.3,.42,"PRIMARY RESULT: 0 OF 80 RUNS REACHED THE GOAL",21,RED,True,align=PP_ALIGN.CENTER,margin=0)
    add_text(s,1.05,5.18,11.2,.55,"All runs reached the step limit. The study does not demonstrate successful autonomous arrival or physical vehicle performance.",14,TEXT,align=PP_ALIGN.CENTER,margin=.02)

    # 3 problem and objectives
    s=new_slide(prs,"Problem statement and objectives","Introduction")
    add_label(s,.7,1.28,5.5,"Problem")
    add_text(s,.7,1.65,5.55,2.2,"How can a low-cost UGV combine imperfect onboard measurements, estimate its pose, represent unknown and occupied space, replan around changes, and select feasible motion?",18,TEXT)
    add_label(s,6.75,1.28,5.7,"Objectives")
    add_bullets(s,6.75,1.65,5.7,4.8,["Model ToF, ultrasonic, IMU, encoder and GNSS inputs.","Fuse relative motion and GNSS in a planar EKF.","Build an observation-derived occupancy grid.","Compare Dijkstra, A*, D* Lite and D*LHACA-inspired planning.","Use DWA-style motion selection and simulated wheel PID loops.","Measure outcomes and report failures transparently."],15,spacing=7)

    # 4 scope
    s=new_slide(prs,"Project scope and contribution","Introduction")
    add_box(s,.7,1.35,5.7,4.95,WHITE,LINE);add_box(s,6.75,1.35,5.85,4.95,WHITE,LINE)
    add_label(s,1.0,1.65,5.1,"Implemented in software")
    add_bullets(s,1.0,2.05,5.05,3.95,["Synthetic sensor models and GNSS modes","Planar EKF and 2-D occupancy mapping","Four global planner options","DWA-style local control + wheel PID","Tkinter dashboard and CSV logging","Five procedural scenarios and batch runner"],14)
    add_label(s,7.05,1.65,5.2,"Not completed / not claimed",RED)
    add_bullets(s,7.05,2.05,5.15,3.95,["No physical sensor or motor connection","No calibrated hardware or field trial","No exact D*LHACA reproduction","No integrated ROS 2 / Gazebo package","No goal completion in 80 benchmark runs","No safety certification"],14,RED)

    # 5 literature
    s=new_slide(prs,"Research foundation and design relationship","Literature")
    lit=[["Reference","Core idea","Use and limit in this project"],["D* Lite [1]","Incremental heuristic replanning","Persistent grid planner; simplified four-neighbor map"],["D*LHACA [2]","Distance + terrain difficulty + dynamic-risk costs","Research inspiration; current variant is approximate"],["DWA [3]","Velocity-space local collision avoidance","Sampled local controller; not full safe-stop formulation"],["Occupancy grids [4]","Probabilistic cell-level spatial representation","Fixed log-odds increments; uncalibrated sensor proxy"],["robot_localization [5]","ROS multi-sensor EKF package","Future reference; custom planar EKF is used here"],["VL53L5CX [6]","8x8 multizone ToF hardware","Proxy only; no driver or optical model"]]
    add_table(s,.68,1.35,12.0,4.95,lit,[.20,.35,.45],10)
    add_text(s,.72,6.4,11.8,.35,"Published algorithm performance is not evidence that this simplified implementation has the same guarantees.",11,RED,True,align=PP_ALIGN.CENTER,margin=0)

    # 6 hardware proposed
    s=new_slide(prs,"Proposed onboard hardware and current status","System design")
    hw=[["Component","Proposed role","Current software status"],["VL53L5CX","8×8 short-range depth zones","Repeated-azimuth ray proxy"],["HC-SR04 × 2–3","Close-range left/front/right sensing","Three synthetic beams"],["MPU6050 + encoders","Yaw / relative wheel motion","Noisy increments only"],["NEO-6M GNSS","Global x/y correction","Periodic synthetic fixes"],["ESP32 + motor driver","Low-level I/O and wheel actuation","Not connected"],["Raspberry Pi-class SBC","Mapping, planning, dashboard","No ROS package/runtime integration"]]
    add_table(s,.82,1.4,11.65,4.65,hw,[.22,.39,.39],11)
    add_text(s,.9,6.25,11.4,.38,"Sensor outputs shown in the application are synthetic, not readings from these devices.",12,RED,True,align=PP_ALIGN.CENTER,margin=0)

    # 7 architecture
    s=new_slide(prs,"Software architecture and information flow","System design")
    nodes=[("ONBOARD INPUTS","ToF + sonar\nIMU + encoders\nGNSS"),("STATE + MAP","Planar EKF\nObserved occupancy\nUnknown / free / occupied"),("GLOBAL ROUTE","Dijkstra / A*\nD* Lite\nD*LHACA-inspired"),("LOCAL CONTROL","DWA sampling\nCollision checks\nWheel PID + plant")]
    xs=[.65,3.85,7.05,10.25]
    for i,(head,body) in enumerate(nodes):
        add_box(s,xs[i],2.1,2.45,2.15,PALE_TEAL if i==0 else WHITE,TEAL if i==0 else LINE)
        add_text(s,xs[i]+.1,2.35,2.25,.34,head,13,NAVY,True,align=PP_ALIGN.CENTER,margin=0)
        add_text(s,xs[i]+.14,2.9,2.17,1.1,body,13,TEXT,align=PP_ALIGN.CENTER,margin=.02)
        if i<3: add_arrow(s,xs[i]+2.52,3.18,xs[i+1]-.08,3.18)
    add_box(s,1.1,4.82,11.1,1.05,WHITE,LINE)
    add_text(s,1.35,5.02,10.6,.62,"Closed loop: new scan → map update → route repair → local command → virtual movement → EKF update → next scan",15,TEXT,True,align=PP_ALIGN.CENTER,valign=MSO_ANCHOR.MIDDLE,margin=.02)
    add_text(s,.9,6.25,11.6,.4,"Truth world generates synthetic measurements and evaluation labels; planner receives estimated pose and observed map.",11,MUTED,align=PP_ALIGN.CENTER,margin=0)

    # 8 sensing models
    s=new_slide(prs,"Sensor models: hardware versus simulation","Method")
    add_box(s,.7,1.35,5.75,4.95,WHITE,LINE);add_box(s,6.75,1.35,5.85,4.95,WHITE,LINE)
    add_label(s,1.0,1.65,5.0,"Range and motion")
    add_bullets(s,1.0,2.05,5.0,3.95,["ToF proxy: 64 rays across 8 azimuths, repeated in rows.","Simulation maximum: 7 cells = 1.75 m.","Sonar: three rays at -60°, 0°, +60°; 6 cells max.","Encoder/IMU: noisy distance and yaw increments.","Dropouts tracked separately from valid max-range returns."],14)
    add_label(s,7.05,1.65,5.2,"GNSS assumptions and caveat")
    add_bullets(s,7.05,2.05,5.1,3.95,["Fix generated every 8 ticks (0.8 s).","Nominal sigma: 0.45 cells = 0.1125 m.","Degraded sigma: 2.2 cells = 0.55 m with dropouts.","Outage mode provides no fix.","Noise values are assumptions, not NEO-6M calibration.","Nominal value is optimistic for many standalone GNSS conditions."],14)

    # 9 estimation/map
    s=new_slide(prs,"Pose estimation and occupancy mapping","Method")
    add_label(s,.72,1.35,5.9,"Planar EKF")
    add_box(s,.72,1.72,5.72,1.65,WHITE,LINE)
    add_text(s,.98,1.98,5.2,1.05,"State: q = [x, y, θ]\nx' = x + d cos(θ + Δθ/2)\ny' = y − d sin(θ + Δθ/2)",15,NAVY,True,align=PP_ALIGN.CENTER,valign=MSO_ANCHOR.MIDDLE,margin=.02)
    add_bullets(s,.82,3.62,5.55,2.1,["Prediction: noisy encoder distance + gyro yaw increment.","Correction: periodic GNSS x/y measurement when valid.","Truth pose is used only to calculate evaluation error."],13)
    add_label(s,6.85,1.35,5.7,"Occupancy grid")
    add_box(s,6.85,1.72,5.72,1.65,WHITE,LINE)
    add_text(s,7.1,1.98,5.2,1.05,"p(occupied) = 1 / (1 + e^(−l))\nfree evidence: −0.55 × confidence\nhit evidence: +0.95 × confidence",14,NAVY,True,align=PP_ALIGN.CENTER,valign=MSO_ANCHOR.MIDDLE,margin=.02)
    add_bullets(s,6.95,3.62,5.55,2.1,["Ray cells become free evidence; hit endpoint becomes occupied.","Unknown cells carry an explicit planning penalty.","Fixed evidence increments; no calibrated Bayesian sensor model."],13)

    # 10 planners
    s=new_slide(prs,"Global planners and fidelity to research","Method",source="[1], [2]")
    planners=[["Planner","Role","Project implementation"],["Dijkstra","Weighted shortest-path baseline","Fresh search"],["A*","Heuristic grid search","Manhattan heuristic"],["D* Lite","Incremental heuristic replanning","Persistent g/rhs state; changed-cell repair"],["D*LHACA-inspired","Adds terrain/risk key terms","Approximate D* Lite key bias; not paper-faithful"]]
    add_table(s,.75,1.35,11.8,3.2,planners,[.22,.37,.41],12)
    add_box(s,.8,4.85,11.7,1.25,RGBColor(255,244,239),RGBColor(229,194,182))
    add_text(s,1.05,5.08,11.2,.8,"Ahn et al. (2023) use distance, terrain difficulty and dynamic-obstacle risk. The current variant does not reproduce the full neighborhood/risk-zone rules or experimental protocol.",14,RED,True,align=PP_ALIGN.CENTER,valign=MSO_ANCHOR.MIDDLE,margin=.02)

    # 11 local control
    s=new_slide(prs,"Local motion selection and wheel control","Method",source="[3]")
    add_label(s,.75,1.35,5.6,"DWA-style short-horizon search")
    add_bullets(s,.75,1.75,5.65,3.6,["Samples 5 linear × 5 angular velocity candidates.","Uses acceleration-bounded dynamic windows.","Simulates 1.2 s of motion at 0.1 s increments.","Rejects out-of-map / mapped occupied footprints.","Scores route progress, goal distance, clearance, speed, terrain and uncertainty."],14)
    add_label(s,6.8,1.35,5.5,"Differential drive + PID")
    add_box(s,6.8,1.75,5.65,2.25,WHITE,LINE)
    add_text(s,7.05,2.03,5.15,1.72,"vL = v − ωb/2        vR = v + ωb/2\n\nKp = 4.5   Ki = 0.8   Kd = 0.05\nwheel-speed cap = 1.4 cells/s",15,NAVY,True,align=PP_ALIGN.CENTER,valign=MSO_ANCHOR.MIDDLE,margin=.02)
    add_text(s,6.9,4.25,5.5,1.15,"Parameters are teaching values, not measured chassis or motor constants. The local controller is not a certified safe-stopping DWA implementation.",13,RED,False,margin=.02)

    # 12 software and dashboard
    s=new_slide(prs,"Software implementation and dashboard","Implementation")
    add_table(s,.72,1.3,11.85,3.05,[["Module","Responsibility"],["app.py","Tkinter dashboard, controls, map and CSV export"],["simulator.py","Scenario world, orchestration and metrics"],["sensors.py / estimation.py","Synthetic sensor suite and planar EKF"],["mapping.py / planning.py","Occupancy grid and global planner variants"],["control.py","DWA-style controller, virtual plant and wheel PID"],["run_experiments.py","Repeatable batch experiment generation"]],[.28,.72],11)
    add_box(s,.75,4.7,5.7,1.45,WHITE,LINE);add_box(s,6.75,4.7,5.75,1.45,WHITE,LINE)
    add_label(s,1.0,4.95,5.2,"Dashboard exposes")
    add_text(s,1.0,5.3,5.1,.67,"Scenario | planner | GNSS | alpha/beta | map | ToF/sonar | run controls",12,TEXT,margin=.02)
    add_label(s,7.0,4.95,5.2,"CSV records")
    add_text(s,7.0,5.3,5.15,.67,"Pose truth/estimate | sensor flags | motion increments | route and map metrics",12,TEXT,margin=.02)

    # 13 experiments
    s=new_slide(prs,"Experimental design","Evaluation")
    add_label(s,.75,1.3,5.7,"Scenario set")
    add_bullets(s,.75,1.7,5.6,3.9,["Obstacle course","Narrow passage","Dynamic crossing","Cluttered field","Rough terrain with synthetic prior"],15)
    add_label(s,6.8,1.3,5.5,"Factorial run matrix")
    add_box(s,6.8,1.7,5.7,2.0,WHITE,LINE)
    add_text(s,7.05,1.98,5.2,1.35,"5 scenarios × 4 planners × 2 GNSS modes × 2 seeds\n= 80 runs\n\nα = 1, β = 1 | cap = 250 ticks",16,NAVY,True,align=PP_ALIGN.CENTER,valign=MSO_ANCHOR.MIDDLE,margin=.02)
    add_text(s,6.9,4.0,5.5,1.4,"Matched initial seed per scenario/trial across planner and GNSS conditions. Later random draws can diverge when sensor branches differ. Two seeds per cell are exploratory.",13,TEXT,margin=.02)
    add_text(s,.8,6.25,11.8,.35,"Metrics: goal success, travel, collision stops, clearance, pose RMSE, map coverage/IoU, logged planner time.",12,TEAL,True,align=PP_ALIGN.CENTER,margin=0)

    # 14 planner outcome table
    s=new_slide(prs,"Results I: planner comparison","Results")
    rows_pl=[["Global planner","Goal success","Travel (cells)","Pose RMSE (m)","Logged time (ms)"]]
    for p in ["Dijkstra","A*","D* Lite","D*LHACA-inspired"]:
        g=[r for r in rows if r["planner"]==p]
        import statistics
        mean=lambda k:statistics.mean(float(r[k]) for r in g)
        sd=lambda k:statistics.stdev(float(r[k]) for r in g)
        rows_pl.append([p,"0 / 20",f"{mean('travel_cells'):.2f} ± {sd('travel_cells'):.2f}",f"{mean('localization_rmse_m'):.3f} ± {sd('localization_rmse_m'):.3f}",f"{mean('mean_plan_ms'):.3f} ± {sd('mean_plan_ms'):.3f}"])
    add_table(s,.75,1.55,11.8,2.9,rows_pl,[.25,.17,.21,.20,.17],12)
    add_box(s,.75,4.9,11.8,1.1,RGBColor(255,244,239),RGBColor(229,194,182))
    add_text(s,1.0,5.14,11.3,.63,"No planner reached the goal in any of its 20 runs. Mean differences are descriptive; they do not establish successful-route superiority.",15,RED,True,align=PP_ALIGN.CENTER,valign=MSO_ANCHOR.MIDDLE,margin=.02)
    add_text(s,.85,6.3,11.5,.3,"± indicates sample standard deviation. Each planner group includes 20 runs.",10,MUTED,align=PP_ALIGN.CENTER,margin=0)

    # 15 plots
    s=new_slide(prs,"Results II: goal completion and localization","Results")
    s.shapes.add_picture(str(FIG/"benchmark_outcomes.png"),Inches(.8),Inches(1.35),width=Inches(7.1),height=Inches(2.72))
    add_box(s,8.2,1.45,4.25,2.45,WHITE,LINE)
    add_label(s,8.48,1.73,3.7,"GNSS effect in model")
    add_text(s,8.48,2.12,3.65,1.3,"Nominal GPS RMSE\n0.109 ± 0.012 m\n\nGPS outage RMSE\n0.513 ± 0.169 m",15,NAVY,True,margin=.02)
    add_box(s,.9,4.55,11.55,1.35,RGBColor(255,244,239),RGBColor(229,194,182))
    add_text(s,1.2,4.8,10.95,.82,"The nominal GNSS noise model is optimistic and uncalibrated. These RMSE values characterize the simulator settings, not expected NEO-6M field accuracy.",14,RED,True,align=PP_ALIGN.CENTER,valign=MSO_ANCHOR.MIDDLE,margin=.02)

    # 16 representative trajectory
    s=new_slide(prs,"Results III: representative failed trajectory","Results")
    s.shapes.add_picture(str(FIG/"representative_run_failure.png"),Inches(.75),Inches(1.2),width=Inches(7.3),height=Inches(4.9))
    add_box(s,8.35,1.55,4.05,3.9,WHITE,LINE)
    add_label(s,8.62,1.85,3.5,"Run record")
    add_bullets(s,8.62,2.22,3.45,2.85,["Obstacle course","A* global planner","Nominal GPS","Seed 20261125","250-tick cap","Stopped before goal"],13)
    add_text(s,8.55,5.72,3.55,.66,"Truth overlay is used for evaluation only; the planner uses its estimated map.",10,MUTED,italic=True,margin=.02)

    # 17 discussion
    s=new_slide(prs,"Discussion and validity of evidence","Discussion")
    add_box(s,.72,1.35,5.72,4.95,WHITE,LINE);add_box(s,6.78,1.35,5.75,4.95,WHITE,LINE)
    add_label(s,1.0,1.65,5.0,"What the data support")
    add_bullets(s,1.0,2.05,5.0,3.95,["Modules ran together and emitted telemetry.","Vehicle moved in all tested scenarios.","Nominal-GPS model had lower RMSE than outage mode.","Planner timing differed in this software run.","All cases failed the goal criterion."],14)
    add_label(s,7.05,1.65,5.0,"What the data do not support",RED)
    add_bullets(s,7.05,2.05,5.0,3.95,["Real sensor accuracy or calibration.","Physical safety or obstacle stopping distance.","Terrain perception.","Algorithmic superiority or statistical significance.","Field autonomy or ROS 2 integration."],14,RED)

    # 18 limitations + next
    s=new_slide(prs,"Limitations and staged completion plan","Discussion")
    add_table(s,.7,1.3,12.0,2.85,[["Current limitation","Required next evidence"],["Proxy sensor models and fixed noise","Calibrate sensors and model timing / dropout from real data"],["2-D map; no object tracks or terrain sensing","Add dynamic tracking, vertical/terrain measurements as available"],["Approximate D*LHACA and simplified DWA","Validate equations and safe motion model against references"],["0 / 80 goal completions; 27 empty final routes","Trace route loss and controller progress; fix then rerun"],["No ROS 2, Gazebo, or hardware integration","Build and verify the package incrementally with safety interlocks"]],[.45,.55],11)
    add_text(s,.85,4.5,11.7,1.1,"Immediate next milestone: diagnose the first tick of route loss, expose current route/goal occupancy and DWA candidate costs, then verify a known-map baseline before repeating the full batch.",15,NAVY,True,align=PP_ALIGN.CENTER,valign=MSO_ANCHOR.MIDDLE,margin=.04)
    add_text(s,.9,5.9,11.5,.35,"Do not connect this application directly to physical motors.",12,RED,True,align=PP_ALIGN.CENTER,margin=0)

    # 19 conclusion
    s=new_slide(prs,"Conclusion","Conclusion")
    add_text(s,.95,1.45,11.4,1.2,"A modular software simulation now represents the onboard-sensor navigation pipeline from synthetic observations to wheel-level control.",22,NAVY,True,align=PP_ALIGN.CENTER,valign=MSO_ANCHOR.MIDDLE,margin=.02)
    add_box(s,1.05,3.0,11.2,1.25,RGBColor(255,244,239),RGBColor(229,194,182))
    add_text(s,1.35,3.28,10.6,.65,"However, the current benchmark did not demonstrate goal completion: 0 / 80 runs arrived.",18,RED,True,align=PP_ALIGN.CENTER,valign=MSO_ANCHOR.MIDDLE,margin=.02)
    add_text(s,1.2,4.8,10.9,.95,"The valid contribution is an inspectable simulation, dashboard, and reproducible exploratory evaluation. Physical integration and successful autonomy remain future work.",17,TEXT,align=PP_ALIGN.CENTER,valign=MSO_ANCHOR.MIDDLE,margin=.02)

    # 20 references
    s=new_slide(prs,"Selected references","References")
    refs=[
      "[1] S. Koenig and M. Likhachev, ‘D* Lite,’ AAAI, 2002, pp. 476–483. https://idm-lab.org/bib/abstracts/Koen02e.html",
      "[2] J. Ahn et al., ‘A study on unmanned combat vehicle path planning for collision avoidance with enemy forces in dynamic situations,’ Journal of Computational Design and Engineering, 10(6), 2251–2270, 2023. doi:10.1093/jcde/qwad099.",
      "[3] D. Fox, W. Burgard and S. Thrun, ‘The Dynamic Window Approach to Collision Avoidance,’ IEEE Robotics & Automation Magazine, 4(1), 23–33, 1997. doi:10.1109/100.580977.",
      "[4] A. Elfes, ‘Using Occupancy Grids for Mobile Robot Perception and Navigation,’ Computer, 22(6), 46–57, 1989. doi:10.1109/2.30720.",
      "[5] T. Moore and D. Stouch, ‘A Generalized EKF Implementation for ROS,’ IAS-13, 2014, pp. 335–348. doi:10.1007/978-3-319-08338-4_25.",
      "[6] STMicroelectronics, VL53L5CX product documentation and datasheet. https://www.st.com/en/imaging-and-photonics-solutions/vl53l5cx.html",
      "[7] Open Navigation, Nav2 Environmental Representation documentation. https://docs.nav2.org/jazzy/getting_started/navigation_concepts/environmental_representation/",
      "Project sources: README.md, IMPLEMENTATION_STATUS.md, docs/IMPLEMENTATION_GUIDE.md, docs/EXPERIMENT_GUIDE.md, and run_experiments.py."
    ]
    for i,item in enumerate(refs):
        add_text(s,.78,1.35+i*.66,11.8,.56,item,11,TEXT,margin=.02)

    prs.save(OUT)
    print(OUT)
    print("slides",len(prs.slides))


if __name__=="__main__": build()
