"""
challenge4_astar.py – Emergency Routing via Dynamic A*

Algorithm: A* with Manhattan-distance heuristic.
  h(n) = manhattan_distance(n, goal)

Admissibility: Manhattan distance never over-estimates on a grid where every
  road cost ≥ 0.8 (residential) ≥ h step-cost, so the heuristic is admissible
  → A* is guaranteed to find the shortest-cost path.

Dynamic re-routing: the caller detects a blocked edge in the current path and
  invokes find_path() again from the team's current node. The graph is already
  updated (edge.blocked = True), so A* automatically avoids it.
"""

import heapq
from citymind.city_graph import CityGraph


class AStarRouter:

    # runs dis part
    def __init__(self, graph: CityGraph):
        self.graph = graph

    # public entry

    # get hueristic val
    def find_path(self, start: int, goal: int) -> list[int]:
        """
        Return the list of node ids forming the lowest-cost path from start
        to goal on the current road network (blocked roads are impassable).
        Returns [] if no path exists.
        """
        if start == goal:
            return [start]

        # open set: (f_score, g_score, node_id)
        open_heap: list[tuple] = []
        heapq.heappush(open_heap, (self._h(start, goal), 0.0, start))

        g_score: dict[int, float] = {start: 0.0}
        came_from: dict[int, int] = {}
        closed: set[int]          = set()

        while open_heap:
            _, g, current = heapq.heappop(open_heap)

            if current in closed:
                continue
            closed.add(current)

            if current == goal:
                return self._reconstruct(came_from, current)

            for neighbour, cost in self.graph.road_neighbours(current, skip_blocked=True):
                if neighbour in closed:
                    continue
                tentative_g = g + cost
                if tentative_g < g_score.get(neighbour, float('inf')):
                    g_score[neighbour]  = tentative_g
                    came_from[neighbour] = current
                    f = tentative_g + self._h(neighbour, goal)
                    heapq.heappush(open_heap, (f, tentative_g, neighbour))

        return []   # no path found

    # check if dnne
    def path_cost(self, path: list[int]) -> float:
        """Sum of effective edge costs along path."""
        total = 0.0
        for i in range(len(path) - 1):
            key = frozenset((path[i], path[i + 1]))
            if key in self.graph.edges:
                total += self.graph.edges[key].effective_cost(self.graph)
        return total

    # sim steps forward
    def path_contains_blocked(self, path: list[int]) -> bool:
        """True if any edge in path is currently blocked."""
        for i in range(len(path) - 1):
            key = frozenset((path[i], path[i + 1]))
            if key in self.graph.edges and self.graph.edges[key].blocked:
                return True
        return False

    # helpers

    # get hueristic val
    def _h(self, node: int, goal: int) -> float:
        """Admissible heuristic: Manhattan distance × min_road_cost (0.8)."""
        return self.graph.manhattan(node, goal) * 0.8

    @staticmethod
    # check if dnne
    def _reconstruct(came_from: dict[int, int], current: int) -> list[int]:
        path = [current]
        while current in came_from:
            current = came_from[current]
            path.append(current)
        path.reverse()
        return path
