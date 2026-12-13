# Mô tả Bài toán Định tuyến Xe buýt Trường học (School Bus Routing Problem - SBRP)

## 1. Tổng quan bài toán

Bài toán **Định tuyến xe buýt trường học (Single-School Bus Routing Problem - SBRP)** với **lựa chọn điểm dừng (Bus Stop Selection)** yêu cầu lập kế hoạch:
1. **Chọn tập điểm dừng xe buýt (Bus Stop Selection)** từ tập các điểm dừng tiềm năng.
2. **Phân công học sinh (Student Assignment)** tại mỗi địa chỉ nhà ở đến một điểm dừng khả thi trong phạm vi đi bộ cho phép.
3. **Lập lộ trình cho đội xe buýt (Bus Routing)** đi qua các điểm dừng đã chọn để đón toàn bộ học sinh và đưa về trường học sao cho thỏa mãn các ràng buộc về sức chứa và thời gian hành trình.

Bài toán kết hợp hai lớp bài toán NP-khó kinh điển: **Set Covering Problem (SCP)** và **Capacitated Open Vehicle Routing Problem with Maximum Duration (COVRP-MD)**.

---

## 2. Hàm mục tiêu (Thứ tự ưu tiên từ điển — Lexicographic Objective)

Trong dự án này, lời giải được tối ưu và so sánh theo **thứ tự ưu tiên từ điển (lexicographic)**:

1. **Tính khả thi (Feasibility):** Thỏa mãn toàn bộ các ràng buộc cứng (sức chứa xe, khoảng cách đi bộ tối đa, mọi học sinh đều được đón, thời gian phục vụ tối đa của mỗi tuyến).
2. **Mục tiêu 1 (Ưu tiên cao nhất):** **Tối thiểu hóa số lượng xe buýt cần sử dụng** ($K = \text{num\_bus}$).
   - Cận dưới lý thuyết về số xe: $K_{\min} = \left\lceil \frac{\sum_{a \in V_2} q_a}{C_{\max}} \right\rceil$.
3. **Mục tiêu 2:** Với cùng số lượng xe nhỏ nhất, **tối thiểu hóa tổng thời gian phục vụ của tất cả các xe** ($\sum_{r=1}^{K} T_r$, tính bằng giây).
4. **Các chỉ số phụ theo dõi thêm:** Tổng quãng đường xe chạy ($\text{km}$), tổng quãng đường học sinh đi bộ ($\text{km}$), thời gian tuyến dài nhất ($\text{s}$), tỉ lệ lấp đầy xe trung bình ($\%$).

---

## 3. Các ràng buộc bài toán

Cho tập điểm dừng $V_1 = \{0, 1, \dots, |V_1|-1\}$ (với $0$ là **trường học**, $1 \dots |V_1|-1$ là các điểm dừng tiềm năng) và tập địa chỉ học sinh $V_2 = \{0, 1, \dots, |V_2|-1\}$:

1. **Phục vụ đầy đủ học sinh:** Mọi địa chỉ $a \in V_2$ (có $q_a$ học sinh) phải được gán vào đúng một điểm dừng $s_a \in V_1 \setminus \{0\}$.
2. **Ràng buộc khoảng cách đi bộ tối đa ($m_w$):** Địa chỉ $a$ chỉ được gán vào điểm dừng $s$ nếu khoảng cách đi bộ thỏa mãn:
   $$d_{\text{walk}}(a, s) \le m_w$$
3. **Đón đủ học sinh tại mỗi điểm dừng (cho phép tách đón — Split Delivery):** Một điểm dừng có thể có nhiều hơn một xe buýt đi qua nếu lượng học sinh lớn hoặc để tối ưu hành trình. Tổng số học sinh các xe đón tại điểm dừng $s$ phải không nhỏ hơn tổng số học sinh được gán tới $s$:
   $$\sum_{r=1}^{K} w_{r,s} \ge \sum_{a \in V_2 : s_a = s} q_a \quad \forall s \in V_1 \setminus \{0\}$$
4. **Mỗi xe qua một điểm dừng tối đa 1 lần:** Trên cùng một tuyến xe $r$, không có điểm dừng nào xuất hiện lặp lại.
5. **Ràng buộc sức chứa tối đa của xe ($C_{\max}$):** Tổng số học sinh trên mỗi xe không vượt quá sức chứa:
   $$\sum_{s \in R_r} w_{r,s} \le C_{\max} \quad \forall r \in \{1, \dots, K\}$$
