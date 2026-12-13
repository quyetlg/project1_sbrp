# Báo cáo Thực nghiệm & Đánh giá Thuật toán SBRP

- **Nguồn dữ liệu benchmark:** `Benchmark\results\v1_full_10s.csv`
- **Phiên bản:** `v1_full_10s`
- **Số bộ test:** 25 | **Số thuật toán:** 7
- **Tiêu chí xếp hạng (Lexicographic):** Tính khả thi (`feasible`) -> Số xe ít nhất (`num_buses`) -> Tổng thời gian phục vụ ít nhất (`total_service_time`).

## 1. Bảng tổng hợp trung bình theo thuật toán

| algorithm | tests | feasible_rate_pct | avg_buses | avg_service_time_s | avg_drive_dist_km | avg_walk_dist_km | avg_util_pct | avg_runtime_s |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| tabu_search | 25 | 92.0 | 14.76 | 30150.8 | 206.38 | 164.65 | 86.6 | 3.851 |
| alns | 25 | 92.0 | 14.76 | 30156.1 | 207.23 | 164.65 | 86.6 | 10.001 |
| tool_ortools_routing | 25 | 92.0 | 14.8 | 31916.7 | 219.8 | 170.45 | 86.5 | 10.029 |
| greedy_savings | 25 | 92.0 | 14.8 | 32451.6 | 224.5 | 162.06 | 86.5 | 0.039 |
| greedy_nearest_neighbor | 25 | 92.0 | 14.84 | 31203.2 | 215.41 | 170.53 | 85.6 | 0.03 |
| tool_ortools_milp | 25 | 92.0 | 15.0 | 31501.3 | 218.75 | 174.85 | 83.9 | 3.391 |
| ils_main | 25 | 80.0 | 13.64 | 26732.5 | 181.27 | 157.81 | 89.9 | 6.001 |

## 2. Biểu đồ so sánh

![So sánh số xe trung bình](charts/avg_buses_comparison.png)

![So sánh tổng thời gian phục vụ](charts/avg_service_time_comparison.png)

![So sánh thời gian chạy](charts/runtime_comparison.png)

## 3. Chi tiết kết quả theo từng bộ test

