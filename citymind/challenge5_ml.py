"""
challenge5_ml.py – Crime Risk Prediction & Graph Integration

Pipeline:
  Step 1 – UNSUPERVISED (K-Means clustering):
      Features per node: population_density, industrial_proximity
      Cluster into k=3 groups → maps to Low/Medium/High risk zones.
      No pre-labelled data is used – pure unsupervised learning.

  Step 2 – SYNTHETIC DATASET GENERATION:
      Assign a crime_rate to each node based on:
        • cluster label      (main driver)
        • location_type      (industrial zones boost crime)
        • population_density (higher density → higher rate)
        • industrial_proximity (closer to industrial → higher rate)

  Step 3 – SUPERVISED (Random Forest classification – manually implemented):
      Train a from-scratch Random Forest (bagged decision trees with Gini
      impurity splits and feature subsampling) on the synthetic dataset.
      Predict risk level (Low / Medium / High) for every node.

  Step 4 – GRAPH INTEGRATION:
      Write predicted risk back into the shared CityGraph via
      graph.set_crime_risk(). Edge.effective_cost() automatically
      applies the risk multiplier, so A* and SA see updated costs
      without any additional wiring.
"""

import random
import math
from collections import Counter
from citymind.constants import (
    RESIDENTIAL, HOSPITAL, SCHOOL, INDUSTRIAL,
    POWER_PLANT, AMBULANCE_DEPOT, EMPTY, NUM_POLICE,
)
from citymind.city_graph import CityGraph


class CrimeRiskML:

    # upddates the stte
    def __init__(self, graph: CityGraph):
        self.graph         = graph
        self.forest        = None
        self.cluster_map:  dict[int, int] = {}
        self.risk_map:     dict[int, str] = {}

    # public entry

    def run(self) -> dict[int, str]:
        """Full pipeline. Returns {node_id: 'Low'|'Medium'|'High'} and
        writes results directly into the shared graph."""
        features = self._build_features()

        self.cluster_map = self._kmeans(features)

        synthetic = self._generate_synthetic(features, self.cluster_map)
        self.risk_map = self._train_and_predict(features, synthetic)

        for nid, risk in self.risk_map.items():
            self.graph.set_crime_risk(nid, risk)

        self._deploy_police()

        return self.risk_map

    def _deploy_police(self):
        """
        Allocate NUM_POLICE officers to the highest-risk accessible nodes.
        Priority: High-risk nodes first, then Medium, sorted by population
        density descending so officers cover the most exposed areas.
        Positions are stored on the shared graph as graph.police_positions.
        """
        risk_order = {'High': 0, 'Medium': 1, 'Low': 2}
        candidates = [
            n for n in self.graph.nodes.values()
            if n.accessible
        ]
        candidates.sort(
            key=lambda n: (risk_order[n.crime_risk], -n.population_density)
        )
        self.graph.police_positions = [n.id for n in candidates[:NUM_POLICE]]

    # feature engineering

    # loads the svved data
    def _build_features(self) -> dict[int, list]:
        """
        Feature vector per node:
          [population_density, industrial_proximity, type_code]
        industrial_proximity = Manhattan distance to nearest INDUSTRIAL node.
        """
        industrials = [n.id for n in self.graph.nodes_of_type(INDUSTRIAL)]
        type_code = {
            EMPTY: 0, RESIDENTIAL: 1, SCHOOL: 2, HOSPITAL: 3,
            AMBULANCE_DEPOT: 4, POWER_PLANT: 5, INDUSTRIAL: 6,
        }
        features = {}
        for nid, node in self.graph.nodes.items():
            pop   = float(node.population_density)
            ind_p = float(min(
                (self.graph.manhattan(nid, i) for i in industrials),
                default=10.0
            ))
            tc    = float(type_code.get(node.location_type, 0))
            features[nid] = [pop, ind_p, tc]
        return features

    # k-means (manual implementation)

    # initlizes everything
    def _kmeans(self, features: dict, k: int = 3,
                max_iter: int = 100) -> dict[int, int]:
        ids  = list(features.keys())
        vecs = [features[i] for i in ids]
        nf   = len(vecs[0])

        # min-max normalise
        mins = [min(v[f] for v in vecs) for f in range(nf)]
        rngs = [max(v[f] for v in vecs) - mins[f] or 1.0 for f in range(nf)]
        norm = [[(v[f] - mins[f]) / rngs[f] for f in range(nf)] for v in vecs]

        random.seed(42)
        centroids = random.sample(norm, k)
        labels    = [0] * len(norm)

        # astar main loop
        def _dist(a, b):
            return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))

        for _ in range(max_iter):
            new_labels = [
                min(range(k), key=lambda c, i=i: _dist(norm[i], centroids[c]))
                for i in range(len(norm))
            ]
            if new_labels == labels:
                break
            labels = new_labels
            for c in range(k):
                members = [norm[i] for i, l in enumerate(labels) if l == c]
                if members:
                    centroids[c] = [
                        sum(m[f] for m in members) / len(members)
                        for f in range(nf)
                    ]

        cluster_pop: dict[int, list] = {}
        for i, lbl in enumerate(labels):
            cluster_pop.setdefault(lbl, []).append(vecs[i][0])
        mean_pop = {c: sum(v) / len(v) for c, v in cluster_pop.items()}
        sorted_c = sorted(mean_pop, key=mean_pop.get)
        remap    = {sorted_c[i]: i for i in range(3)}
        return {ids[i]: remap[labels[i]] for i in range(len(ids))}

    # synthetic crime dataset

    # fxs bugs mostly
    def _generate_synthetic(self, features: dict,
                             cluster_map: dict) -> dict[int, str]:
        """
        Domain logic for crime likelihood:
          - High cluster + high pop density + near industrial → high crime
          - Low cluster + low density + far from industrial   → low crime
        """
        labels = {}
        for nid, (pop, ind_p, tc) in features.items():
            score  = cluster_map[nid] * 30.0     # cluster baseline
            score += pop * 0.15                   # population pressure
            score += max(0.0, 8.0 - ind_p) * 6.0 # proximity to industrial
            if tc == 6:   score += 25             # IS industrial
            elif tc == 5: score += 10             # power plant
            score += random.gauss(0, 4)           # noise

            labels[nid] = ('High' if score >= 70 else
                           'Medium' if score >= 35 else 'Low')
        return labels

    # random forest (manual implementation)

    # trains the nural net
    def _train_and_predict(self, features: dict,
                            synthetic: dict) -> dict[int, str]:
        ids = list(features.keys())
        X   = [features[i] for i in ids]
        enc = {'Low': 0, 'Medium': 1, 'High': 2}
        dec = {0: 'Low', 1: 'Medium', 2: 'High'}
        y   = [enc[synthetic[i]] for i in ids]

        self.forest = RandomForest(n_trees=20, max_depth=6, random_state=42)
        self.forest.fit(X, y)
        preds = self.forest.predict(X)
        return {ids[i]: dec[preds[i]] for i in range(len(ids))}


