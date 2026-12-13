# Project 1 (IT3150) — School Bus Routing Problem (SBRP)

**Trường Công nghệ Thông tin và Truyền thông — Đại học Bách khoa Hà Nội (HUST)**  
- **Sinh viên thực hiện:** Lỗ Gia Quyết (MSSV: 202416330) — Khoa học Máy tính K69  
- **Giảng viên hướng dẫn:** Vũ Đức Vượng  
- **Học kỳ:** 2026.1  

Dự án xây dựng một hệ thống hoàn chỉnh bằng **Python** để mô hình hóa, giải quyết, kiểm chứng và đánh giá thực nghiệm **Bài toán Định tuyến Xe buýt Trường học (Single-School Bus Routing Problem with Bus Stop Selection)** theo mục tiêu thứ tự từ điển (**ưu tiên tối thiểu số xe cần dùng → tối thiểu tổng thời gian phục vụ**).

---

## 1. Cấu trúc dự án

```text
project1_sbrp/
├── README.md                            # Hướng dẫn cấu trúc dự án và cách chạy
├── requirements.txt                     # Danh sách thư viện Python cần thiết
├── Chon_de_tai_va_dinh_huong.docx       # Báo cáo định hướng đề tài Project 1
├── Baitoanxebuyt/                       # Tài liệu, bộ test & source C++ gốc để đối chiếu
├── Problem/
│   └── PROBLEM.md                       # Mô tả bài toán SBRP, ràng buộc, mô hình MILP, Input/Output
├── Algorithm/
│   ├── common.py                        # Cấu trúc dữ liệu, parser nhanh (NumPy), evaluator, Set Cover & 2-Opt
│   ├── ils_main.py                      # Thuật toán chính (chuyển thể sang Python từ code_solver.cpp)
│   ├── greedy_nearest_neighbor.py       # Greedy 1: Max-Coverage Set Cover + Farthest-First Nearest Neighbor
│   ├── greedy_savings.py                # Greedy 2: Min-Walk Set Cover + Open-Start Clarke-Wright Savings
│   ├── tool_ortools_routing.py          # Tool 1: Google OR-Tools Routing Solver (Open-Start VRP + GLS)
│   ├── tool_ortools_milp.py             # Tool 2: Google OR-Tools Linear Solver (SCIP MILP)
│   ├── tabu_search.py                   # Metaheuristic 1: Tabu Search (Relocate, Swap, 2-Opt, Aspiration)
│   └── alns.py                          # Metaheuristic 2: Adaptive Large Neighborhood Search (4 Destroy + 2 Repair)
├── Test/
│   ├── small/                           # 5 bộ test nhỏ (12-30 điểm dừng) + nghiệm chuẩn Oracle (MILP)
│   ├── testver2/                        # 10 bộ test Hà Nội (0..9) từ Baitoanxebuyt/Testver2 + reference .out
│   └── opt_10s/                         # 10 bộ test thực tế UK/Australia (0..9) từ Baitoanxebuyt/opt_10s + .out
├── Output/
│   └── <ten_thuat_toan>/                # Lưu file .out của từng thuật toán ứng với từng bộ test
├── Benchmark/
│   ├── compare_versions.py              # Công cụ so sánh benchmark giữa các phiên bản code khác nhau
│   ├── latest_benchmark.csv             # Kết quả benchmark lần chạy gần nhất
│   ├── results/                         # Lưu trữ lịch sử các phiên bản benchmark (.csv & .json)
│   └── reports/                         # Báo cáo Markdown, Excel (.xlsx), biểu đồ & bản đồ lộ trình PNG
└── Scripts/
    ├── generator.py                     # Sinh bộ dữ liệu test SBRP (Haversine, nhiều kích thước)
    ├── evaluator.py                     # Kiểm tra toàn bộ ràng buộc & tính chỉ số đầu ra
    ├── runner.py                        # Chạy hàng loạt thuật toán trên các bộ test & ghi Benchmark/Output
    ├── oracle.py                        # Xây dựng nghiệm chuẩn MILP (test nhỏ) & đối chiếu Oracle
    └── report_exporter.py               # Xuất báo cáo Markdown, Excel, biểu đồ so sánh & bản đồ lộ trình
```

---

## 2. Cài đặt môi trường

Yêu cầu Python 3.10+ (đã kiểm thử trên Python 3.13):

```bash
pip install -r requirements.txt
```

---

## 3. Hướng dẫn chạy các thành phần

### 3.1. Chạy từng thuật toán riêng lẻ

Tất cả 7 thuật toán trong `Algorithm/` đều hỗ trợ cùng một giao diện dòng lệnh:

```bash
# 1. Thuật toán chính (ILS - port từ code_solver.cpp)
python Algorithm/ils_main.py -i Test/testver2/0.inp -o Output/ils_main/testver2_0.out -t 5

# 2. Greedy 1 (Max-Coverage Set Cover + Farthest-First Nearest Neighbor)
python Algorithm/greedy_nearest_neighbor.py -i Test/testver2/0.inp -o Output/greedy_nearest_neighbor/testver2_0.out

# 3. Greedy 2 (Min-Walk Set Cover + Open-Start Clarke-Wright Savings)
python Algorithm/greedy_savings.py -i Test/testver2/0.inp -o Output/greedy_savings/testver2_0.out

# 4. Tool 1 (Google OR-Tools Routing Solver)
python Algorithm/tool_ortools_routing.py -i Test/testver2/0.inp -o Output/tool_ortools_routing/testver2_0.out -t 5

# 5. Tool 2 (Google OR-Tools SCIP MILP)
python Algorithm/tool_ortools_milp.py -i Test/small/small_0.inp -o Output/tool_ortools_milp/small_0.out -t 10

# 6. Tabu Search
python Algorithm/tabu_search.py -i Test/testver2/0.inp -o Output/tabu_search/testver2_0.out -t 5

# 7. ALNS (Adaptive Large Neighborhood Search)
python Algorithm/alns.py -i Test/testver2/0.inp -o Output/alns/testver2_0.out -t 5
```

