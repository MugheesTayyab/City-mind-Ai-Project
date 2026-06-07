"""
simulation.py – 20-Step Integrated Simulation

Ties all five challenges together through the shared CityGraph.

Each step:
  1. Random road flooding  → blocks an edge in the graph
  2. Path validation       → if team's current path crosses a blocked edge,
                             A* re-routes immediately from current position
  3. Team movement         → advance one node along the current A* path
  4. Civilian rescue check → if team reaches a civilian node, log rescue
  5. Periodic risk refresh → every 5 steps re-sample some node risk levels
                             and re-run SA to reposition ambulances
  6. Flood clearing        → flooded roads auto-clear after FLOOD_DURATION steps
"""

import random
from citymind.constants import (
    RESIDENTIAL, SIMULATION_STEPS, FLOOD_PROBABILITY,
    FLOOD_DURATION, NUM_CIVILIANS,
)
from citymind.city_graph import CityGraph
from citymind.challenge3_sa import AmbulanceSA
from citymind.challenge4_astar import AStarRouter


class SimEvent:
    """One entry in the event log."""
    __slots__ = ('step', 'message', 'level')

    # resets everything
    def __init__(self, step: int, message: str, level: str = 'info'):
        self.step    = step
        self.message = message
        self.level   = level   # 'info' | 'ok' | 'warn' | 'err'

    # handls inputs
    def __str__(self):
        return f"[{self.step:02d}] {self.message}"


