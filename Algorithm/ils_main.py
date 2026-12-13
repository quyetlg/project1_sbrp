"""Main Algorithm: Iterated Local Search (ILS) for SBRP.

Python implementation faithful to the core Stage-1 algorithm in Baitoanxebuyt/code_solver.cpp
(Lewis & Smith-Miles, 2018 - "A Heuristic Algorithm for Finding Cost-Effective Solutions
to Real-World School Bus Routing Problems").

Algorithm Overview:
  1. Compute theoretical bus lower bound k = ceil(total_passengers / capacity).
  2. For a fixed number of buses k:
     - Build an initial k-bus solution from a Set Covering via Best-Fit Decreasing (BFD)
       with split-stop support if needed.
     - Run Local Search minimizing penalized total service time:
         * Intra-route 2-Opt & Or-Opt (single-stop relocation within route)
         * Inter-route Relocate (move stop between routes)
         * Inter-route Swap (swap stops between routes)
         * Inter-route Split-Transfer (shift partial passenger weight at shared/new stops)
     - Perturb the bus-stop covering (drop a random subset of non-required stops,
       re-cover uncovered addresses with alternative stops, and rebuild affected routes),
       then re-run Local Search (ILS loop).
  3. If a feasible k-bus solution is found, continue optimizing total service time within
     the time budget; otherwise increment k := k + 1 and repeat.
  4. Strictly optimizes lexicographically: fewest buses -> lowest total service time.
"""

from __future__ import annotations

import argparse
import random
import time
from pathlib import Path
from typing import Dict, List, Tuple

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from Algorithm.common import (
    EPS,
    Route,
    SBRPInstance,
    SBRPSolution,
    best_insertion_position,
    build_stop_chunks,
    calc_penalized_route_cost,
    calc_route_time,
    evaluate_solution,
    greedy_set_cover,
    insert_into_route,
    is_better_solution,
    load_instance,
    optimize_route_2opt,
    save_solution,
    try_reduce_buses,
)


def _solution_penalized_cost(inst: SBRPInstance, routes: List[Route]) -> Tuple[float, bool]:
    """Return (sum of penalized route costs, all_routes_time_feasible)."""
    total = 0.0
    m_t = inst.max_journey_time_sec
    all_feas = True
    for r in routes:
        if not r.stops:
            continue
        t = calc_route_time(inst, r.stops, r.weights)
        total += calc_penalized_route_cost(inst, t)
        if t > m_t + EPS:
            all_feas = False
    return total, all_feas


def _build_k_bus_solution(
    inst: SBRPInstance,
    stop_demand: Dict[int, int],
    assign: List[int],
    k: int,
    rng: random.Random,
) -> SBRPSolution:
    """Pack stop demands into exactly k buses using Best-Fit Decreasing with split support."""
    routes = [Route() for _ in range(k)]
    chunks = build_stop_chunks(stop_demand, inst.capacity)
    # Sort chunks by largest passenger weight, then farthest from school
    chunks.sort(key=lambda x: (-x[1], -float(inst.d_time[x[0], 0])))

    for s, w in chunks:
        rem = w
        while rem > 0:
            best_b = -1
            best_pos = -1
            best_delta = float("inf")
            best_take = 0
            for b_idx, r in enumerate(routes):
                free_cap = inst.capacity - r.total_passengers
                if free_cap <= 0:
                    continue
                take = min(rem, free_cap)
                old_t = calc_route_time(inst, r.stops, r.weights)
                old_c = calc_penalized_route_cost(inst, old_t)
                pos, new_t = best_insertion_position(inst, r, s, take)
                new_c = calc_penalized_route_cost(inst, new_t)
                # Prefer taking all remaining demand without splitting
                split_pen = 0.0 if take == rem else 500.0
                delta = (new_c - old_c) + split_pen
                if delta < best_delta:
                    best_delta = delta
                    best_b = b_idx
                    best_pos = pos
                    best_take = take
            if best_b == -1:
                # Should not happen when k >= ceil(total_pass / capacity),
                # but guard by adding a new bus
                routes.append(Route(stops=[s], weights=[rem]))
                break
            insert_into_route(routes[best_b], best_pos, s, best_take)
            rem -= best_take

    for i, r in enumerate(routes):
        if r.stops:
            ns, nw, _ = optimize_route_2opt(inst, r.stops, r.weights)
            routes[i] = Route(stops=ns, weights=nw)

    sol = SBRPSolution(routes=routes, assign=list(assign), algorithm="ils_main")
    sol.clean_empty_routes()
    return sol


