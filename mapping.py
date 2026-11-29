"""Probabilistic local occupancy grid and sensor-ray integration."""
from __future__ import annotations
import math
from planning import GridMap

UNKNOWN, FREE, OCCUPIED = -1, 0, 1


def grid_ray(a,b):
    x0,y0=a; x1,y1=b; dx=abs(x1-x0); sx=1 if x0<x1 else -1; dy=-abs(y1-y0); sy=1 if y0<y1 else -1; err=dx+dy
    while True:
        yield x0,y0
        if (x0,y0)==(x1,y1): return
        e2=2*err
        if e2>=dy: err+=dy; x0+=sx
        if e2<=dx: err+=dx; y0+=sy


class OccupancyGrid:
    def __init__(self,width,height):
        self.width=width; self.height=height
        self.log_odds=[[0.0 for _ in range(width)] for _ in range(height)]
        self.last_seen=[[-1 for _ in range(width)] for _ in range(height)]
        self.version=0; self.changed=set(); self.scan_id=0

    def probability(self,c):
        x,y=c; l=self.log_odds[y][x]
        return 1.0/(1.0+math.exp(-l))

    def state(self,c):
        x,y=c; l=self.log_odds[y][x]
        if abs(l)<0.35: return UNKNOWN
        return OCCUPIED if l>0 else FREE

    def _update(self,c,delta):
        x,y=c
        if not(0<=x<self.width and 0<=y<self.height): return
        before_state=self.state(c); before_risk=self._risk(c)
        self.log_odds[y][x]=max(-4.0,min(4.0,self.log_odds[y][x]+delta)); self.last_seen[y][x]=self.scan_id
        if before_state!=self.state(c) or abs(before_risk-self._risk(c))>=0.035: self.changed.add(c)

    def _risk(self,c):
        p=self.probability(c)
        return max(0.0,1.0-abs(p-0.5)*2.0)*0.25

    def risk(self,c):
        """Return normalized occupancy uncertainty for a traversability cost."""
        return self._risk(c)

    def integrate_ray(self,origin,angle,distance_cells,max_cells,hit,confidence=1.0):
        end_distance=min(max_cells,max(0.0,distance_cells)); end=(round(origin[0]+math.cos(angle)*end_distance),round(origin[1]-math.sin(angle)*end_distance))
        cells=list(grid_ray((round(origin[0]),round(origin[1])),end))
        free_delta=-0.55*confidence; hit_delta=0.95*confidence
        for c in cells[1:-1] if hit else cells[1:]: self._update(c,free_delta)
        if hit and cells: self._update(cells[-1],hit_delta)

    def begin_scan(self): self.scan_id+=1; self.changed.clear()
    def end_scan(self):
        if self.changed: self.version+=1

    def to_planner_grid(self,unknown_penalty=1.15,terrain_layer=None):
        g=GridMap(self.width,self.height)
        terrain_layer=terrain_layer or {}
        lethal=[]
        for y in range(self.height):
            for x in range(self.width):
                c=(x,y); state=self.state(c); p=self.probability(c)
                if state==OCCUPIED: g.blocked.add(c); lethal.append(c)
                else:
                    value=float(terrain_layer.get(c,0.0))
                    if state==UNKNOWN: value+=unknown_penalty
                    if value: g.terrain[c]=value
                # Uncertain cells near the occupancy threshold carry a small risk cost.
                if state!=OCCUPIED: g.risk[c]=self._risk(c)
        # Conservative one-cell inflation approximates the circular chassis footprint.
        # Keep it as a traversal cost rather than declaring every nearby cell lethal.
        for ox,oy in lethal:
            for y in range(max(0,oy-2),min(self.height,oy+3)):
                for x in range(max(0,ox-2),min(self.width,ox+3)):
                    c=(x,y); d=math.hypot(x-ox,y-oy)
                    if c not in g.blocked and d<=1.5: g.risk[c]=max(g.risk.get(c,0.0),0.75/(d+0.35))
        return g

