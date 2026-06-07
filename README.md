# 🏙️ CityMind: AI-Driven City Planning & Crisis Response Simulator

![CityMind Banner](assets/banner.png)

[![Python Version](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)
[![UI Framework](https://img.shields.io/badge/UI-Pygame-orange.svg)](https://www.pygame.org/)
[![Algorithms](https://img.shields.io/badge/algorithms-from--scratch-success.svg)](#key-features--architectural-breakdown)
[![Course](https://img.shields.io/badge/course-Spring%202026%20AI%20Project-red.svg)](#)

**CityMind** is a modular, interactive simulation platform that models an intelligent city layout and manages crisis response resources. Rather than relying on black-box optimization frameworks, CityMind implements all core algorithms (Constraint Satisfaction, Genetic Algorithms, Simulated Annealing, Pathfinding, and Machine Learning classifiers) completely **from scratch**. 

Designed for scalability and live interaction, the application updates a unified, shared-memory graph representation in real-time, causing shifts in one module (like a machine learning risk assessment) to immediately propagate and reconfigure others (like emergency routing costs or dispatch locations).

---

## 🏗️ Core Project Architecture & Data Flow

CityMind operates on a unified **City Graph** representing a $12 \times 12$ grid of city blocks (144 nodes). All optimization modules read from and write to this single shared graph instance in memory, enabling seamless real-time integration.

```mermaid
graph TD
    classDef algo fill:#2d3748,stroke:#4a5568,color:#edf2f7;
    classDef data fill:#1a202c,stroke:#3182ce,color:#63b3ed;

    SG[Unified City Graph]:::data -->|1. Node Types| Ch1[Ch 1: CSP Layout Planner]:::algo
    Ch1 -->|Update Positions & Types| SG
    
    SG -->|2. Grid Topology| Ch2[Ch 2: GA Road Optimizer]:::algo
    Ch2 -->|Verify disjoint paths & Add Roads| SG
    
    SG -->|3. Population & Risk| Ch3[Ch 3: SA Ambulance Placement]:::algo
    Ch3 -->|Place 3 Ambulances| SG
    
    SG -->|4. Road Blocks & Floods| Ch4[Ch 4: Dynamic A* Router]:::algo
    Ch4 -->|Dispatch & Route Emergency| SG
    
    SG -->|5. Population & Proximity| Ch5[Ch 5: Crime Risk ML Pipeline]:::algo
    Ch5 -->|Predict Risk & Update Edge Cost| SG
    
    SG -->|State & Metrics| UI[Pygame Dashboard & Voice Pack]:::data
```

---

## 🚀 Key Features & Algorithmic Breakdown

### 🧩 Challenge 1: Layout Planning via Constraint Satisfaction Problem (CSP)
Determines the optimal placement of various zone types (`Residential`, `Hospital`, `School`, `Industrial`, `PowerPlant`, `AmbulanceDepot`) across the 144 grid positions.
*   **Enforced Constraints**:
    *   **C1 (Adjacency)**: No `Industrial` zone can be grid-adjacent (8-connectivity) to a `School` or `Hospital`.
    *   **C2 (Proximity)**: Every `Residential` zone must reside within $\le 3$ grid-hops of at least one `Hospital`.
    *   **C3 (Power Link)**: Every `PowerPlant` must reside within $\le 2$ grid-hops of at least one `Industrial` node.
*   **Algorithmic Approach**: Greedy backtracking search combined with **Most Constrained Variable (MRV)** heuristic selection, batch-based placement order optimization, and **Forward Checking** to prune invalid branches early.
*   **Conflict Resolution & Live Editing**: If a manual node type change occurs in the UI, the system runs local constraint checks. If a conflict arises, it suggests a **minimum-conflict fix** (e.g. swapping nodes or reverting) rather than re-generating the map. If greedy search fails, it falls back to a **Min-Conflicts** local search repair algorithm.

### 🧬 Challenge 2: Road Network Design via Genetic Algorithm (GA)
Builds the physical connections between zones to optimize construction costs while ensuring safety redundancy.
*   **Objectives & Constraints**:
    *   **Spanning Constraint**: The city must be fully connected (verified via Breadth-First Search).
    *   **Redundancy (Menger's Theorem)**: At least $2$ edge-disjoint paths must exist between the `Primary Hospital` and the first `Ambulance Depot` to guarantee path availability during floods.
    *   **Cost Minimization**: Road building costs are minimized, with roads touching `Residential` nodes costing less (0.8 vs 1.0 base).
*   **Algorithmic Approach**: 
    *   **Representation**: Binary chromosome corresponding to all potential grid edges.
    *   **Initialization**: Seeded with a **Kruskal's Minimum Spanning Tree (MST)** and perturbed versions to speed up convergence.
    *   **Operators**: Uniform crossover, tournament selection (size 5), bit-flip mutation, and elitism.
    *   **Disjoint Paths Verification**: Evaluated using a custom-implemented **Ford-Fulkerson Max-Flow** algorithm over the road network with unit edge capacities.

### 🌡️ Challenge 3: Ambulance Dispatch via Simulated Annealing (SA)
Places three ambulances on the road network to minimize worst-case response times.
*   **Objective Function (Minimax)**:
    $$\text{Minimize } \max_{r \in \text{Residential}} \left( \text{PopulationDensity}(r) \times \text{RiskMultiplier}(r) \times \text{ShortestRoadDistance}(r, \text{NearestAmbulance}) \right)$$
*   **Algorithmic Approach**:
    *   **State Space**: A 3-tuple of node IDs representing ambulance locations.
    *   **Transition Model**: Moving one ambulance to a road-adjacent node.
    *   **Acceptance Probability**: Standard **Metropolis Criterion** ($e^{-\Delta E / T}$).
    *   **Thermal Schedule**: Geometric cooling schedule ($T_{new} = \alpha \times T_{old}$ with $\alpha = 0.997$) over $8000$ iterations. Shortest road distances are calculated and cached using a queue-based BFS.

### 📍 Challenge 4: Emergency Routing via Dynamic A*
Calculates the fastest route for ambulances during live-spawned emergencies.
*   **Algorithm**: A* search using a custom **Manhattan-distance heuristic** scaled by the minimum road cost ($0.8$) to guarantee admissibility (it will never overestimate path costs).
*   **Dynamic Adaptation**: If a road block or flood occurs during the ambulance's trip, the system flags the blocked edge, modifies the graph, and triggers a real-time path recalculation from the ambulance's current node to the target emergency.

### 🧠 Challenge 5: Predictive Crime Modeling & ML Pipeline
Enriches the simulator with a machine learning engine to anticipate crime risk zones and deploy police officers.
*   **Step 1: Unsupervised Clustering (K-Means)**:
    *   Extracts normalized features per node (`[population_density, industrial_proximity, type_code]`).
    *   Runs a custom **K-Means clustering** (with min-max scaling) to divide nodes into 3 groups corresponding to baseline risk levels (Low, Medium, High).
*   **Step 2: Synthetic Dataset Generation**:
    *   Generates a crime rate target for each block using cluster baselines, industrial proximity multipliers, and Gaussian noise.
*   **Step 3: Supervised Classification (Random Forest)**:
    *   Implements a complete **Random Forest Classifier** from scratch.
    *   Features a collection of bagging decision trees utilizing **Gini impurity splits**, random bootstrap sampling, and feature subsampling ($\sqrt{D}$).
    *   Predicts the final categorical crime risk class (Low/Medium/High) for every node.
*   **Step 4: Cost Propagation**:
    *   Writes predicted risk levels back to the nodes, triggering an automated cost multiplier on adjacent roads. Thus, both A* routing and Simulated Annealing automatically adapt to crime risk.

---

## 🎨 Visual Aesthetics & Audio Feedback

CityMind prioritizes premium presentation:
*   **Modern UI Dashboard**: Built with Pygame, featuring sleek dark mode, clear grid visualizations showing current node types, road networks, traffic flow, ambulance movements, and risk heatmaps.
*   **Interactive Controls**: Run algorithms individually, spawn random emergencies, place road blockades, toggle node types, and reset the grid.
*   **Voice Pack Integration**: High-quality verbal feedback narrating major simulation events in real-time (e.g., "startup", "building roads", "placing ambulances", "crime predicted", "routing active").

---

## 📦 Installation & Setup

1.  **Clone the Repository**:
    ```bash
    git clone https://github.com/MugheesTayyab/City-mind-Ai-Project.git
    cd City-mind-Ai-Project
    ```

2.  **Create and Activate Virtual Environment**:
    ```bash
    python -m venv venv
    
    # Windows
    venv\Scripts\activate
    
    # macOS/Linux
    source venv/bin/activate
    ```

3.  **Install Dependencies**:
    ```bash
    pip install -r requirements.txt
    ```

4.  **Run the Simulation**:
    ```bash
    python main.py
    ```

---

## 📂 Project Structure

```
├── assets/
│   └── banner.png                     # Repository Graphic
├── citymind/
│   ├── __init__.py
│   ├── city_graph.py                  # Core shared graph data structure
│   ├── constants.py                   # Simulation limits and costs
│   ├── challenge1_csp.py              # Constraint Satisfaction Layout
│   ├── challenge2_ga.py               # Genetic Algorithm Road Design
│   ├── challenge3_sa.py               # Simulated Annealing Dispatch
│   ├── challenge4_astar.py            # Dynamic A* Router
│   ├── challenge5_ml.py               # KMeans & Random Forest Pipelines
│   ├── gfx.py                         # Graphics utilities & sprite helper
│   ├── icons.py                       # Icon bitmaps / custom drawings
│   ├── simulation.py                  # Simulation loop and emergency dispatcher
│   └── ui.py                          # Pygame user interface
├── voice pack/                        # Narrative audio feedback files (MP3)
├── main.py                            # Application entry point
├── requirements.txt                   # Dependency list
└── .gitignore                         # Version control exclusions
```

---

## 🎓 Academic Context & Grading Criteria

This repository represents the final project submission for the **Spring 2026 Artificial Intelligence Course**. Key grading constraints satisfied:
- **Zero high-level library dependencies** for core AI algorithms (custom CSP backtracking, custom GA crossover/mutation, custom SA energy loop, custom K-Means, and custom Decision Trees/Random Forests).
- **Single-Graph Shared State** verified in memory across all components.
- **Menger's Theorem** road redundancy checked using max-flow paths.
- **Dynamic Replanning** during path blocking.
- **Feedback Loop**: Changes made in the UI or ML predictions trigger live constraint re-evaluations and routing adjustments.
