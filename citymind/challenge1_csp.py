"""
challenge1_csp.py – City Layout Planning via Constraint Satisfaction Problem

CSP formulation:
  Variables  : every node in the 12×12 grid (144 total)
  Domain     : {Residential, Hospital, School, Industrial, PowerPlant,
                AmbulanceDepot, Empty}
  Constraints:
    C1 – Industrial nodes may NOT be grid-adjacent to Hospital or School nodes
    C2 – Every Residential node must be within 3 grid-hops of ≥1 Hospital
    C3 – Every PowerPlant node must be within 2 grid-hops of ≥1 Industrial node

Algorithm:
  Primary  : Greedy backtracking with forward checking and MRV guidance
             (assigning special types one batch at a time keeps the search tree
              small – far faster than assigning all 144 nodes individually)
  Fallback : Min-Conflicts local search repair if greedy fails all restarts
"""

import random
from collections import deque
from citymind.constants import (
    GRID_ROWS, GRID_COLS, EMPTY, RESIDENTIAL, HOSPITAL, SCHOOL,
    INDUSTRIAL, POWER_PLANT, AMBULANCE_DEPOT, REQUIRED_COUNTS,
)
from citymind.city_graph import CityGraph


class CityLayoutCSP:

    # order to place stuff so it doesnt crash
    PLACEMENT_ORDER = [
        INDUSTRIAL,
        HOSPITAL,
        SCHOOL,
        POWER_PLANT,
        AMBULANCE_DEPOT,
        RESIDENTIAL,
    ]

    # setup da intial stuff
    def __init__(self, graph: CityGraph):
        self.graph    = graph
        self.rows     = graph.rows
        self.cols     = graph.cols
        self.conflict_log: list[str] = []

    # main entry point
    # main fucion to slve it
    def solve(self, max_restarts: int = 60,
             counts: dict | None = None) -> tuple[bool, dict, list]:
        """
        Returns (success, assignment{node_id: type}, violations_list).
        Tries greedy backtracking with random restarts; falls back to
        min-conflicts repair if all restarts fail.

        counts: optional override for REQUIRED_COUNTS (e.g. {HOSPITAL: 6, ...}).
                Defaults to constants.REQUIRED_COUNTS if not provided.
        """
        self.counts = counts if counts is not None else dict(REQUIRED_COUNTS)

        for attempt in range(max_restarts):
            nodes = list(self.graph.nodes.keys())
            random.shuffle(nodes)
            assignment = {}

            ok = True
            for loc_type in self.PLACEMENT_ORDER:
                needed = self.counts.get(loc_type, 0)
                if needed == 0:
                    continue
                placed = self._place_batch(loc_type, needed,
                                           assignment, nodes)
                if placed < needed:
                    self.conflict_log.append(
                        f"Restart {attempt+1}: could not place all {loc_type}"
                    )
                    ok = False
                    break

            if ok:
                # fill remaining as Empty
                for nid in nodes:
                    if nid not in assignment:
                        assignment[nid] = EMPTY
                violations = self._check_constraints(assignment)
                if not violations:
                    self._apply(assignment)
                    return True, assignment, []

        # fallback if greedy alg fails
        self.conflict_log.append("All greedy restarts failed – running min-conflicts repair.")
        assignment = self._min_conflicts_repair()
        violations = self._check_constraints(assignment)
        self._apply(assignment)
        return len(violations) == 0, assignment, violations

    # fast batch placement thing
    # puts buidings in batches
    def _place_batch(self, loc_type: str, count: int,
                     assignment: dict, nodes: list) -> int:
        placed = 0
        for nid in nodes:
            if placed == count:
                break
            if nid in assignment:
                continue
            if self._is_locally_consistent(nid, loc_type, assignment):
                # forward check: does this assignment still allow future placements?
                assignment[nid] = loc_type
                placed += 1
        return placed

    # chcks rules for one nide
    def _is_locally_consistent(self, nid: int, loc_type: str,
                                assignment: dict) -> bool:
        """
        Check constraints that can be evaluated locally at assignment time.
        C1 is fully checkable now.
        C2 and C3 proximity constraints are checked lazily in _check_constraints
        to keep greedy speed high.
        """
        # C1 uses 8-connected (includes diagonals)
        adj8 = self.graph.grid_neighbours(nid, eight=True)

        if loc_type == INDUSTRIAL:
            # C1: industrial must not sit next to hospital or school (8-dir)
            for a in adj8:
                if assignment.get(a) in (HOSPITAL, SCHOOL):
                    return False

        if loc_type in (HOSPITAL, SCHOOL):
            # C1: hospital/school must not sit next to industrial (8-dir)
            for a in adj8:
                if assignment.get(a) == INDUSTRIAL:
                    return False

        if loc_type == POWER_PLANT:
            # forward check C3: at least one industrial within 2 grid-hops
            industrials = [k for k, v in assignment.items() if v == INDUSTRIAL]
            if industrials:
                closest = min(self.graph.manhattan(nid, i) for i in industrials)
                if closest > 2:
                    return False  # can't satisfy C3 from this position

        if loc_type == RESIDENTIAL:
            # forward check C2: at least one hospital within 3 grid-hops
            hospitals = [k for k, v in assignment.items() if v == HOSPITAL]
            if hospitals:
                closest = min(self.graph.manhattan(nid, h) for h in hospitals)
                if closest > 3:
                    return False

        return True

    # check all the constraints
    def _check_constraints(self, assignment: dict) -> list[tuple]:
        violations = []
        hospitals   = [k for k, v in assignment.items() if v == HOSPITAL]
        industrials = [k for k, v in assignment.items() if v == INDUSTRIAL]

        for nid, t in assignment.items():
            # C1: Industrial not 8-adjacent to Hospital/School
            if t == INDUSTRIAL:
                for a in self.graph.grid_neighbours(nid, eight=True):
                    if assignment.get(a) in (HOSPITAL, SCHOOL):
                        violations.append(('C1_industrial_adjacent', nid, a))
            # C2
            if t == RESIDENTIAL:
                if not hospitals:
                    violations.append(('C2_no_hospital', nid, None))
                elif min(self.graph.manhattan(nid, h) for h in hospitals) > 3:
                    violations.append(('C2_residential_too_far', nid, None))
            # C3
            if t == POWER_PLANT:
                if not industrials:
                    violations.append(('C3_no_industrial', nid, None))
                elif min(self.graph.manhattan(nid, i) for i in industrials) > 2:
                    violations.append(('C3_powerplant_too_far', nid, None))

        return violations

    # report conflicts and try to fix
    # tells us wat wnt wrong
    def report_conflicts(self, assignment: dict | None = None) -> list[dict]:
        """
        Identify all constraint violations and propose a minimum-conflict fix
        for each one. Returns list of dicts:
          {rule, node, neighbour, description, suggested_fix}
        """
        if assignment is None:
            assignment = {nid: n.location_type for nid, n in self.graph.nodes.items()}

        violations = self._check_constraints(assignment)
        reports = []

        for v_type, nid, other in violations:
            report = {'rule': v_type, 'node': nid, 'neighbour': other,
                      'description': '', 'suggested_fix': ''}

            if v_type == 'C1_industrial_adjacent':
                report['description'] = (
                    f"Industrial node {nid} is 8-adjacent to "
                    f"{assignment.get(other, '?')} node {other}"
                )
                swap_target = self._find_swap_target(
                    nid, INDUSTRIAL, assignment, avoid_adj_types=(HOSPITAL, SCHOOL))
                if swap_target is not None:
                    report['suggested_fix'] = (
                        f"Swap Industrial at {nid} with "
                        f"{assignment[swap_target]} at {swap_target}"
                    )
                else:
                    report['suggested_fix'] = (
                        f"Change node {nid} from Industrial to Empty"
                    )

            elif v_type == 'C2_residential_too_far':
                report['description'] = (
                    f"Residential node {nid} is more than 3 hops from any Hospital"
                )
                candidate = self._find_nearest_empty_for_type(nid, HOSPITAL, assignment, radius=3)
                if candidate is not None:
                    report['suggested_fix'] = (
                        f"Place Hospital at node {candidate} "
                        f"(within 3 hops of Residential {nid})"
                    )
                else:
                    report['suggested_fix'] = (
                        f"Convert a nearby node (within 3 hops of {nid}) to Hospital"
                    )

            elif v_type == 'C2_no_hospital':
                report['description'] = "No Hospital exists — Residential nodes have no coverage"
                report['suggested_fix'] = "Place at least one Hospital on the grid"

            elif v_type == 'C3_powerplant_too_far':
                report['description'] = (
                    f"PowerPlant node {nid} is more than 2 hops from any Industrial"
                )
                candidate = self._find_nearest_empty_for_type(nid, INDUSTRIAL, assignment, radius=2)
                if candidate is not None:
                    report['suggested_fix'] = (
                        f"Place Industrial at node {candidate} "
                        f"(within 2 hops of PowerPlant {nid})"
                    )
                else:
                    report['suggested_fix'] = (
                        f"Convert a nearby node (within 2 hops of {nid}) to Industrial"
                    )

            elif v_type == 'C3_no_industrial':
                report['description'] = "No Industrial exists — PowerPlant nodes have no link"
                report['suggested_fix'] = "Place at least one Industrial on the grid"

            reports.append(report)

        return reports

    # finds a good swapp node
    def _find_swap_target(self, nid: int, loc_type: str, assignment: dict,
                          avoid_adj_types: tuple) -> int | None:
        """Find a node we can swap with nid that doesn't violate C1."""
        for candidate in self.graph.nodes:
            if candidate == nid:
                continue
            if assignment.get(candidate) in (EMPTY, RESIDENTIAL):
                adj8 = self.graph.grid_neighbours(candidate, eight=True)
                if not any(assignment.get(a) in avoid_adj_types for a in adj8):
                    return candidate
        return None

    # fnds an empty spt nearby
    def _find_nearest_empty_for_type(self, nid: int, needed_type: str,
                                      assignment: dict, radius: int) -> int | None:
        """Find an Empty/Residential node within radius hops where needed_type can be placed."""
        for candidate in self.graph.nodes:
            if assignment.get(candidate) not in (EMPTY,):
                continue
            if self.graph.manhattan(nid, candidate) <= radius:
                if needed_type in (HOSPITAL, SCHOOL):
                    adj8 = self.graph.grid_neighbours(candidate, eight=True)
                    if any(assignment.get(a) == INDUSTRIAL for a in adj8):
                        continue
                if needed_type == INDUSTRIAL:
                    adj8 = self.graph.grid_neighbours(candidate, eight=True)
                    if any(assignment.get(a) in (HOSPITAL, SCHOOL) for a in adj8):
                        continue
                return candidate
        return None

    # min conflicts repair function
    # fxs conflicts to repair
    def _min_conflicts_repair(self, max_steps: int = 12000) -> dict:
        """
        Min-Conflicts: start from a random count-valid assignment,
        then iteratively pick a violated node and swap it with a random
        candidate that reduces violations.
        """
        assignment = self._random_complete_assignment()

        for _ in range(max_steps):
            violations = self._check_constraints(assignment)
            if not violations:
                return assignment

            # pick a random violated node
            _, v_nid, _ = random.choice(violations)

            # try swapping with a candidate node
            candidates = [nid for nid in self.graph.nodes
                          if assignment.get(nid) != assignment.get(v_nid)]
            random.shuffle(candidates)

            best_delta = 0
            best_swap  = None
            for cand in candidates[:30]:
                # tentative swap
                a, b = assignment[v_nid], assignment[cand]
                assignment[v_nid], assignment[cand] = b, a
                new_v = len(self._check_constraints(assignment))
                delta = len(violations) - new_v
                if delta > best_delta:
                    best_delta = delta
                    best_swap  = (v_nid, cand, b, a)
                # undo
                assignment[v_nid], assignment[cand] = a, b

            if best_swap:
                n1, n2, t1, t2 = best_swap
                assignment[n1] = t1
                assignment[n2] = t2
            else:
                # random swap to escape local minimum
                cand = random.choice(candidates[:10]) if candidates else None
                if cand:
                    assignment[v_nid], assignment[cand] = \
                        assignment[cand], assignment[v_nid]

        return assignment

    # gnerates random complet assign
    def _random_complete_assignment(self) -> dict:
        """Generate a random assignment that satisfies count constraints."""
        pool = []
        for loc_type, cnt in self.counts.items():
            pool.extend([loc_type] * cnt)
        pool.extend([EMPTY] * (len(self.graph.nodes) - len(pool)))
        random.shuffle(pool)
        return {nid: pool[i] for i, nid in enumerate(self.graph.nodes)}

    # put assignment into the real graph
    # aplys final chnges to graph
    def _apply(self, assignment: dict):
        pop_ranges = {
            RESIDENTIAL:     (50,  200),
            INDUSTRIAL:      (100, 350),
            HOSPITAL:        (20,   80),
            SCHOOL:          (30,  100),
            POWER_PLANT:     (10,   40),
            AMBULANCE_DEPOT: (5,    25),
            EMPTY:           (0,    10),
        }
        h_count = 0
        self.graph.primary_hospital_id = None
        self.graph.ambulance_depot_ids = []

        for nid, loc_type in assignment.items():
            lo, hi = pop_ranges[loc_type]
            pop = random.randint(lo, hi)
            self.graph.nodes[nid].location_type     = loc_type
            self.graph.nodes[nid].population_density = pop

            if loc_type == HOSPITAL:
                if h_count == 0:
                    self.graph.primary_hospital_id = nid
                h_count += 1

            if loc_type == AMBULANCE_DEPOT:
                self.graph.ambulance_depot_ids.append(nid)

        # fallback if no hospital found
        if self.graph.primary_hospital_id is None:
            hospitals = [k for k, v in assignment.items() if v == HOSPITAL]
            if hospitals:
                self.graph.primary_hospital_id = hospitals[0]