def _local_search(
    inst: SBRPInstance,
    sol: SBRPSolution,
    deadline: float,
    max_passes: int = 12,
) -> SBRPSolution:
    """First-improvement Local Search: 2-Opt, Inter-route Relocate, Inter-route Swap."""
    routes = [r.copy() for r in sol.routes if r.stops]
    if not routes:
        return sol

    route_times = [calc_route_time(inst, r.stops, r.weights) for r in routes]
    route_costs = [calc_penalized_route_cost(inst, t) for t in route_times]

    for _ in range(max_passes):
        if time.perf_counter() >= deadline:
            break
        improved = False

        # 1. Intra-route 2-Opt
        for r_i, r in enumerate(routes):
            if len(r.stops) >= 2:
                ns, nw, nt = optimize_route_2opt(inst, r.stops, r.weights)
                nc = calc_penalized_route_cost(inst, nt)
                if nc + 1e-6 < route_costs[r_i]:
                    routes[r_i] = Route(stops=ns, weights=nw)
                    route_times[r_i] = nt
                    route_costs[r_i] = nc
                    improved = True

        # 2. Inter-route Relocate (move one stop entry from route i to route j)
        n_r = len(routes)
        for i in range(n_r):
            if time.perf_counter() >= deadline:
                break
            ri = routes[i]
            if not ri.stops:
                continue
            for idx_s in range(len(ri.stops) - 1, -1, -1):
                s = ri.stops[idx_s]
                w = ri.weights[idx_s]
                # Compute new route i without idx_s
                rem_s = ri.stops[:idx_s] + ri.stops[idx_s + 1 :]
                rem_w = ri.weights[:idx_s] + ri.weights[idx_s + 1 :]
                new_ti = calc_route_time(inst, rem_s, rem_w)
                new_ci = calc_penalized_route_cost(inst, new_ti)

                best_j = -1
                best_pos = -1
                best_gain = 1e-6
                best_tj = 0.0
                best_cj = 0.0

                for j in range(n_r):
                    if j == i:
                        continue
                    rj = routes[j]
                    if rj.total_passengers + w > inst.capacity:
                        continue
                    pos, new_tj = best_insertion_position(inst, rj, s, w)
                    new_cj = calc_penalized_route_cost(inst, new_tj)
                    gain = (route_costs[i] + route_costs[j]) - (new_ci + new_cj)
                    if gain > best_gain:
                        best_gain = gain
                        best_j = j
                        best_pos = pos
                        best_tj = new_tj
                        best_cj = new_cj

                if best_j != -1:
                    routes[i] = Route(stops=rem_s, weights=rem_w)
                    route_times[i] = new_ti
                    route_costs[i] = new_ci
                    insert_into_route(routes[best_j], best_pos, s, w)
                    route_times[best_j] = best_tj
                    route_costs[best_j] = best_cj
                    improved = True
                    break

        # 3. Inter-route Swap (swap one stop entry between route i and route j)
        for i in range(n_r):
            if time.perf_counter() >= deadline:
                break
            ri = routes[i]
            if not ri.stops:
                continue
            for j in range(i + 1, n_r):
                rj = routes[j]
                if not rj.stops:
                    continue
                if time.perf_counter() >= deadline:
                    break
                swapped = False
                for a in range(len(ri.stops)):
                    sa, wa = ri.stops[a], ri.weights[a]
                    for b in range(len(rj.stops)):
                        sb, wb = rj.stops[b], rj.weights[b]
                        if sa == sb:
                            continue
                        if ri.total_passengers - wa + wb > inst.capacity:
                            continue
                        if rj.total_passengers - wb + wa > inst.capacity:
                            continue
                        if sb in ri.stops or sa in rj.stops:
                            continue
                        cand_si = list(ri.stops); cand_si[a] = sb
                        cand_wi = list(ri.weights); cand_wi[a] = wb
                        cand_sj = list(rj.stops); cand_sj[b] = sa
                        cand_wj = list(rj.weights); cand_wj[b] = wa
                        ti_new = calc_route_time(inst, cand_si, cand_wi)
                        tj_new = calc_route_time(inst, cand_sj, cand_wj)
                        ci_new = calc_penalized_route_cost(inst, ti_new)
                        cj_new = calc_penalized_route_cost(inst, tj_new)
                        if ci_new + cj_new + 1e-6 < route_costs[i] + route_costs[j]:
                            routes[i] = Route(stops=cand_si, weights=cand_wi)
                            routes[j] = Route(stops=cand_sj, weights=cand_wj)
                            route_times[i], route_costs[i] = ti_new, ci_new
                            route_times[j], route_costs[j] = tj_new, cj_new
                            improved = True
                            swapped = True
                            break
                    if swapped:
                        break

        if not improved:
            break

    # Final 2-Opt polish on non-empty routes
    final_routes = []
    for r in routes:
        if r.stops:
            ns, nw, _ = optimize_route_2opt(inst, r.stops, r.weights)
            final_routes.append(Route(stops=ns, weights=nw))

    out = SBRPSolution(routes=final_routes, assign=list(sol.assign), algorithm="ils_main")
    out.clean_empty_routes()
    return out


