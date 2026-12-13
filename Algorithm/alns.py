"""Metaheuristic 2: Adaptive Large Neighborhood Search (ALNS) for SBRP.

Algorithm Overview (Ropke & Pisinger, 2006 adapted to Open-Start SBRP):
  1. Initial solution: Best of Greedy Nearest Neighbor and Greedy Savings.
  2. Destroy Operators (selected adaptively via roulette-wheel weights):
     - D0 (random_removal): Remove q random stop visits across routes.
     - D1 (worst_removal): Remove q stop visits with highest marginal service-time cost.
     - D2 (shaw_removal): Remove q temporally/spatially related stop visits.
     - D3 (route_removal): Remove an entire route (biased toward lightest route) to
       actively drive down the total number of buses!
  3. Repair Operators (selected adaptively via roulette-wheel weights):
     - R0 (greedy_insertion): Sequentially insert removed items into the feasible position
       causing minimal service-time increase (opening a new bus only if necessary).
     - R1 (regret2_insertion): Insert the item with maximum 2-regret (2nd-best minus
       1st-best insertion cost) first, preventing late-stage forced bus openings.
  4. Acceptance & Adaptation:
     - Simulated Annealing acceptance criterion over lexicographic scalarized objective
       (W_bus * num_buses + total_service_time).
     - Adaptive operator weight updates every segment (scores sigma1 > sigma2 > sigma3).
"""

from __future__ import annotations

import argparse
import math
import random
import time
from pathlib import Path
from typing import List, Tuple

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


def _roulette_select(weights: List[float], rng: random.Random) -> int:
    total = sum(weights)
    r = rng.random() * total
    acc = 0.0
    for i, w in enumerate(weights):
        acc += w
        if r <= acc:
            return i
    return len(weights) - 1


def _destroy_random(routes: List[Route], q: int, rng: random.Random) -> Tuple[List[Route], List[Tuple[int, int]]]:
    new_routes = [r.copy() for r in routes]
    removed: List[Tuple[int, int]] = []
    for _ in range(q):
        non_empty = [i for i, r in enumerate(new_routes) if r.stops]
        if not non_empty:
            break
        ri = rng.choice(non_empty)
        idx = rng.randrange(len(new_routes[ri].stops))
        removed.append((new_routes[ri].stops.pop(idx), new_routes[ri].weights.pop(idx)))
    new_routes = [r for r in new_routes if r.stops]
    return new_routes, removed


def _destroy_worst(
    inst: SBRPInstance, routes: List[Route], q: int, rng: random.Random
) -> Tuple[List[Route], List[Tuple[int, int]]]:
    new_routes = [r.copy() for r in routes]
    removed: List[Tuple[int, int]] = []
    for _ in range(q):
        candidates: List[Tuple[float, int, int]] = []
        for ri, r in enumerate(new_routes):
            if not r.stops:
                continue
            base_t = calc_route_time(inst, r.stops, r.weights)
            for idx in range(len(r.stops)):
                rem_s = r.stops[:idx] + r.stops[idx + 1 :]
                rem_w = r.weights[:idx] + r.weights[idx + 1 :]
                saving = base_t - calc_route_time(inst, rem_s, rem_w)
                candidates.append((saving, ri, idx))
        if not candidates:
            break
        candidates.sort(key=lambda x: -x[0])
        # Randomized worst selection (power-law bias toward worst)
        pick = int((rng.random() ** 3) * len(candidates))
        _, ri, idx = candidates[pick]
        removed.append((new_routes[ri].stops.pop(idx), new_routes[ri].weights.pop(idx)))
    new_routes = [r for r in new_routes if r.stops]
    return new_routes, removed


def _destroy_shaw(
    inst: SBRPInstance, routes: List[Route], q: int, rng: random.Random
) -> Tuple[List[Route], List[Tuple[int, int]]]:
    new_routes = [r.copy() for r in routes]
    removed: List[Tuple[int, int]] = []
    non_empty = [i for i, r in enumerate(new_routes) if r.stops]
    if not non_empty:
        return new_routes, removed

    # Seed stop
    ri = rng.choice(non_empty)
    idx = rng.randrange(len(new_routes[ri].stops))
    seed_s = new_routes[ri].stops.pop(idx)
    seed_w = new_routes[ri].weights.pop(idx)
    removed.append((seed_s, seed_w))

    d_time = inst.d_time
    while len(removed) < q:
        ref_s = rng.choice(removed)[0]
        cands: List[Tuple[float, int, int]] = []
        for r_i, r in enumerate(new_routes):
            for j, s in enumerate(r.stops):
                rel = float(d_time[ref_s, s]) + float(d_time[s, ref_s])
                cands.append((rel, r_i, j))
        if not cands:
            break
        cands.sort(key=lambda x: x[0])
        pick = int((rng.random() ** 3) * len(cands))
        _, r_i, j = cands[pick]
        removed.append((new_routes[r_i].stops.pop(j), new_routes[r_i].weights.pop(j)))

    new_routes = [r for r in new_routes if r.stops]
    return new_routes, removed


