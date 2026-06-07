"""
mutation.py – Dynamic Node Mutation Manager

Handles three mutation events:
  1. Node type toggle  – validate constraints, apply, cascade
  2. Node closure      – mark inaccessible, trigger re-routing
  3. Bulk type change  – validate globally, apply atomically
"""

from collections import deque
from citymind.constants import (
    HOSPITAL, SCHOOL, INDUSTRIAL, POWER_PLANT, AMBULANCE_DEPOT,
    RESIDENTIAL, EMPTY, SPECIAL_TYPES,
)
from citymind.city_graph import CityGraph


class MutationManager:

    # finds shortst path
    def __init__(self, graph: CityGraph, sa=None, router=None, sim=None):
        self.graph = graph
        self.sa = sa
        self.router = router
        self.sim = sim

    # constraint validation

    # astar main loop
    def validate_type_change(self, node_id: int, new_type: str) -> tuple[bool, str]:
        """
        Check if changing node_id to new_type satisfies C1/C2/C3.
        Returns (valid, reason). Does NOT mutate the graph.
        """
        graph = self.graph
        old_type = graph.nodes[node_id].location_type

        if old_type == new_type:
            return True, ""

        # Build a snapshot of types with the proposed change
        def get_type(nid):
            return new_type if nid == node_id else graph.nodes[nid].location_type

        # C1: Industrial cannot be 8-adjacent to Hospital/School (includes diagonals)
        adj8 = graph.grid_neighbours(node_id, eight=True)

        if new_type == INDUSTRIAL:
            for adj in adj8:
                if get_type(adj) in (HOSPITAL, SCHOOL):
                    return False, f"C1: Industrial cannot be adjacent to {get_type(adj)} at node {adj}"

        if new_type in (HOSPITAL, SCHOOL):
            for adj in adj8:
                if get_type(adj) == INDUSTRIAL:
                    return False, f"C1: {new_type} cannot be adjacent to Industrial at node {adj}"

        # C2: Every Residential must be within 3 road-hops of a Hospital
        hospitals = set(n.id for n in graph.nodes.values() if n.location_type == HOSPITAL)
        if node_id in hospitals and new_type != HOSPITAL:
            hospitals.discard(node_id)
        if new_type == HOSPITAL:
            hospitals.add(node_id)

        if new_type == RESIDENTIAL:
            if not hospitals:
                return False, "C2: No hospitals exist — cannot place Residential"
            closest = min(graph.bfs_hops(node_id, h) for h in hospitals)
            if closest > 3:
                return False, f"C2: Residential too far from nearest Hospital (hops={closest})"

        if old_type == HOSPITAL and new_type != HOSPITAL:
            if not hospitals:
                return False, "C2: Cannot remove last Hospital — Residential nodes need coverage"
            for nid, node in graph.nodes.items():
                if nid == node_id:
                    continue
                if node.location_type == RESIDENTIAL:
                    closest = min(graph.bfs_hops(nid, h) for h in hospitals)
                    if closest > 3:
                        return False, f"C2: Residential node {nid} would be too far from any Hospital"

        # C3: Every PowerPlant must be within 2 road-hops of an Industrial
        industrials = set(n.id for n in graph.nodes.values() if n.location_type == INDUSTRIAL)
        if node_id in industrials and new_type != INDUSTRIAL:
            industrials.discard(node_id)
        if new_type == INDUSTRIAL:
            industrials.add(node_id)

        if new_type == POWER_PLANT:
            if not industrials:
                return False, "C3: No Industrial nodes exist — cannot place PowerPlant"
            closest = min(graph.bfs_hops(node_id, i) for i in industrials)
            if closest > 2:
                return False, f"C3: PowerPlant too far from nearest Industrial (hops={closest})"

        if old_type == INDUSTRIAL and new_type != INDUSTRIAL:
            for nid, node in graph.nodes.items():
                if node.location_type == POWER_PLANT and nid != node_id:
                    if not industrials:
                        return False, f"C3: PowerPlant node {nid} would have no Industrial nearby"
                    closest = min(graph.bfs_hops(nid, i) for i in industrials)
                    if closest > 2:
                        return False, f"C3: PowerPlant node {nid} would be too far from Industrial"

        # Also check that this node becoming a new type doesn't create C1 violations
        # for existing 8-connected neighbours
        for adj in adj8:
            adj_type = get_type(adj)
            if adj_type == INDUSTRIAL and new_type in (HOSPITAL, SCHOOL):
                return False, f"C1: {new_type} cannot be adjacent to Industrial at node {adj}"
            if adj_type in (HOSPITAL, SCHOOL) and new_type == INDUSTRIAL:
                return False, f"C1: Industrial cannot be adjacent to {adj_type} at node {adj}"

        return True, ""

    # apply type change

    # get hueristic val
    def apply_type_change(self, node_id: int, new_type: str, pop: int | None = None) -> list[str]:
        """
        Commit a validated type change and run cascading updates.
        Returns list of actions taken.
        """
        graph = self.graph
        old_type = graph.nodes[node_id].location_type
        actions = []

        graph.set_type(node_id, new_type, pop)
        actions.append(f"Node {node_id}: {old_type} → {new_type}")

        # Update hospital/depot tracking
        if old_type == HOSPITAL and graph.primary_hospital_id == node_id:
            remaining = [n.id for n in graph.nodes.values()
                         if n.location_type == HOSPITAL and n.id != node_id]
            graph.primary_hospital_id = remaining[0] if remaining else None
            actions.append(f"Primary hospital reassigned to {graph.primary_hospital_id}")

        if new_type == HOSPITAL and graph.primary_hospital_id is None:
            graph.primary_hospital_id = node_id
            actions.append(f"Primary hospital set to {node_id}")

        if old_type == AMBULANCE_DEPOT and node_id in graph.ambulance_depot_ids:
            graph.ambulance_depot_ids.remove(node_id)
            actions.append(f"Removed depot {node_id}")

        if new_type == AMBULANCE_DEPOT and node_id not in graph.ambulance_depot_ids:
            graph.ambulance_depot_ids.append(node_id)
            actions.append(f"Added depot {node_id}")

        # Cascade: re-run SA if hospital/depot changed
        if old_type in (HOSPITAL, AMBULANCE_DEPOT) or new_type in (HOSPITAL, AMBULANCE_DEPOT):
            if self.sa is not None:
                new_pos = self.sa.optimise(steps=2000)
                actions.append(f"SA re-optimised: ambulances at {new_pos}")

        # Cascade: check 2-disjoint-path constraint
        if graph.primary_hospital_id and graph.ambulance_depot_ids:
            paths = graph.edge_independent_paths(
                graph.primary_hospital_id, graph.ambulance_depot_ids[0])
            if paths < 2:
                actions.append(f"WARNING: Only {paths} independent path(s) hospital↔depot")

        # Cascade: re-route if simulation active
        if self.sim and self.sim.current_path:
            self.sim._recompute_path()
            actions.append("A* path recomputed")

        return actions

    # node closure / reopening

    # trains the nural net
    def close_node(self, node_id: int) -> list[str]:
        """Mark node inaccessible. All edges become impassable."""
        node = self.graph.nodes[node_id]
        node.accessible = False
        self.graph._notify('node_updated', node)
        actions = [f"Node {node_id} ({node.location_type}) CLOSED"]

        # If simulation active, handle re-routing
        if self.sim:
            if self.sim.target == node_id:
                if node_id in self.sim.civilians:
                    self.sim.civilians.remove(node_id)
                    actions.append(f"Civilian at closed node {node_id} removed from targets")
                self.sim._pick_next_target()
                actions.append("New target selected")
            elif node_id in (self.sim.current_path or []):
                self.sim._recompute_path()
                actions.append("Path re-routed around closed node")

        # Re-run SA if a hospital or depot was closed
        if node.location_type in (HOSPITAL, AMBULANCE_DEPOT):
            if self.sa:
                new_pos = self.sa.optimise(steps=2000)
                actions.append(f"SA re-optimised: ambulances at {new_pos}")

        return actions

    # fxs bugs mostly
    def open_node(self, node_id: int) -> list[str]:
        """Restore node accessibility."""
        node = self.graph.nodes[node_id]
        node.accessible = True
        self.graph._notify('node_updated', node)
        actions = [f"Node {node_id} ({node.location_type}) REOPENED"]

        if self.sim and self.sim.current_path:
            self.sim._recompute_path()
            actions.append("Path recomputed with reopened node")

        return actions

    # bulk type change

    # gnerates random stuff
    def bulk_type_change(self, changes: dict[int, str]) -> tuple[bool, list[str]]:
        """
        Validate and apply multiple type changes atomically.
        Returns (success, list_of_reasons_or_actions).
        """
        # Validate all changes together
        graph = self.graph

        # runs dis part
        def get_type(nid):
            if nid in changes:
                return changes[nid]
            return graph.nodes[nid].location_type

        # Check C1 for all affected nodes and their 8-connected neighbours
        for nid, new_type in changes.items():
            for adj in graph.grid_neighbours(nid, eight=True):
                adj_type = get_type(adj)
                if new_type == INDUSTRIAL and adj_type in (HOSPITAL, SCHOOL):
                    return False, [f"C1: Node {nid} Industrial adjacent to {adj_type} at {adj}"]
                if new_type in (HOSPITAL, SCHOOL) and adj_type == INDUSTRIAL:
                    return False, [f"C1: Node {nid} {new_type} adjacent to Industrial at {adj}"]

        # Check C2: all residential must be within 3 hops of a hospital
        hospitals = set()
        for nid, node in graph.nodes.items():
            t = get_type(nid)
            if t == HOSPITAL:
                hospitals.add(nid)

        for nid, node in graph.nodes.items():
            t = get_type(nid)
            if t == RESIDENTIAL:
                if not hospitals:
                    return False, [f"C2: No hospitals — Residential node {nid} has no coverage"]
                closest = min(graph.manhattan(nid, h) for h in hospitals)
                if closest > 3:
                    return False, [f"C2: Residential node {nid} too far from Hospital (dist={closest})"]

        # Check C3: all power plants within 2 hops of industrial
        industrials = set()
        for nid, node in graph.nodes.items():
            t = get_type(nid)
            if t == INDUSTRIAL:
                industrials.add(nid)

        for nid, node in graph.nodes.items():
            t = get_type(nid)
            if t == POWER_PLANT:
                if not industrials:
                    return False, [f"C3: No industrials — PowerPlant node {nid} has no link"]
                closest = min(graph.manhattan(nid, i) for i in industrials)
                if closest > 2:
                    return False, [f"C3: PowerPlant node {nid} too far from Industrial (dist={closest})"]

        # All valid — apply
        actions = []
        for nid, new_type in changes.items():
            old = graph.nodes[nid].location_type
            graph.set_type(nid, new_type)
            actions.append(f"Node {nid}: {old} → {new_type}")

        # Update tracking
        graph.primary_hospital_id = None
        graph.ambulance_depot_ids = []
        for nid, node in graph.nodes.items():
            if node.location_type == HOSPITAL and graph.primary_hospital_id is None:
                graph.primary_hospital_id = nid
            if node.location_type == AMBULANCE_DEPOT:
                graph.ambulance_depot_ids.append(nid)

        # Cascade SA
        if self.sa:
            new_pos = self.sa.optimise(steps=2000)
            actions.append(f"SA re-optimised: ambulances at {new_pos}")

        if self.sim and self.sim.current_path:
            self.sim._recompute_path()
            actions.append("Path recomputed")

        return True, actions
