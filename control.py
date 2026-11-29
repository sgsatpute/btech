"""Dynamic-window velocity selection and encoder-feedback wheel PID model."""
from __future__ import annotations
import math

class WheelPID:
    def __init__(self,kp=4.5,ki=0.8,kd=0.05,max_accel=3.0):
        self.kp=kp; self.ki=ki; self.kd=kd; self.max_accel=max_accel
        self.integral=0.0; self.last_error=0.0
    def update(self,target,measured,dt):
        error=target-measured; self.integral=max(-1.5,min(1.5,self.integral+error*dt))
        derivative=(error-self.last_error)/max(dt,1e-6); self.last_error=error
        return max(-self.max_accel,min(self.max_accel,self.kp*error+self.ki*self.integral+self.kd*derivative))

class DifferentialDrivePlant:
    def __init__(self,track_cells=1.45):
        self.track=track_cells; self.left=0.0; self.right=0.0
        self.pid_l=WheelPID(); self.pid_r=WheelPID(); self.max_wheel_speed=1.4
    def step(self,v_target,omega_target,dt,encoder_noise=lambda:0.0):
        vl_target=max(-self.max_wheel_speed,min(self.max_wheel_speed,v_target-omega_target*self.track/2))
        vr_target=max(-self.max_wheel_speed,min(self.max_wheel_speed,v_target+omega_target*self.track/2))
        lm=self.left+encoder_noise(); rm=self.right+encoder_noise()
        self.left=max(-self.max_wheel_speed,min(self.max_wheel_speed,self.left+self.pid_l.update(vl_target,lm,dt)*dt))
        self.right=max(-self.max_wheel_speed,min(self.max_wheel_speed,self.right+self.pid_r.update(vr_target,rm,dt)*dt))
        return (self.left+self.right)/2,(self.right-self.left)/self.track

class DWA:
    def __init__(self,dt=0.1,horizon=1.2,footprint_radius=0.48):
        self.dt=dt; self.horizon=horizon; self.radius=footprint_radius
    def choose(self,pose,goal,path,occupancy,world_bounds,current_v=0.0,current_omega=0.0,
               terrain_layer=None,alpha=1.0,beta=1.0):
        if len(path)<2: return 0.0,0.0,[]
        terrain_layer=terrain_layer or {}
        # Select a lookahead waypoint by distance along the current global plan.
        target=path[min(5,len(path)-1)]; best=None
        # Dynamic window: only velocities reachable within the next control period.
        vmin=max(0.0,current_v-2.0*self.dt); vmax=min(1.35,current_v+2.0*self.dt)
        omin=max(-1.6,current_omega-4.0*self.dt); omax=min(1.6,current_omega+4.0*self.dt)
        velocities=[vmin+(vmax-vmin)*i/4 for i in range(5)]
        omegas=[omin+(omax-omin)*i/4 for i in range(5)]
        for v in velocities:
            for omega in omegas:
                x,y,th=pose.x,pose.y,pose.yaw; rollout=[]; safe=True; clearance=20.0
                terrain_exposure=0.0; uncertainty_exposure=0.0; exposure_samples=0
                n=max(1,int(self.horizon/self.dt))
                for _ in range(n):
                    th+=omega*self.dt; x+=v*self.dt*math.cos(th); y-=v*self.dt*math.sin(th); rollout.append((x,y))
                    gx,gy=round(x),round(y)
                    if not(0<=gx<world_bounds[0] and 0<=gy<world_bounds[1]): safe=False; break
                    for yy in range(max(0,gy-1),min(world_bounds[1],gy+2)):
                        for xx in range(max(0,gx-1),min(world_bounds[0],gx+2)):
                            if occupancy.state((xx,yy))==1:
                                d=math.hypot(xx-x,yy-y); clearance=min(clearance,d)
                                if d<self.radius: safe=False
                            else:
                                # Average the local traversal costs over the
                                # predicted footprint. The same alpha/beta
                                # weights are used by the global planner.
                                terrain_exposure+=terrain_layer.get((xx,yy),0.0)
                                uncertainty_exposure+=occupancy.risk((xx,yy))
                                exposure_samples+=1
                    if not safe: break
                if not safe: continue
                distance=math.hypot(target[0]-x,target[1]-y)
                goal_distance=math.hypot(goal[0]-x,goal[1]-y)
                denom=max(1,exposure_samples)
                score=(2.0*distance+0.15*goal_distance-0.25*v
                       +0.45/(clearance+0.08)
                       +0.45*alpha*terrain_exposure/denom
                       +0.45*beta*uncertainty_exposure/denom
                       +0.08*abs(omega))
                if best is None or score<best[0]: best=(score,v,omega,rollout)
        return (0.0,0.0,[]) if best is None else (best[1],best[2],best[3])