6. **Ràng buộc thời gian phục vụ tối đa của một xe ($m_t$):**
   - Mỗi tuyến $R_r = (v_1, v_2, \dots, v_l)$ là **tuyến mở đầu (open-start)** bắt đầu đón khách từ điểm dừng đầu tiên $v_1$, lần lượt đi qua $v_2, \dots, v_l$ và kết thúc tại **trường học ($0$)**.
   - Thời gian dừng đón khách (dwell time) tại điểm dừng $v_j$ có $w_{r, v_j}$ học sinh lên xe là:
     $$\text{dwell}(w_{r, v_j}) = t_{\text{stop}} + t_{\text{pass}} \cdot w_{r, v_j}$$
     (mặc định $t_{\text{stop}} = 15\text{s}$, $t_{\text{pass}} = 5\text{s/học sinh}$).
   - Tổng thời gian phục vụ của xe $r$:
     $$T_r = \sum_{j=1}^{l-1} t_{\text{drive}}(v_j, v_{j+1}) + t_{\text{drive}}(v_l, 0) + \sum_{j=1}^{l} \left(t_{\text{stop}} + t_{\text{pass}} \cdot w_{r, v_j}\right)$$
   - Ràng buộc cứng:
     $$T_r \le 60 \cdot m_t \quad (\text{giây}), \quad \forall r \in \{1, \dots, K\}$$
   - Trong quá trình tìm kiếm (penalty relaxation), nếu tuyến vượt quá giới hạn $M_T = 60 \cdot m_t$, hàm phạt quá thời gian theo Lewis & Smith-Miles (2018) được tính:
     $$\text{cost}(T_r) = \begin{cases} T_r & \text{nếu } T_r \le M_T \\ M_T + M_T \cdot (1 + T_r - M_T) & \text{nếu } T_r > M_T \end{cases}$$

---

## 4. Mô hình hóa Toán học (MILP)

Xét tập xe tiềm năng $B = \{1, \dots, K_{\max}\}$ và nút bắt đầu ảo $0'$ (với $t_{\text{drive}}(0', s) = 0$ cho mọi $s \in V_1 \setminus \{0\}$ để biểu diễn tuyến open-start kết thúc tại trường $0$):

- **Biến quyết định:**
  - $u_k \in \{0, 1\}$: bằng $1$ nếu xe $k \in B$ được sử dụng.
  - $y_{a, s} \in \{0, 1\}$: bằng $1$ nếu địa chỉ $a \in V_2$ được gán tới điểm dừng $s \in S(a)$ (với $S(a) = \{s \in V_1 \setminus \{0\} : d_{\text{walk}}(a, s) \le m_w\}$).
  - $x_{i, j, k} \in \{0, 1\}$: bằng $1$ nếu xe $k$ đi trực tiếp từ $i$ đến $j$.
  - $z_{s, k} \in \{0, 1\}$: bằng $1$ nếu xe $k$ ghé điểm dừng $s$.
  - $w_{s, k} \ge 0$ (nguyên): số học sinh xe $k$ đón tại điểm dừng $s$.
  - $\tau_{s, k} \ge 0$: thời điểm xe $k$ rời điểm dừng $s$ (dùng để loại chu trình con kiểu MTZ và ràng buộc thời gian hành trình).

- **Hàm mục tiêu (Lexicographic bằng trọng số lớn $W \gg \sum T_r$):**
  $$\min \; W \sum_{k \in B} u_k + \sum_{k \in B} \left( \sum_{i, j} t_{\text{drive}}(i, j)\, x_{i, j, k} + \sum_{s \in V_1 \setminus \{0\}} \left( t_{\text{stop}}\, z_{s, k} + t_{\text{pass}}\, w_{s, k} \right) \right)$$

- **Các ràng buộc chính:**
  1. Gán địa chỉ: $\sum_{s \in S(a)} y_{a, s} = 1, \quad \forall a \in V_2$.
  2. Đón đủ học sinh: $\sum_{k \in B} w_{s, k} = \sum_{a : s \in S(a)} q_a\, y_{a, s}, \quad \forall s \in V_1 \setminus \{0\}$.
  3. Liên kết đón khách & ghé điểm dừng: $w_{s, k} \le C_{\max}\, z_{s, k}, \quad \forall s, k$.
  4. Sức chứa xe: $\sum_{s \in V_1 \setminus \{0\}} w_{s, k} \le C_{\max}\, u_k, \quad \forall k \in B$.
  5. Bảo toàn luồng (Flow conservation): mỗi xe $k$ nếu dùng ($u_k = 1$) xuất phát từ $0'$, đi qua các điểm có $z_{s, k}=1$, và kết thúc tại trường $0$.
  6. Loại chu trình con & thời gian hành trình (MTZ): nếu $x_{i, j, k} = 1$ thì $\tau_{j, k} \ge \tau_{i, k} + t_{\text{drive}}(i, j) + t_{\text{stop}}\, z_{j, k} + t_{\text{pass}}\, w_{j, k}$ và thời gian về đến trường $\tau_{0, k} \le 60 \cdot m_t$.