def _destroy_route(routes: List[Route], rng: random.Random) -> Tuple[List[Route], List[Tuple[int, int]]]:
    if not routes:
        return [], []
    new_routes = [r.copy() for r in routes]
    # Bias heavily toward removing the lightest route to eliminate a bus
    order = sorted(range(len(new_routes)), key=lambda i: new_routes[i].total_passengers)
    pick_idx = order[0] if rng.random() < 0.7 else rng.choice(order)
    victim = new_routes.pop(pick_idx)
    removed = list(zip(victim.stops, victim.weights))
    return new_routes, removed


def _repair_greedy(
    inst: SBRPInstance,
    routes: List[Route],
    removed: List[Tuple[int, int]],
    rng: random.Random,
) -> List[Route]:
    routes = [r.copy() for r in routes]
    m_t = inst.max_journey_time_sec
    items = list(removed)
    rng.shuffle(items)
    # Sort heavier items slightly earlier to pack capacity tightly
    items.sort(key=lambda x: -x[1])

    for s, w in items:
        rem = w
        while rem > 0:
            best_b = -1
            best_pos = -1
            best_delta = float("inf")
            best_take = 0
            for b_i, r in enumerate(routes):
                free_cap = inst.capacity - r.total_passengers
                if free_cap <= 0:
                    continue
                take = min(rem, free_cap)
                old_t = calc_route_time(inst, r.stops, r.weights)
                pos, new_t = best_insertion_position(inst, r, s, take)
                if new_t <= m_t + EPS:
                    # Prefer taking all remaining weight without splitting
                    delta = (new_t - old_t) - (2000.0 if take == rem else 0.0)
                    if delta < best_delta:
                        best_delta = delta
                        best_b = b_i
                        best_pos = pos
                        best_take = take
            if best_b != -1:
                insert_into_route(routes[best_b], best_pos, s, best_take)
                rem -= best_take
            else:
                take = min(rem, inst.capacity)
                routes.append(Route(stops=[s], weights=[take]))
                rem -= take
    return routes


def _repair_regret2(
    inst: SBRPInstance,
    routes: List[Route],
    removed: List[Tuple[int, int]],
) -> List[Route]:
    routes = [r.copy() for r in routes]
    m_t = inst.max_journey_time_sec
    unplaced = list(removed)
    NEW_BUS_COST = m_t * 5.0 + 50_000.0

    while unplaced:
        best_item_idx = -1
        best_regret = -1e18
        best_action = None  # (route_idx or -1 for new bus, pos)

        for idx, (s, w) in enumerate(unplaced):
            # Find 1st and 2nd best insertion costs into existing buses
            costs: List[Tuple[float, int, int]] = []
            for b_i, r in enumerate(routes):
                if r.total_passengers + w > inst.capacity:
                    continue
                old_t = calc_route_time(inst, r.stops, r.weights)
                pos, new_t = best_insertion_position(inst, r, s, w)
                if new_t <= m_t + EPS:
                    costs.append((new_t - old_t, b_i, pos))
            costs.sort(key=lambda x: x[0])

            if not costs:
                # Must open a new bus (or split); handle with highest priority
                regret = NEW_BUS_COST
                action = (-1, 0)
            elif len(costs) == 1:
                regret = NEW_BUS_COST - costs[0][0]
                action = (costs[0][1], costs[0][2])
            else:
                regret = costs[1][0] - costs[0][0]
                action = (costs[0][1], costs[0][2])

            if regret > best_regret:
                best_regret = regret
                best_item_idx = idx
                best_action = action

        s, w = unplaced.pop(best_item_idx)
        assert best_action is not None
        b_i, pos = best_action
        if b_i == -1:
            # Try splitting across existing buses before opening a new bus
            rem = w
            for r in routes:
                free_cap = inst.capacity - r.total_passengers
                if free_cap <= 0 or rem <= 0:
                    continue
                take = min(rem, free_cap)
                p_ins, new_t = best_insertion_position(inst, r, s, take)
                if new_t <= m_t + EPS:
                    insert_into_route(r, p_ins, s, take)
                    rem -= take
            while rem > 0:
                take = min(rem, inst.capacity)
                routes.append(Route(stops=[s], weights=[take]))
                rem -= take
        else:
            insert_into_route(routes[b_i], pos, s, w)

    return routes


