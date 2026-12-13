"""SBRP Oracle: Optimal / Best-Known Reference Generator & Verifier.

Modes:
  1. Build Oracle for small tests (--build-small):
     Runs Exact MILP (OR-Tools SCIP) on Test/small/*.inp to generate exact optimal
     reference .out files (saved beside each .inp file).
  2. Verify algorithms against Oracle (--verify):
     Compares outputs in Output/<algo>/ against the Oracle .out files in Test/
     (exact MILP for small, Jury/Reference .out from Baitoanxebuyt for testver2 & opt_10s)
     under lexicographic priority: Feasible > Fewest Buses > Lowest Service Time.
"""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from Algorithm.common import evaluate_solution, load_instance, load_solution, save_solution
from Algorithm.tool_ortools_milp import solve as milp_solve
from Scripts.evaluator import compare_solutions


def find_oracle_out(input_path: Path) -> Optional[Path]:
    """Locate the reference .out file sitting next to a test .in/.inp file."""
    cand = input_path.with_suffix(".out")
    return cand if cand.exists() else None


def build_small_oracle(small_dir: str | Path = "Test/small", time_limit: float = 20.0) -> None:
    """Solve all Test/small/*.inp instances with Exact MILP and save .out oracle files."""
    base = Path(small_dir)
    inputs = sorted(base.glob("*.inp"))
    if not inputs:
        print(f"No .inp files found in {base}. Run Scripts/generator.py --preset small first.")
        return
    for inp in inputs:
        inst = load_instance(inp)
        sol = milp_solve(inst, time_limit=time_limit, seed=42, exact_vrp_max_chunks=30)
        out_path = inp.with_suffix(".out")
        save_solution(sol, out_path)
        m = evaluate_solution(inst, sol)
        print(
            f"[ORACLE] {inp.name}: buses={m['num_buses']} (LB={m['lower_bound_buses']}), "
            f"service_time={m['total_service_time']:.1f}s, feasible={m['feasible']}, "
            f"mode={sol.metadata.get('routing_milp')}, runtime={sol.runtime_sec:.2f}s"
        )


def verify_against_oracle(
    test_root: str | Path = "Test",
    output_root: str | Path = "Output",
    save_csv: Optional[str | Path] = None,
) -> List[Dict[str, object]]:
    """Verify every algorithm output in Output/ against Oracle .out files in Test/."""
    test_root_p = Path(test_root)
    output_root_p = Path(output_root)

    # Index all test instances as "{suite}_{stem}" -> input_path
    test_map: Dict[str, Path] = {}
    for suite_dir in sorted(test_root_p.iterdir()):
        if not suite_dir.is_dir():
            continue
        for ext in ("*.inp", "*.in"):
            for inp in sorted(suite_dir.glob(ext)):
                key = f"{suite_dir.name}_{inp.stem}"
                test_map[key] = inp

    rows: List[Dict[str, object]] = []
    for algo_dir in sorted(output_root_p.iterdir()):
        if not algo_dir.is_dir():
            continue
        algo_name = algo_dir.name
        for out_file in sorted(algo_dir.glob("*.out")):
            key = out_file.stem
            if key not in test_map:
                continue
            inp_path = test_map[key]
            oracle_path = find_oracle_out(inp_path)
            if oracle_path is None:
                continue
            cmp = compare_solutions(inp_path, oracle_path, out_file)
            rows.append(
                {
                    "algorithm": algo_name,
                    "test": key,
                    "verdict": cmp["verdict"],
                    "oracle_buses": cmp["reference"]["num_buses"],
                    "algo_buses": cmp["candidate"]["num_buses"],
                    "bus_diff": cmp["bus_diff"],
                    "oracle_time_s": cmp["reference"]["total_service_time"],
                    "algo_time_s": cmp["candidate"]["total_service_time"],
                    "time_gap_pct": cmp["time_gap_pct"],
                    "feasible": cmp["candidate"]["feasible"],
                }
            )

    if save_csv and rows:
        csv_p = Path(save_csv)
        csv_p.parent.mkdir(parents=True, exist_ok=True)
        with csv_p.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)
        print(f"Saved oracle verification table to {csv_p}")

    # Print concise summary per algorithm
    by_algo: Dict[str, List[Dict[str, object]]] = {}
    for r in rows:
        by_algo.setdefault(str(r["algorithm"]), []).append(r)

    print("\n=== ORACLE VERIFICATION SUMMARY ===")
    for algo, items in sorted(by_algo.items()):
        better = sum(1 for x in items if x["verdict"] == "BETTER")
        equal = sum(1 for x in items if x["verdict"] == "EQUAL")
        worse = sum(1 for x in items if x["verdict"] == "WORSE")
        invalid = sum(1 for x in items if x["verdict"] == "INVALID")
        avg_gap = sum(float(x["time_gap_pct"]) for x in items) / len(items)
        avg_bdiff = sum(int(x["bus_diff"]) for x in items) / len(items)
        print(
            f"  {algo:<25s} | tests={len(items):2d} | BETTER={better:2d}, EQUAL={equal:2d}, "
            f"WORSE={worse:2d}, INVALID={invalid:2d} | avg_bus_diff={avg_bdiff:+.2f} | avg_time_gap={avg_gap:+.2f}%"
        )

    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description="SBRP Oracle Builder & Verifier")
    parser.add_argument("--build-small", action="store_true", help="Build exact MILP oracle for Test/small")
    parser.add_argument("--verify", action="store_true", help="Verify Output/ solutions against Oracle")
    parser.add_argument("--time-limit", type=float, default=15.0, help="MILP time limit per small test (sec)")
    parser.add_argument("--save-csv", default="Benchmark/reports/oracle_verification.csv")
    args = parser.parse_args()

    if args.build_small:
        build_small_oracle("Test/small", time_limit=args.time_limit)
    if args.verify:
        verify_against_oracle("Test", "Output", save_csv=args.save_csv)
    if not args.build_small and not args.verify:
        parser.print_help()


if __name__ == "__main__":
    main()
