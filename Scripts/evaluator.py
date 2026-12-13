"""SBRP Solution Evaluator & Constraint Checker.

Validates any .out file against its .in/.inp instance, checks all hard constraints,
computes primary & secondary metrics, and supports lexicographic comparison:
  Feasible > Fewer Buses > Lower Total Service Time > Lower Driving Distance.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Dict

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from Algorithm.common import (
    evaluate_solution,
    lexicographic_key,
    load_instance,
    load_solution,
)


def evaluate_files(input_path: str | Path, output_path: str | Path) -> Dict[str, object]:
    """Load input & output files and return full evaluation metrics."""
    inst = load_instance(input_path)
    sol = load_solution(output_path)
    metrics = evaluate_solution(inst, sol)
    metrics["instance"] = Path(input_path).stem
    metrics["output_file"] = str(output_path)
    return metrics


def compare_solutions(
    input_path: str | Path,
    ref_out_path: str | Path,
    cand_out_path: str | Path,
) -> Dict[str, object]:
    """Compare candidate output against reference output under lexicographic order."""
    inst = load_instance(input_path)
    m_ref = evaluate_solution(inst, load_solution(ref_out_path))
    m_cand = evaluate_solution(inst, load_solution(cand_out_path))

    if not m_cand["feasible"]:
        verdict = "INVALID"
    elif not m_ref["feasible"]:
        verdict = "BETTER"
    else:
        k_ref = lexicographic_key(m_ref)
        k_cand = lexicographic_key(m_cand)
        if k_cand < k_ref:
            verdict = "BETTER"
        elif k_cand > k_ref:
            verdict = "WORSE"
        else:
            verdict = "EQUAL"

    bus_diff = int(m_cand["num_buses"]) - int(m_ref["num_buses"])
    ref_t = float(m_ref["total_service_time"])
    cand_t = float(m_cand["total_service_time"])
    time_gap_pct = ((cand_t - ref_t) / ref_t * 100.0) if ref_t > 0 else 0.0

    return {
        "verdict": verdict,
        "bus_diff": bus_diff,
        "time_gap_pct": round(time_gap_pct, 2),
        "reference": m_ref,
        "candidate": m_cand,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="SBRP Solution Evaluator & Checker")
    parser.add_argument("--input", "-i", required=True, help="Path to input .in/.inp file")
    parser.add_argument("--output", "-o", required=True, help="Path to solution .out file")
    parser.add_argument("--reference", "-r", help="Optional reference .out file to compare against")
    parser.add_argument("--json", action="store_true", help="Output result as JSON")
    args = parser.parse_args()

    if args.reference:
        res = compare_solutions(args.input, args.reference, args.output)
        if args.json:
            print(json.dumps(res, indent=2, ensure_ascii=False))
        else:
            ref = res["reference"]
            cand = res["candidate"]
            print(f"=== Lexicographic Comparison ({Path(args.input).name}) ===")
            print(f"Verdict   : {res['verdict']}")
            print(
                f"Reference : feasible={ref['feasible']}, buses={ref['num_buses']}, "
                f"service_time={ref['total_service_time']:.1f}s"
            )
            print(
                f"Candidate : feasible={cand['feasible']}, buses={cand['num_buses']} "
                f"(diff={res['bus_diff']:+d}), service_time={cand['total_service_time']:.1f}s "
                f"(gap={res['time_gap_pct']:+.2f}%)"
            )
    else:
        metrics = evaluate_files(args.input, args.output)
        if args.json:
            print(json.dumps(metrics, indent=2, ensure_ascii=False))
        else:
            print(f"=== Evaluation Report: {metrics['instance']} ===")
            print(f"Feasible          : {metrics['feasible']} (violations={metrics['num_violations']})")
            print(f"Buses Used        : {metrics['num_buses']} (Lower Bound = {metrics['lower_bound_buses']})")
            print(f"Total Service Time: {metrics['total_service_time']:.2f} s")
            print(f"Max Route Time    : {metrics['max_route_time']:.2f} s / {metrics['time_limit_sec']:.0f} s")
            print(f"Total Drive Dist  : {metrics['total_drive_dist']:.2f} km")
            print(f"Total Walk Dist   : {metrics['total_walk_dist']:.2f} km (max={metrics['max_walk_dist_used']:.3f} km)")
            print(f"Active Stops Used : {metrics['num_used_stops']}")
            print(f"Avg Bus Fill      : {metrics['avg_utilization_pct']:.1f}%")
            if metrics["violations"]:
                print("Violations:")
                for v in metrics["violations"]:
                    print(f"  - {v}")


if __name__ == "__main__":
    main()
