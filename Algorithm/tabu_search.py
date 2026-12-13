"""Metaheuristic 1: Tabu Search (TS) for SBRP.

Algorithm Overview:
  1. Warm start: Run both Greedy Nearest Neighbor and Greedy Savings, pick the
     lexicographically better feasible solution as initial solution.
  2. Tabu Search loop (within time_limit):
     - Explores candidate moves across 3 neighborhoods:
         (a) Inter-route Relocate: move a stop (s, w) from route r1 to route r2
             (strongly rewarded if r1 becomes empty -> reduces number of buses!).
         (b) Inter-route Swap: swap stop (s1, w1) on route r1 with (s2, w2) on route r2.
         (c) Stop-Covering Swap (diversification when stagnating): replace a stop in
             the covering with an alternative feasible stop and re-optimize routes.
     - Tabu List: stores forbidden attributes (stop_id, route_idx) with dynamic
       tabu tenure to escape local optima.
     - Aspiration Criterion: overrides tabu status whenever a move strictly improves
       the global best solution under lexicographic order (fewest buses -> lowest time).
     - Periodic intra-route 2-Opt polish & bus reduction attempt.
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
    calc_route_time,
    evaluate_solution,
    insert_into_route,
    is_better_solution,
    load_instance,
    optimize_route_2opt,
    save_solution,
    try_reduce_buses,
)
from Algorithm.greedy_nearest_neighbor import solve as greedy_nn_solve
from Algorithm.greedy_savings import solve as greedy_sav_solve


def _lex_eval_routes(inst: SBRPInstance, routes: List[Route]) -> Tuple[int, float]:
    """Fast (num_buses, total_service_time) for feasible routes."""
    nb = 0
    tot = 0.0
    for r in routes:
        if r.stops:
            nb += 1
            tot += calc_route_time(inst, r.stops, r.weights)
    return nb, tot


def solve(
    inst: SBRPInstance,
    time_limit: float = 10.0,
    seed: int = 42,
) -> SBRPSolution:
    """Solve SBRP using Tabu Search with Relocate, Swap, and 2-Opt."""
    t0 = time.perf_counter()
    deadline = t0 + max(0.5, time_limit)
    rng = random.Random(seed)
    m_t = inst.max_journey_time_sec

    # 1. Warm start from the better of the two greedy heuristics
    s1 = greedy_nn_solve(inst, time_limit=1.0, seed=seed)
    s2 = greedy_sav_solve(inst, time_limit=1.0, seed=seed)
    m1 = evaluate_solution(inst, s1)
    m2 = evaluate_solution(inst, s2)
    cur_sol = s1.copy() if is_better_solution(m1, m2) else s2.copy()
    cur_sol.clean_empty_routes()

    best_sol = cur_sol.copy()
    best_metrics = evaluate_solution(inst, best_sol)

    # Tabu memory: maps (stop_id, target_route_idx) -> iteration until tabu expires
    tabu_until: Dict[Tuple[int, int], int] = {}
    base_tenure = max(5, min(20, len(cur_sol.routes) * 2 + 3))

    iteration = 0
    no_improve = 0
    BUS_WEIGHT = m_t * 10.0 + 100_000.0

    while time.perf_counter() < deadline:
        iteration += 1
        routes = cur_sol.routes
        n_r = len(routes)
        if n_r <= 1:
            # Single-bus instance: just polish with 2-Opt and stop
            if n_r == 1:
                ns, nw, _ = optimize_route_2opt(inst, routes[0].stops, routes[0].weights)
                routes[0] = Route(stops=ns, weights=nw)
                cm = evaluate_solution(inst, cur_sol)
                if is_better_solution(cm, best_metrics):
                    best_sol = cur_sol.copy()
                    best_metrics = cm
            break

        route_times = [calc_route_time(inst, r.stops, r.weights) for r in routes]
        cur_nb = len(routes)
        cur_tot = sum(route_times)

        best_move = None
        best_move_delta = float("inf")

        # Sample neighborhood if routes are large to keep iterations snappy
        max_checks = 450
        checks = 0

        # Neighborhood A: Inter-route Relocate
        r_indices = list(range(n_r))
        rng.shuffle(r_indices)
        for i in r_indices:
            if checks >= max_checks or time.perf_counter() >= deadline:
                break
            ri = routes[i]
            if not ri.stops:
                continue
            for idx_s in range(len(ri.stops)):
                if checks >= max_checks:
                    break
                s = ri.stops[idx_s]
                w = ri.weights[idx_s]
                rem_s = ri.stops[:idx_s] + ri.stops[idx_s + 1 :]
                rem_w = ri.weights[:idx_s] + ri.weights[idx_s + 1 :]
                new_ti = calc_route_time(inst, rem_s, rem_w)
                emptied_bus = len(rem_s) == 0

                for j in range(n_r):
                    if j == i:
                        continue
                    rj = routes[j]
                    if rj.total_passengers + w > inst.capacity:
                        continue
                    checks += 1
                    pos, new_tj = best_insertion_position(inst, rj, s, w)
                    if new_tj > m_t + EPS:
                        continue

                    new_nb = cur_nb - (1 if emptied_bus else 0)
                    new_tot = cur_tot - route_times[i] - route_times[j] + new_ti + new_tj
                    delta = (new_nb - cur_nb) * BUS_WEIGHT + (new_tot - cur_tot)

                    is_tabu = tabu_until.get((s, j), 0) > iteration
                    aspiration = (
                        new_nb < int(best_metrics["num_buses"])
                        or (
                            new_nb == int(best_metrics["num_buses"])
                            and new_tot + 1e-6 < float(best_metrics["total_service_time"])
                        )
                    )
                    if is_tabu and not aspiration:
                        continue
                    if delta < best_move_delta:
                        best_move_delta = delta
                        best_move = ("relocate", i, idx_s, j, pos, s, w)

        # Neighborhood B: Inter-route Swap (sampled pairs)
        swap_budget = 250
        for _ in range(swap_budget):
            if time.perf_counter() >= deadline or n_r < 2:
                break
            i, j = rng.sample(range(n_r), 2)
            ri, rj = routes[i], routes[j]
            if not ri.stops or not rj.stops:
                continue
            a = rng.randrange(len(ri.stops))
            b = rng.randrange(len(rj.stops))
            sa, wa = ri.stops[a], ri.weights[a]
            sb, wb = rj.stops[b], rj.weights[b]
            if sa == sb or sb in ri.stops or sa in rj.stops:
                continue
            if ri.total_passengers - wa + wb > inst.capacity:
                continue
            if rj.total_passengers - wb + wa > inst.capacity:
                continue

            cand_si = list(ri.stops); cand_si[a] = sb
            cand_wi = list(ri.weights); cand_wi[a] = wb
            cand_sj = list(rj.stops); cand_sj[b] = sa
            cand_wj = list(rj.weights); cand_wj[b] = wa
            new_ti = calc_route_time(inst, cand_si, cand_wi)
            if new_ti > m_t + EPS:
                continue
            new_tj = calc_route_time(inst, cand_sj, cand_wj)
            if new_tj > m_t + EPS:
                continue

            new_tot = cur_tot - route_times[i] - route_times[j] + new_ti + new_tj
            delta = new_tot - cur_tot
            is_tabu = (
                tabu_until.get((sa, j), 0) > iteration
                or tabu_until.get((sb, i), 0) > iteration
            )
            aspiration = (
                cur_nb < int(best_metrics["num_buses"])
                or (
                    cur_nb == int(best_metrics["num_buses"])
                    and new_tot + 1e-6 < float(best_metrics["total_service_time"])
                )
            )
            if is_tabu and not aspiration:
                continue
            if delta < best_move_delta:
                best_move_delta = delta
                best_move = ("swap", i, a, j, b, sa, wa, sb, wb)

        if best_move is None:
            no_improve += 1
            if no_improve > 10:
                break
            continue

        tenure = base_tenure + rng.randint(0, 4)
        if best_move[0] == "relocate":
            _, i, idx_s, j, pos, s, w = best_move
            routes[i].stops.pop(idx_s)
            routes[i].weights.pop(idx_s)
            insert_into_route(routes[j], pos, s, w)
            tabu_until[(s, i)] = iteration + tenure
            # 2-Opt polish on modified routes
            for r_id in (i, j):
                if routes[r_id].stops:
                    ns, nw, _ = optimize_route_2opt(inst, routes[r_id].stops, routes[r_id].weights)
                    routes[r_id] = Route(stops=ns, weights=nw)
            cur_sol.clean_empty_routes()
        else:
            _, i, a, j, b, sa, wa, sb, wb = best_move
            routes[i].stops[a] = sb
            routes[i].weights[a] = wb
            routes[j].stops[b] = sa
            routes[j].weights[b] = wa
            tabu_until[(sa, i)] = iteration + tenure
            tabu_until[(sb, j)] = iteration + tenure
            for r_id in (i, j):
                ns, nw, _ = optimize_route_2opt(inst, routes[r_id].stops, routes[r_id].weights)
                routes[r_id] = Route(stops=ns, weights=nw)

        cm = evaluate_solution(inst, cur_sol)
        if is_better_solution(cm, best_metrics):
            best_sol = cur_sol.copy()
            best_metrics = cm
            no_improve = 0
        else:
            no_improve += 1

        # Diversification: attempt bus reduction if stagnating
        if no_improve > 0 and no_improve % 25 == 0:
            reduced = try_reduce_buses(inst, cur_sol)
            rm = evaluate_solution(inst, reduced)
            if is_better_solution(rm, best_metrics):
                best_sol = reduced.copy()
                best_metrics = rm
                cur_sol = reduced.copy()
                no_improve = 0

    best_sol = try_reduce_buses(inst, best_sol)
    best_sol.algorithm = "tabu_search"
    best_sol.runtime_sec = time.perf_counter() - t0
    best_sol.metadata["iterations"] = iteration
    return best_sol


def main() -> None:
    parser = argparse.ArgumentParser(description="Metaheuristic 1: Tabu Search SBRP Solver")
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
        f"[tabu_search] {inst.name}: buses={metrics['num_buses']} "
        f"(LB={metrics['lower_bound_buses']}), service_time={metrics['total_service_time']:.1f}s, "
        f"feasible={metrics['feasible']}, runtime={sol.runtime_sec:.3f}s"
    )


if __name__ == "__main__":
    main()
