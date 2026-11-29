"""Configurable synthetic onboard range, IMU, encoder and GNSS sensors."""
from __future__ import annotations
from dataclasses import dataclass
import math, random

@dataclass
class RangeReturn:
    angle_offset: float
    range_cells: float
    hit: bool
    valid: bool

class SensorSuite:
    def __init__(self,seed=7,tof_sigma=0.10,sonar_sigma=0.14,dropout=0.02,imu_yaw_bias=0.0015):
        self.rng=random.Random(seed); self.tof_sigma=tof_sigma; self.sonar_sigma=sonar_sigma; self.dropout=dropout
        self.max_range=7.0; self.last_tof=[[0.0]*8 for _ in range(8)]
        self.last_tof_valid=[[False]*8 for _ in range(8)]
        self.last_sonar=[0.0]*3; self.last_sonar_valid=[False]*3
        self.imu_bias=imu_yaw_bias

    def _cast(self,truth,world,offset,max_range,sigma):
        angle=truth.yaw+offset; distance=max_range; hit=False
        step=0.12; d=0.25
        while d<=max_range:
            p=(truth.x+math.cos(angle)*d,truth.y-math.sin(angle)*d)
            if world.occupied((round(p[0]),round(p[1]))): distance=d; hit=True; break
            d+=step
        if self.rng.random()<self.dropout: return RangeReturn(offset,max_range,False,False)
        measured=max(0.0,min(max_range,distance+self.rng.gauss(0,sigma)))
        return RangeReturn(offset,measured,hit,True)

    def scan(self,truth,world):
        self.last_tof=[[0.0]*8 for _ in range(8)]
        self.last_tof_valid=[[False]*8 for _ in range(8)]; rays=[]
        # Top-down 2-D abstraction: 8 horizontal zones repeated across 8 rows.
        for row in range(8):
            for col in range(8):
                offset=math.radians(-32.0+col*(64.0/7.0))
                ret=self._cast(truth,world,offset,self.max_range,self.tof_sigma*(1+0.06*row))
                rays.append(ret); self.last_tof[row][col]=ret.range_cells if ret.valid else 0.0
                self.last_tof_valid[row][col]=ret.valid
        sonar=[]; self.last_sonar_valid=[False]*3
        for offset in (-math.pi/3,0.0,math.pi/3):
            ret=self._cast(truth,world,offset,6.0,self.sonar_sigma)
            sonar.append(ret); index=len(sonar)-1
            self.last_sonar[index]=ret.range_cells if ret.valid else 0.0
            self.last_sonar_valid[index]=ret.valid
        return rays,sonar

    def odometry_imu(self,true_distance,true_yaw_delta):
        ds=true_distance+self.rng.gauss(0,0.025+abs(true_distance)*0.025)
        dyaw=true_yaw_delta+self.imu_bias+self.rng.gauss(0,0.006)
        return ds,dyaw

    def gnss(self,truth,mode,tick):
        if tick%8!=0 or mode=='GPS outage': return None
        sigma={'Nominal GPS':0.45,'Degraded GPS':2.2}.get(mode,0.45)
        if mode=='Degraded GPS' and self.rng.random()<0.25: return None
        return (truth.x+self.rng.gauss(0,sigma),truth.y+self.rng.gauss(0,sigma),sigma*sigma)