def solve(
    inst: SBRPInstance,
    time_limit: float = 10.0,
    seed: int = 42,
) -> SBRPSolution:
    """Solve SBRP using Adaptive Large Neighborhood Search (ALNS)."""
    t0 = time.perf_counter()
    deadline = t0 + max(0.5, time_limit)
    rng = random.Random(seed)
    m_t = inst.max_journey_time_sec

    # 1. Warm start from best greedy solution
    s1 = greedy_nn_solve(inst, time_limit=1.0, seed=seed)
    s2 = greedy_sav_solve(inst, time_limit=1.0, seed=seed)
    m1 = evaluate_solution(inst, s1)
    m2 = evaluate_solution(inst, s2)
    cur_sol = s1.copy() if is_better_solution(m1, m2) else s2.copy()
    cur_sol.clean_empty_routes()

    best_sol = cur_sol.copy()
    best_metrics = evaluate_solution(inst, best_sol)

    BUS_WEIGHT = m_t * 10.0 + 100_000.0

    def scalar_cost(metrics: dict) -> float:
        return int(metrics["num_buses"]) * BUS_WEIGHT + float(metrics["total_service_time"])

    cur_metrics = evaluate_solution(inst, cur_sol)
    cur_val = scalar_cost(cur_metrics)
    best_val = scalar_cost(best_metrics)

    # Adaptive weights for 4 destroy & 2 repair operators
    d_weights = [1.0, 1.0, 1.0, 1.2]
    r_weights = [1.0, 1.0]
    d_scores = [0.0] * 4
    r_scores = [0.0] * 2
    d_uses = [0] * 4
    r_uses = [0] * 2

    segment_len = 25
    reaction = 0.2
    temp = max(50.0, float(best_metrics["total_service_time"]) * 0.05)
    cooling = 0.992

    iteration = 0
    while time.perf_counter() < deadline:
        iteration += 1
        total_visits = sum(len(r.stops) for r in cur_sol.routes)
        if total_visits <= 1:
            break

        q = max(2, min(15, int(total_visits * rng.uniform(0.12, 0.35))))
        d_idx = _roulette_select(d_weights, rng)
        r_idx = _roulette_select(r_weights, rng)
        d_uses[d_idx] += 1
        r_uses[r_idx] += 1

        # Destroy
        if d_idx == 0:
            partial, removed = _destroy_random(cur_sol.routes, q, rng)
        elif d_idx == 1:
            partial, removed = _destroy_worst(inst, cur_sol.routes, q, rng)
        elif d_idx == 2:
            partial, removed = _destroy_shaw(inst, cur_sol.routes, q, rng)
        else:
            partial, removed = _destroy_route(cur_sol.routes, rng)

        # Repair
        if r_idx == 0:
            cand_routes = _repair_greedy(inst, partial, removed, rng)
        else:
            cand_routes = _repair_regret2(inst, partial, removed)

        # Light 2-Opt polish on repaired routes
        polished: List[Route] = []
        for r in cand_routes:
            if r.stops:
                ns, nw, _ = optimize_route_2opt(inst, r.stops, r.weights)
                polished.append(Route(stops=ns, weights=nw))

        cand_sol = SBRPSolution(routes=polished, assign=list(cur_sol.assign), algorithm="alns")
        cand_m = evaluate_solution(inst, cand_sol)
        if not cand_m["feasible"]:
            temp *= cooling
            continue

        cand_val = scalar_cost(cand_m)
        delta = cand_val - cur_val

        # Simulated Annealing acceptance
        accepted = False
        if is_better_solution(cand_m, best_metrics):
            best_sol = cand_sol.copy()
            best_metrics = cand_m
            best_val = cand_val
            cur_sol = cand_sol
            cur_metrics = cand_m
            cur_val = cand_val
            d_scores[d_idx] += 15.0  # sigma1: new global best
            r_scores[r_idx] += 15.0
            accepted = True
        elif delta < 0:
            cur_sol = cand_sol
            cur_metrics = cand_m
            cur_val = cand_val
            d_scores[d_idx] += 6.0  # sigma2: improved current
            r_scores[r_idx] += 6.0
            accepted = True
        elif temp > 1e-3 and cand_m["num_buses"] <= cur_metrics["num_buses"]:
            prob = math.exp(-delta / max(temp, 1e-6))
            if rng.random() < prob:
                cur_sol = cand_sol
                cur_metrics = cand_m
                cur_val = cand_val
                d_scores[d_idx] += 2.0  # sigma3: accepted worse
                r_scores[r_idx] += 2.0
                accepted = True

        temp *= cooling

        # Adaptive weight update per segment
        if iteration % segment_len == 0:
            for i in range(len(d_weights)):
                if d_uses[i] > 0:
                    d_weights[i] = max(
                        0.1, (1.0 - reaction) * d_weights[i] + reaction * (d_scores[i] / d_uses[i])
                    )
                d_scores[i] = 0.0
                d_uses[i] = 0
            for i in range(len(r_weights)):
                if r_uses[i] > 0:
                    r_weights[i] = max(
                        0.1, (1.0 - reaction) * r_weights[i] + reaction * (r_scores[i] / r_uses[i])
                    )
                r_scores[i] = 0.0
                r_uses[i] = 0

    best_sol = try_reduce_buses(inst, best_sol)
    best_sol.algorithm = "alns"
    best_sol.runtime_sec = time.perf_counter() - t0
    best_sol.metadata["iterations"] = iteration
    return best_sol


def main() -> None:
    parser = argparse.ArgumentParser(description="Metaheuristic 2: ALNS SBRP Solver")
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
        f"[alns] {inst.name}: buses={metrics['num_buses']} "
        f"(LB={metrics['lower_bound_buses']}), service_time={metrics['total_service_time']:.1f}s, "
        f"feasible={metrics['feasible']}, runtime={sol.runtime_sec:.3f}s"
    )


if __name__ == "__main__":
    main()