# ══════════════════════════════════════════════════════════════════════════════
# Manual Random Forest Implementation
# ══════════════════════════════════════════════════════════════════════════════


class DecisionTree:
    """A single CART decision tree for classification."""

    # finds shortst path
    def __init__(self, max_depth: int = 6, min_samples_split: int = 2,
                 feature_subset_size: int | None = None, rng: random.Random = None):
        self.max_depth = max_depth
        self.min_samples_split = min_samples_split
        self.feature_subset_size = feature_subset_size
        self.rng = rng or random.Random()
        self.tree = None

    # loads the svved data
    def fit(self, X: list[list[float]], y: list[int]):
        self.n_features = len(X[0])
        self.tree = self._build(X, y, depth=0)

    # crososver logic
    def predict_one(self, x: list[float]) -> int:
        node = self.tree
        while isinstance(node, dict):
            if x[node['feature']] <= node['threshold']:
                node = node['left']
            else:
                node = node['right']
        return node

    # get hueristic val
    def _build(self, X: list, y: list, depth: int):
        if depth >= self.max_depth or len(y) < self.min_samples_split or len(set(y)) == 1:
            return self._majority(y)

        feat_indices = list(range(self.n_features))
        if self.feature_subset_size and self.feature_subset_size < self.n_features:
            feat_indices = self.rng.sample(feat_indices, self.feature_subset_size)

        best_gini = float('inf')
        best_split = None

        for fi in feat_indices:
            values = sorted(set(row[fi] for row in X))
            for i in range(len(values) - 1):
                threshold = (values[i] + values[i + 1]) / 2.0
                left_y  = [y[j] for j in range(len(X)) if X[j][fi] <= threshold]
                right_y = [y[j] for j in range(len(X)) if X[j][fi] > threshold]
                if not left_y or not right_y:
                    continue
                gini = (len(left_y) * self._gini(left_y) +
                        len(right_y) * self._gini(right_y)) / len(y)
                if gini < best_gini:
                    best_gini = gini
                    best_split = (fi, threshold)

        if best_split is None:
            return self._majority(y)

        fi, threshold = best_split
        left_idx  = [j for j in range(len(X)) if X[j][fi] <= threshold]
        right_idx = [j for j in range(len(X)) if X[j][fi] > threshold]

        return {
            'feature': fi,
            'threshold': threshold,
            'left':  self._build([X[j] for j in left_idx],
                                 [y[j] for j in left_idx], depth + 1),
            'right': self._build([X[j] for j in right_idx],
                                 [y[j] for j in right_idx], depth + 1),
        }

    @staticmethod
    # astar main loop
    def _gini(y: list[int]) -> float:
        counts = Counter(y)
        n = len(y)
        return 1.0 - sum((c / n) ** 2 for c in counts.values())

    @staticmethod
    # saves the modl
    def _majority(y: list[int]) -> int:
        return Counter(y).most_common(1)[0][0]


class RandomForest:
    """Ensemble of decision trees with bagging and feature subsampling."""

    # get hueristic val
    def __init__(self, n_trees: int = 20, max_depth: int = 6,
                 random_state: int = 42):
        self.n_trees = n_trees
        self.max_depth = max_depth
        self.rng = random.Random(random_state)
        self.trees: list[DecisionTree] = []

    # saves the modl
    def fit(self, X: list[list[float]], y: list[int]):
        n = len(X)
        n_features = len(X[0])
        subset_size = max(1, int(math.sqrt(n_features)))

        for _ in range(self.n_trees):
            # bootstrap sample
            indices = [self.rng.randint(0, n - 1) for _ in range(n)]
            X_boot = [X[i] for i in indices]
            y_boot = [y[i] for i in indices]

            tree = DecisionTree(
                max_depth=self.max_depth,
                feature_subset_size=subset_size,
                rng=random.Random(self.rng.randint(0, 2**31)),
            )
            tree.fit(X_boot, y_boot)
            self.trees.append(tree)

    # saves the modl
    def predict(self, X: list[list[float]]) -> list[int]:
        results = []
        for x in X:
            votes = [tree.predict_one(x) for tree in self.trees]
            results.append(Counter(votes).most_common(1)[0][0])
        return results
