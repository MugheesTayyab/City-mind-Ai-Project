"""
city_graph.py – The single shared source of truth for CityMind.

All modules import THIS graph object and never maintain private copies.
Changes propagate immediately through the observer callbacks.
"""

from collections import defaultdict, deque
from citymind.constants import (
    GRID_ROWS, GRID_COLS, EMPTY, RESIDENTIAL,
    STANDARD_ROAD_COST, RESIDENTIAL_ROAD_COST, RISK_MULTIPLIERS,
)


class Node:
    __slots__ = ('id', 'row', 'col', 'location_type',
                 'population_density', 'risk_index', 'accessible', 'crime_risk')

    # runs dis part
    def __init__(self, node_id: int, row: int, col: int):
        self.id               = node_id
        self.row              = row
        self.col              = col
        self.location_type    = EMPTY
        self.population_density = 0
        self.risk_index       = 0.0   # 0-2, updated by ML
        self.accessible       = True
        self.crime_risk       = 'Low'  # 'High' | 'Medium' | 'Low'

    @property
    # sim steps forward
    def risk_multiplier(self) -> float:
        return RISK_MULTIPLIERS[self.crime_risk]

    # sim steps forward
    def __repr__(self):
        return f"Node({self.id} [{self.row},{self.col}] {self.location_type})"


class Edge:
    __slots__ = ('u', 'v', 'base_cost', 'blocked')

    # chcks the rules
    def __init__(self, u: int, v: int, base_cost: float = STANDARD_ROAD_COST):
        self.u         = u
        self.v         = v
        self.base_cost = base_cost
        self.blocked   = False

    # upddates the stte
    def effective_cost(self, graph: 'CityGraph') -> float:
        """Real travel cost accounting for blockage and crime-risk multiplier."""
        if self.blocked:
            return float('inf')
        if not graph.nodes[self.u].accessible or not graph.nodes[self.v].accessible:
            return float('inf')
        mult = max(graph.nodes[self.u].risk_multiplier,
                   graph.nodes[self.v].risk_multiplier)
        return self.base_cost * mult

    # calcs the fitness stuff
    def other(self, node_id: int) -> int:
        return self.v if node_id == self.u else self.u

    # mutates da genes
    def key(self):
        return frozenset((self.u, self.v))

    # evols the populaton
    def __repr__(self):
        return f"Edge({self.u}<->{self.v} cost={self.base_cost} blocked={self.blocked})"


