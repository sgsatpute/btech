"""Grid path planners used by the UGV project simulator.

The D* Lite implementation follows Koenig & Likhachev (2002). The
D*LHACA-inspired planner adds local terrain/risk terms to D* Lite's queue
keys, following the published paper's stated key equations. See README.md
for the modelling assumptions and limits of this educational prototype.
"""

from __future__ import annotations

from dataclasses import dataclass
from heapq import heappop, heappush
from itertools import count
from math import inf
from time import perf_counter
from typing import Iterable

Cell = tuple[int, int]


@dataclass
class PlanResult:
    name: str
    path: list[Cell]
    elapsed_ms: float
    expanded: int
    distance: float
    terrain_cost: float
    risk_cost: float
    message: str = ""


class GridMap:
    def __init__(self, width: int, height: int):
        self.width = width
        self.height = height
        self.blocked: set[Cell] = set()
        self.terrain: dict[Cell, float] = {}
        self.risk: dict[Cell, float] = {}
        self.confidence: dict[Cell, float] = {}

    def inside(self, cell: Cell) -> bool:
        x, y = cell
        return 0 <= x < self.width and 0 <= y < self.height

    def neighbors(self, cell: Cell) -> Iterable[Cell]:
        x, y = cell
        for nxt in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if self.inside(nxt) and nxt not in self.blocked:
                yield nxt

    def cell_cost(self, cell: Cell, alpha: float = 1.0, beta: float = 1.0) -> float:
        if cell in self.blocked:
            return inf
        return 1.0 + alpha * self.terrain.get(cell, 0.0) + beta * self.risk.get(cell, 0.0)

    def edge_cost(self, source: Cell, destination: Cell, alpha: float = 1.0, beta: float = 1.0) -> float:
        if destination in self.blocked or source in self.blocked:
            return inf
        # Symmetric cell-cost average makes cost changes local and keeps the
        # four-connected grid's Manhattan heuristic admissible (minimum step 1).
        return 1.0 + alpha * (self.terrain.get(source, 0.0) + self.terrain.get(destination, 0.0)) / 2.0 \
            + beta * (self.risk.get(source, 0.0) + self.risk.get(destination, 0.0)) / 2.0


def manhattan(a: Cell, b: Cell) -> float:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def _consistent(a: float, b: float) -> bool:
    if a == b:
        return True
    if a == inf or b == inf:
        return False
    return abs(a - b) <= 1e-10 * max(1.0, abs(a), abs(b))


def summarize(grid: GridMap, path: list[Cell], alpha: float, beta: float) -> tuple[float, float, float]:
    if not path:
        return inf, inf, inf
    distance = max(0, len(path) - 1)
    terrain = sum((grid.terrain.get(c, 0.0) for c in path[1:]))
    risk = sum((grid.risk.get(c, 0.0) for c in path[1:]))
    return float(distance), terrain, risk


def _result(name: str, grid: GridMap, path: list[Cell], start_time: float,
            expanded: int, alpha: float, beta: float, message: str = "") -> PlanResult:
    distance, terrain, risk = summarize(grid, path, alpha, beta)
    return PlanResult(name, path, (perf_counter() - start_time) * 1000.0,
                      expanded, distance, terrain, risk, message)


def dijkstra(grid: GridMap, start: Cell, goal: Cell, alpha: float = 1.0,
             beta: float = 1.0) -> PlanResult:
    t0 = perf_counter()
    if start in grid.blocked or goal in grid.blocked:
        return _result("Dijkstra", grid, [], t0, 0, alpha, beta, "Start or goal is blocked")
    dist: dict[Cell, float] = {start: 0.0}
    parent: dict[Cell, Cell] = {}
    heap: list[tuple[float, int, Cell]] = [(0.0, 0, start)]
    tie = count(1)
    expanded = 0
    while heap:
        cost, _, here = heappop(heap)
        if cost != dist.get(here, inf):
            continue
        expanded += 1
        if here == goal:
            break
        for nxt in grid.neighbors(here):
            alt = cost + grid.edge_cost(here, nxt, alpha, beta)
            if alt < dist.get(nxt, inf):
                dist[nxt] = alt
                parent[nxt] = here
                heappush(heap, (alt, next(tie), nxt))
    path = _reconstruct(parent, start, goal)
    return _result("Dijkstra", grid, path, t0, expanded, alpha, beta,
                   "" if path else "No route found")


def astar(grid: GridMap, start: Cell, goal: Cell, alpha: float = 1.0,
          beta: float = 1.0) -> PlanResult:
    t0 = perf_counter()
    if start in grid.blocked or goal in grid.blocked:
        return _result("A*", grid, [], t0, 0, alpha, beta, "Start or goal is blocked")
    g: dict[Cell, float] = {start: 0.0}
    parent: dict[Cell, Cell] = {}
    heap: list[tuple[float, int, float, Cell]] = [(manhattan(start, goal), 0, 0.0, start)]
    tie = count(1)
    expanded = 0
    while heap:
        _, _, queued_g, here = heappop(heap)
        if queued_g != g.get(here, inf):
            continue
        expanded += 1
        if here == goal:
            break
        for nxt in grid.neighbors(here):
            candidate = queued_g + grid.edge_cost(here, nxt, alpha, beta)
            if candidate < g.get(nxt, inf):
                g[nxt] = candidate
                parent[nxt] = here
                heappush(heap, (candidate + manhattan(nxt, goal), next(tie), candidate, nxt))
    path = _reconstruct(parent, start, goal)
    return _result("A*", grid, path, t0, expanded, alpha, beta,
                   "" if path else "No route found")