### 3.2. Sinh bộ test mới (`Scripts/generator.py`)

```bash
# Sinh bộ 5 test nhỏ vào Test/small/
python Scripts/generator.py --preset small

# Hoặc sinh 1 bộ test tùy chỉnh (ví dụ 35 điểm dừng, 60 địa chỉ, sức chứa 45)
python Scripts/generator.py -o Test/small/custom.inp --stops 35 --addrs 60 --capacity 45 --seed 99
```

### 3.3. Kiểm tra & đánh giá lời giải (`Scripts/evaluator.py`)

```bash
# Đánh giá 1 file output bất kỳ
python Scripts/evaluator.py -i Test/testver2/0.inp -o Output/alns/testver2_0.out

# So sánh lexicographic với nghiệm tham chiếu (Oracle)
python Scripts/evaluator.py -i Test/testver2/0.inp -r Test/testver2/0.out -o Output/alns/testver2_0.out
```

### 3.4. Xây dựng & đối chiếu Oracle (`Scripts/oracle.py`)

```bash
# Sinh nghiệm chuẩn Exact MILP cho bộ Test/small/
python Scripts/oracle.py --build-small --time-limit 15

# Kiểm chứng toàn bộ kết quả trong Output/ so với Oracle
python Scripts/oracle.py --verify
```

### 3.5. Chạy thực nghiệm hàng loạt (`Scripts/runner.py`)

```bash
# Chạy tất cả 7 thuật toán trên bộ test nhỏ (lưu vào phiên bản v1_baseline)
python Scripts/runner.py --suite small --algos all --time-limit 3 --version v1_baseline

# Chạy trên nhiều bộ test (small + testver2 + opt_10s)
python Scripts/runner.py --suite small,testver2,opt_10s --algos all --time-limit 5 --version v1_full

# Chạy chọn lọc một số bộ test cụ thể và thuật toán cụ thể
python Scripts/runner.py --suite testver2 --tests 0,2,3 --algos ils_main,tabu_search,alns --time-limit 5 --version v2_tuned
```

### 3.6. Xuất báo cáo Markdown, Excel & Biểu đồ (`Scripts/report_exporter.py`)

```bash
# Xuất báo cáo tổng hợp + biểu đồ so sánh từ Benchmark/latest_benchmark.csv
python Scripts/report_exporter.py --csv Benchmark/latest_benchmark.csv --out-dir Benchmark/reports

# Vẽ bản đồ lộ trình 2D cho một kết quả cụ thể
python Scripts/report_exporter.py --plot-input Test/testver2/0.inp --plot-output Output/alns/testver2_0.out --plot-save Benchmark/reports/charts/route_map_testver2_0.png
```

### 3.7. So sánh Benchmark giữa các phiên bản code (`Benchmark/compare_versions.py`)

Khi tối ưu thuật toán và chạy lại với `--version v2_improved`, dùng công cụ sau để so sánh trực tiếp độ cải thiện về số xe, tổng thời gian phục vụ và thời gian chạy giữa 2 phiên bản:

```bash
python Benchmark/compare_versions.py --base Benchmark/results/v1_baseline.csv --new Benchmark/results/v2_improved.csv
```

---

## 4. Tóm tắt các thuật toán đã cài đặt

| Nhóm | Tệp mã nguồn | Ý tưởng chính |
| :--- | :--- | :--- |
| **Thuật toán chính** | `Algorithm/ils_main.py` | Iterated Local Search (chuyển thể từ `code_solver.cpp` của dự án): duyệt từ cận dưới số xe $k_{\min}$, BFD + Local Search (2-Opt, Relocate, Swap) + Nhiễu tập phủ điểm dừng (`makeNewCovering`). |
| **Greedy 1** | `Algorithm/greedy_nearest_neighbor.py` | Max-Coverage Set Cover + Farthest-First Nearest Neighbor (khởi tạo từ điểm xa trường nhất, lấp đầy sức chứa để giảm số xe) + Bus Consolidation + 2-Opt. |
| **Greedy 2** | `Algorithm/greedy_savings.py` | Min-Walk Set Cover + Open-Start Clarke-Wright Savings ($\text{saving}(u,v) = t(u,0) - t(u,v)$) + Bus Consolidation + 2-Opt. |
| **Tool 1** | `Algorithm/tool_ortools_routing.py` | Google OR-Tools `RoutingModel` (mô hình hóa tuyến open-start bằng nút ảo, phạt cố định lớn cho mỗi xe để tối ưu lexicographic + Guided Local Search). |
| **Tool 2** | `Algorithm/tool_ortools_milp.py` | Google OR-Tools `pywraplp` (SCIP MILP): giải chính xác Minimum-Stop Set Cover MILP + Exact Open-Start VRP MILP với ràng buộc MTZ cho test nhỏ (và phân rã MILP Set Cover + Savings cho test lớn). |
| **Metaheuristic 1** | `Algorithm/tabu_search.py` | Tabu Search trên lân cận Inter-route Relocate, Inter-route Swap, 2-Opt với danh sách Tabu động và tiêu chuẩn Aspiration theo thứ tự từ điển. |
| **Metaheuristic 2** | `Algorithm/alns.py` | Adaptive Large Neighborhood Search gồm 4 toán tử Destroy (Random, Worst, Shaw, Route Removal) và 2 toán tử Repair (Greedy, Regret-2), cập nhật trọng số thích nghi + Simulated Annealing. |
