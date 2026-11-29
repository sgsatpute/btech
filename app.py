"""Professional Tk dashboard for the synthetic onboard UGV navigation stack."""
from __future__ import annotations
import csv, math, tkinter as tk
from tkinter import ttk, filedialog, messagebox
from planning import compare_planners
from simulator import NavigationSimulation, SCENARIOS, WIDTH, HEIGHT, CELL_M
from mapping import UNKNOWN, OCCUPIED

BG='#0a101b'; PANEL='#121c2b'; EDGE='#25354a'; TEXT='#e7edf5'; MUTED='#91a2b8'; TEAL='#38d6c2'; BLUE='#55a0ff'; CYAN='#36c7d5'; YELLOW='#ffd166'; RED='#f0646e'; GREEN='#2b6558';

class Dashboard:
    def __init__(self,root):
        self.root=root; root.title('FIELDLAB | Onboard UGV Navigation'); root.geometry('1540x960'); root.minsize(1200,760); root.configure(bg=BG)
        self.style=ttk.Style(); self.style.theme_use('clam'); self.style.configure('TFrame',background=BG); self.style.configure('TLabel',background=BG,foreground=TEXT,font=('Segoe UI',9)); self.style.configure('TButton',font=('Segoe UI',9,'bold'),padding=(8,7)); self.style.map('TButton',background=[('active','#29425a')]); self.style.configure('TCombobox',padding=5)
        self.scenario=tk.StringVar(value='Obstacle course'); self.planner=tk.StringVar(value='D* Lite'); self.gnss=tk.StringVar(value='Nominal GPS'); self.seed=tk.IntVar(value=17); self.show_truth=tk.BooleanVar(value=False)
        self.alpha=tk.DoubleVar(value=1.0); self.beta=tk.DoubleVar(value=1.0)
        self.sim=NavigationSimulation(self.scenario.get(),self.seed.get()); self.running=False; self.after_id=None; self.trail=[]
        self._build(); self._draw()

    def _build(self):
        head=tk.Frame(self.root,bg=BG); head.pack(fill='x',padx=20,pady=(14,10))
        tk.Label(head,text='FIELDLAB',bg=BG,fg=TEAL,font=('Segoe UI',19,'bold')).pack(side='left')
        tk.Label(head,text='  /  ONBOARD UGV NAVIGATION',bg=BG,fg='#a9b8ca',font=('Segoe UI',12,'bold')).pack(side='left',pady=(4,0))
        self.status=tk.Label(head,text='●  READY',bg=BG,fg='#68d6a4',font=('Segoe UI',10,'bold')); self.status.pack(side='right')
        content=tk.Frame(self.root,bg=BG); content.pack(fill='both',expand=True,padx=16,pady=(0,12))
        side=tk.Frame(content,bg=PANEL,width=276,highlightbackground=EDGE,highlightthickness=1); side.pack(side='left',fill='y',padx=(0,12)); side.pack_propagate(False)
        self._section(side,'MISSION SETUP')
        self.scenario_box=self._field(side,'Scenario',self.scenario,SCENARIOS); self.scenario_box.bind('<<ComboboxSelected>>',lambda _e:self.reset())
        self.planner_box=self._field(side,'Global planner',self.planner,('Dijkstra','A*','D* Lite','D*LHACA-inspired')); self.planner_box.bind('<<ComboboxSelected>>',lambda _e:self.replan())
        self._field(side,'GNSS condition',self.gnss,('Nominal GPS','Degraded GPS','GPS outage'))
        tk.Label(side,text='Repeatable seed',bg=PANEL,fg=MUTED).pack(anchor='w',padx=14,pady=(5,1))
        tk.Spinbox(side,from_=0,to=999999,textvariable=self.seed,bg='#1a2637',fg=TEXT,insertbackground=TEXT,buttonbackground='#26384f',relief='flat').pack(fill='x',padx=14,pady=(0,6))
        self._section(side,'MISSION ACTIONS')
        for label,cmd in [('Plan / Replan',self.replan),('Step',self.step),('Start / Pause',self.toggle),('Insert obstacle ahead',self.insert_obstacle),('Compare planners',self.compare),('Export run data (CSV)',self.export_csv),('Reset scenario',self.reset)]:
            ttk.Button(side,text=label,command=cmd).pack(fill='x',padx=14,pady=3)
        tk.Checkbutton(side,text='Show hidden world (debug)',variable=self.show_truth,command=self._draw,bg=PANEL,fg=TEXT,selectcolor='#223349',activebackground=PANEL).pack(anchor='w',padx=10,pady=(5,2))
        self._section(side,'SENSOR TELEMETRY')
        tk.Label(side,text='VL53L5CX proxy · ranges in metres',bg=PANEL,fg=TEXT,font=('Segoe UI',9,'bold')).pack(anchor='w',padx=14)
        self.sensor_canvas=tk.Canvas(side,width=224,height=168,bg='#0c1420',highlightthickness=0); self.sensor_canvas.pack(padx=14,pady=6)
        self.sonar_label=tk.Label(side,text='Sonar metres  L —  F —  R —',bg=PANEL,fg='#c5d1df',font=('Consolas',9)); self.sonar_label.pack(anchor='w',padx=14)
        self._section(side,'MAP LEGEND')
        tk.Label(side,text='Blue triangle  fused pose\nGray trail  estimated history\nGreen  observed free\nRed  occupied estimate\nSlate  unknown\nAmber  terrain prior\nCyan  global route\nYellow  DWA rollout\nOrange outline  truth debug',justify='left',bg=PANEL,fg='#c5d1df',font=('Segoe UI',9)).pack(anchor='w',padx=14,pady=(0,8))

        main=tk.Frame(content,bg=BG); main.pack(side='left',fill='both',expand=True)
        cards=tk.Frame(main,bg=BG); cards.pack(fill='x',pady=(0,10)); self.card=[]
        for title in ('POSE FUSION','GLOBAL PLANNER','LOCAL CONTROL','MISSION HEALTH'):
            box=tk.Frame(cards,bg=PANEL,highlightbackground=EDGE,highlightthickness=1); box.pack(side='left',fill='x',expand=True,padx=3)
            tk.Label(box,text=title,bg=PANEL,fg=MUTED,font=('Segoe UI',8,'bold')).pack(anchor='w',padx=11,pady=(8,2))
            v=tk.Label(box,text='—',bg=PANEL,fg=TEXT,font=('Segoe UI',10,'bold'),justify='left'); v.pack(anchor='w',padx=11,pady=(0,9)); self.card.append(v)
        weights=tk.Frame(main,bg=PANEL,highlightbackground=EDGE,highlightthickness=1); weights.pack(fill='x',pady=(0,8))
        tk.Label(weights,text='Cost weights',bg=PANEL,fg=TEXT,font=('Segoe UI',9,'bold')).pack(side='left',padx=10)
        tk.Label(weights,text='Terrain α',bg=PANEL,fg=MUTED).pack(side='left',padx=(12,2))
        tk.Scale(weights,from_=0,to=3,resolution=.25,orient='horizontal',length=170,showvalue=True,variable=self.alpha,command=self._weights_changed,bg=PANEL,fg=TEXT,troughcolor='#223349',highlightthickness=0).pack(side='left')
        tk.Label(weights,text='Uncertainty / risk β',bg=PANEL,fg=MUTED).pack(side='left',padx=(14,2))
        tk.Scale(weights,from_=0,to=3,resolution=.25,orient='horizontal',length=170,showvalue=True,variable=self.beta,command=self._weights_changed,bg=PANEL,fg=TEXT,troughcolor='#223349',highlightthickness=0).pack(side='left')
        mapframe=tk.Frame(main,bg=PANEL,highlightbackground=EDGE,highlightthickness=1); mapframe.pack(fill='both',expand=True)
        maphead=tk.Frame(mapframe,bg=PANEL); maphead.pack(fill='x')
        tk.Label(maphead,text='LOCAL OCCUPANCY MAP',bg=PANEL,fg=TEXT,font=('Segoe UI',10,'bold')).pack(side='left',padx=12,pady=9)
        tk.Label(maphead,text='32 × 24 CELLS  ·  0.25 m RESOLUTION  ·  RANGE-BASED UPDATES',bg=PANEL,fg=MUTED,font=('Segoe UI',8,'bold')).pack(side='right',padx=12)
        self.canvas=tk.Canvas(mapframe,bg='#080d15',highlightthickness=0); self.canvas.pack(fill='both',expand=True,padx=4,pady=4)
        foot=tk.Frame(main,bg=BG); foot.pack(fill='x',pady=(7,0))
        self.footer=tk.Label(foot,text='SYNTHETIC SOFTWARE SIMULATION  ·  NOT CONNECTED TO A PHYSICAL UGV',bg=BG,fg='#708199',font=('Segoe UI',8,'bold')); self.footer.pack(side='left')
        self.metrics=tk.Label(foot,text='',bg=BG,fg='#aebcd0',font=('Segoe UI',8)); self.metrics.pack(side='right')

    def _section(self,parent,title):
        tk.Label(parent,text=title,bg=PANEL,fg=TEAL,font=('Segoe UI',9,'bold')).pack(anchor='w',padx=14,pady=(12,5))
    def _field(self,parent,label,var,values):
        tk.Label(parent,text=label,bg=PANEL,fg=MUTED).pack(anchor='w',padx=14,pady=(3,1))
        combo=ttk.Combobox(parent,textvariable=var,values=values,state='readonly'); combo.pack(fill='x',padx=14,pady=(0,4))
        return combo
    def _set_status(self,text,color='#68d6a4'): self.status.config(text='●  '+text.upper(),fg=color)
    def _weights_changed(self,_=None):
        self.sim.alpha=self.alpha.get(); self.sim.beta=self.beta.get(); self.replan()
    def replan(self): self.sim.planner_name=self.planner.get(); self.sim.alpha=self.alpha.get(); self.sim.beta=self.beta.get(); result=self.sim.plan(); self._set_status(self.sim.last_plan,'#68d6a4' if result.path else RED); self._draw()
    def step(self):
        self.sim.gnss_mode=self.gnss.get(); done=self.sim.step(); self._draw()
        if done: self.running=False; self._set_status('GOAL REACHED' if math.hypot(self.sim.truth.x-self.sim.goal[0],self.sim.truth.y-self.sim.goal[1])<0.65 else 'STEP LIMIT',YELLOW)
    def toggle(self):
        self.running=not self.running
        if self.running: self._set_status('MISSION RUNNING'); self._animate()
        else:
            if self.after_id is not None: self.root.after_cancel(self.after_id); self.after_id=None
            self._set_status('MISSION PAUSED',YELLOW)
    def _animate(self):
        if self.running:
            self.step()
            if self.running: self.after_id=self.root.after(100,self._animate)
    def insert_obstacle(self):
        x=round(self.sim.truth.x+4*math.cos(self.sim.truth.yaw)); y=round(self.sim.truth.y-4*math.sin(self.sim.truth.yaw))
        if 1<x<WIDTH-1 and 1<y<HEIGHT-1: self.sim.world.static.add((x,y))
        self.sim.scan(); self.sim.plan(); self._set_status('NEW OBSTACLE INSERTED · RESCANNING',YELLOW); self._draw()
    def reset(self):
        self.running=False
        if self.after_id is not None: self.root.after_cancel(self.after_id); self.after_id=None
        self.sim=NavigationSimulation(self.scenario.get(),self.seed.get()); self.sim.planner_name=self.planner.get(); self.sim.gnss_mode=self.gnss.get(); self.sim.alpha=self.alpha.get(); self.sim.beta=self.beta.get(); self.sim.plan(); self.trail=[]; self._set_status('SCENARIO RESET'); self._draw()
    def compare(self):
        results=compare_planners(self.sim.occupancy.to_planner_grid(terrain_layer=self.sim.world.terrain),self.sim._start(),self.sim.goal,self.sim.alpha,self.sim.beta)
        win=tk.Toplevel(self.root); win.title('Planner benchmark · current observed map'); win.geometry('820x390'); win.configure(bg=BG)
        tk.Label(win,text='GLOBAL PLANNER SNAPSHOT',bg=BG,fg=TEAL,font=('Segoe UI',13,'bold')).pack(anchor='w',padx=18,pady=(16,10))
        tk.Label(win,text='Same start, goal, occupancy snapshot and unknown-space costs. Timings are local synthetic software measurements.',bg=BG,fg=MUTED).pack(anchor='w',padx=18,pady=(0,12))
        tree=ttk.Treeview(win,columns=('status','length','terrain','risk','expanded','ms'),show='headings',height=5)
        for col,title,width in [('status','Result',120),('length','Path cells',100),('terrain','Terrain / unknown',130),('risk','Risk cost',100),('expanded','Expanded',100),('ms','Time (ms)',110)]: tree.heading(col,text=title); tree.column(col,width=width,anchor='center')
        tree.pack(fill='x',padx=18)
        for r in results: tree.insert('', 'end',text=r.name,values=('Found' if r.path else 'No path',len(r.path),f'{r.terrain_cost:.2f}',f'{r.risk_cost:.2f}',r.expanded,f'{r.elapsed_ms:.3f}'))
        # Show planner name in the tree's first column by making it visible in window title label.
        tree.configure(show='tree headings'); tree.heading('#0',text='Planner'); tree.column('#0',width=180)
        if self.planner.get() in ('D* Lite','D*LHACA-inspired'):
            tk.Label(win,text='Comparison starts fresh planner instances; mission D* Lite state remains separate.',bg=BG,fg='#8292a7').pack(anchor='w',padx=18,pady=10)
    def export_csv(self):
        if not self.sim.log: messagebox.showinfo('No records','Run or step the simulation first.'); return
        path=filedialog.asksaveasfilename(defaultextension='.csv',initialfile='ugv_navigation_run.csv',filetypes=[('CSV','*.csv')])
        if not path: return
        with open(path,'w',newline='',encoding='utf-8') as f:
            w=csv.DictWriter(f,fieldnames=list(self.sim.log[0])); w.writeheader(); w.writerows(self.sim.log)
        messagebox.showinfo('Export complete',f'Saved simulation log:\n{path}')

    def _draw_sensors(self):
        c=self.sensor_canvas; c.delete('all'); values=self.sim.sensors.last_tof; cell=19
        for row in range(8):
            for col in range(8):
                d=values[row][col]; valid=self.sim.sensors.last_tof_valid[row][col]; frac=max(0,min(1,d/self.sim.sensors.max_range)); r=int(45+30*(1-frac)); g=int(105+90*frac); b=int(125+95*frac); color=f'#{r:02x}{g:02x}{b:02x}' if valid else '#303946'
                x0=4+col*cell; y0=4+row*cell; c.create_rectangle(x0,y0,x0+17,y0+17,fill=color,outline='#26354a')
                c.create_text(x0+8,y0+8,text=f'{d*CELL_M:.1f}' if valid else '—',fill='white',font=('Segoe UI',6))
        vals=self.sim.sensors.last_sonar; valid=self.sim.sensors.last_sonar_valid
        shown=[f'{vals[i]*CELL_M:.2f}' if valid[i] else '—' for i in range(3)]
        self.sonar_label.config(text=f'Sonar m  L {shown[0]}  F {shown[1]}  R {shown[2]}')

    def _draw(self):
        c=self.canvas; c.delete('all'); cw=max(400,c.winfo_width()); ch=max(360,c.winfo_height()); size=min((cw-42)/WIDTH,(ch-34)/HEIGHT); ox=(cw-WIDTH*size)/2; oy=(ch-HEIGHT*size)/2
        for y in range(HEIGHT):
            for x in range(WIDTH):
                p=self.sim.occupancy.probability((x,y)); state=self.sim.occupancy.state((x,y))
                if state==UNKNOWN: color='#182333'
                elif state==OCCUPIED: color='#cf5260'
                else:
                    shade=max(0,min(1,p)); terrain=self.sim.world.terrain.get((x,y),0.0)
                    color=f'#{int(24+105*terrain):02x}{int(69-18*shade+35*terrain):02x}{int(61-8*shade):02x}'
                c.create_rectangle(ox+x*size,oy+y*size,ox+(x+1)*size,oy+(y+1)*size,fill=color,outline='#263448',width=.5)
        if self.show_truth.get():
            for x,y in self.sim.world.static|({self.sim.world.dynamic} if self.sim.world.dynamic else set()):
                c.create_rectangle(ox+x*size+2,oy+y*size+2,ox+(x+1)*size-2,oy+(y+1)*size-2,outline='#ff9f6e',dash=(3,2),width=1)
        for x,y in self.sim.path:
            c.create_oval(ox+(x+.36)*size,oy+(y+.36)*size,ox+(x+.64)*size,oy+(y+.64)*size,fill=CYAN,outline='')
        if self.sim.rollout:
            pts=[]
            for x,y in self.sim.rollout: pts.extend((ox+(x+.5)*size,oy+(y+.5)*size))
            if len(pts)>3: c.create_line(*pts,fill=YELLOW,width=3,smooth=True)
        gx,gy=self.sim.goal; c.create_rectangle(ox+gx*size+4,oy+gy*size+4,ox+(gx+1)*size-4,oy+(gy+1)*size-4,fill='#75d895',outline='white',width=1)
        # The always-visible path history must follow the estimator too;
        # plotting truth here would leak hidden ground truth outside debug mode.
        self.trail.append((self.sim.filter.x,self.sim.filter.y)); self.trail=self.trail[-120:]
        if len(self.trail)>1:
            pts=[]
            for x,y in self.trail: pts.extend((ox+(x+.5)*size,oy+(y+.5)*size))
            c.create_line(*pts,fill='#8296ad',width=1,smooth=True)
        # Display estimated pose; the dashed truth marker is only visible in debug mode.
        x,y=self.sim.filter.x,self.sim.filter.y; cx=ox+(x+.5)*size; cy=oy+(y+.5)*size; theta=self.sim.filter.yaw
        tri=[]
        for a,rad in ((theta,.48),(theta+2.45,.32),(theta-2.45,.32)): tri.extend((cx+math.cos(a)*size*rad,cy-math.sin(a)*size*rad))
        c.create_polygon(*tri,fill=BLUE,outline='white',width=1)
        if self.show_truth.get():
            tx=ox+(self.sim.truth.x+.5)*size; ty=oy+(self.sim.truth.y+.5)*size; c.create_oval(tx-4,ty-4,tx+4,ty+4,outline='#ff9f6e',dash=(2,2))
        self._draw_sensors()
        fix=self.sim.latest_gnss
        gps_text=(f'GNSS fix {fix[0]*CELL_M:.2f}, {fix[1]*CELL_M:.2f} m' if fix else 'GNSS: no fix this tick')
        self.card[0].config(text=f'x {x*CELL_M:.2f} m  y {y*CELL_M:.2f} m\nσxy {self.sim.filter.position_sigma*CELL_M:.2f} m · {self.gnss.get()}\n{gps_text}')
        self.card[1].config(text=f'{self.planner.get()} · α {self.sim.alpha:.2f} / β {self.sim.beta:.2f}\n{len(self.sim.path)} cells · {self.sim.plan_ms:.2f} ms · {self.sim.expanded} expanded')
        self.card[2].config(text=f'v {self.sim.actual_v:.2f} cells/s · ω {self.sim.actual_omega:.2f} rad/s\nDWA {self.sim.target_v:.2f} · PID active\nEncoder Δ {self.sim.latest_encoder_distance_cells*CELL_M:.3f} m · gyro Δ {math.degrees(self.sim.latest_gyro_yaw_delta_rad):.2f}°')
        self.card[3].config(text=f'Map {self.sim.observed_fraction*100:.0f}% observed · IoU {self.sim.map_iou:.2f}\n{self.sim.collisions} collision stops · {self.sim.replans} replans')
        self.metrics.config(text=f'Pose RMSE {self.sim.localization_rmse*CELL_M:.2f} m  |  seed {self.sim.seed}  |  step {self.sim.tick_count}')

def main():
    root=tk.Tk(); Dashboard(root); root.mainloop()
if __name__=='__main__': main()

