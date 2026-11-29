"""Deterministic, sensor-driven UGV simulation core; independent of Tkinter."""
from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime
import json, math, random, time
from pathlib import Path

from planning import GridMap, PlanResult, astar, dijkstra, dstar_plan, summarize
from estimation import PoseEKF
from mapping import OccupancyGrid, UNKNOWN, OCCUPIED
from sensors import SensorSuite
from control import DWA, DifferentialDrivePlant

WIDTH,HEIGHT,CELL_M=32,24,0.25
SCENARIOS=('Obstacle course','Narrow passage','Dynamic crossing','Cluttered field','Rough terrain (simulated prior)')

@dataclass
class Pose:
    x:float; y:float; yaw:float=0.0

class TruthWorld:
    def __init__(self,scenario='Obstacle course',seed=1):
        self.scenario=scenario; self.seed=seed; self.rng=random.Random(seed); self.tick=0; self.dynamic=None; self.static=set(); self.terrain={}
        if scenario=='Narrow passage':
            self.static.update((14,y) for y in range(2,22) if y not in (10,11,12))
            self.static.update((x,16) for x in range(15,30) if x not in (21,22,23))
        elif scenario=='Dynamic crossing':
            self.static.update((11,y) for y in range(1,19) if y not in (7,8,9))
            self.static.update((21,y) for y in range(5,23) if y not in (14,15,16))
            self.dynamic=(17,7)
        elif scenario=='Cluttered field':
            self.static.update({(7,5),(8,5),(9,5),(8,6),(16,4),(17,4),(22,8),(23,8),(24,8),(5,14),(6,14),(17,17),(18,17),(25,18),(26,18)})
        elif scenario=='Rough terrain (simulated prior)':
            self.static.update((12,y) for y in range(2,20) if y not in range(8,12))
            for y in range(4,10):
                for x in range(16,22): self.terrain[(x,y)]=0.7
            for y in range(15,21):
                for x in range(5,11): self.terrain[(x,y)]=0.45
            for y in range(11,16):
                for x in range(23,28): self.terrain[(x,y)]=0.9
        else:
            self.static.update((12,y) for y in range(2,20) if y not in range(8,12))
            self.static.update((x,15) for x in range(17,29) if x not in range(22,26))
            self.static.update({(7,6),(8,6),(20,5),(21,5),(26,18),(5,18),(16,9)})
            self.dynamic=(18,6)
    def advance(self):
        self.tick+=1
        if self.scenario in ('Dynamic crossing','Obstacle course'):
            track=range(16,23) if self.scenario=='Dynamic crossing' else range(18,24)
            seq=list(track); self.dynamic=(seq[(self.tick//8)%len(seq)],6 if self.scenario=='Obstacle course' else 10)
    def occupied(self,cell):
        x,y=cell
        return not(0<=x<WIDTH and 0<=y<HEIGHT) or cell in self.static or cell==self.dynamic

class NavigationSimulation:
    def __init__(self,scenario='Obstacle course',seed=1,sensor_config=None):
        self.scenario=scenario; self.seed=seed; self.rng=random.Random(seed+101)
        self.start=(2,2); self.goal=(29,21) if scenario!='Narrow passage' else (29,20)
        self.truth=Pose(float(self.start[0]),float(self.start[1]),0.0)
        self.filter=PoseEKF(self.start[0],self.start[1],0.0); self.world=TruthWorld(scenario,seed)
        if sensor_config is None:
            cfg=Path(__file__).resolve().parent/'configs'/'sensors_default.json'
            sensor_config=json.loads(cfg.read_text(encoding='utf-8')) if cfg.exists() else {}
        self.occupancy=OccupancyGrid(WIDTH,HEIGHT); self.sensors=SensorSuite(seed+5,**sensor_config); self.dwa=DWA(); self.plant=DifferentialDrivePlant()
        self.gnss_mode='Nominal GPS'; self.planner_name='D* Lite'; self.alpha=1.0; self.beta=1.0; self.path=[]; self.rollout=[]
        self.target_v=0.0; self.target_omega=0.0; self.actual_v=0.0; self.actual_omega=0.0
        self.tick_count=0; self.collisions=0; self.replans=0; self.localization_sq_error=0.0; self.pose_samples=0
        self.travelled_cells=0.0; self.minimum_clearance=float('inf')
        self.plan_ms=0.0; self.expanded=0; self.last_plan='Not planned'; self.log=[]
        self.latest_rays=[]; self.latest_sonars=[]
        self.latest_encoder_distance_cells=0.0; self.latest_gyro_yaw_delta_rad=0.0
        self.latest_gnss=None
        self._dstar=None; self._dstar_grid=None; self._dstar_mode=None
        self.scan(); self.plan(); self._last_plan_start=self._start()

    def scan(self):
        rays,sonars=self.sensors.scan(self.truth,self.world); self.latest_rays=rays; self.latest_sonars=sonars; self.occupancy.begin_scan()
        origin=(self.filter.x,self.filter.y)
        for ret in rays:
            if ret.valid: self.occupancy.integrate_ray(origin,self.filter.yaw+ret.angle_offset,ret.range_cells,self.sensors.max_range,ret.hit,0.70)
        for ret in sonars:
            if ret.valid: self.occupancy.integrate_ray(origin,self.filter.yaw+ret.angle_offset,ret.range_cells,6.0,ret.hit,0.85)
        self.occupancy.end_scan()
        return rays,sonars

    def _start(self): return max(0,min(WIDTH-1,round(self.filter.x))),max(0,min(HEIGHT-1,round(self.filter.y)))

    def plan(self):
        grid=self.occupancy.to_planner_grid(terrain_layer=self.world.terrain); start=self._start(); goal=self.goal; t0=time.perf_counter()
        if self.planner_name=='Dijkstra':
            result=dijkstra(grid,start,goal,self.alpha,self.beta); self._dstar=None; self._dstar_grid=None; self._dstar_mode=None
        elif self.planner_name=='A*':
            result=astar(grid,start,goal,self.alpha,self.beta); self._dstar=None; self._dstar_grid=None; self._dstar_mode=None
        else:
            dlhaca=self.planner_name=='D*LHACA-inspired'
            plan_key=f'{self.planner_name}|{self.alpha:.3f}|{self.beta:.3f}'
            if self._dstar is None or self._dstar_mode!=plan_key:
                result,self._dstar=dstar_plan(grid,start,goal,self.alpha,self.beta,dlhaca); self._dstar_grid=grid; self._dstar_mode=plan_key
            else:
                changed=set()
                old=self._dstar_grid; new=grid
                for y in range(HEIGHT):
                    for x in range(WIDTH):
                        c=(x,y)
                        was=c in old.blocked; now=c in new.blocked
                        if was!=now: changed.add(c)
                        if old.terrain.get(c,0.0)!=new.terrain.get(c,0.0) or old.risk.get(c,0.0)!=new.risk.get(c,0.0): changed.add(c)
                old.blocked=set(new.blocked); old.terrain=dict(new.terrain); old.risk=dict(new.risk)
                self._dstar.move_start(start)
                if changed: self._dstar.update_changed_cells(changed)
                self._dstar.compute(); path=self._dstar.extract_path(); dist,terr,risk=summarize(old,path,self.alpha,self.beta)
                result=PlanResult(self.planner_name,path,(time.perf_counter()-t0)*1000,self._dstar.expanded,dist,terr,risk,'' if path else 'No route found')
        self.path=result.path; self.plan_ms=result.elapsed_ms; self.expanded=result.expanded; self.last_plan='Route ready' if self.path else 'No route found'
        self.replans+=1
        return result

    def _truth_collision(self,x,y):
        # Circular footprint in cell units.
        radius=0.48
        for yy in range(round(y-radius),round(y+radius)+1):
            for xx in range(round(x-radius),round(x+radius)+1):
                if math.hypot(xx-x,yy-y)<=radius and self.world.occupied((xx,yy)): return True
        return False

    def step(self):
        self.world.advance(); self.tick_count+=1
        # Sense the newly advanced world before choosing this interval's
        # control. Previously the dynamic obstacle moved first, while DWA
        # used the previous interval's map; that made obstacle avoidance one
        # full simulation step stale.
        old_version=self.occupancy.version
        self.scan()
        current_start=self._start()
        if (self.occupancy.version!=old_version
                or current_start!=getattr(self,'_last_plan_start',None)
                or not self.path):
            self.plan()
        self._last_plan_start=current_start
        self.target_v,self.target_omega,self.rollout=self.dwa.choose(
            self.filter,self.goal,self.path,self.occupancy,(WIDTH,HEIGHT),
            self.actual_v,self.actual_omega,terrain_layer=self.world.terrain,
            alpha=self.alpha,beta=self.beta)
        old_x,old_y,old_yaw=self.truth.x,self.truth.y,self.truth.yaw
        self.actual_v,self.actual_omega=self.plant.step(self.target_v,self.target_omega,self.dwa.dt,lambda:self.rng.gauss(0,0.015))
        dt=self.dwa.dt; mid=self.truth.yaw+self.actual_omega*dt*0.5
        nx=self.truth.x+self.actual_v*dt*math.cos(mid); ny=self.truth.y-self.actual_v*dt*math.sin(mid); nyaw=(self.truth.yaw+self.actual_omega*dt+math.pi)%(2*math.pi)-math.pi
        if self._truth_collision(nx,ny):
            self.collisions+=1; self.plant.left=0.0; self.plant.right=0.0; self.actual_v=0.0; self.actual_omega=0.0
        else: self.truth.x,self.truth.y,self.truth.yaw=nx,ny,nyaw
        self.travelled_cells+=math.hypot(self.truth.x-old_x,self.truth.y-old_y)
        obstacles=self.world.static|({self.world.dynamic} if self.world.dynamic else set())
        if obstacles:
            d=min(math.hypot(self.truth.x-ox,self.truth.y-oy) for ox,oy in obstacles)-0.48
            self.minimum_clearance=min(self.minimum_clearance,max(0.0,d))
        true_ds=math.hypot(self.truth.x-old_x,self.truth.y-old_y); true_dyaw=(self.truth.yaw-old_yaw+math.pi)%(2*math.pi)-math.pi
        ds,dyaw=self.sensors.odometry_imu(true_ds,true_dyaw)
        self.latest_encoder_distance_cells=ds
        self.latest_gyro_yaw_delta_rad=dyaw
        self.filter.predict(ds,dyaw)
        gps=self.sensors.gnss(self.truth,self.gnss_mode,self.tick_count)
        self.latest_gnss=gps
        if gps: self.filter.update_gnss(*gps)
        ex=self.filter.x-self.truth.x; ey=self.filter.y-self.truth.y; self.localization_sq_error+=ex*ex+ey*ey; self.pose_samples+=1
        # The next interval begins with a fresh scan, so the controller always
        # reacts to the latest environment before it moves again.
        row={
            'timestamp':datetime.now().isoformat(timespec='milliseconds'),
            'tick':self.tick_count,'simulation_time_s':self.tick_count*self.dwa.dt,
            'truth_x_cell':self.truth.x,'truth_y_cell':self.truth.y,
            'estimate_x_cell':self.filter.x,'estimate_y_cell':self.filter.y,
            'position_sigma_cells':self.filter.position_sigma,
            'encoder_distance_m':ds*CELL_M,
            'imu_yaw_delta_rad':dyaw,
            'gnss_fix_valid':int(gps is not None),
            'gnss_x_cell':gps[0] if gps else '',
            'gnss_y_cell':gps[1] if gps else '',
            'gnss_sigma_m':math.sqrt(gps[2])*CELL_M if gps else '',
            'speed_cells_s':self.actual_v,'yaw_rate_rad_s':self.actual_omega,
            'gnss_mode':self.gnss_mode,'planner':self.planner_name,
            'route_cells':len(self.path),'planning_time_ms':self.plan_ms,
            'expanded_nodes':self.expanded,'collision_count':self.collisions,
            'observed_map_fraction':self.observed_fraction,'observed_map_iou':self.map_iou,
        }
        for row_idx in range(8):
            for col_idx in range(8):
                key=f'tof_r{row_idx}_c{col_idx}'
                valid=self.sensors.last_tof_valid[row_idx][col_idx]
                row[f'{key}_range_m']=self.sensors.last_tof[row_idx][col_idx]*CELL_M if valid else ''
                row[f'{key}_valid']=int(valid)
        for idx,label in enumerate(('left','front','right')):
            valid=self.sensors.last_sonar_valid[idx]
            row[f'sonar_{label}_range_m']=self.sensors.last_sonar[idx]*CELL_M if valid else ''
            row[f'sonar_{label}_valid']=int(valid)
        self.log.append(row)
        return self.tick_count>=10*60 or math.hypot(self.truth.x-self.goal[0],self.truth.y-self.goal[1])<0.65

    @property
    def localization_rmse(self): return math.sqrt(self.localization_sq_error/max(1,self.pose_samples))
    @property
    def observed_fraction(self):
        seen=sum(1 for y in range(HEIGHT) for x in range(WIDTH) if self.occupancy.state((x,y))!=UNKNOWN)
        return seen/(WIDTH*HEIGHT)
    @property
    def map_iou(self):
        tp=fp=fn=0
        for y in range(HEIGHT):
            for x in range(WIDTH):
                if self.occupancy.last_seen[y][x]<0: continue
                pred=self.occupancy.state((x,y))==OCCUPIED; truth=self.world.occupied((x,y))
                tp+=pred and truth; fp+=pred and not truth; fn+=not pred and truth
        return tp/max(1,tp+fp+fn)

