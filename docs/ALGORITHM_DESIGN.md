# Algorithm Design — Risk-Aware A* & Dijkstra Comparison

> **Simulation Notice:** All hazard risk scores (`0`, `1`, `3`, `6`, `10`) are manually supplied or simulated demonstration values. They do not represent measured real-world danger probabilities, and grid paths are discrete spatial approximations rather than road-network routes.

## 1. Search Algorithms

### A* Search (`backend/app/algorithms/astar.py`)
A* evaluates candidate grid cells using:
$$f(n) = g(n) + h(n)$$
- $g(n)$: Accumulated total cost from the start cell to node $n$ (movement cost + hazard penalty).
- $h(n)$: Admissible heuristic estimate of the remaining movement cost from $n$ to the goal.
- Uses a `heapq` min-priority queue, `closed_set` for expanded nodes, and parent tracking (`came_from`) for path reconstruction.

### Dijkstra's Algorithm (`backend/app/algorithms/dijkstra.py`)
Dijkstra's algorithm is implemented independently from scratch using `heapq` with priority $g(n)$ ($h(n) = 0$). It shares the exact same `Grid` neighbor rules and `RoutingConfig` cost model so optimal costs can be verified directly against A*.

## 2. Admissible Heuristics (`backend/app/algorithms/heuristics.py`)

- **Manhattan Distance (4-directional):**
  $$h_{\text{Manhattan}}(a, b) = |r_a - r_b| + |c_a - c_b|$$
- **Octile Distance (8-directional, diagonal cost $\sqrt{2}$):**
  $$h_{\text{Octile}}(a, b) = \max(\Delta r, \Delta c) + (\sqrt{2} - 1)\min(\Delta r, \Delta c)$$

## 3. Risk-Aware Cost Function (`backend/app/algorithms/cost_model.py`)

For each entered neighbor cell $v$:
$$\text{Step Cost}(v) = \text{Movement Cost} + (\text{Risk Weight} \times \text{Cell Risk Score}(v))$$

- The starting cell is never charged as an entered cell.
- Blocked cells (`1`) are never traversable.
- Hazard cells (`2`) are traversable only when `allow_hazards=True`; when `allow_hazards=False`, they are excluded.

### Route Strategies
1. **Shortest (`shortest`):** `risk_weight = 0.0` — minimizes movement distance while avoiding blocked cells.
2. **Balanced (`balanced`):** `risk_weight = 1.5` (configurable) — trades off distance against modeled hazard exposure.
3. **Safest Modeled Route (`safest`):** `risk_weight = 10.0` (configurable) — strongly penalizes modeled hazard cells, preferring longer lower-risk detours.

## 4. Optimality & Admissibility Guarantee
Because $\text{Risk Weight} \ge 0$ and $\text{Cell Risk Score}(v) \ge 0$, every step's total cost is $\ge \text{Movement Cost}$. Therefore, the movement-only Manhattan or Octile heuristic $h(n)$ never overestimates the remaining total cost ($h(n) \le h^*(n)$), preserving admissibility and consistency for A* without multiplying $h(n)$ by arbitrary weights.

## 5. Complexity & Performance Notes
- **Time Complexity:** $O(E \log V)$ with a binary heap (`heapq`), where $V = \text{width} \times \text{height}$ and $E \le 8V$.
- **Space Complexity:** $O(V)$ for `g_scores`, `came_from`, and `closed_set`.
- **A* vs Dijkstra:** Actual runtime depends on grid size, obstacle/hazard layout, heuristic tightness, and Python heap overhead; A* typically expands fewer nodes when the heuristic guides search toward the goal, though this is scenario-dependent.

## 6. Dynamic Rerouting & Multi-Victim Planning (Phase 8)
- **Dynamic Rerouting (`POST /api/routes/reroute`):** Validates whether a previously computed path remains traversable under updated obstacle/hazard inputs and recalculates via A* or Dijkstra if invalidated.
- **Multi-Victim Heuristic Planning (`POST /api/routes/multi-victim`):** Uses `nearest_neighbor` or `priority_first` ordering across individual A*/Dijkstra segments. These are practical heuristics and do **not** guarantee globally optimal multi-stop TSP solutions. Unreachable victims are explicitly reported.
