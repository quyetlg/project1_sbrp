"""Synthetic SBRP Test Instance Generator (Haversine-based, compatible with Testver2/opt_10s format).

Generates realistic Single-School Bus Routing Problem instances centered around
Hanoi University of Science and Technology (HUST, 21.0050, 105.8431) or custom coordinates.
Guarantees:
  - Every student address has at least 1 reachable bus stop within max_walk_dist (m_w).
  - Every bus stop covers at least 1 student address within m_w.
  - Driving distances/times include realistic urban road tortuosity (~1.25x Haversine)
    and average urban bus speed (~25 km/h), walking speed (~4.5 km/h).
"""

from __future__ import annotations

import argparse
import math
import random
from pathlib import Path
from typing import List, Tuple

EARTH_RADIUS_KM = 6371.0
HUST_LAT = 21.0050
HUST_LON = 105.8431


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance in kilometers between two (lat, lon) points."""
    p = math.pi / 180.0
    dlat = (lat2 - lat1) * p
    dlon = (lon2 - lon1) * p
    a = (
        math.sin(dlat / 2.0) ** 2
        + math.cos(lat1 * p) * math.cos(lat2 * p) * math.sin(dlon / 2.0) ** 2
    )
    a = min(1.0, max(0.0, a))
    return EARTH_RADIUS_KM * 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))


def generate_instance(
    output_path: str | Path,
    num_stops: int = 20,
    num_addrs: int = 30,
    capacity: int = 45,
    max_walk_dist: float = 0.8,
    max_journey_time_mins: int = 60,
    sec_per_passenger: float = 5.0,
    sec_per_stop: float = 15.0,
    radius_km: float = 3.5,
    seed: int = 42,
) -> Path:
    """Generate a single SBRP .inp file and return its path."""
    rng = random.Random(seed)
    out_path = Path(output_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    # 1 deg lat ~ 111.32 km, 1 deg lon ~ 111.32 * cos(lat) km
    lat_per_km = 1.0 / 111.32
    lon_per_km = 1.0 / (111.32 * math.cos(math.radians(HUST_LAT)))

    # Stop 0 is the school
    stops: List[Tuple[float, float]] = [(HUST_LAT, HUST_LON)]
    for _ in range(num_stops - 1):
        r = radius_km * math.sqrt(rng.uniform(0.08, 1.0))
        theta = rng.uniform(0.0, 2.0 * math.pi)
        lat = HUST_LAT + r * math.cos(theta) * lat_per_km
        lon = HUST_LON + r * math.sin(theta) * lon_per_km
        stops.append((lat, lon))

    # Generate student addresses near randomly selected bus stops so every stop is active
    # and every address is guaranteed within max_walk_dist of at least one stop
    addrs: List[Tuple[float, float, int]] = []
    # Passenger distribution similar to Lewis & Smith-Miles (2018): 1(45%), 2(40%), 3(14%), 4(1%)
    pass_choices = [1, 2, 3, 4]
    pass_weights = [0.45, 0.40, 0.14, 0.01]

    for idx in range(num_addrs):
        # Ensure first (num_stops - 1) addresses cover every stop at least once
        anchor_stop = (idx % (num_stops - 1)) + 1 if idx < (num_stops - 1) else rng.randint(1, num_stops - 1)
        s_lat, s_lon = stops[anchor_stop]
        # Place address within 0.05..0.65 * max_walk_dist of anchor stop (allowing ~1.2x walk tortuosity)
        r_walk = rng.uniform(0.05, 0.62 * max_walk_dist)
        theta = rng.uniform(0.0, 2.0 * math.pi)
        a_lat = s_lat + r_walk * math.cos(theta) * lat_per_km
        a_lon = s_lon + r_walk * math.sin(theta) * lon_per_km
        n_pass = rng.choices(pass_choices, weights=pass_weights, k=1)[0]
        addrs.append((a_lat, a_lon, n_pass))

    # Compute stop-to-stop driving distance (km) and driving time (sec)
    # Urban tortuosity ~ 1.25, average school bus speed ~ 25 km/h
    d_dist = [[0.0] * num_stops for _ in range(num_stops)]
    d_time = [[0.0] * num_stops for _ in range(num_stops)]
    for i in range(num_stops):
        for j in range(num_stops):
            if i == j:
                continue
            hav = haversine_km(stops[i][0], stops[i][1], stops[j][0], stops[j][1])
            road_km = hav * rng.uniform(1.18, 1.32)
            speed_kmh = rng.uniform(22.0, 28.0)
            d_dist[i][j] = round(road_km, 4)
            d_time[i][j] = round((road_km / speed_kmh) * 3600.0, 2)

    # Compute feasible walks (walk_dist <= max_walk_dist), walking speed ~ 4.5 km/h
    walks_per_addr: List[List[Tuple[int, float, float]]] = []
    total_walks = 0
    for a_lat, a_lon, _ in addrs:
        w_list: List[Tuple[int, float, float]] = []
        for s_idx in range(1, num_stops):
            hav = haversine_km(a_lat, a_lon, stops[s_idx][0], stops[s_idx][1])
            w_km = round(hav * 1.15, 4)
            if w_km <= max_walk_dist:
                w_sec = round((w_km / 4.5) * 3600.0, 2)
                w_list.append((s_idx, w_km, w_sec))
        # Safety fallback: guarantee at least closest stop is feasible
        if not w_list:
            best_s = min(
                range(1, num_stops),
                key=lambda s: haversine_km(a_lat, a_lon, stops[s][0], stops[s][1]),
            )
            w_km = round(min(max_walk_dist * 0.95, haversine_km(a_lat, a_lon, stops[best_s][0], stops[best_s][1])), 4)
            w_sec = round((w_km / 4.5) * 3600.0, 2)
            w_list.append((best_s, w_km, w_sec))
        walks_per_addr.append(w_list)
        total_walks += len(w_list)

    # Write in standard SBRP format
    lines: List[str] = []
    lines.append(
        f"{num_stops} {num_addrs} {total_walks} 0.000000 {max_walk_dist:.6f} "
        f"{max_journey_time_mins} {capacity} {sec_per_passenger:.6f} {sec_per_stop:.6f}"
    )
    for lat, lon in stops:
        lines.append(f"{lat:.6f} {lon:.6f}")
    for lat, lon, npass in addrs:
        lines.append(f"{lat:.6f} {lon:.6f} {npass}")
    for i in range(num_stops):
        lines.append(" ".join(f"{v:.4f}" for v in d_dist[i]))
    for i in range(num_stops):
        lines.append(" ".join(f"{v:.2f}" for v in d_time[i]))
    for w_list in walks_per_addr:
        parts = [str(len(w_list))]
        for st, wd, wt in w_list:
            parts.extend([str(st), f"{wd:.4f}", f"{wt:.2f}"])
        lines.append(" ".join(parts))

    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out_path


def generate_small_suite(out_dir: str | Path = "Test/small") -> List[Path]:
    """Generate 5 small benchmark instances (12-30 stops) suitable for Exact MILP & Oracle."""
    configs = [
        # (filename, num_stops, num_addrs, capacity, max_walk_km, m_t_mins, radius_km, seed)
        ("small_0.inp", 12, 18, 20, 0.8, 45, 2.2, 101),
        ("small_1.inp", 16, 25, 25, 0.8, 45, 2.6, 102),
        ("small_2.inp", 20, 32, 30, 0.8, 50, 3.0, 103),
        ("small_3.inp", 25, 40, 35, 0.8, 55, 3.3, 104),
        ("small_4.inp", 30, 50, 40, 0.8, 60, 3.8, 105),
    ]
    paths: List[Path] = []
    base = Path(out_dir)
    for fname, ns, na, cap, mw, mt, rad, sd in configs:
        p = generate_instance(
            base / fname,
            num_stops=ns,
            num_addrs=na,
            capacity=cap,
            max_walk_dist=mw,
            max_journey_time_mins=mt,
            radius_km=rad,
            seed=sd,
        )
        paths.append(p)
        print(f"Generated {p} (stops={ns}, addrs={na}, cap={cap}, m_t={mt}m)")
    return paths


def main() -> None:
    parser = argparse.ArgumentParser(description="SBRP Synthetic Test Instance Generator")
    parser.add_argument("--preset", choices=["small"], help="Generate preset suite (e.g. small)")
    parser.add_argument("--output", "-o", help="Output .inp file path (for single instance)")
    parser.add_argument("--stops", type=int, default=20, help="Number of stops incl. school")
    parser.add_argument("--addrs", type=int, default=30, help="Number of student addresses")
    parser.add_argument("--capacity", type=int, default=45, help="Max bus capacity")
    parser.add_argument("--max-walk", type=float, default=0.8, help="Max walk distance (km)")
    parser.add_argument("--max-time", type=int, default=60, help="Max journey time (minutes)")
    parser.add_argument("--radius", type=float, default=3.5, help="Catchment radius (km)")
    parser.add_argument("--seed", type=int, default=42, help="Random seed")
    args = parser.parse_args()

    if args.preset == "small":
        generate_small_suite("Test/small")
    elif args.output:
        p = generate_instance(
            args.output,
            num_stops=args.stops,
            num_addrs=args.addrs,
            capacity=args.capacity,
            max_walk_dist=args.max_walk,
            max_journey_time_mins=args.max_time,
            radius_km=args.radius,
            seed=args.seed,
        )
        print(f"Generated single instance: {p}")
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