def _reconstruct(parent: dict[Cell, Cell], start: Cell, goal: Cell) -> list[Cell]:
    if start == goal:
        return [start]
    if goal not in parent:
        return []
    path = [goal]
    while path[-1] != start:
        prev = parent.get(path[-1])
        if prev is None:
            return []
        path.append(prev)
    path.reverse()
    return path


class DStarLite:
    """Incremental D* Lite for a four-connected, changing grid map."""

    def __init__(self, grid: GridMap, start: Cell, goal: Cell,
                 alpha: float = 1.0, beta: float = 1.0,
                 dlhaca_key_bias: bool = False):
        self.grid = grid
        self.start = start
        self.last_start = start
        self.goal = goal
        self.alpha = alpha
        self.beta = beta
        self.dlhaca_key_bias = dlhaca_key_bias
        self.km = 0.0
        self.g = {(x, y): inf for y in range(grid.height) for x in range(grid.width)}
        self.rhs = dict(self.g)
        self.heap: list[tuple[float, float, int, Cell, int]] = []
        self.versions: dict[Cell, int] = {}
        self.ties = count()
        self.expanded = 0
        self.rhs[self.goal] = 0.0
        self._enqueue(self.goal)

    def _heuristic(self, a: Cell, b: Cell) -> float:
        return manhattan(a, b)

    def _key(self, cell: Cell) -> tuple[float, float]:
        base = min(self.g[cell], self.rhs[cell])
        bias = 0.0
        if self.dlhaca_key_bias:
            # Paper-inspired additions to k1/k2: local terrain and dynamic risk.
            bias = self.alpha * self.grid.terrain.get(cell, 0.0) + self.beta * self.grid.risk.get(cell, 0.0)
        return base + self._heuristic(self.start, cell) + self.km + bias, base + bias

    def _enqueue(self, cell: Cell) -> None:
        version = self.versions.get(cell, 0) + 1
        self.versions[cell] = version
        if not _consistent(self.g[cell], self.rhs[cell]):
            k1, k2 = self._key(cell)
            heappush(self.heap, (k1, k2, next(self.ties), cell, version))

    def _top(self) -> tuple[float, float]:
        while self.heap:
            k1, k2, _, cell, version = self.heap[0]
            if version != self.versions.get(cell) or _consistent(self.g[cell], self.rhs[cell]):
                heappop(self.heap)
                continue
            return k1, k2
        return inf, inf

    def _update_vertex(self, cell: Cell) -> None:
        if cell != self.goal:
            best = inf
            for nxt in self.grid.neighbors(cell):
                best = min(best, self.grid.edge_cost(cell, nxt, self.alpha, self.beta) + self.g[nxt])
            self.rhs[cell] = best
        self.versions[cell] = self.versions.get(cell, 0) + 1
        if not _consistent(self.g[cell], self.rhs[cell]):
            k1, k2 = self._key(cell)
            heappush(self.heap, (k1, k2, next(self.ties), cell, self.versions[cell]))

    def compute(self) -> None:
        self.expanded = 0
        while self._top() < self._key(self.start) or not _consistent(self.rhs[self.start], self.g[self.start]):
            if not self.heap:
                break
            old1, old2, _, cell, version = heappop(self.heap)
            if version != self.versions.get(cell) or _consistent(self.g[cell], self.rhs[cell]):
                continue
            new_key = self._key(cell)
            if (old1, old2) < new_key:
                self._enqueue(cell)
            elif self.g[cell] > self.rhs[cell] and not _consistent(self.g[cell], self.rhs[cell]):
                self.g[cell] = self.rhs[cell]
                self.expanded += 1
                for pred in self.grid.neighbors(cell):
                    self._update_vertex(pred)
            else:
                self.g[cell] = inf
                self._update_vertex(cell)
                for pred in self.grid.neighbors(cell):
                    self._update_vertex(pred)

    def move_start(self, new_start: Cell) -> None:
        self.km += self._heuristic(self.last_start, new_start)
        self.last_start = new_start
        self.start = new_start

    def update_changed_cells(self, changed: Iterable[Cell]) -> None:
        touched: set[Cell] = set()
        for cell in changed:
            if self.grid.inside(cell):
                touched.add(cell)
                touched.update(self.grid.neighbors(cell))
        for cell in touched:
            self._update_vertex(cell)

    def extract_path(self) -> list[Cell]:
        if self.g[self.start] == inf:
            return []
        path = [self.start]
        seen = {self.start}
        here = self.start
        for _ in range(self.grid.width * self.grid.height):
            if here == self.goal:
                return path
            options = [(self.grid.edge_cost(here, nxt, self.alpha, self.beta) + self.g[nxt], nxt)
                       for nxt in self.grid.neighbors(here)]
            if not options:
                return []
            value, nxt = min(options)
            if value == inf or nxt in seen:
                return []
            path.append(nxt)
            seen.add(nxt)
            here = nxt
        return []


def dstar_plan(grid: GridMap, start: Cell, goal: Cell, alpha: float = 1.0,
               beta: float = 1.0, dlhaca: bool = False) -> tuple[PlanResult, DStarLite]:
    t0 = perf_counter()
    name = "D*LHACA-inspired" if dlhaca else "D* Lite"
    planner = DStarLite(grid, start, goal, alpha, beta, dlhaca_key_bias=dlhaca)
    planner.compute()
    path = planner.extract_path()
    result = _result(name, grid, path, t0, planner.expanded, alpha, beta,
                     "" if path else "No route found")
    return result, planner


def compare_planners(grid: GridMap, start: Cell, goal: Cell,
                     alpha: float = 1.0, beta: float = 1.0) -> list[PlanResult]:
    results = [dijkstra(grid, start, goal, alpha, beta),
               astar(grid, start, goal, alpha, beta)]
    for is_dlhaca in (False, True):
        result, _ = dstar_plan(grid, start, goal, alpha, beta, is_dlhaca)
        results.append(result)
    return results
