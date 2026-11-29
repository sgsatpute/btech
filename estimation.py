"""Small 2-D pose EKF used by the synthetic navigation simulator."""
from __future__ import annotations
import math


class PoseEKF:
    """State [x, y, yaw] in grid cells/radians; sequential GNSS x/y updates."""
    def __init__(self, x: float, y: float, yaw: float = 0.0):
        self.x=x; self.y=y; self.yaw=yaw
        self.P=[[0.25,0.0,0.0],[0.0,0.25,0.0],[0.0,0.0,0.08]]

    def predict(self, distance: float, yaw_delta: float,
                distance_variance: float=0.006, yaw_variance: float=0.002):
        mid=self.yaw+yaw_delta*0.5
        self.x+=distance*math.cos(mid); self.y-=distance*math.sin(mid); self.yaw=(self.yaw+yaw_delta+math.pi)%(2*math.pi)-math.pi
        F=[[1.0,0.0,-distance*math.sin(mid)],[0.0,1.0,-distance*math.cos(mid)],[0.0,0.0,1.0]]
        FP=[[sum(F[i][k]*self.P[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
        self.P=[[sum(FP[i][k]*F[j][k] for k in range(3)) for j in range(3)] for i in range(3)]
        self.P[0][0]+=distance_variance; self.P[1][1]+=distance_variance; self.P[2][2]+=yaw_variance

    def update_gnss(self, x: float, y: float, variance: float):
        self._update_axis(0,x,variance); self._update_axis(1,y,variance)

    def _update_axis(self, axis: int, measurement: float, variance: float):
        s=max(1e-8,self.P[axis][axis]+variance)
        K=[self.P[i][axis]/s for i in range(3)]
        residual=measurement-(self.x if axis==0 else self.y)
        self.x+=K[0]*residual; self.y+=K[1]*residual; self.yaw=(self.yaw+K[2]*residual+math.pi)%(2*math.pi)-math.pi
        old=[row[:] for row in self.P]
        for i in range(3):
            for j in range(3): self.P[i][j]=old[i][j]-K[i]*old[axis][j]
        for i in range(3):
            for j in range(i): self.P[i][j]=self.P[j][i]=(self.P[i][j]+self.P[j][i])*0.5

    @property
    def position_sigma(self): return math.sqrt(max(0.0,self.P[0][0]+self.P[1][1]))

