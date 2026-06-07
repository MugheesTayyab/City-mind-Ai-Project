"""
challenge3_sa.py – Ambulance Placement via Simulated Annealing

Problem:
  Position 3 ambulances on the road network so that the WORST-CASE
  weighted response time across all residential nodes is minimised.

  Weighted response time for residential node r:
      cost(r) = population_density(r) × shortest_road_distance(r, nearest_ambulance)

  Objective: minimise max(cost(r)) over all residential nodes r.

Simulated Annealing:
  State      : tuple of 3 node ids (one per ambulance)
  Energy     : objective above (lower = better)
  Neighbour  : move ONE randomly chosen ambulance to an adjacent road-connected node
  Acceptance : standard Metropolis criterion – e^(-ΔE/T)
  Schedule   : geometric cooling T_new = α × T_old
"""

import math
import random
from collections import deque
from citymind.constants import RESIDENTIAL, NUM_AMBULANCES
from citymind.city_graph import CityGraph


class AmbulanceSA:

    T_START = 1500.0
    T_END   = 0.5
    ALPHA   = 0.997     # cooling rate
    STEPS   = 8000      # iterations per full run

    # chcks the rules
    def __init__(self, graph: CityGraph):
        self.graph      = graph
        self._dist_cache: dict[tuple, int] = {}   # (src, dst) → BFS hops

    # public entry

    # fxs bugs mostly
    def optimise(self, steps: int | None = None) -> list[int]:
        """
        Run SA and return the best list of ambulance positions (node ids).
        Also writes positions into graph.ambulance_positions.
        """
        steps = steps or self.STEPS
        self._dist_cache.clear()

        state   = self._initial_state()
        energy  = self._energy(state)
        best    = list(state)
        best_e  = energy
        T       = self.T_START

        for _ in range(steps):
            neighbour = self._neighbour(state)
            new_e     = self._energy(neighbour)
            delta     = new_e - energy

            if delta < 0 or random.random() < math.exp(-delta / max(T, 1e-9)):
                state  = neighbour
                energy = new_e

            if energy < best_e:
                best_e = energy
                best   = list(state)

            T *= self.ALPHA
            if T < self.T_END:
                break

        self.graph.ambulance_positions = best
        return best

    # energy function

    # sim steps forward
    def _energy(self, state: list[int]) -> float:
        residential = self.graph.nodes_of_type(RESIDENTIAL)
        if not residential:
            return 0.0

        worst = 0.0
        for node in residential:
            dist = min(self._road_dist(node.id, amb) for amb in state)
            if dist == 999:
                dist = 200   # large penalty for unreachable
            weighted = node.population_density * node.risk_multiplier * dist
            if weighted > worst:
                worst = weighted
        return worst

    # drws the ui to screen
    def _road_dist(self, src: int, dst: int) -> int:
        key = (src, dst) if src <= dst else (dst, src)
        if key not in self._dist_cache:
            self._dist_cache[key] = self._bfs(src, dst)
        return self._dist_cache[key]

    # upddates the stte
    def _bfs(self, src: int, dst: int) -> int:
        if src == dst:
            return 0
        visited = {src}
        q = deque([(src, 0)])
        while q:
            node, d = q.popleft()
            for nb, _ in self.graph.road_neighbours(node):
                if nb == dst:
                    return d + 1
                if nb not in visited:
                    visited.add(nb)
                    q.append((nb, d + 1))
        return 999

    # state helpers

    # saves the modl
    def _initial_state(self) -> list[int]:
        """Start ambulances at the depot nodes (or random nodes if none)."""
        depots = list(self.graph.ambulance_depot_ids)
        all_nodes = list(self.graph.nodes.keys())

        state = []
        for i in range(NUM_AMBULANCES):
            if i < len(depots):
                state.append(depots[i])
            else:
                state.append(random.choice(all_nodes))
        return state

    # loads the svved data
    def _neighbour(self, state: list[int]) -> list[int]:
        """Move one randomly chosen ambulance to a road-adjacent node."""
        new_state = list(state)
        idx       = random.randrange(NUM_AMBULANCES)
        current   = new_state[idx]
        occupied  = set(new_state[:idx] + new_state[idx+1:])
        neighbours = [nb for nb, _ in self.graph.road_neighbours(current)
                      if nb not in occupied]
        if neighbours:
            new_state[idx] = random.choice(neighbours)
        return new_state
