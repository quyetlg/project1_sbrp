"""Core data structures, fast I/O, evaluation, and shared utilities for SBRP."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np

EPS = 1e-6


@dataclass
class SBRPInstance:
    """Represents a single-school bus routing problem instance."""

    name: str
    num_stops: int
    num_addrs: int
    num_walks: int
    min_eligibility_dist: float
    max_walk_dist: float
    max_journey_time_mins: float
    capacity: int
    sec_per_passenger: float
    sec_per_stop: float
    stop_coords: np.ndarray  # shape (num_stops, 2)
    addr_coords: np.ndarray  # shape (num_addrs, 2)
    addr_passengers: np.ndarray  # shape (num_addrs,), int
    d_dist: np.ndarray  # shape (num_stops, num_stops), float64
    d_time: np.ndarray  # shape (num_stops, num_stops), float64
    # Adjacency filtered by walk_dist <= max_walk_dist
    addr_feasible_stops: List[List[Tuple[int, float, float]]]  # (stop_id, dist, time)
    stop_feasible_addrs: List[List[int]]
    walk_dist_lookup: List[Dict[int, float]]
    walk_time_lookup: List[Dict[int, float]]

    @property
    def max_journey_time_sec(self) -> float:
        return self.max_journey_time_mins * 60.0

    @property
    def total_passengers(self) -> int:
        return int(self.addr_passengers.sum())

    @property
    def min_buses_lower_bound(self) -> int:
        return max(1, int(math.ceil(self.total_passengers / float(self.capacity))))


@dataclass
class Route:
    """Single bus route: open-start visiting stops in order and ending at school (0)."""

    stops: List[int] = field(default_factory=list)
    weights: List[int] = field(default_factory=list)

    @property
    def total_passengers(self) -> int:
        return sum(self.weights)

    def copy(self) -> "Route":
        return Route(stops=list(self.stops), weights=list(self.weights))


@dataclass
class SBRPSolution:
    """Complete SBRP solution: list of bus routes + stop assignment per address."""

    routes: List[Route]
    assign: List[int]
    algorithm: str = ""
    runtime_sec: float = 0.0
    metadata: Dict[str, object] = field(default_factory=dict)

    def copy(self) -> "SBRPSolution":
        return SBRPSolution(
            routes=[r.copy() for r in self.routes],
            assign=list(self.assign),
            algorithm=self.algorithm,
            runtime_sec=self.runtime_sec,
            metadata=dict(self.metadata),
        )

    def clean_empty_routes(self) -> None:
        cleaned: List[Route] = []
        for r in self.routes:
            new_s, new_w = [], []
            for s, w in zip(r.stops, r.weights):
                if w > 0:
                    new_s.append(int(s))
                    new_w.append(int(w))
            if new_s:
                cleaned.append(Route(stops=new_s, weights=new_w))
        self.routes = cleaned


def load_instance(path: str | Path) -> SBRPInstance:
    """Load an SBRP .in / .inp instance file efficiently using NumPy."""
    p = Path(path)
    text = p.read_text(encoding="utf-8", errors="ignore")
    tokens = text.split()
    idx = 0

    num_stops = int(tokens[idx]); idx += 1
    num_addrs = int(tokens[idx]); idx += 1
    num_walks = int(tokens[idx]); idx += 1
    min_e = float(tokens[idx]); idx += 1
    max_w = float(tokens[idx]); idx += 1
    max_t = float(tokens[idx]); idx += 1
    capacity = int(tokens[idx]); idx += 1
    sec_per_pass = float(tokens[idx]); idx += 1
    sec_per_stop = float(tokens[idx]); idx += 1

    # Stop coordinates
    stop_end = idx + 2 * num_stops
    stop_coords = np.array(tokens[idx:stop_end], dtype=np.float64).reshape(num_stops, 2)
    idx = stop_end

    # Address coordinates and passenger counts
    addr_end = idx + 3 * num_addrs
    addr_raw = np.array(tokens[idx:addr_end], dtype=np.float64).reshape(num_addrs, 3)
    addr_coords = addr_raw[:, :2].copy()
    addr_passengers = addr_raw[:, 2].astype(np.int64)
    idx = addr_end

    # Distance matrix
    n2 = num_stops * num_stops
    d_dist = np.array(tokens[idx : idx + n2], dtype=np.float64).reshape(num_stops, num_stops)
    idx += n2

    # Driving time matrix
    d_time = np.array(tokens[idx : idx + n2], dtype=np.float64).reshape(num_stops, num_stops)
    idx += n2

    # Walking lists per address
    addr_feasible: List[List[Tuple[int, float, float]]] = [[] for _ in range(num_addrs)]
    stop_feasible: List[List[int]] = [[] for _ in range(num_stops)]
    walk_dist_lookup: List[Dict[int, float]] = [{} for _ in range(num_addrs)]
    walk_time_lookup: List[Dict[int, float]] = [{} for _ in range(num_addrs)]

    for a in range(num_addrs):
        sz = int(tokens[idx]); idx += 1
        entries: List[Tuple[int, float, float]] = []
        for _ in range(sz):
            st = int(tokens[idx])
            wd = float(tokens[idx + 1])
            wt = float(tokens[idx + 2])
            idx += 3
            walk_dist_lookup[a][st] = wd
            walk_time_lookup[a][st] = wt
            if st != 0 and wd <= max_w + EPS:
                entries.append((st, wd, wt))
                stop_feasible[st].append(a)
        entries.sort(key=lambda item: (item[1], item[2], item[0]))
        addr_feasible[a] = entries

    return SBRPInstance(
        name=p.stem,
        num_stops=num_stops,
        num_addrs=num_addrs,
        num_walks=num_walks,
        min_eligibility_dist=min_e,
        max_walk_dist=max_w,
        max_journey_time_mins=max_t,
        capacity=capacity,
        sec_per_passenger=sec_per_pass,
        sec_per_stop=sec_per_stop,
        stop_coords=stop_coords,
        addr_coords=addr_coords,
        addr_passengers=addr_passengers,
        d_dist=d_dist,
        d_time=d_time,
        addr_feasible_stops=addr_feasible,
        stop_feasible_addrs=stop_feasible,
        walk_dist_lookup=walk_dist_lookup,
        walk_time_lookup=walk_time_lookup,
    )


def save_solution(sol: SBRPSolution, path: str | Path) -> None:
    """Write an SBRPSolution to the standard .out format."""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    sol.clean_empty_routes()
    lines = [str(len(sol.routes))]
    for r in sol.routes:
        parts = [str(len(r.stops))]
        for s, w in zip(r.stops, r.weights):
            parts.append(str(int(s)))
            parts.append(str(int(w)))
        lines.append(" ".join(parts))
    lines.append(" ".join(str(int(a)) for a in sol.assign))
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")


def load_solution(path: str | Path) -> SBRPSolution:
    """Load an SBRPSolution from a standard .out file."""
    tokens = Path(path).read_text(encoding="utf-8", errors="ignore").split()
    idx = 0
    num_buses = int(tokens[idx]); idx += 1
    routes: List[Route] = []
    for _ in range(num_buses):
        k = int(tokens[idx]); idx += 1
        stops: List[int] = []
        weights: List[int] = []
        for _ in range(k):
            stops.append(int(tokens[idx]))
            weights.append(int(tokens[idx + 1]))
            idx += 2
        routes.append(Route(stops=stops, weights=weights))
    assign = [int(t) for t in tokens[idx:]]
    return SBRPSolution(routes=routes, assign=assign)


def calc_route_time(inst: SBRPInstance, stops: Sequence[int], weights: Sequence[int]) -> float:
    """Compute service time (seconds) for an open-start route ending at school 0."""
    if not stops:
        return 0.0
    d_time = inst.d_time
    total = float(d_time[stops[-1], 0])
    for i in range(1, len(stops)):
        total += float(d_time[stops[i - 1], stops[i]])
    total += len(stops) * inst.sec_per_stop + sum(weights) * inst.sec_per_passenger
    return total


def calc_route_drive_dist(inst: SBRPInstance, stops: Sequence[int]) -> float:
    """Compute driving distance (km) for an open-start route ending at school 0."""
    if not stops:
        return 0.0
    d_dist = inst.d_dist
    total = float(d_dist[stops[-1], 0])
    for i in range(1, len(stops)):
        total += float(d_dist[stops[i - 1], stops[i]])
    return total


def calc_penalized_route_cost(inst: SBRPInstance, route_time: float) -> float:
    """Penalized cost for a single route exceeding max_journey_time_sec."""
    m_t = inst.max_journey_time_sec
    if route_time <= m_t + EPS:
        return route_time
    return m_t + m_t * (1.0 + route_time - m_t)


def evaluate_solution(inst: SBRPInstance, sol: SBRPSolution) -> Dict[str, object]:
    """Validate all constraints and compute comprehensive SBRP metrics."""
    violations: List[str] = []
    m_t = inst.max_journey_time_sec

    if len(sol.assign) != inst.num_addrs:
        violations.append(
            f"Assignment length {len(sol.assign)} != num_addrs {inst.num_addrs}"
        )

    # Check address assignments and walking distance
    stop_assigned_pass = np.zeros(inst.num_stops, dtype=np.int64)
    total_walk_dist = 0.0
    max_walk_dist_used = 0.0
    for a, st in enumerate(sol.assign[: inst.num_addrs]):
        if st <= 0 or st >= inst.num_stops:
            violations.append(f"Address {a} assigned to invalid stop {st}")
            continue
        wd = inst.walk_dist_lookup[a].get(st, float("inf"))
        if wd > inst.max_walk_dist + EPS:
            violations.append(
                f"Address {a} -> stop {st} walk_dist={wd:.4f} > m_w={inst.max_walk_dist:.4f}"
            )
        else:
            total_walk_dist += wd
            if wd > max_walk_dist_used:
                max_walk_dist_used = wd
        stop_assigned_pass[st] += int(inst.addr_passengers[a])

    # Check routes
    stop_picked_pass = np.zeros(inst.num_stops, dtype=np.int64)
    total_service_time = 0.0
    penalized_cost = 0.0
    total_drive_dist = 0.0
    max_route_time = 0.0
    total_picked = 0
    used_stops = set()
    time_violations = 0

    for b_idx, r in enumerate(sol.routes):
        if not r.stops:
            continue
        if len(r.stops) != len(r.weights):
            violations.append(f"Route {b_idx}: stops/weights length mismatch")
            continue
        if len(set(r.stops)) != len(r.stops):
            violations.append(f"Route {b_idx}: duplicate stop visited on same bus")
        bus_load = 0
        for s, w in zip(r.stops, r.weights):
            if s <= 0 or s >= inst.num_stops:
                violations.append(f"Route {b_idx}: invalid stop {s}")
                continue
            if w < 0:
                violations.append(f"Route {b_idx}: negative weight {w} at stop {s}")
                continue
            bus_load += w
            stop_picked_pass[s] += w
            used_stops.add(s)
        if bus_load > inst.capacity:
            violations.append(
                f"Route {b_idx}: load {bus_load} > capacity {inst.capacity}"
            )
        r_time = calc_route_time(inst, r.stops, r.weights)
        r_dist = calc_route_drive_dist(inst, r.stops)
        total_service_time += r_time
        penalized_cost += calc_penalized_route_cost(inst, r_time)
        total_drive_dist += r_dist
        total_picked += bus_load
        if r_time > max_route_time:
            max_route_time = r_time
        if r_time > m_t + EPS:
            time_violations += 1
            violations.append(
                f"Route {b_idx}: time {r_time:.2f}s > m_t {m_t:.2f}s"
            )

    # Check all assigned students are picked up
    uncovered_stops = 0
    for s in range(1, inst.num_stops):
        if stop_picked_pass[s] < stop_assigned_pass[s]:
            uncovered_stops += 1
    if uncovered_stops > 0:
        violations.append(f"{uncovered_stops} stop(s) have insufficient bus pickup")

    num_buses = sum(1 for r in sol.routes if r.stops)
    feasible = len(violations) == 0
    avg_util = (
        100.0 * total_picked / (num_buses * inst.capacity) if num_buses > 0 else 0.0
    )

    return {
        "feasible": feasible,
        "num_violations": len(violations),
        "violations": violations[:10],
        "num_buses": num_buses,
        "lower_bound_buses": inst.min_buses_lower_bound,
        "total_service_time": round(total_service_time, 3),
        "penalized_cost": round(penalized_cost, 3),
        "max_route_time": round(max_route_time, 3),
        "time_limit_sec": round(m_t, 3),
        "total_drive_dist": round(total_drive_dist, 3),
        "total_walk_dist": round(total_walk_dist, 3),
        "max_walk_dist_used": round(max_walk_dist_used, 4),
        "num_used_stops": len(used_stops),
        "total_passengers": inst.total_passengers,
        "avg_utilization_pct": round(avg_util, 2),
    }


def lexicographic_key(metrics: Dict[str, object]) -> Tuple[int, int, float, float]:
    """Comparison key: smaller is strictly better.

    Priority:
      1. Feasible (0) < Infeasible (1)
      2. Fewer buses
      3. Lower total service time (or penalized cost if infeasible)
      4. Lower total driving distance
    """
    feas_flag = 0 if metrics["feasible"] else 1
    cost = (
        float(metrics["total_service_time"])
        if metrics["feasible"]
        else float(metrics["penalized_cost"])
    )
    return (
        feas_flag,
        int(metrics["num_buses"]),
        cost,
        float(metrics["total_drive_dist"]),
    )


def is_better_solution(m_new: Dict[str, object], m_old: Dict[str, object]) -> bool:
    """Return True iff m_new is strictly better than m_old under lexicographic order."""
    return lexicographic_key(m_new) < lexicographic_key(m_old)


def greedy_set_cover(
    inst: SBRPInstance,
    mode: str = "max_coverage",
    rng: Optional[random.Random] = None,
) -> Tuple[List[int], List[int], Dict[int, int]]:
    """Select a feasible subset of bus stops and assign every address to a selected stop.

    Modes:
      - 'max_coverage': classic greedy Set Cover maximizing newly covered passengers/addresses
        (tie-break by closer driving time to school).
      - 'min_walk': prioritize stops with smallest average walking distance and fewest stops.
      - 'randomized': randomized greedy Set Cover (for multi-start / ILS / Tabu perturbation).
    """
    if rng is None:
        rng = random.Random(42)

    uncovered = set(range(inst.num_addrs))
    selected: List[int] = []
    selected_set = set()

    # First, force-select stops that are the ONLY feasible stop for some address
    for a in range(inst.num_addrs):
        f_stops = inst.addr_feasible_stops[a]
        if len(f_stops) == 1:
            s = f_stops[0][0]
            if s not in selected_set:
                selected_set.add(s)
                selected.append(s)
                for a2 in inst.stop_feasible_addrs[s]:
                    uncovered.discard(a2)

    # Precompute candidate stops that cover at least one uncovered address
    candidate_stops = [
        s for s in range(1, inst.num_stops)
        if s not in selected_set and inst.stop_feasible_addrs[s]
    ]

    while uncovered:
        best_s = -1
        best_score = -1e18
        if mode == "randomized":
            # Pick a random uncovered address and choose among its feasible stops
            # biased toward stops covering more uncovered addresses
            target_a = rng.choice(tuple(uncovered))
            choices = [st for st, _, _ in inst.addr_feasible_stops[target_a]]
            weights = []
            for s in choices:
                cov = sum(1 for a in inst.stop_feasible_addrs[s] if a in uncovered)
                weights.append(max(1, cov))
            best_s = rng.choices(choices, weights=weights, k=1)[0]
        else:
            for s in candidate_stops:
                if s in selected_set:
                    continue
                cov_addrs = [a for a in inst.stop_feasible_addrs[s] if a in uncovered]
                if not cov_addrs:
                    continue
                cov_cnt = len(cov_addrs)
                cov_pass = sum(int(inst.addr_passengers[a]) for a in cov_addrs)
                if mode == "max_coverage":
                    # Maximize covered addresses & passengers; tie-break by proximity to school
                    score = cov_cnt * 1000.0 + cov_pass * 10.0 - 0.01 * float(inst.d_time[s, 0])
                elif mode == "min_walk":
                    avg_w = sum(inst.walk_dist_lookup[a][s] for a in cov_addrs) / cov_cnt
                    score = cov_cnt * 100.0 - avg_w * 80.0 - 0.005 * float(inst.d_time[s, 0])
                else:
                    score = float(cov_cnt)
                if score > best_score:
                    best_score = score
                    best_s = s

        if best_s == -1:
            # Fallback: pick closest feasible stop for an uncovered address
            a = next(iter(uncovered))
            best_s = inst.addr_feasible_stops[a][0][0]

        selected_set.add(best_s)
        selected.append(best_s)
        for a in inst.stop_feasible_addrs[best_s]:
            uncovered.discard(a)

    # Assign each address to its closest selected stop
    assign: List[int] = [0] * inst.num_addrs
    stop_demand: Dict[int, int] = {}
    for a in range(inst.num_addrs):
        chosen = -1
        for st, _, _ in inst.addr_feasible_stops[a]:
            if st in selected_set:
                chosen = st
                break
        if chosen == -1:
            chosen = inst.addr_feasible_stops[a][0][0]
            selected_set.add(chosen)
        assign[a] = chosen
        stop_demand[chosen] = stop_demand.get(chosen, 0) + int(inst.addr_passengers[a])

    # Prune any selected stop that received 0 assigned passengers
    active_stops = sorted(s for s, d in stop_demand.items() if d > 0)
    stop_demand = {s: stop_demand[s] for s in active_stops}
    return active_stops, assign, stop_demand


def build_stop_chunks(stop_demand: Dict[int, int], capacity: int) -> List[Tuple[int, int]]:
    """Split stops whose demand exceeds capacity into capacity-feasible (stop_id, weight) chunks."""
    chunks: List[Tuple[int, int]] = []
    for s, dem in stop_demand.items():
        rem = dem
        while rem > capacity:
            chunks.append((s, capacity))
            rem -= capacity
        if rem > 0:
            chunks.append((s, rem))
    return chunks


def optimize_route_2opt(
    inst: SBRPInstance,
    stops: List[int],
    weights: List[int],
) -> Tuple[List[int], List[int], float]:
    """Intra-route 2-Opt for an open-start route ending at school (0)."""
    n = len(stops)
    if n <= 1:
        return list(stops), list(weights), calc_route_time(inst, stops, weights)

    cur_s = list(stops)
    cur_w = list(weights)
    d_time = inst.d_time
    dwell = n * inst.sec_per_stop + sum(cur_w) * inst.sec_per_passenger

    def drive_t(seq: List[int]) -> float:
        t = float(d_time[seq[-1], 0])
        for i in range(1, len(seq)):
            t += float(d_time[seq[i - 1], seq[i]])
        return t

    best_drive = drive_t(cur_s)
    improved = True
    while improved:
        improved = False
        for i in range(n - 1):
            for j in range(i + 1, n):
                cand_s = cur_s[:i] + cur_s[i : j + 1][::-1] + cur_s[j + 1 :]
                cand_drive = drive_t(cand_s)
                if cand_drive + 1e-9 < best_drive:
                    cur_s = cand_s
                    cur_w = cur_w[:i] + cur_w[i : j + 1][::-1] + cur_w[j + 1 :]
                    best_drive = cand_drive
                    improved = True
                    break
            if improved:
                break

    return cur_s, cur_w, best_drive + dwell


def best_insertion_position(
    inst: SBRPInstance,
    route: Route,
    stop_id: int,
    weight: int,
) -> Tuple[int, float]:
    """Find best position to insert (stop_id, weight) into route, returning (pos, new_route_time).

    If stop_id is already in route, returns (-2, new_time) indicating weight merge at existing stop.
    """
    if stop_id in route.stops:
        # Merge weight into existing stop on the same bus
        new_w = list(route.weights)
        pos = route.stops.index(stop_id)
        new_w[pos] += weight
        return -2, calc_route_time(inst, route.stops, new_w)

    n = len(route.stops)
    if n == 0:
        t = float(inst.d_time[stop_id, 0]) + inst.sec_per_stop + weight * inst.sec_per_passenger
        return 0, t

    base_time = calc_route_time(inst, route.stops, route.weights)
    d_time = inst.d_time
    dwell_inc = inst.sec_per_stop + weight * inst.sec_per_passenger

    best_pos = 0
    best_time = float("inf")
    for pos in range(n + 1):
        if pos == 0:
            delta = float(d_time[stop_id, route.stops[0]])
        elif pos == n:
            delta = (
                float(d_time[route.stops[-1], stop_id])
                + float(d_time[stop_id, 0])
                - float(d_time[route.stops[-1], 0])
            )
        else:
            prev_s = route.stops[pos - 1]
            next_s = route.stops[pos]
            delta = (
                float(d_time[prev_s, stop_id])
                + float(d_time[stop_id, next_s])
                - float(d_time[prev_s, next_s])
            )
        cand_time = base_time + delta + dwell_inc
        if cand_time < best_time:
            best_time = cand_time
            best_pos = pos
    return best_pos, best_time


def insert_into_route(route: Route, pos: int, stop_id: int, weight: int) -> None:
    """Apply insertion returned by best_insertion_position in-place."""
    if pos == -2:
        idx = route.stops.index(stop_id)
        route.weights[idx] += weight
    else:
        route.stops.insert(pos, stop_id)
        route.weights.insert(pos, weight)


def try_reduce_buses(inst: SBRPInstance, sol: SBRPSolution, max_sec: float = 1.5) -> SBRPSolution:
    """Attempt to eliminate routes (smallest load first) by redistributing stops/weights."""
    import time
    deadline = time.perf_counter() + max_sec
    sol = sol.copy()
    sol.clean_empty_routes()
    m_t = inst.max_journey_time_sec

    improved = True
    while improved and len(sol.routes) > inst.min_buses_lower_bound and time.perf_counter() < deadline:
        improved = False
        # Sort routes by passenger load ascending to try eliminating lightest route first
        order = sorted(range(len(sol.routes)), key=lambda i: sol.routes[i].total_passengers)
        for r_idx in order:
            if time.perf_counter() >= deadline:
                break
            victim = sol.routes[r_idx]
            others = [r.copy() for i, r in enumerate(sol.routes) if i != r_idx]
            # Try reinserting all (stop, weight) items from victim (allowing split if needed)
            items = sorted(
                zip(victim.stops, victim.weights),
                key=lambda x: -x[1],
            )
            success = True
            for s, w in items:
                rem = w
                while rem > 0:
                    best_b = -1
                    best_pos = -1
                    best_inc = float("inf")
                    best_take = 0
                    for b_i, r in enumerate(others):
                        free_cap = inst.capacity - r.total_passengers
                        if free_cap <= 0:
                            continue
                        take = min(rem, free_cap)
                        old_t = calc_route_time(inst, r.stops, r.weights)
                        pos, new_t = best_insertion_position(inst, r, s, take)
                        if new_t <= m_t + EPS:
                            # Prefer taking full remaining weight, then smallest time increase
                            inc = (new_t - old_t) - (1000.0 if take == rem else 0.0)
                            if inc < best_inc:
                                best_inc = inc
                                best_b = b_i
                                best_pos = pos
                                best_take = take
                    if best_b == -1:
                        success = False
                        break
                    insert_into_route(others[best_b], best_pos, s, best_take)
                    rem -= best_take
                if not success:
                    break
            if success:
                for b_i, r in enumerate(others):
                    ns, nw, _ = optimize_route_2opt(inst, r.stops, r.weights)
                    others[b_i] = Route(stops=ns, weights=nw)
                sol.routes = others
                sol.clean_empty_routes()
                improved = True
                break
    return sol