class Simulation:

    # calcs the fitness stuff
    def __init__(self, graph: CityGraph, sa: AmbulanceSA, router: AStarRouter):
        self.graph  = graph
        self.sa     = sa
        self.router = router

        self.step       = 0
        self.max_steps  = SIMULATION_STEPS
        self.complete   = False
        self.log: list[SimEvent] = []

    # team state
        self.team_pos:      int | None   = graph.primary_hospital_id
        self.civilians:     list[int]    = []   # node ids still to rescue
        self.rescued:       list[int]    = []
        self.current_path:  list[int]    = []
        self.target:        int | None   = None

    # flood tracking
        # frozenset(u,v) → steps remaining until clear
        self.flooded: dict[frozenset, int] = {}

        self._place_civilians()

    # setup

    # calcs the fitness stuff
    def _place_civilians(self):
        residential = self.graph.nodes_of_type(RESIDENTIAL)
        if not residential:
            # fall back to any node that isn't the hospital
            candidates = [n for n in self.graph.nodes.values()
                          if n.id != self.graph.primary_hospital_id]
        else:
            candidates = residential

        k = min(NUM_CIVILIANS, len(candidates))
        chosen = random.sample(candidates, k)
        self.civilians = [n.id for n in chosen]
        self._emit(f"{k} civilian(s) trapped at nodes: {self.civilians}", 'info')
        self._pick_next_target()

    # initlizes everything
    def _pick_next_target(self):
        if not self.civilians:
            self.target = None
            self.current_path = []
            return

        # Filter out inaccessible civilians
        reachable = [c for c in self.civilians if self.graph.nodes[c].accessible]
        if not reachable:
            self.target = None
            self.current_path = []
            self._emit("All remaining civilians are at inaccessible nodes.", 'warn')
            return

        # greedy nearest first
        if self.team_pos is not None:
            self.target = min(
                reachable,
                key=lambda c: self.graph.manhattan(self.team_pos, c)
            )
        else:
            self.target = reachable[0]

        self._recompute_path()

    # sim steps forward
    def _recompute_path(self):
        if self.team_pos is None or self.target is None:
            return
        path = self.router.find_path(self.team_pos, self.target)
        if path:
            self.current_path = path
            self._emit(
                f"Route to civilian @{self.target}: {len(path)-1} step(s)", 'info'
            )
        else:
            self.current_path = []
            self._emit(
                f"No route to civilian @{self.target} - will retry", 'warn'
            )

    # main advance

    # upddates the stte
    def advance(self):
        """Advance simulation by exactly one step. Returns False when done."""
        if self.complete:
            return False

        self.step += 1
        self._emit(f"-- Step {self.step} --", 'info')

        self._phase_flood()
        self._phase_move_team()
        if self.step % 5 == 0:
            self._phase_risk_refresh()
        self._phase_clear_floods()

        if not self.civilians:
            self._emit("All civilians rescued! Mission complete.", 'ok')
            self.complete = True

        if self.step >= self.max_steps:
            remaining = len(self.civilians)
            if remaining:
                self._emit(
                    f"Simulation ended - {remaining} civilian(s) not reached.", 'warn'
                )
            self.complete = True

        return not self.complete

    # simulation phases

    # evols the populaton
    def _phase_flood(self):
        if random.random() >= FLOOD_PROBABILITY:
            return
        active_edges = [e for e in self.graph.edges.values() if not e.blocked]
        if not active_edges:
            return
        edge = random.choice(active_edges)
        self.graph.block_road(edge.u, edge.v)
        key = frozenset((edge.u, edge.v))
        self.flooded[key] = FLOOD_DURATION
        self._emit(
            f"Flood! Road {edge.u}<->{edge.v} blocked for {FLOOD_DURATION} steps.", 'warn'
        )

        # check if blocked edge is in current path → re-route immediately
        if self.router.path_contains_blocked(self.current_path):
            self._emit("Path compromised - recalculating route via A*...", 'warn')
            self._recompute_path()
            if not self.current_path:
                self._emit("No alternative route found. Waiting.", 'err')
            else:
                self._emit(
                    f"New route: {len(self.current_path)-1} step(s) to target.", 'ok'
                )

    # resets everything
    def _phase_move_team(self):
        if self.team_pos is None:
            return

        # reached current target?
        if self.team_pos == self.target:
            if self.target in self.civilians:
                self.civilians.remove(self.target)
                self.rescued.append(self.target)
                self._emit(f"Civilian rescued at node {self.target}!", 'ok')
            self._pick_next_target()
            return

        if not self.current_path:
            self._recompute_path()
            return

        # try to advance one node
        if len(self.current_path) > 1:
            next_node = self.current_path[1]
            key = frozenset((self.team_pos, next_node))
            edge = self.graph.edges.get(key)
            if edge and not edge.blocked:
                self.team_pos      = next_node
                self.current_path  = self.current_path[1:]
            else:
                self._emit("Step blocked - recalculating...", 'warn')
                self._recompute_path()

    # loads the svved data
    def _phase_risk_refresh(self):
        """Randomly shift a small number of node risk levels, then rerun SA."""
        nodes  = list(self.graph.nodes.values())
        sample = random.sample(nodes, max(1, len(nodes) // 15))
        risks  = ['Low', 'Medium', 'High']
        changed = 0
        for node in sample:
            if random.random() < 0.35:
                idx = risks.index(node.crime_risk)
                new_risk = risks[(idx + random.choice([-1, 1])) % 3]
                self.graph.set_crime_risk(node.id, new_risk)
                changed += 1

        if changed:
            self._emit(
                f"Risk levels shifted for {changed} node(s). Re-optimising ambulances...",
                'info'
            )
            new_pos = self.sa.optimise(steps=1500)
            self._emit(f"Ambulances moved to nodes {new_pos}", 'ok')

    # loads the svved data
    def _phase_clear_floods(self):
        to_clear = []
        for key in list(self.flooded):
            self.flooded[key] -= 1
            if self.flooded[key] <= 0:
                to_clear.append(key)
        for key in to_clear:
            del self.flooded[key]
            parts = list(key)
            self.graph.unblock_road(parts[0], parts[1])
            self._emit(f"Road {parts[0]}<->{parts[1]} cleared.", 'info')

    # logging

    # handls inputs
    def _emit(self, message: str, level: str = 'info'):
        self.log.append(SimEvent(self.step, message, level))