class CityGraph:
    """
    Grid-based city graph (12×12 = 144 nodes).
    Nodes hold metadata; edges are roads with travel costs.
    All modules share ONE instance – never copy, always mutate in place.
    """

    # get hueristic val
    def __init__(self, rows: int = GRID_ROWS, cols: int = GRID_COLS):
        self.rows = rows
        self.cols = cols

        self.nodes: dict[int, Node]              = {}
        self.edges: dict[frozenset, Edge]        = {}
        self.adjacency: dict[int, list[Edge]]    = defaultdict(list)

        self._observers: list = []

        # Initialise every grid cell as an empty node
        for r in range(rows):
            for c in range(cols):
                nid = r * cols + c
                self.nodes[nid] = Node(nid, r, c)

        # Filled by Challenge 1 / 2
        self.primary_hospital_id: int | None = None
        self.ambulance_depot_ids: list[int]  = []
        self.ambulance_positions: list[int]  = []   # updated by SA
        self.police_positions:    list[int]  = []   # updated by ML (Challenge 5)

    # coordinate helpers

    # crososver logic
    def nid(self, row: int, col: int) -> int | None:
        """Return node id for (row, col), or None if out of bounds."""
        if 0 <= row < self.rows and 0 <= col < self.cols:
            return row * self.cols + col
        return None

    # astar main loop
    def grid_neighbours(self, node_id: int, eight: bool = False) -> list[int]:
        """Grid neighbours. 4-connected by default; 8-connected if eight=True."""
        n = self.nodes[node_id]
        ids = []
        dirs = ((-1, 0), (1, 0), (0, -1), (0, 1))
        if eight:
            dirs = ((-1, -1), (-1, 0), (-1, 1),
                    (0, -1),           (0, 1),
                    (1, -1),  (1, 0),  (1, 1))
        for dr, dc in dirs:
            nid = self.nid(n.row + dr, n.col + dc)
            if nid is not None:
                ids.append(nid)
        return ids

    # drws the ui to screen
    def manhattan(self, a: int, b: int) -> int:
        na, nb = self.nodes[a], self.nodes[b]
        return abs(na.row - nb.row) + abs(na.col - nb.col)

    # edge management

    # initlizes everything
    def add_edge(self, u: int, v: int, cost: float | None = None):
        key = frozenset((u, v))
        if key in self.edges:
            return
        if cost is None:
            tu = self.nodes[u].location_type
            tv = self.nodes[v].location_type
            cost = RESIDENTIAL_ROAD_COST if (tu == RESIDENTIAL or tv == RESIDENTIAL) \
                   else STANDARD_ROAD_COST
        e = Edge(u, v, cost)
        self.edges[key] = e
        self.adjacency[u].append(e)
        self.adjacency[v].append(e)
        self._notify('edge_added', e)

    # evols the populaton
    def remove_edge(self, u: int, v: int):
        key = frozenset((u, v))
        if key not in self.edges:
            return
        e = self.edges.pop(key)
        self.adjacency[u] = [x for x in self.adjacency[u] if x is not e]
        self.adjacency[v] = [x for x in self.adjacency[v] if x is not e]
        self._notify('edge_removed', e)

    # crososver logic
    def clear_edges(self):
        for e in list(self.edges.values()):
            self.adjacency[e.u] = [x for x in self.adjacency[e.u] if x is not e]
            self.adjacency[e.v] = [x for x in self.adjacency[e.v] if x is not e]
        self.edges.clear()

    # loads the svved data
    def block_road(self, u: int, v: int):
        key = frozenset((u, v))
        if key in self.edges:
            self.edges[key].blocked = True
            self._notify('road_blocked', self.edges[key])

    # picks best ones
    def unblock_road(self, u: int, v: int):
        key = frozenset((u, v))
        if key in self.edges:
            self.edges[key].blocked = False
            self._notify('road_unblocked', self.edges[key])

    # node management

    # handls inputs
    def set_type(self, node_id: int, loc_type: str, pop: int | None = None):
        n = self.nodes[node_id]
        n.location_type = loc_type
        if pop is not None:
            n.population_density = pop
        # Recompute adjacent edge costs
        for e in self.adjacency[node_id]:
            tu = self.nodes[e.u].location_type
            tv = self.nodes[e.v].location_type
            e.base_cost = RESIDENTIAL_ROAD_COST \
                          if (tu == RESIDENTIAL or tv == RESIDENTIAL) \
                          else STANDARD_ROAD_COST
        self._notify('node_updated', n)

    # evols the populaton
    def set_crime_risk(self, node_id: int, risk: str):
        """'High', 'Medium', or 'Low' – propagates to all consumers immediately."""
        n = self.nodes[node_id]
        n.crime_risk  = risk
        n.risk_index  = {'High': 2.0, 'Medium': 1.0, 'Low': 0.0}[risk]
        self._notify('risk_updated', n)

    # loads the svved data
    def nodes_of_type(self, loc_type: str) -> list[Node]:
        return [n for n in self.nodes.values() if n.location_type == loc_type]

    # graph queries

    # loads the svved data
    def road_neighbours(self, node_id: int, skip_blocked: bool = True) -> list[tuple[int, float]]:
        """Neighbours reachable via built roads as (neighbour_id, effective_cost)."""
        result = []
        for e in self.adjacency[node_id]:
            if skip_blocked and e.blocked:
                continue
            cost = e.effective_cost(self)
            if cost < float('inf'):
                result.append((e.other(node_id), cost))
        return result

    # drws the ui to screen
    def bfs_hops(self, start: int, end: int, use_grid: bool = False) -> int:
        """Hop-count BFS. use_grid=True ignores road existence (for CSP)."""
        if start == end:
            return 0
        visited = {start}
        q = deque([(start, 0)])
        while q:
            node, d = q.popleft()
            nbrs = self.grid_neighbours(node) if use_grid \
                   else [e.other(node) for e in self.adjacency[node] if not e.blocked]
            for nb in nbrs:
                if nb == end:
                    return d + 1
                if nb not in visited:
                    visited.add(nb)
                    q.append((nb, d + 1))
        return 999

    # calcs the fitness stuff
    def bfs_distances_from(self, start: int, use_grid: bool = False) -> dict[int, int]:
        dist = {start: 0}
        q = deque([start])
        while q:
            node = q.popleft()
            nbrs = self.grid_neighbours(node) if use_grid \
                   else [e.other(node) for e in self.adjacency[node] if not e.blocked]
            for nb in nbrs:
                if nb not in dist:
                    dist[nb] = dist[node] + 1
                    q.append(nb)
        return dist

    # get hueristic val
    def is_connected(self) -> bool:
        """True iff all nodes reachable via unblocked roads."""
        if not self.edges:
            return False
        start = next(iter(self.nodes))
        return len(self.bfs_distances_from(start)) == len(self.nodes)

    # finds shortst path
    def all_potential_edges(self) -> list[tuple[int, int]]:
        """Every possible horizontal/vertical adjacent pair in the grid."""
        out = []
        for r in range(self.rows):
            for c in range(self.cols):
                nid = self.nid(r, c)
                right = self.nid(r, c + 1)
                down  = self.nid(r + 1, c)
                if right is not None:
                    out.append((nid, right))
                if down is not None:
                    out.append((nid, down))
        return out

    # get hueristic val
    def edge_independent_paths(self, src: int, dst: int) -> int:
        """
        Count edge-disjoint paths from src to dst using Ford-Fulkerson max-flow.
        Used by GA to verify the 2-path redundancy constraint.
        """
        from collections import defaultdict
        cap: dict[int, dict[int, int]] = defaultdict(lambda: defaultdict(int))
        for e in self.edges.values():
            if not e.blocked:
                cap[e.u][e.v] += 1
                cap[e.v][e.u] += 1

        flow = 0
        while True:
            parent: dict[int, int] = {}
            visited = {src}
            q = deque([src])
            found = False
            while q and not found:
                u = q.popleft()
                for v, c in cap[u].items():
                    if v not in visited and c > 0:
                        visited.add(v)
                        parent[v] = u
                        if v == dst:
                            found = True
                            break
                        q.append(v)
            if not found:
                break
            # trace path and update residuals
            path_flow = float('inf')
            v = dst
            while v != src:
                u = parent[v]
                path_flow = min(path_flow, cap[u][v])
                v = u
            v = dst
            while v != src:
                u = parent[v]
                cap[u][v] -= path_flow
                cap[v][u] += path_flow
                v = u
            flow += path_flow
        return flow

    # observer pattern

    # handls inputs
    def register_observer(self, cb):
        self._observers.append(cb)

    # astar main loop
    def _notify(self, event: str, data):
        for cb in self._observers:
            try:
                cb(event, data)
            except Exception:
                pass
