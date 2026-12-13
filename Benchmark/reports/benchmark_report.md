# Báo cáo Thực nghiệm & Đánh giá Thuật toán SBRP

- **Nguồn dữ liệu benchmark:** `Benchmark\latest_benchmark.csv`
- **Phiên bản:** `v1_baseline`
- **Số bộ test:** 10 | **Số thuật toán:** 7
- **Tiêu chí xếp hạng (Lexicographic):** Tính khả thi (`feasible`) -> Số xe ít nhất (`num_buses`) -> Tổng thời gian phục vụ ít nhất (`total_service_time`).

## 1. Bảng tổng hợp trung bình theo thuật toán

| algorithm | tests | feasible_rate_pct | avg_buses | avg_service_time_s | avg_drive_dist_km | avg_walk_dist_km | avg_util_pct | avg_runtime_s |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ils_main | 10 | 90.0 | 3.7 | 8170.4 | 58.8 | 31.59 | 83.9 | 1.375 |
| tool_ortools_milp | 10 | 90.0 | 3.8 | 8326.5 | 60.06 | 34.57 | 83.0 | 1.344 |
| tabu_search | 10 | 90.0 | 3.8 | 8408.0 | 59.45 | 30.38 | 83.0 | 0.808 |
| alns | 10 | 90.0 | 3.8 | 8510.6 | 60.57 | 30.38 | 83.0 | 2.5 |
| tool_ortools_routing | 10 | 90.0 | 3.8 | 8523.5 | 60.69 | 33.84 | 83.0 | 2.006 |
| greedy_savings | 10 | 90.0 | 3.8 | 8695.1 | 62.1 | 29.99 | 83.0 | 0.001 |
| greedy_nearest_neighbor | 10 | 90.0 | 4.0 | 9683.2 | 71.09 | 33.9 | 80.6 | 0.001 |

## 2. Biểu đồ so sánh

![So sánh số xe trung bình](charts/avg_buses_comparison.png)

![So sánh tổng thời gian phục vụ](charts/avg_service_time_comparison.png)

![So sánh thời gian chạy](charts/runtime_comparison.png)

## 3. Chi tiết kết quả theo từng bộ test

