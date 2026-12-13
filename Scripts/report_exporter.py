"""SBRP Automated Report & Visualization Exporter.

Generates:
  1. Markdown summary report: Benchmark/reports/benchmark_report.md
  2. Multi-sheet Excel workbook: Benchmark/reports/benchmark_report.xlsx
  3. Comparative charts (PNG):
     - avg_buses_comparison.png (average buses used per algorithm)
     - avg_service_time_comparison.png (average total service time per algorithm)
     - runtime_comparison.png (average runtime in seconds, log scale)
  4. 2D Geographic Route Map visualization for any (input, output) pair!
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Optional

import matplotlib
matplotlib.use("Agg")  # Non-interactive backend for headless PNG export
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from Algorithm.common import evaluate_solution, load_instance, load_solution


def plot_route_map(
    input_path: str | Path,
    output_path: str | Path,
    save_png: str | Path,
    title: Optional[str] = None,
) -> Path:
    """Plot a 2D geographic map of school, stops, addresses, walking links, and bus routes."""
    inst = load_instance(input_path)
    sol = load_solution(output_path)
    m = evaluate_solution(inst, sol)

    fig, ax = plt.subplots(figsize=(10, 8), dpi=140)

    # Plot all unused potential stops faintly
    used_stops = {s for r in sol.routes for s in r.stops}
    unused = [s for s in range(1, inst.num_stops) if s not in used_stops]
    if unused:
        ax.scatter(
            inst.stop_coords[unused, 1],
            inst.stop_coords[unused, 0],
            c="#d0d7de",
            s=18,
            marker="o",
            alpha=0.5,
            label="Potential stops (unused)",
            zorder=1,
        )

    # Plot student addresses and walking lines to assigned stop
    ax.scatter(
        inst.addr_coords[:, 1],
        inst.addr_coords[:, 0],
        c="#6c757d",
        s=14,
        marker=".",
        alpha=0.65,
        label=f"Student addresses ({inst.num_addrs})",
        zorder=2,
    )
    for a, st in enumerate(sol.assign[: inst.num_addrs]):
        if 0 < st < inst.num_stops:
            ax.plot(
                [inst.addr_coords[a, 1], inst.stop_coords[st, 1]],
                [inst.addr_coords[a, 0], inst.stop_coords[st, 0]],
                color="#adb5bd",
                linewidth=0.5,
                alpha=0.45,
                zorder=1,
            )

    # Plot each bus route in a distinct color
    cmap = plt.get_cmap("tab20")
    for b_idx, r in enumerate(sol.routes):
        if not r.stops:
            continue
        color = cmap(b_idx % 20)
        seq = list(r.stops) + [0]  # Open-start ending at school (0)
        lons = [inst.stop_coords[s, 1] for s in seq]
        lats = [inst.stop_coords[s, 0] for s in seq]
        ax.plot(
            lons,
            lats,
            color=color,
            linewidth=2.0,
            alpha=0.9,
            label=f"Bus {b_idx + 1} ({r.total_passengers}/{inst.capacity} pax, {len(r.stops)} stops)",
            zorder=4,
        )
        # Mark active stops on this bus
        ax.scatter(
            lons[:-1],
            lats[:-1],
            color=color,
            edgecolors="black",
            linewidths=0.6,
            s=48,
            zorder=5,
        )
        # Highlight first stop of route with a triangle
        ax.scatter(
            [lons[0]],
            [lats[0]],
            color=color,
            edgecolors="black",
            marker="^",
            s=85,
            zorder=6,
        )

    # Plot School (node 0)
    ax.scatter(
        [inst.stop_coords[0, 1]],
        [inst.stop_coords[0, 0]],
        c="#d62728",
        edgecolors="black",
        marker="*",
        s=260,
        label="School (Depot 0)",
        zorder=7,
    )

    ax.set_xlabel("Longitude")
    ax.set_ylabel("Latitude")
    header = title or f"SBRP Route Map: {Path(input_path).stem} ({Path(output_path).parent.name})"
    ax.set_title(
        f"{header}\n"
        f"Buses: {m['num_buses']} (LB={m['lower_bound_buses']}) | "
        f"Service Time: {m['total_service_time']:.1f}s | "
        f"Drive: {m['total_drive_dist']:.2f} km | Feasible: {m['feasible']}",
        fontsize=11,
        fontweight="bold",
    )
    ax.grid(True, linestyle="--", alpha=0.3)
    if len(sol.routes) <= 12:
        ax.legend(loc="best", fontsize=8, framealpha=0.88)
    else:
        ax.legend(loc="upper right", fontsize=7, ncol=2, framealpha=0.85)

    out_png = Path(save_png)
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(out_png)
    plt.close(fig)
    return out_png


def _df_to_markdown(df: pd.DataFrame) -> str:
    """Zero-dependency GitHub-flavored Markdown table formatter."""
    cols = [str(c) for c in df.columns]
    header = "| " + " | ".join(cols) + " |"
    sep = "| " + " | ".join("---" for _ in cols) + " |"
    rows = []
    for _, row in df.iterrows():
        rows.append("| " + " | ".join(str(row[c]) for c in df.columns) + " |")
    return "\n".join([header, sep] + rows)


def export_reports(
    csv_path: str | Path = "Benchmark/latest_benchmark.csv",
    report_dir: str | Path = "Benchmark/reports",
) -> None:
    """Export Markdown report, Excel workbook, and comparative charts from a benchmark CSV."""
    csv_p = Path(csv_path)
    if not csv_p.exists():
        raise FileNotFoundError(f"Benchmark CSV not found: {csv_p}")

    df = pd.read_csv(csv_p)
    rep_dir = Path(report_dir)
    charts_dir = rep_dir / "charts"
    charts_dir.mkdir(parents=True, exist_ok=True)

    # Aggregate summary per algorithm (lexicographic order: feas rate desc, avg buses asc, avg service time asc)
    summary = (
        df.groupby("algorithm", as_index=False)
        .agg(
            tests=("test_id", "count"),
            feasible_rate_pct=("feasible", lambda s: round(100.0 * s.astype(bool).mean(), 1)),
            avg_buses=("num_buses", lambda s: round(s.mean(), 2)),
            avg_service_time_s=("total_service_time", lambda s: round(s.mean(), 1)),
            avg_drive_dist_km=("total_drive_dist", lambda s: round(s.mean(), 2)),
            avg_walk_dist_km=("total_walk_dist", lambda s: round(s.mean(), 2)),
            avg_util_pct=("avg_utilization_pct", lambda s: round(s.mean(), 1)),
            avg_runtime_s=("runtime_sec", lambda s: round(s.mean(), 3)),
        )
        .sort_values(
            by=["feasible_rate_pct", "avg_buses", "avg_service_time_s"],
            ascending=[False, True, True],
        )
    )

    # 1. Export Excel workbook
    xlsx_path = rep_dir / "benchmark_report.xlsx"
    with pd.ExcelWriter(xlsx_path, engine="openpyxl") as writer:
        summary.to_excel(writer, sheet_name="Summary", index=False)
        df.to_excel(writer, sheet_name="Detailed_Results", index=False)
        if "verdict_vs_oracle" in df.columns:
            oracle_pivot = pd.crosstab(df["algorithm"], df["verdict_vs_oracle"])
            oracle_pivot.to_excel(writer, sheet_name="Oracle_Verdicts")
    print(f"Exported Excel report   : {xlsx_path}")

    # 2. Export Charts
    algos = summary["algorithm"].tolist()
    palette = plt.get_cmap("viridis")(np.linspace(0.15, 0.85, len(algos)))

    # Chart 1: Average Buses Used
    fig, ax = plt.subplots(figsize=(9, 5), dpi=130)
    bars = ax.bar(algos, summary["avg_buses"], color=palette, edgecolor="black", linewidth=0.6)
    avg_lb = df["lower_bound_buses"].mean()
    ax.axhline(avg_lb, color="#d62728", linestyle="--", linewidth=1.6, label=f"Avg Lower Bound ({avg_lb:.2f})")
    for b in bars:
        h = b.get_height()
        ax.text(b.get_x() + b.get_width() / 2, h + 0.05, f"{h:.2f}", ha="center", va="bottom", fontsize=9)
    ax.set_ylabel("Average Number of Buses")
    ax.set_title("Primary Objective: Average Number of Buses Used (Lower is Better)", fontweight="bold")
    ax.legend()
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    plt.xticks(rotation=22, ha="right")
    fig.tight_layout()
    fig.savefig(charts_dir / "avg_buses_comparison.png")
    plt.close(fig)

    # Chart 2: Average Total Service Time
    fig, ax = plt.subplots(figsize=(9, 5), dpi=130)
    bars = ax.bar(algos, summary["avg_service_time_s"], color=palette, edgecolor="black", linewidth=0.6)
    for b in bars:
        h = b.get_height()
        ax.text(b.get_x() + b.get_width() / 2, h + h * 0.01, f"{h:.1f}s", ha="center", va="bottom", fontsize=9)
    ax.set_ylabel("Average Total Service Time (seconds)")
    ax.set_title("Secondary Objective: Average Total Service Time (Lower is Better)", fontweight="bold")
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    plt.xticks(rotation=22, ha="right")
    fig.tight_layout()
    fig.savefig(charts_dir / "avg_service_time_comparison.png")
    plt.close(fig)

    # Chart 3: Average Runtime
    fig, ax = plt.subplots(figsize=(9, 5), dpi=130)
    bars = ax.bar(algos, summary["avg_runtime_s"], color=palette, edgecolor="black", linewidth=0.6)
    for b in bars:
        h = b.get_height()
        ax.text(b.get_x() + b.get_width() / 2, h * 1.04 + 0.005, f"{h:.3f}s", ha="center", va="bottom", fontsize=9)
    ax.set_ylabel("Average Runtime (seconds)")
    ax.set_title("Algorithm Execution Time Comparison", fontweight="bold")
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    plt.xticks(rotation=22, ha="right")
    fig.tight_layout()
    fig.savefig(charts_dir / "runtime_comparison.png")
    plt.close(fig)

    print(f"Exported charts         : {charts_dir}")

    # 3. Export Markdown Report
    md_path = rep_dir / "benchmark_report.md"
    lines = [
        "# Báo cáo Thực nghiệm & Đánh giá Thuật toán SBRP",
        "",
        f"- **Nguồn dữ liệu benchmark:** `{csv_p}`",
        f"- **Phiên bản:** `{df['version'].iloc[0] if 'version' in df.columns else 'N/A'}`",
        f"- **Số bộ test:** {df['test_id'].nunique()} | **Số thuật toán:** {df['algorithm'].nunique()}",
        "- **Tiêu chí xếp hạng (Lexicographic):** Tính khả thi (`feasible`) -> Số xe ít nhất (`num_buses`) -> Tổng thời gian phục vụ ít nhất (`total_service_time`).",
        "",
        "## 1. Bảng tổng hợp trung bình theo thuật toán",
        "",
        _df_to_markdown(summary),
        "",
        "## 2. Biểu đồ so sánh",
        "",
        "![So sánh số xe trung bình](charts/avg_buses_comparison.png)",
        "",
        "![So sánh tổng thời gian phục vụ](charts/avg_service_time_comparison.png)",
        "",
        "![So sánh thời gian chạy](charts/runtime_comparison.png)",
        "",
        "## 3. Chi tiết kết quả theo từng bộ test",
        "",
        _df_to_markdown(
            df[
                [
                    "test_id",
                    "algorithm",
                    "feasible",
                    "num_buses",
                    "lower_bound_buses",
                    "total_service_time",
                    "total_drive_dist",
                    "runtime_sec",
                    "verdict_vs_oracle",
                ]
            ]
        ),
        "",
    ]
    md_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"Exported Markdown report: {md_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="SBRP Report & Visualization Exporter")
    parser.add_argument("--csv", default="Benchmark/latest_benchmark.csv", help="Benchmark CSV file")
    parser.add_argument("--out-dir", default="Benchmark/reports", help="Output reports directory")
    parser.add_argument("--plot-input", help="Optional input file to plot route map")
    parser.add_argument("--plot-output", help="Optional output .out file to plot route map")
    parser.add_argument("--plot-save", default="Benchmark/reports/charts/route_map.png", help="PNG save path")
    args = parser.parse_args()

    if args.plot_input and args.plot_output:
        png = plot_route_map(args.plot_input, args.plot_output, args.plot_save)
        print(f"Saved route map: {png}")
    else:
        export_reports(args.csv, args.out_dir)


if __name__ == "__main__":
    main()
