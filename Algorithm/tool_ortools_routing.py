"""Tool 1: Google OR-Tools Routing Solver (VRP with Open-Start & Lexicographic Objective).

Strategy:
  1. Bus Stop Selection: Greedy Max-Coverage Set Cover to choose active stops and assign
     addresses within m_w.
  2. Open-Start VRP Modeling in Google OR-Tools (pywrapcp.RoutingModel):
     - Node 0: School (end depot for every bus).
     - Node 1: Virtual open-start node (start depot for every bus, transit time = 0 to any stop).
     - Nodes 2..M+1: Stop demand chunks (s, w) with w <= capacity.
     - Transit time from node u to node v:
         * u == virtual_start -> v (stop): dwell(v)  [open-start: no deadhead drive to 1st stop]
         * u (stop) -> v (stop): d_time[stop(u), stop(v)] + dwell(v)
         * u (stop) -> school (0): d_time[stop(u), 0]
     - Capacity dimension: sum(w) <= capacity.
     - Time dimension: cumulative service time <= max_journey_time_sec (m_t * 60).
     - Lexicographic objective: SetFixedCostOfAllVehicles(LARGE_BUS_COST) so OR-Tools
       strictly minimizes number of buses first, then total service time!
  3. Search: PATH_CHEAPEST_ARC + GUIDED_LOCAL_SEARCH within time_limit.
"""

from __future__ import annotations

import argparse
import random
import time
from pathlib import Path
from typing import List, Tuple

from ortools.constraint_solver import pywrapcp, routing_enums_pb2

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from Algorithm.common import (
    Route,
    SBRPInstance,
    SBRPSolution,
    build_stop_chunks,
    evaluate_solution,
    greedy_set_cover,
    load_instance,
    optimize_route_2opt,
    save_solution,
    try_reduce_buses,
)
from Algorithm.greedy_savings import solve as fallback_solve

TIME_SCALE = 10  # 0.1 second integer precision for OR-Tools


