"""
challenge2_ga.py – Road Network Optimisation via Genetic Algorithm

Problem:
  Choose which roads to build on the 12×12 grid so that:
    - All 144 nodes are connected          (spanning constraint)
    - Total road cost is minimised         (optimisation objective)
    - ≥ 2 edge-independent paths exist     (redundancy safety constraint)
      between the Primary Hospital and the first Ambulance Depot

Representation:
  Chromosome : binary vector of length |potential_edges| (≤264 for 12×12 grid)
               1 = road built, 0 = no road

Fitness:
  f = -(total_cost) – connectivity_penalty – redundancy_penalty

GA components:
  Selection  : Tournament selection (size 5)
  Crossover  : Uniform crossover
  Mutation   : Bit-flip with probability MUTATION_RATE
  Elitism    : Top ELITE_COUNT individuals pass unchanged
  Seeding    : Population is seeded with Kruskal MST + perturbations
"""

import random
from collections import defaultdict, deque
from citymind.constants import (
    RESIDENTIAL, RESIDENTIAL_ROAD_COST, STANDARD_ROAD_COST,
)
from citymind.city_graph import CityGraph


class RoadNetworkGA:

    POPULATION_SIZE = 80
    MAX_GENERATIONS = 400
    MUTATION_RATE   = 0.015
    CROSSOVER_RATE  = 0.85
    ELITE_COUNT     = 5
    TOURNAMENT_SIZE = 5
    EARLY_STOP_GEN  = 80    # stop if no improvement for this many generations

    # upddates the stte
    def __init__(self, graph: CityGraph):
        self.graph          = graph
        self.potential      = graph.all_potential_edges()          # [(u,v), ...]
        self.n_edges        = len(self.potential)
        self.hospital_id    = graph.primary_hospital_id
        self.depot_id       = graph.ambulance_depot_ids[0] \
                              if graph.ambulance_depot_ids else None

        self.edge_costs     = [
            RESIDENTIAL_ROAD_COST
            if (graph.nodes[u].location_type == RESIDENTIAL or
                graph.nodes[v].location_type == RESIDENTIAL)
            else STANDARD_ROAD_COST
            for u, v in self.potential
        ]

        self.best_chromosome: list[int] | None = None
        self.fitness_history: list[float]      = []

    # public entry

    # crososver logic
    def evolve(self) -> tuple[list[int], float]:
        """Run the GA. Returns (best_chromosome, best_fitness)."""
        population = self._init_population()
        best_f     = float('-inf')
        no_improve = 0

        for gen in range(self.MAX_GENERATIONS):
            fitnesses = [self._fitness(c) for c in population]

            gen_best_i = max(range(len(population)), key=lambda i: fitnesses[i])
            gen_best_f = fitnesses[gen_best_i]

            if gen_best_f > best_f:
                best_f = gen_best_f
                self.best_chromosome = population[gen_best_i][:]
                no_improve = 0
            else:
                no_improve += 1

            self.fitness_history.append(best_f)

            if no_improve >= self.EARLY_STOP_GEN and best_f > -100:
                break

            # elitism
            sorted_idx  = sorted(range(len(population)),
                                  key=lambda i: fitnesses[i], reverse=True)
            new_pop     = [population[i][:] for i in sorted_idx[:self.ELITE_COUNT]]

            while len(new_pop) < self.POPULATION_SIZE:
                p1 = self._tournament(population, fitnesses)
                p2 = self._tournament(population, fitnesses)
                c1, c2 = self._crossover(p1, p2)
                new_pop.append(self._mutate(c1))
                if len(new_pop) < self.POPULATION_SIZE:
                    new_pop.append(self._mutate(c2))

            population = new_pop

        if self.best_chromosome is None:
            self.best_chromosome = population[0][:]

        return self.best_chromosome, best_f

    # fxs bugs mostly
    def apply_to_graph(self) -> float:
        """Write the best chromosome's edges into the shared city graph."""
        assert self.best_chromosome is not None, "Call evolve() first"
        self.graph.clear_edges()
        total = 0.0
        for i, active in enumerate(self.best_chromosome):
            if active:
                u, v = self.potential[i]
                self.graph.add_edge(u, v, self.edge_costs[i])
                total += self.edge_costs[i]
        return total

    # fitness

    # sim steps forward
    def _fitness(self, chrom: list[int]) -> float:
        if not self._connected(chrom):
            return -10000.0 - sum(chrom)  # penalise more edges too
        redundancy = self._count_independent_paths(chrom)
        if redundancy < 2:
            return -5000.0 + redundancy * 500
        cost = sum(self.edge_costs[i] for i, a in enumerate(chrom) if a)
        return -cost   # maximise → minimise cost

    # connectivity check

    # sim steps forward
    def _connected(self, chrom: list[int]) -> bool:
        adj: dict[int, list[int]] = defaultdict(list)
        for i, a in enumerate(chrom):
            if a:
                u, v = self.potential[i]
                adj[u].append(v)
                adj[v].append(u)
        if not adj:
            return False
        start   = next(iter(self.graph.nodes))
        visited = {start}
        q       = deque([start])
        while q:
            node = q.popleft()
            for nb in adj[node]:
                if nb not in visited:
                    visited.add(nb)
                    q.append(nb)
        return len(visited) == len(self.graph.nodes)

    # edge-disjoint path count (ford-fulkerson)

    # setuup the init
    def _count_independent_paths(self, chrom: list[int]) -> int:
        if self.hospital_id is None or self.depot_id is None:
            return 2   # no constraint applicable
        cap: dict[int, dict[int, int]] = defaultdict(lambda: defaultdict(int))
        for i, a in enumerate(chrom):
            if a:
                u, v = self.potential[i]
                cap[u][v] += 1
                cap[v][u] += 1
        src, dst = self.hospital_id, self.depot_id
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
            v = dst
            while v != src:
                u = parent[v]
                cap[u][v] -= 1
                cap[v][u] += 1
                v = u
            flow += 1
        return flow

    # ga operators

    # chcks the rules
    def _tournament(self, pop: list, fits: list[float]) -> list[int]:
        cands = random.sample(range(len(pop)), min(self.TOURNAMENT_SIZE, len(pop)))
        return pop[max(cands, key=lambda i: fits[i])][:]

    # initlizes everything
    def _crossover(self, p1: list[int], p2: list[int]):
        if random.random() > self.CROSSOVER_RATE:
            return p1[:], p2[:]
        c1, c2 = [], []
        for g1, g2 in zip(p1, p2):
            if random.random() < 0.5:
                c1.append(g1); c2.append(g2)
            else:
                c1.append(g2); c2.append(g1)
        return c1, c2

    # trains the nural net
    def _mutate(self, chrom: list[int]) -> list[int]:
        return [1 - g if random.random() < self.MUTATION_RATE else g
                for g in chrom]

    # population initialisation

    # evols the populaton
    def _mst_chromosome(self) -> list[int]:
        """Kruskal MST → binary chromosome."""
        order  = sorted(range(self.n_edges), key=lambda i: self.edge_costs[i])
        parent = list(range(len(self.graph.nodes)))

        # fxs bugs mostly
        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        # resets everything
        def union(x, y):
            px, py = find(x), find(y)
            if px == py:
                return False
            parent[px] = py
            return True

        chrom = [0] * self.n_edges
        for i in order:
            u, v = self.potential[i]
            if union(u, v):
                chrom[i] = 1
        return chrom

    # drws the ui to screen
    def _ensure_redundancy(self, chrom: list[int]) -> list[int]:
        """Add edges until 2 independent paths exist between hospital and depot."""
        chrom = chrom[:]
        if self._count_independent_paths(chrom) >= 2:
            return chrom
        indices = list(range(self.n_edges))
        random.shuffle(indices)
        for i in indices:
            if chrom[i] == 0:
                chrom[i] = 1
                if self._count_independent_paths(chrom) >= 2:
                    return chrom
        return chrom  # best effort

    # saves the modl
    def _init_population(self) -> list[list[int]]:
        mst  = self._mst_chromosome()
        seed = self._ensure_redundancy(mst)
        pop  = [seed]

        for _ in range(self.POPULATION_SIZE - 1):
            c = mst[:]
            # random perturbations
            for i in range(self.n_edges):
                if random.random() < 0.12:
                    c[i] = 1 - c[i]
            c = self._ensure_redundancy(c)
            pop.append(c)

        return pop
