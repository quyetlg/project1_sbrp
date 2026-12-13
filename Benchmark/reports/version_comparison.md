# So sánh Benchmark giữa các phiên bản: `v1_baseline` vs `v2_extended`

- **Phiên bản gốc (Baseline):** `Benchmark/results/v1_baseline.csv` (`v1_baseline`)
- **Phiên bản mới (Candidate):** `Benchmark/results/v2_extended.csv` (`v2_extended`)
- **Quy ước:** `delta < 0` ở số xe (`bus_delta`) và thời gian phục vụ (`time_delta_%`) là **cải thiện tốt hơn**.

## 1. Tổng hợp theo thuật toán

| algorithm | tests | avg_buses (v1_baseline) | avg_buses (v2_extended) | bus_delta | avg_time_s (v1_baseline) | avg_time_s (v2_extended) | time_delta_% | runtime_delta_% | improved | equal | regressed |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| alns | 5 | 2.4 | 2.4 | 0.0 | 3500.5 | 3488.8 | -0.2 | 59.99 | 1 | 4 | 0 |
| greedy_nearest_neighbor | 5 | 2.4 | 2.4 | 0.0 | 4064.1 | 4064.1 | 0.0 | -6.67 | 0 | 5 | 0 |
| greedy_savings | 5 | 2.4 | 2.4 | 0.0 | 3772.9 | 3772.9 | 0.0 | -3.57 | 0 | 5 | 0 |
| ils_main | 5 | 2.4 | 2.4 | 0.0 | 3436.9 | 3436.4 | -0.01 | 59.99 | 1 | 4 | 0 |
| tabu_search | 5 | 2.4 | 2.4 | 0.0 | 3525.9 | 3529.4 | 0.14 | 30.87 | 0 | 4 | 1 |
| tool_ortools_milp | 5 | 2.4 | 2.4 | 0.0 | 3527.3 | 3527.3 | 0.0 | 5.55 | 0 | 5 | 0 |
| tool_ortools_routing | 5 | 2.4 | 2.4 | 0.0 | 3505.7 | 3505.7 | 0.0 | 99.44 | 0 | 5 | 0 |

## 2. Biểu đồ so sánh

![Version Comparison](charts/version_comparison.png)

## 3. Chi tiết từng bộ test

| test_id | algorithm | num_buses_v1 | num_buses_v2 | bus_delta | total_service_time_v1 | total_service_time_v2 | time_delta_pct | verdict |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| small_small_0 | ils_main | 2 | 2 | 0 | 1611.64 | 1611.64 | 0.0 | EQUAL |
| small_small_0 | greedy_nearest_neighbor | 2 | 2 | 0 | 1745.66 | 1745.66 | 0.0 | EQUAL |
| small_small_0 | greedy_savings | 2 | 2 | 0 | 1617.41 | 1617.41 | 0.0 | EQUAL |
| small_small_0 | tool_ortools_routing | 2 | 2 | 0 | 1617.41 | 1617.41 | 0.0 | EQUAL |
| small_small_0 | tool_ortools_milp | 2 | 2 | 0 | 1617.41 | 1617.41 | 0.0 | EQUAL |
| small_small_0 | tabu_search | 2 | 2 | 0 | 1617.41 | 1617.41 | 0.0 | EQUAL |
| small_small_0 | alns | 2 | 2 | 0 | 1617.41 | 1617.41 | 0.0 | EQUAL |
| small_small_1 | ils_main | 2 | 2 | 0 | 2477.67 | 2477.67 | 0.0 | EQUAL |
| small_small_1 | greedy_nearest_neighbor | 2 | 2 | 0 | 2749.16 | 2749.16 | 0.0 | EQUAL |
| small_small_1 | greedy_savings | 2 | 2 | 0 | 2835.05 | 2835.05 | 0.0 | EQUAL |
| small_small_1 | tool_ortools_routing | 2 | 2 | 0 | 2487.92 | 2487.92 | 0.0 | EQUAL |
| small_small_1 | tool_ortools_milp | 2 | 2 | 0 | 2487.92 | 2487.92 | 0.0 | EQUAL |
| small_small_1 | tabu_search | 2 | 2 | 0 | 2487.92 | 2505.45 | 0.7 | REGRESSED |
| small_small_1 | alns | 2 | 2 | 0 | 2487.92 | 2487.92 | 0.0 | EQUAL |
| small_small_2 | ils_main | 2 | 2 | 0 | 3264.75 | 3264.75 | 0.0 | EQUAL |
| small_small_2 | greedy_nearest_neighbor | 2 | 2 | 0 | 3637.94 | 3637.94 | 0.0 | EQUAL |
| small_small_2 | greedy_savings | 2 | 2 | 0 | 3757.02 | 3757.02 | 0.0 | EQUAL |
| small_small_2 | tool_ortools_routing | 2 | 2 | 0 | 3261.75 | 3261.75 | 0.0 | EQUAL |
| small_small_2 | tool_ortools_milp | 2 | 2 | 0 | 3261.75 | 3261.75 | 0.0 | EQUAL |
| small_small_2 | tabu_search | 2 | 2 | 0 | 3539.94 | 3539.94 | 0.0 | EQUAL |
| small_small_2 | alns | 2 | 2 | 0 | 3261.75 | 3261.75 | 0.0 | EQUAL |
| small_small_3 | ils_main | 3 | 3 | 0 | 4215.85 | 4215.85 | 0.0 | EQUAL |
| small_small_3 | greedy_nearest_neighbor | 3 | 3 | 0 | 5397.95 | 5397.95 | 0.0 | EQUAL |
| small_small_3 | greedy_savings | 3 | 3 | 0 | 4902.29 | 4902.29 | 0.0 | EQUAL |
| small_small_3 | tool_ortools_routing | 3 | 3 | 0 | 4425.98 | 4425.98 | 0.0 | EQUAL |
| small_small_3 | tool_ortools_milp | 3 | 3 | 0 | 4425.98 | 4425.98 | 0.0 | EQUAL |
| small_small_3 | tabu_search | 3 | 3 | 0 | 4382.71 | 4382.71 | 0.0 | EQUAL |
| small_small_3 | alns | 3 | 3 | 0 | 4382.71 | 4382.71 | 0.0 | EQUAL |
| small_small_4 | ils_main | 3 | 3 | 0 | 5614.63 | 5612.26 | -0.04 | IMPROVED |
| small_small_4 | greedy_nearest_neighbor | 3 | 3 | 0 | 6789.58 | 6789.58 | 0.0 | EQUAL |
| small_small_4 | greedy_savings | 3 | 3 | 0 | 5752.5 | 5752.5 | 0.0 | EQUAL |
| small_small_4 | tool_ortools_routing | 3 | 3 | 0 | 5735.65 | 5735.65 | 0.0 | EQUAL |
| small_small_4 | tool_ortools_milp | 3 | 3 | 0 | 5843.59 | 5843.59 | 0.0 | EQUAL |
| small_small_4 | tabu_search | 3 | 3 | 0 | 5601.54 | 5601.54 | 0.0 | EQUAL |
| small_small_4 | alns | 3 | 3 | 0 | 5752.5 | 5694.25 | -1.01 | IMPROVED |