def solve(
    inst: SBRPInstance,
    time_limit: float = 10.0,
    seed: int = 42,
) -> SBRPSolution:
    """Solve SBRP using Google OR-Tools RoutingModel."""
    t0 = time.perf_counter()
    rng = random.Random(seed)

    _, assign, stop_demand = greedy_set_cover(inst, mode="max_coverage", rng=rng)
    chunks = build_stop_chunks(stop_demand, inst.capacity)

    # Nodes: 0 = school (end), 1 = virtual start, 2..len(chunks)+1 = chunks
    num_chunks = len(chunks)
    num_nodes = num_chunks + 2
    school_node = 0
    start_node = 1

    # Upper bound on number of vehicles: enough to guarantee feasibility
    lb_buses = inst.min_buses_lower_bound
    num_vehicles = min(num_chunks, max(lb_buses + 6, int(lb_buses * 1.5) + 2))

    starts = [start_node] * num_vehicles
    ends = [school_node] * num_vehicles
    manager = pywrapcp.RoutingIndexManager(num_nodes, num_vehicles, starts, ends)
    routing = pywrapcp.RoutingModel(manager)

    # Precompute integer scaled dwell and travel times
    dwell_scaled = [0, 0]
    demands = [0, 0]
    chunk_stops = [0, 0]
    for s, w in chunks:
        dwell_scaled.append(
            int(round((inst.sec_per_stop + inst.sec_per_passenger * w) * TIME_SCALE))
        )
        demands.append(int(w))
        chunk_stops.append(int(s))

    d_time = inst.d_time

    def time_callback(from_index: int, to_index: int) -> int:
        u = manager.IndexToNode(from_index)
        v = manager.IndexToNode(to_index)
        if u == v:
            return 0
        if u == start_node:
            # Open-start: bus begins at first stop v (no driving before first stop)
            if v == school_node:
                return 0
            return dwell_scaled[v]
        if v == school_node:
            return int(round(float(d_time[chunk_stops[u], 0]) * TIME_SCALE))
        if v == start_node:
            return 0
        # Stop u -> Stop v
        return int(round(float(d_time[chunk_stops[u], chunk_stops[v]]) * TIME_SCALE)) + dwell_scaled[v]

    transit_cb_idx = routing.RegisterTransitCallback(time_callback)
    routing.SetArcCostEvaluatorOfAllVehicles(transit_cb_idx)

    # Lexicographic priority: huge fixed cost per used vehicle >> total service time
    max_t_scaled = int(round(inst.max_journey_time_sec * TIME_SCALE))
    fixed_bus_cost = max(1_000_000, max_t_scaled * 20)
    routing.SetFixedCostOfAllVehicles(fixed_bus_cost)

    # Time dimension (service time <= m_t * 60)
    routing.AddDimension(
        transit_cb_idx,
        0,  # no waiting slack
        max_t_scaled,
        True,  # start cumul to zero
        "Time",
    )

    # Capacity dimension
    def demand_callback(from_index: int) -> int:
        return demands[manager.IndexToNode(from_index)]

    demand_cb_idx = routing.RegisterUnaryTransitCallback(demand_callback)
    routing.AddDimensionWithVehicleCapacity(
        demand_cb_idx,
        0,
        [inst.capacity] * num_vehicles,
        True,
        "Capacity",
    )

    # Search parameters
    search_params = pywrapcp.DefaultRoutingSearchParameters()
    search_params.first_solution_strategy = (
        routing_enums_pb2.FirstSolutionStrategy.PATH_CHEAPEST_ARC
    )
    search_params.local_search_metaheuristic = (
        routing_enums_pb2.LocalSearchMetaheuristic.GUIDED_LOCAL_SEARCH
    )
    remaining = max(1, int(round(time_limit - (time.perf_counter() - t0))))
    search_params.time_limit.FromSeconds(remaining)

    solution = routing.SolveWithParameters(search_params)

    if solution is None:
        # Fallback if OR-Tools did not find a feasible solution in time_limit
        sol = fallback_solve(inst, time_limit=1.0, seed=seed)
        sol.algorithm = "tool_ortools_routing"
        sol.metadata["status"] = "fallback_greedy"
        sol.runtime_sec = time.perf_counter() - t0
        return sol

    routes: List[Route] = []
    for v_id in range(num_vehicles):
        index = routing.Start(v_id)
        r_stops: List[int] = []
        r_weights: List[int] = []
        while not routing.IsEnd(index):
            node = manager.IndexToNode(index)
            if node >= 2:
                st = chunk_stops[node]
                wt = demands[node]
                if st in r_stops:
                    # Merge split chunks of the same stop if OR-Tools put them on the same bus
                    pos = r_stops.index(st)
                    r_weights[pos] += wt
                else:
                    r_stops.append(st)
                    r_weights.append(wt)
            index = solution.Value(routing.NextVar(index))
        if r_stops:
            ns, nw, _ = optimize_route_2opt(inst, r_stops, r_weights)
            routes.append(Route(stops=ns, weights=nw))

    sol = SBRPSolution(
        routes=routes,
        assign=assign,
        algorithm="tool_ortools_routing",
        metadata={"status": "ortools_solved"},
    )
    sol = try_reduce_buses(inst, sol)
    sol.runtime_sec = time.perf_counter() - t0
    return sol


def main() -> None:
    parser = argparse.ArgumentParser(description="Tool 1: Google OR-Tools Routing SBRP Solver")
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
        f"[tool_ortools_routing] {inst.name}: buses={metrics['num_buses']} "
        f"(LB={metrics['lower_bound_buses']}), service_time={metrics['total_service_time']:.1f}s, "
        f"feasible={metrics['feasible']}, runtime={sol.runtime_sec:.3f}s"
    )


if __name__ == "__main__":
    main()