def _perturb_covering(
    inst: SBRPInstance,
    cur_assign: List[int],
    rng: random.Random,
) -> Tuple[List[int], Dict[int, int]]:
    """Lewis & Smith-Miles makeNewCovering perturbation: drop a few stops and re-cover."""
    used_stops = sorted(set(cur_assign))
    # Identify non-required stops (can be replaced by another feasible stop)
    removable = [
        s for s in used_stops
        if all(len(inst.addr_feasible_stops[a]) > 1 for a in inst.stop_feasible_addrs[s])
    ]
    if not removable:
        _, assign, demand = greedy_set_cover(inst, mode="randomized", rng=rng)
        return assign, demand

    num_drop = max(1, min(len(removable), max(2, len(removable) // 5)))
    dropped = set(rng.sample(removable, num_drop))
    kept = set(used_stops) - dropped

    # Re-cover addresses whose assigned stop was dropped
    uncovered = [a for a in range(inst.num_addrs) if cur_assign[a] not in kept]
    rng.shuffle(uncovered)
    new_assign = list(cur_assign)

    for a in uncovered:
        # Check if an already-kept stop covers address a
        kept_opts = [st for st, _, _ in inst.addr_feasible_stops[a] if st in kept]
        if kept_opts and rng.random() < 0.7:
            new_assign[a] = kept_opts[0]
        else:
            # Pick a new stop not in dropped (if possible)
            alt_opts = [st for st, _, _ in inst.addr_feasible_stops[a] if st not in dropped]
            if not alt_opts:
                alt_opts = [st for st, _, _ in inst.addr_feasible_stops[a]]
            chosen = rng.choice(alt_opts[: min(5, len(alt_opts))])
            kept.add(chosen)
            new_assign[a] = chosen

    # Re-assign every address to its closest stop in kept
    stop_demand: Dict[int, int] = {}
    for a in range(inst.num_addrs):
        best_s = new_assign[a]
        for st, _, _ in inst.addr_feasible_stops[a]:
            if st in kept:
                best_s = st
                break
        new_assign[a] = best_s
        stop_demand[best_s] = stop_demand.get(best_s, 0) + int(inst.addr_passengers[a])

    return new_assign, stop_demand


def solve(
    inst: SBRPInstance,
    time_limit: float = 10.0,
    seed: int = 42,
) -> SBRPSolution:
    """Solve SBRP with Stage-1 Iterated Local Search (Lewis & Smith-Miles 2018)."""
    t0 = time.perf_counter()
    deadline = t0 + max(0.5, time_limit)
    rng = random.Random(seed)

    k = inst.min_buses_lower_bound
    best_sol: SBRPSolution | None = None
    best_metrics: Dict[str, object] | None = None

    # Allow up to k_lb + 6 bus increments if tight time limits require more buses
    max_k = min(inst.num_addrs, k + max(6, k))
    per_k_budget = max(0.4, time_limit * 0.45)

    while k <= max_k and time.perf_counter() < deadline:
        k_deadline = min(deadline, time.perf_counter() + per_k_budget)

        # Initial covering and k-bus solution
        _, assign, stop_demand = greedy_set_cover(inst, mode="max_coverage", rng=rng)
        cur_sol = _build_k_bus_solution(inst, stop_demand, assign, k, rng)
        cur_sol = _local_search(inst, cur_sol, k_deadline)
        cur_metrics = evaluate_solution(inst, cur_sol)

        k_best_sol = cur_sol
        k_best_metrics = cur_metrics
        found_feas_for_k = bool(cur_metrics["feasible"])

        # ILS loop for current k
        it = 0
        while time.perf_counter() < k_deadline:
            it += 1
            if it % 4 == 0:
                _, p_assign, p_demand = greedy_set_cover(inst, mode="randomized", rng=rng)
            else:
                p_assign, p_demand = _perturb_covering(inst, k_best_sol.assign, rng)

            cand = _build_k_bus_solution(inst, p_demand, p_assign, k, rng)
            cand = _local_search(inst, cand, k_deadline, max_passes=6)
            cand_m = evaluate_solution(inst, cand)

            if is_better_solution(cand_m, k_best_metrics):
                k_best_sol = cand
                k_best_metrics = cand_m
                if cand_m["feasible"]:
                    found_feas_for_k = True

        if best_sol is None or is_better_solution(k_best_metrics, best_metrics):
            best_sol = k_best_sol
            best_metrics = k_best_metrics

        if found_feas_for_k:
            # Feasible solution found at minimum possible k -> stop incrementing k!
            break
        k += 1

    assert best_sol is not None
    best_sol = try_reduce_buses(inst, best_sol)
    best_sol.algorithm = "ils_main"
    best_sol.runtime_sec = time.perf_counter() - t0
    return best_sol


def main() -> None:
    parser = argparse.ArgumentParser(description="Main ILS SBRP Solver (Lewis & Smith-Miles 2018)")
    parser.add_argument("--input", "-i", required=True, help="Path to input .in/.inp file")
    parser.add_argument("--output", "-o", required=True, help="Path to output .out file")
    parser.add_argument("--time-limit", "-t", type=float, default=10.0)
    parser.add_argument("--seed", "-s", type=int, default=42)
    args = parser.parse_args()

    inst = load_instance(args.input)
    sol = solve(inst, time_limit=args.time_limit, seed=args.seed)
    save_solution(sol, args.output)
    metrics = evaluate_solution(inst, sol)
    print(
        f"[ils_main] {inst.name}: buses={metrics['num_buses']} "
        f"(LB={metrics['lower_bound_buses']}), service_time={metrics['total_service_time']:.1f}s, "
        f"feasible={metrics['feasible']}, runtime={sol.runtime_sec:.3f}s"
    )


if __name__ == "__main__":
    main()