---

## 5. Định dạng Input & Output

### 5.1. Định dạng tệp Input (`.in` / `.inp`)

```text
num_stop num_addr num_walks m_e m_w m_t capacity sec_per_passenger sec_per_stop
stop_lat[0] stop_lon[0]
...
stop_lat[num_stop - 1] stop_lon[num_stop - 1]
addr_lat[0] addr_lon[0] num_passengers[0]
...
addr_lat[num_addr - 1] addr_lon[num_addr - 1] num_passengers[num_addr - 1]
d_dist[0][0] d_dist[0][1] ... d_dist[0][num_stop - 1]
...
d_dist[num_stop - 1][0] ... d_dist[num_stop - 1][num_stop - 1]
d_time[0][0] d_time[0][1] ... d_time[0][num_stop - 1]
...
d_time[num_stop - 1][0] ... d_time[num_stop - 1][num_stop - 1]
k[0] st[0][0] w_dist[0][0] w_time[0][0] ... st[0][k[0]-1] w_dist[0][k[0]-1] w_time[0][k[0]-1]
...
k[num_addr - 1] ...
```

Trong đó:
- `num_stop` ($|V_1|$): số điểm dừng kể cả trường học (chỉ số `0` là trường học).
- `num_addr` ($|V_2|$): số địa chỉ học sinh.
- `num_walks`: tổng số cạnh đi bộ khả thi.
- `m_e`: khoảng cách tối thiểu được đi xe buýt ($\text{km}$).
- `m_w`: khoảng cách đi bộ tối đa cho phép ($\text{km}$).
- `m_t`: thời gian phục vụ tối đa của mỗi xe (**phút**, khi tính toán nhân `60` để đổi sang **giây**).
- `capacity` ($C_{\max}$): sức chứa tối đa của mỗi xe.
- `sec_per_passenger` ($t_{\text{pass}}$): thời gian lên xe cho mỗi học sinh (giây).
- `sec_per_stop` ($t_{\text{stop}}$): thời gian dừng cố định tại mỗi điểm dừng (giây).
- `d_dist[i][j]`, `d_time[i][j]`: ma trận khoảng cách ($\text{km}$) và thời gian lái xe ($\text{s}$) giữa hai điểm dừng $i, j$.
- `k[i]`: số điểm dừng có thông tin đi bộ từ địa chỉ $i$, theo sau là `k[i]` bộ ba `(stop_id, walk_dist_km, walk_time_sec)`.

### 5.2. Định dạng tệp Output (`.out`)

```text
num_bus
k_0 stop_0_0 weight_0_0 stop_0_1 weight_0_1 ... stop_0_{k_0-1} weight_0_{k_0-1}
...
k_{num_bus-1} stop_{...} weight_{...}
assign[0] assign[1] ... assign[num_addr - 1]
```

Trong đó:
- `num_bus`: tổng số xe buýt được sử dụng.
- `num_bus` dòng tiếp theo: mỗi dòng mô tả 1 tuyến xe bắt đầu bằng số điểm dừng `k_r`, theo sau là `k_r` cặp `(stop_id, weight)` (thứ tự ghé điểm dừng và số học sinh xe đón tại điểm đó). Điểm cuối của mọi tuyến mặc định là trường học `0`.
- Dòng cuối cùng gồm `num_addr` số nguyên `assign[0..num_addr-1]`: chỉ số điểm dừng mà địa chỉ thứ $i$ được phân công đi bộ tới.

---

## 6. Bộ dữ liệu thực nghiệm trong dự án

| Bộ dữ liệu | Thư mục | Nguồn gốc | Số bộ test | Quy mô (`stops / addrs`) | Tham số (`cap / m_t / m_w`) |
| :--- | :--- | :--- | :---: | :---: | :---: |
| **Small Synthetic** | `Test/small/` | Sinh bởi `Scripts/generator.py` | 5 | 12–30 / 15–45 | 25–45 / 45–60 phút / 0.8 km |
| **Hanoi Synthetic (Testver2)** | `Test/testver2/` | Từ `Baitoanxebuyt/Testver2/` | 10 (`0..9`) | 42–640 / 74–1246 | 45 / 60 phút / 0.8 km |
| **Real-World (Lewis 2018)** | `Test/opt_10s/` | Từ `Baitoanxebuyt/opt_10s/` (UK & Australia) | 10 (`0..9`) | 153–1817 / 42–438 | 70 / 45 phút / 1.0–1.6 km |
