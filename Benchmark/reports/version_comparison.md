# So sánh Benchmark giữa các phiên bản: `v1_baseline` vs `v1_full_10s`

- **Phiên bản gốc (Baseline):** `Benchmark/results/v1_baseline.csv` (`v1_baseline`)
- **Phiên bản mới (Candidate):** `Benchmark/results/v1_full_10s.csv` (`v1_full_10s`)
- **Quy ước:** `delta < 0` ở số xe (`bus_delta`) và thời gian phục vụ (`time_delta_%`) là **cải thiện tốt hơn**.

## 1. Tổng hợp theo thuật toán

| algorithm | tests | avg_buses (v1_baseline) | avg_buses (v1_full_10s) | bus_delta | avg_time_s (v1_baseline) | avg_time_s (v1_full_10s) | time_delta_% | runtime_delta_% | improved | equal | regressed |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| alns | 10 | 3.8 | 3.8 | 0.0 | 8510.6 | 8510.6 | 0.0 | 299.98 | 0 | 10 | 0 |
| greedy_nearest_neighbor | 10 | 4.0 | 4.0 | 0.0 | 9683.2 | 9683.2 | 0.0 | 57.94 | 0 | 10 | 0 |
| greedy_savings | 10 | 3.8 | 3.8 | 0.0 | 8695.1 | 8695.1 | 0.0 | 21.67 | 0 | 10 | 0 |
| ils_main | 10 | 3.7 | 3.7 | 0.0 | 8170.4 | 8132.4 | -0.68 | 299.94 | 4 | 6 | 0 |
| tabu_search | 10 | 3.8 | 3.8 | 0.0 | 8408.0 | 8408.0 | 0.0 | 107.5 | 0 | 10 | 0 |
| tool_ortools_milp | 10 | 3.8 | 3.9 | 0.1 | 8326.5 | 8609.9 | 1.28 | 106.38 | 1 | 8 | 1 |
| tool_ortools_routing | 10 | 3.8 | 3.8 | 0.0 | 8523.5 | 8523.5 | 0.0 | 398.85 | 0 | 10 | 0 |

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
| small_small_1 | tabu_search | 2 | 2 | 0 | 2487.92 | 2487.92 | 0.0 | EQUAL |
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
| small_small_4 | tool_ortools_milp | 3 | 3 | 0 | 5843.59 | 5726.9 | -2.0 | IMPROVED |
| small_small_4 | tabu_search | 3 | 3 | 0 | 5601.54 | 5601.54 | 0.0 | EQUAL |
| small_small_4 | alns | 3 | 3 | 0 | 5752.5 | 5752.5 | 0.0 | EQUAL |
| testver2_0 | ils_main | 4 | 4 | 0 | 2228.147 | 2228.147 | 0.0 | EQUAL |
| testver2_0 | greedy_nearest_neighbor | 4 | 4 | 0 | 2627.298 | 2627.298 | 0.0 | EQUAL |
| testver2_0 | greedy_savings | 4 | 4 | 0 | 2507.619 | 2507.619 | 0.0 | EQUAL |
| testver2_0 | tool_ortools_routing | 4 | 4 | 0 | 2493.62 | 2493.62 | 0.0 | EQUAL |
| testver2_0 | tool_ortools_milp | 4 | 4 | 0 | 2311.443 | 2311.443 | 0.0 | EQUAL |
| testver2_0 | tabu_search | 4 | 4 | 0 | 2470.729 | 2470.729 | 0.0 | EQUAL |
| testver2_0 | alns | 4 | 4 | 0 | 2497.905 | 2497.905 | 0.0 | EQUAL |
| testver2_2 | ils_main | 6 | 6 | 0 | 19324.391 | 19302.189 | -0.11 | IMPROVED |
| testver2_2 | greedy_nearest_neighbor | 8 | 8 | 0 | 27571.16 | 27571.16 | 0.0 | EQUAL |
| testver2_2 | greedy_savings | 6 | 6 | 0 | 20359.503 | 20359.503 | 0.0 | EQUAL |
| testver2_2 | tool_ortools_routing | 6 | 6 | 0 | 20359.503 | 20359.503 | 0.0 | EQUAL |
| testver2_2 | tool_ortools_milp | 6 | 7 | 1 | 19974.156 | 22924.087 | 14.77 | REGRESSED |
| testver2_2 | tabu_search | 6 | 6 | 0 | 20359.503 | 20359.503 | 0.0 | EQUAL |
| testver2_2 | alns | 6 | 6 | 0 | 20065.08 | 20065.08 | 0.0 | EQUAL |
| testver2_3 | ils_main | 10 | 10 | 0 | 33718.569 | 33718.569 | 0.0 | EQUAL |
| testver2_3 | greedy_nearest_neighbor | 11 | 11 | 0 | 35539.708 | 35539.708 | 0.0 | EQUAL |
| testver2_3 | greedy_savings | 11 | 11 | 0 | 35436.563 | 35436.563 | 0.0 | EQUAL |
| testver2_3 | tool_ortools_routing | 11 | 11 | 0 | 35436.563 | 35436.563 | 0.0 | EQUAL |
| testver2_3 | tool_ortools_milp | 11 | 11 | 0 | 33872.111 | 33872.111 | 0.0 | EQUAL |
| testver2_3 | tabu_search | 11 | 11 | 0 | 34009.528 | 34009.528 | 0.0 | EQUAL |
| testver2_3 | alns | 11 | 11 | 0 | 35436.563 | 35436.563 | 0.0 | EQUAL |
| opt_10s_8 | ils_main | 1 | 1 | 0 | 1753.0 | 1710.0 | -2.45 | IMPROVED |
| opt_10s_8 | greedy_nearest_neighbor | 1 | 1 | 0 | 1775.0 | 1775.0 | 0.0 | EQUAL |
| opt_10s_8 | greedy_savings | 1 | 1 | 0 | 1921.0 | 1921.0 | 0.0 | EQUAL |
| opt_10s_8 | tool_ortools_routing | 1 | 1 | 0 | 1770.0 | 1770.0 | 0.0 | EQUAL |
| opt_10s_8 | tool_ortools_milp | 1 | 1 | 0 | 1770.0 | 1770.0 | 0.0 | EQUAL |
| opt_10s_8 | tabu_search | 1 | 1 | 0 | 1775.0 | 1775.0 | 0.0 | EQUAL |
| opt_10s_8 | alns | 1 | 1 | 0 | 1770.0 | 1770.0 | 0.0 | EQUAL |
| opt_10s_9 | ils_main | 4 | 4 | 0 | 7495.0 | 7183.0 | -4.16 | IMPROVED |
| opt_10s_9 | greedy_nearest_neighbor | 4 | 4 | 0 | 8999.0 | 8999.0 | 0.0 | EQUAL |
| opt_10s_9 | greedy_savings | 4 | 4 | 0 | 7862.0 | 7862.0 | 0.0 | EQUAL |
| opt_10s_9 | tool_ortools_routing | 4 | 4 | 0 | 7647.0 | 7647.0 | 0.0 | EQUAL |
| opt_10s_9 | tool_ortools_milp | 4 | 4 | 0 | 7701.0 | 7701.0 | 0.0 | EQUAL |
| opt_10s_9 | tabu_search | 4 | 4 | 0 | 7836.0 | 7836.0 | 0.0 | EQUAL |
| opt_10s_9 | alns | 4 | 4 | 0 | 7834.0 | 7834.0 | 0.0 | EQUAL |