| test_id | algorithm | feasible | num_buses | lower_bound_buses | total_service_time | total_drive_dist | runtime_sec | verdict_vs_oracle |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| small_small_0 | ils_main | True | 2 | 2 | 1611.64 | 9.579 | 4.5001 | BETTER |
| small_small_0 | greedy_nearest_neighbor | True | 2 | 2 | 1745.66 | 10.25 | 0.0002 | WORSE |
| small_small_0 | greedy_savings | True | 2 | 2 | 1617.41 | 9.636 | 0.0001 | EQUAL |
| small_small_0 | tool_ortools_routing | True | 2 | 2 | 1617.41 | 9.636 | 10.0312 | EQUAL |
| small_small_0 | tool_ortools_milp | True | 2 | 2 | 1617.41 | 9.636 | 0.1196 | EQUAL |
| small_small_0 | tabu_search | True | 2 | 2 | 1617.41 | 9.636 | 0.0119 | EQUAL |
| small_small_0 | alns | True | 2 | 2 | 1617.41 | 9.636 | 10.0 | EQUAL |
| small_small_1 | ils_main | True | 2 | 2 | 2477.67 | 15.133 | 4.5001 | BETTER |
| small_small_1 | greedy_nearest_neighbor | True | 2 | 2 | 2749.16 | 16.811 | 0.0002 | WORSE |
| small_small_1 | greedy_savings | True | 2 | 2 | 2835.05 | 16.959 | 0.0002 | WORSE |
| small_small_1 | tool_ortools_routing | True | 2 | 2 | 2487.92 | 15.082 | 10.0016 | EQUAL |
| small_small_1 | tool_ortools_milp | True | 2 | 2 | 2487.92 | 15.082 | 0.7711 | EQUAL |
| small_small_1 | tabu_search | True | 2 | 2 | 2487.92 | 15.082 | 0.023 | EQUAL |
| small_small_1 | alns | True | 2 | 2 | 2487.92 | 15.082 | 10.0001 | EQUAL |
| small_small_2 | ils_main | True | 2 | 2 | 3264.75 | 19.484 | 4.5001 | WORSE |
| small_small_2 | greedy_nearest_neighbor | True | 2 | 2 | 3637.94 | 21.879 | 0.0003 | WORSE |
| small_small_2 | greedy_savings | True | 2 | 2 | 3757.02 | 22.004 | 0.0004 | WORSE |
| small_small_2 | tool_ortools_routing | True | 2 | 2 | 3261.75 | 18.945 | 10.0011 | EQUAL |
| small_small_2 | tool_ortools_milp | True | 2 | 2 | 3261.75 | 18.945 | 1.9542 | EQUAL |
| small_small_2 | tabu_search | True | 2 | 2 | 3539.94 | 21.582 | 0.0125 | WORSE |
| small_small_2 | alns | True | 2 | 2 | 3261.75 | 18.945 | 10.0001 | EQUAL |
| small_small_3 | ils_main | True | 3 | 3 | 4215.85 | 24.932 | 4.5001 | BETTER |
| small_small_3 | greedy_nearest_neighbor | True | 3 | 3 | 5397.95 | 34.09 | 0.0004 | WORSE |
| small_small_3 | greedy_savings | True | 3 | 3 | 4902.29 | 30.687 | 0.0003 | WORSE |
| small_small_3 | tool_ortools_routing | True | 3 | 3 | 4425.98 | 26.46 | 10.0012 | EQUAL |
| small_small_3 | tool_ortools_milp | True | 3 | 3 | 4425.98 | 26.46 | 0.8565 | EQUAL |
| small_small_3 | tabu_search | True | 3 | 3 | 4382.71 | 26.443 | 10.0001 | BETTER |
| small_small_3 | alns | True | 3 | 3 | 4382.71 | 26.443 | 10.0001 | BETTER |
| small_small_4 | ils_main | True | 3 | 3 | 5612.26 | 34.431 | 4.5003 | BETTER |
| small_small_4 | greedy_nearest_neighbor | True | 3 | 3 | 6789.58 | 42.419 | 0.0008 | WORSE |
| small_small_4 | greedy_savings | True | 3 | 3 | 5752.5 | 35.961 | 0.0005 | WORSE |
| small_small_4 | tool_ortools_routing | True | 3 | 3 | 5735.65 | 35.222 | 10.0011 | WORSE |
| small_small_4 | tool_ortools_milp | True | 3 | 3 | 5726.9 | 35.151 | 7.7094 | EQUAL |
| small_small_4 | tabu_search | True | 3 | 3 | 5601.54 | 34.177 | 10.0001 | BETTER |
| small_small_4 | alns | True | 3 | 3 | 5752.5 | 35.961 | 10.0003 | WORSE |
| testver2_0 | ils_main | True | 4 | 4 | 2228.147 | 9.683 | 4.5001 | BETTER |
| testver2_0 | greedy_nearest_neighbor | True | 4 | 4 | 2627.298 | 12.607 | 0.0007 | WORSE |
| testver2_0 | greedy_savings | True | 4 | 4 | 2507.619 | 12.1 | 0.0008 | WORSE |
| testver2_0 | tool_ortools_routing | True | 4 | 4 | 2493.62 | 11.819 | 10.0015 | WORSE |
| testver2_0 | tool_ortools_milp | True | 4 | 4 | 2311.443 | 10.615 | 2.3906 | BETTER |
| testver2_0 | tabu_search | True | 4 | 4 | 2470.729 | 11.878 | 10.0 | BETTER |
| testver2_0 | alns | True | 4 | 4 | 2497.905 | 11.846 | 10.0001 | WORSE |
| testver2_1 | ils_main | True | 19 | 19 | 23386.408 | 138.771 | 4.5009 | WORSE |
| testver2_1 | greedy_nearest_neighbor | True | 19 | 19 | 19475.99 | 110.725 | 0.0157 | BETTER |
| testver2_1 | greedy_savings | True | 19 | 19 | 20562.497 | 120.404 | 0.0189 | WORSE |
| testver2_1 | tool_ortools_routing | True | 19 | 19 | 18368.871 | 103.823 | 10.0149 | BETTER |
| testver2_1 | tool_ortools_milp | True | 19 | 19 | 20730.23 | 123.362 | 0.0345 | WORSE |
| testver2_1 | tabu_search | True | 19 | 19 | 17738.746 | 98.427 | 10.0003 | BETTER |
| testver2_1 | alns | True | 19 | 19 | 18154.728 | 101.319 | 10.0003 | BETTER |
| testver2_2 | ils_main | True | 6 | 6 | 19302.189 | 137.806 | 4.5 | WORSE |
| testver2_2 | greedy_nearest_neighbor | True | 8 | 6 | 27571.16 | 195.608 | 0.0085 | WORSE |
| testver2_2 | greedy_savings | True | 6 | 6 | 20359.503 | 141.163 | 0.0036 | WORSE |
| testver2_2 | tool_ortools_routing | True | 6 | 6 | 20359.503 | 141.163 | 10.008 | WORSE |
| testver2_2 | tool_ortools_milp | True | 7 | 6 | 22924.087 | 163.289 | 9.3078 | WORSE |
| testver2_2 | tabu_search | True | 6 | 6 | 20359.503 | 141.163 | 0.0207 | WORSE |
| testver2_2 | alns | True | 6 | 6 | 20065.08 | 141.388 | 10.0001 | WORSE |
| testver2_3 | ils_main | False | 10 | 10 | 33718.569 | 240.361 | 10.0007 | INVALID |
| testver2_3 | greedy_nearest_neighbor | False | 11 | 10 | 35539.708 | 260.192 | 0.0075 | INVALID |
| testver2_3 | greedy_savings | False | 11 | 10 | 35436.563 | 252.131 | 0.0097 | INVALID |
| testver2_3 | tool_ortools_routing | False | 11 | 10 | 35436.563 | 252.131 | 10.0151 | INVALID |
| testver2_3 | tool_ortools_milp | False | 11 | 10 | 33872.111 | 244.744 | 0.0312 | INVALID |
| testver2_3 | tabu_search | False | 11 | 10 | 34009.528 | 242.457 | 0.8416 | INVALID |
| testver2_3 | alns | False | 11 | 10 | 35436.563 | 252.131 | 10.0035 | INVALID |
| testver2_4 | ils_main | False | 13 | 13 | 86896.873 | 661.798 | 10.0023 | INVALID |
| testver2_4 | greedy_nearest_neighbor | False | 39 | 13 | 281385.996 | 2114.836 | 0.0185 | INVALID |
| testver2_4 | greedy_savings | False | 40 | 13 | 290421.721 | 2169.453 | 0.0289 | INVALID |
| testver2_4 | tool_ortools_routing | False | 40 | 13 | 290421.721 | 2169.453 | 10.0284 | INVALID |
| testver2_4 | tool_ortools_milp | False | 39 | 13 | 273935.283 | 2062.841 | 0.0358 | INVALID |
| testver2_4 | tabu_search | False | 39 | 13 | 281385.996 | 2114.836 | 0.0638 | INVALID |
| testver2_4 | alns | False | 39 | 13 | 281385.996 | 2114.836 | 10.0064 | INVALID |
| testver2_5 | ils_main | True | 20 | 20 | 19911.731 | 111.264 | 4.5013 | BETTER |
| testver2_5 | greedy_nearest_neighbor | True | 20 | 20 | 19535.901 | 108.384 | 0.0263 | BETTER |
| testver2_5 | greedy_savings | True | 20 | 20 | 19073.549 | 105.282 | 0.0331 | BETTER |
| testver2_5 | tool_ortools_routing | True | 20 | 20 | 18425.144 | 101.469 | 10.0208 | BETTER |
| testver2_5 | tool_ortools_milp | True | 20 | 20 | 17437.904 | 94.685 | 0.3381 | BETTER |
| testver2_5 | tabu_search | True | 20 | 20 | 18004.651 | 99.05 | 10.0009 | BETTER |
| testver2_5 | alns | True | 20 | 20 | 17783.665 | 96.975 | 10.0011 | BETTER |
| testver2_6 | ils_main | False | 56 | 56 | 119692.148 | 800.153 | 10.0033 | INVALID |
| testver2_6 | greedy_nearest_neighbor | True | 56 | 56 | 90812.972 | 577.703 | 0.2225 | BETTER |
| testver2_6 | greedy_savings | True | 56 | 56 | 102252.176 | 677.184 | 0.267 | BETTER |
| testver2_6 | tool_ortools_routing | True | 56 | 56 | 95160.076 | 612.477 | 10.1682 | BETTER |
| testver2_6 | tool_ortools_milp | True | 56 | 56 | 104373.816 | 688.374 | 2.7474 | BETTER |
| testver2_6 | tabu_search | True | 56 | 56 | 89276.648 | 569.143 | 10.0011 | BETTER |
| testver2_6 | alns | True | 56 | 56 | 89240.705 | 570.845 | 10.0006 | BETTER |
| testver2_7 | ils_main | False | 56 | 56 | 119692.148 | 800.153 | 10.002 | INVALID |
| testver2_7 | greedy_nearest_neighbor | True | 56 | 56 | 90812.972 | 577.703 | 0.127 | BETTER |
| testver2_7 | greedy_savings | True | 56 | 56 | 102252.176 | 677.184 | 0.1658 | BETTER |
| testver2_7 | tool_ortools_routing | True | 56 | 56 | 95160.076 | 612.477 | 10.1108 | BETTER |
| testver2_7 | tool_ortools_milp | True | 56 | 56 | 104373.816 | 688.374 | 2.7623 | BETTER |
| testver2_7 | tabu_search | True | 56 | 56 | 89276.648 | 569.143 | 10.001 | BETTER |
| testver2_7 | alns | True | 56 | 56 | 89325.501 | 572.209 | 10.0028 | BETTER |
| testver2_8 | ils_main | False | 52 | 52 | 73140.107 | 453.93 | 10.0017 | INVALID |
| testver2_8 | greedy_nearest_neighbor | True | 52 | 52 | 58882.638 | 345.494 | 0.1283 | BETTER |
| testver2_8 | greedy_savings | True | 52 | 52 | 64596.082 | 391.109 | 0.1768 | BETTER |
| testver2_8 | tool_ortools_routing | True | 52 | 52 | 70116.833 | 435.385 | 10.1143 | BETTER |
| testver2_8 | tool_ortools_milp | True | 52 | 52 | 61875.886 | 370.6 | 3.2713 | BETTER |
| testver2_8 | tabu_search | True | 52 | 52 | 57787.317 | 337.726 | 10.0005 | BETTER |
| testver2_8 | alns | True | 52 | 52 | 57629.995 | 340.124 | 10.0044 | BETTER |
| testver2_9 | ils_main | True | 32 | 32 | 69476.895 | 459.983 | 10.0037 | WORSE |
| testver2_9 | greedy_nearest_neighbor | True | 32 | 32 | 43283.196 | 262.757 | 0.0464 | BETTER |
| testver2_9 | greedy_savings | True | 32 | 32 | 48983.981 | 309.58 | 0.0568 | BETTER |
| testver2_9 | tool_ortools_routing | True | 32 | 32 | 49748.942 | 314.312 | 10.0524 | BETTER |
| testver2_9 | tool_ortools_milp | True | 32 | 32 | 47040.313 | 298.599 | 0.6155 | BETTER |
| testver2_9 | tabu_search | True | 32 | 32 | 42634.365 | 259.114 | 10.0001 | BETTER |
| testver2_9 | alns | True | 32 | 32 | 42484.529 | 261.584 | 10.004 | BETTER |
| opt_10s_0 | ils_main | True | 8 | 8 | 12561.0 | 105.883 | 4.5004 | WORSE |
| opt_10s_0 | greedy_nearest_neighbor | True | 8 | 8 | 13637.0 | 119.196 | 0.0082 | WORSE |
| opt_10s_0 | greedy_savings | True | 8 | 8 | 12248.0 | 106.92 | 0.01 | WORSE |
| opt_10s_0 | tool_ortools_routing | True | 8 | 8 | 12688.0 | 113.868 | 10.0085 | WORSE |
| opt_10s_0 | tool_ortools_milp | True | 8 | 8 | 12959.0 | 117.049 | 9.5386 | WORSE |
| opt_10s_0 | tabu_search | True | 8 | 8 | 12179.0 | 104.092 | 4.5307 | WORSE |
| opt_10s_0 | alns | True | 8 | 8 | 12179.0 | 104.092 | 10.0003 | WORSE |
| opt_10s_1 | ils_main | True | 9 | 9 | 9072.0 | 47.507 | 4.5008 | BETTER |
| opt_10s_1 | greedy_nearest_neighbor | True | 9 | 9 | 10784.0 | 61.052 | 0.0288 | WORSE |
| opt_10s_1 | greedy_savings | True | 9 | 9 | 9704.0 | 48.583 | 0.0365 | WORSE |
| opt_10s_1 | tool_ortools_routing | True | 9 | 9 | 9232.0 | 50.756 | 10.0278 | BETTER |
| opt_10s_1 | tool_ortools_milp | True | 9 | 9 | 8524.0 | 44.019 | 3.4391 | BETTER |
| opt_10s_1 | tabu_search | True | 9 | 9 | 9704.0 | 48.583 | 0.3568 | WORSE |
| opt_10s_1 | alns | True | 9 | 9 | 9704.0 | 48.583 | 10.0004 | WORSE |
| opt_10s_2 | ils_main | True | 6 | 6 | 13110.0 | 109.614 | 4.501 | WORSE |
| opt_10s_2 | greedy_nearest_neighbor | True | 7 | 6 | 13464.0 | 119.294 | 0.0095 | WORSE |
| opt_10s_2 | greedy_savings | True | 7 | 6 | 13256.0 | 113.563 | 0.0126 | WORSE |
| opt_10s_2 | tool_ortools_routing | True | 7 | 6 | 12167.0 | 106.011 | 10.0104 | WORSE |
| opt_10s_2 | tool_ortools_milp | True | 9 | 6 | 13083.0 | 120.127 | 9.7983 | WORSE |
| opt_10s_2 | tabu_search | True | 7 | 6 | 13256.0 | 113.563 | 0.0347 | WORSE |
| opt_10s_2 | alns | True | 7 | 6 | 13072.0 | 112.884 | 10.0005 | WORSE |
| opt_10s_3 | ils_main | True | 11 | 11 | 17743.0 | 134.489 | 4.501 | WORSE |
| opt_10s_3 | greedy_nearest_neighbor | True | 11 | 11 | 17082.0 | 122.699 | 0.0515 | BETTER |
| opt_10s_3 | greedy_savings | True | 11 | 11 | 15820.0 | 114.105 | 0.0693 | BETTER |
| opt_10s_3 | tool_ortools_routing | True | 11 | 11 | 16636.0 | 121.449 | 10.0532 | BETTER |
| opt_10s_3 | tool_ortools_milp | True | 12 | 11 | 15774.0 | 117.665 | 10.088 | WORSE |
| opt_10s_3 | tabu_search | True | 11 | 11 | 15805.0 | 114.106 | 0.1475 | BETTER |
| opt_10s_3 | alns | True | 11 | 11 | 15534.0 | 113.422 | 10.0002 | BETTER |
| opt_10s_4 | ils_main | True | 3 | 3 | 3519.0 | 28.084 | 4.5002 | BETTER |
| opt_10s_4 | greedy_nearest_neighbor | True | 3 | 3 | 4938.0 | 46.536 | 0.0029 | WORSE |
| opt_10s_4 | greedy_savings | True | 3 | 3 | 3931.0 | 32.94 | 0.0042 | WORSE |
| opt_10s_4 | tool_ortools_routing | True | 3 | 3 | 3628.0 | 28.609 | 10.0041 | WORSE |
| opt_10s_4 | tool_ortools_milp | True | 3 | 3 | 3628.0 | 28.609 | 0.0384 | WORSE |
| opt_10s_4 | tabu_search | True | 3 | 3 | 3931.0 | 32.94 | 0.017 | WORSE |
| opt_10s_4 | alns | True | 3 | 3 | 3931.0 | 32.94 | 10.0001 | WORSE |
| opt_10s_5 | ils_main | True | 10 | 10 | 10742.0 | 48.036 | 4.5008 | BETTER |
| opt_10s_5 | greedy_nearest_neighbor | True | 10 | 10 | 10463.0 | 50.665 | 0.0288 | BETTER |
| opt_10s_5 | greedy_savings | True | 10 | 10 | 11887.0 | 62.489 | 0.0365 | WORSE |
| opt_10s_5 | tool_ortools_routing | True | 10 | 10 | 12377.0 | 63.812 | 10.0289 | WORSE |
| opt_10s_5 | tool_ortools_milp | True | 11 | 10 | 10040.0 | 45.319 | 9.1925 | WORSE |
| opt_10s_5 | tabu_search | True | 10 | 10 | 10281.0 | 48.823 | 0.0901 | BETTER |
| opt_10s_5 | alns | True | 10 | 10 | 10106.0 | 46.888 | 10.0002 | BETTER |
| opt_10s_6 | ils_main | True | 5 | 5 | 3650.0 | 10.398 | 4.5051 | WORSE |
| opt_10s_6 | greedy_nearest_neighbor | True | 5 | 5 | 3911.0 | 12.1 | 0.0128 | WORSE |
| opt_10s_6 | greedy_savings | True | 5 | 5 | 3964.0 | 12.732 | 0.0197 | WORSE |
| opt_10s_6 | tool_ortools_routing | True | 5 | 5 | 3650.0 | 10.398 | 10.0136 | WORSE |
| opt_10s_6 | tool_ortools_milp | True | 5 | 5 | 3627.0 | 10.851 | 0.1017 | BETTER |
| opt_10s_6 | tabu_search | True | 5 | 5 | 3650.0 | 10.398 | 0.0409 | WORSE |
| opt_10s_6 | alns | True | 5 | 5 | 3650.0 | 10.398 | 10.0003 | WORSE |
| opt_10s_7 | ils_main | True | 4 | 4 | 4395.0 | 38.476 | 4.5004 | WORSE |
| opt_10s_7 | greedy_nearest_neighbor | True | 4 | 4 | 4779.0 | 45.148 | 0.0062 | WORSE |
| opt_10s_7 | greedy_savings | True | 4 | 4 | 5387.0 | 50.041 | 0.0085 | WORSE |
| opt_10s_7 | tool_ortools_routing | True | 4 | 4 | 4902.0 | 43.767 | 10.007 | WORSE |
| opt_10s_7 | tool_ortools_milp | True | 5 | 4 | 4031.0 | 37.067 | 0.0449 | WORSE |
| opt_10s_7 | tabu_search | True | 4 | 4 | 4779.0 | 45.148 | 0.024 | WORSE |
| opt_10s_7 | alns | True | 4 | 4 | 4615.0 | 47.873 | 10.0001 | WORSE |
| opt_10s_8 | ils_main | True | 1 | 1 | 1710.0 | 14.048 | 4.5001 | WORSE |
| opt_10s_8 | greedy_nearest_neighbor | True | 1 | 1 | 1775.0 | 12.281 | 0.0008 | WORSE |
| opt_10s_8 | greedy_savings | True | 1 | 1 | 1921.0 | 15.631 | 0.0011 | WORSE |
| opt_10s_8 | tool_ortools_routing | True | 1 | 1 | 1770.0 | 14.179 | 10.0038 | WORSE |
| opt_10s_8 | tool_ortools_milp | True | 1 | 1 | 1770.0 | 14.179 | 0.0201 | WORSE |
| opt_10s_8 | tabu_search | True | 1 | 1 | 1775.0 | 12.281 | 0.002 | WORSE |
| opt_10s_8 | alns | True | 1 | 1 | 1770.0 | 14.179 | 10.0001 | WORSE |
| opt_10s_9 | ils_main | True | 4 | 3 | 7183.0 | 77.675 | 9.0009 | BETTER |
| opt_10s_9 | greedy_nearest_neighbor | True | 4 | 3 | 8999.0 | 104.804 | 0.0028 | WORSE |
| opt_10s_9 | greedy_savings | True | 4 | 3 | 7862.0 | 84.718 | 0.0032 | WORSE |
| opt_10s_9 | tool_ortools_routing | True | 4 | 3 | 7647.0 | 82.271 | 10.0041 | WORSE |
| opt_10s_9 | tool_ortools_milp | True | 4 | 3 | 7701.0 | 83.208 | 9.5798 | WORSE |
| opt_10s_9 | tabu_search | True | 4 | 3 | 7836.0 | 79.801 | 0.0601 | WORSE |
| opt_10s_9 | alns | True | 4 | 3 | 7834.0 | 80.132 | 10.0002 | WORSE |