| test_id | algorithm | feasible | num_buses | lower_bound_buses | total_service_time | total_drive_dist | runtime_sec | verdict_vs_oracle |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| small_small_0 | ils_main | True | 2 | 2 | 1611.64 | 9.579 | 1.1251 | BETTER |
| small_small_0 | greedy_nearest_neighbor | True | 2 | 2 | 1745.66 | 10.25 | 0.0001 | WORSE |
| small_small_0 | greedy_savings | True | 2 | 2 | 1617.41 | 9.636 | 0.0001 | EQUAL |
| small_small_0 | tool_ortools_routing | True | 2 | 2 | 1617.41 | 9.636 | 2.0322 | EQUAL |
| small_small_0 | tool_ortools_milp | True | 2 | 2 | 1617.41 | 9.636 | 0.0603 | EQUAL |
| small_small_0 | tabu_search | True | 2 | 2 | 1617.41 | 9.636 | 0.0117 | EQUAL |
| small_small_0 | alns | True | 2 | 2 | 1617.41 | 9.636 | 2.5 | EQUAL |
| small_small_1 | ils_main | True | 2 | 2 | 2477.67 | 15.133 | 1.1251 | BETTER |
| small_small_1 | greedy_nearest_neighbor | True | 2 | 2 | 2749.16 | 16.811 | 0.0003 | WORSE |
| small_small_1 | greedy_savings | True | 2 | 2 | 2835.05 | 16.959 | 0.0002 | WORSE |
| small_small_1 | tool_ortools_routing | True | 2 | 2 | 2487.92 | 15.082 | 2.0016 | EQUAL |
| small_small_1 | tool_ortools_milp | True | 2 | 2 | 2487.92 | 15.082 | 0.8113 | EQUAL |
| small_small_1 | tabu_search | True | 2 | 2 | 2487.92 | 15.082 | 0.026 | EQUAL |
| small_small_1 | alns | True | 2 | 2 | 2487.92 | 15.082 | 2.5 | EQUAL |
| small_small_2 | ils_main | True | 2 | 2 | 3264.75 | 19.484 | 1.1252 | WORSE |
| small_small_2 | greedy_nearest_neighbor | True | 2 | 2 | 3637.94 | 21.879 | 0.0003 | WORSE |
| small_small_2 | greedy_savings | True | 2 | 2 | 3757.02 | 22.004 | 0.0007 | WORSE |
| small_small_2 | tool_ortools_routing | True | 2 | 2 | 3261.75 | 18.945 | 2.0017 | EQUAL |
| small_small_2 | tool_ortools_milp | True | 2 | 2 | 3261.75 | 18.945 | 2.0288 | EQUAL |
| small_small_2 | tabu_search | True | 2 | 2 | 3539.94 | 21.582 | 0.0121 | WORSE |
| small_small_2 | alns | True | 2 | 2 | 3261.75 | 18.945 | 2.5003 | EQUAL |
| small_small_3 | ils_main | True | 3 | 3 | 4215.85 | 24.932 | 1.1252 | BETTER |
| small_small_3 | greedy_nearest_neighbor | True | 3 | 3 | 5397.95 | 34.09 | 0.0004 | WORSE |
| small_small_3 | greedy_savings | True | 3 | 3 | 4902.29 | 30.687 | 0.0003 | WORSE |
| small_small_3 | tool_ortools_routing | True | 3 | 3 | 4425.98 | 26.46 | 2.0018 | EQUAL |
| small_small_3 | tool_ortools_milp | True | 3 | 3 | 4425.98 | 26.46 | 0.87 | EQUAL |
| small_small_3 | tabu_search | True | 3 | 3 | 4382.71 | 26.443 | 2.5001 | BETTER |
| small_small_3 | alns | True | 3 | 3 | 4382.71 | 26.443 | 2.5001 | BETTER |
| small_small_4 | ils_main | True | 3 | 3 | 5614.63 | 34.71 | 1.1251 | BETTER |
| small_small_4 | greedy_nearest_neighbor | True | 3 | 3 | 6789.58 | 42.419 | 0.0005 | WORSE |
| small_small_4 | greedy_savings | True | 3 | 3 | 5752.5 | 35.961 | 0.0004 | WORSE |
| small_small_4 | tool_ortools_routing | True | 3 | 3 | 5735.65 | 35.222 | 2.0008 | WORSE |
| small_small_4 | tool_ortools_milp | True | 3 | 3 | 5843.59 | 35.826 | 2.8797 | WORSE |
| small_small_4 | tabu_search | True | 3 | 3 | 5601.54 | 34.177 | 2.5003 | BETTER |
| small_small_4 | alns | True | 3 | 3 | 5752.5 | 35.961 | 2.5002 | WORSE |
| testver2_0 | ils_main | True | 4 | 4 | 2228.147 | 9.683 | 1.1251 | BETTER |
| testver2_0 | greedy_nearest_neighbor | True | 4 | 4 | 2627.298 | 12.607 | 0.0006 | WORSE |
| testver2_0 | greedy_savings | True | 4 | 4 | 2507.619 | 12.1 | 0.0008 | WORSE |
| testver2_0 | tool_ortools_routing | True | 4 | 4 | 2493.62 | 11.819 | 2.0019 | WORSE |
| testver2_0 | tool_ortools_milp | True | 4 | 4 | 2311.443 | 10.615 | 2.4172 | BETTER |
| testver2_0 | tabu_search | True | 4 | 4 | 2470.729 | 11.878 | 2.5001 | BETTER |
| testver2_0 | alns | True | 4 | 4 | 2497.905 | 11.846 | 2.5 | WORSE |
| testver2_2 | ils_main | True | 6 | 6 | 19324.391 | 138.059 | 1.1253 | WORSE |
| testver2_2 | greedy_nearest_neighbor | True | 8 | 6 | 27571.16 | 195.608 | 0.0019 | WORSE |
| testver2_2 | greedy_savings | True | 6 | 6 | 20359.503 | 141.163 | 0.0017 | WORSE |
| testver2_2 | tool_ortools_routing | True | 6 | 6 | 20359.503 | 141.163 | 2.0042 | WORSE |
| testver2_2 | tool_ortools_milp | True | 6 | 6 | 19974.156 | 141.953 | 2.2904 | WORSE |
| testver2_2 | tabu_search | True | 6 | 6 | 20359.503 | 141.163 | 0.0108 | WORSE |
| testver2_2 | alns | True | 6 | 6 | 20065.08 | 141.388 | 2.5001 | WORSE |
| testver2_3 | ils_main | False | 10 | 10 | 33718.569 | 240.361 | 2.5007 | INVALID |
| testver2_3 | greedy_nearest_neighbor | False | 11 | 10 | 35539.708 | 260.192 | 0.0043 | INVALID |
| testver2_3 | greedy_savings | False | 11 | 10 | 35436.563 | 252.131 | 0.0051 | INVALID |
| testver2_3 | tool_ortools_routing | False | 11 | 10 | 35436.563 | 252.131 | 2.008 | INVALID |
| testver2_3 | tool_ortools_milp | False | 11 | 10 | 33872.111 | 244.744 | 0.0141 | INVALID |
| testver2_3 | tabu_search | False | 11 | 10 | 34009.528 | 242.457 | 0.4521 | INVALID |
| testver2_3 | alns | False | 11 | 10 | 35436.563 | 252.131 | 2.501 | INVALID |
| opt_10s_8 | ils_main | True | 1 | 1 | 1753.0 | 14.271 | 1.1252 | WORSE |
| opt_10s_8 | greedy_nearest_neighbor | True | 1 | 1 | 1775.0 | 12.281 | 0.0007 | WORSE |
| opt_10s_8 | greedy_savings | True | 1 | 1 | 1921.0 | 15.631 | 0.0009 | WORSE |
| opt_10s_8 | tool_ortools_routing | True | 1 | 1 | 1770.0 | 14.179 | 2.0039 | WORSE |
| opt_10s_8 | tool_ortools_milp | True | 1 | 1 | 1770.0 | 14.179 | 0.0175 | WORSE |
| opt_10s_8 | tabu_search | True | 1 | 1 | 1775.0 | 12.281 | 0.0019 | WORSE |
| opt_10s_8 | alns | True | 1 | 1 | 1770.0 | 14.179 | 2.5001 | WORSE |
| opt_10s_9 | ils_main | True | 4 | 3 | 7495.0 | 81.817 | 2.2509 | WORSE |
| opt_10s_9 | greedy_nearest_neighbor | True | 4 | 3 | 8999.0 | 104.804 | 0.0028 | WORSE |
| opt_10s_9 | greedy_savings | True | 4 | 3 | 7862.0 | 84.718 | 0.0029 | WORSE |
| opt_10s_9 | tool_ortools_routing | True | 4 | 3 | 7647.0 | 82.271 | 2.0041 | WORSE |
| opt_10s_9 | tool_ortools_milp | True | 4 | 3 | 7701.0 | 83.208 | 2.0536 | WORSE |
| opt_10s_9 | tabu_search | True | 4 | 3 | 7836.0 | 79.801 | 0.061 | WORSE |
| opt_10s_9 | alns | True | 4 | 3 | 7834.0 | 80.132 | 2.5004 | WORSE |
