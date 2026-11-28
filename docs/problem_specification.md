# Đặc tả Bài toán

## Định tuyến xe tải-drone đa mục tiêu với điểm hẹn linh hoạt, sạc từng phần và cửa sổ thời gian mềm

### 1. Loại bài toán

Tĩnh, ngoại tuyến, tất định. Mọi dữ liệu đã biết trước khi lập kế hoạch.

### 2. Cấu hình hệ thống

1. **M** cặp xe tải-drone. Mỗi xe tải mang chính xác một drone.
2. Xe tải xuất phát từ và quay về kho hàng (depot, nút 0).
3. Mỗi khách hàng được phục vụ đúng một lần, bởi xe tải hoặc drone.
4. Mỗi chuyến bay drone phục vụ đúng **một** khách hàng.
5. Drone phóng tại điểm dừng h của xe tải và thu hồi tại điểm dừng h+1.
6. Nút phóng/thu hồi có thể là: depot, nút khách hàng, hoặc điểm linh hoạt (flexible site).
7. Drone phải quay về **cùng** xe tải đã phóng nó.
8. Các chuyến bay của cùng một cặp không chồng chéo.
9. Xe tải và drone đồng bộ tại nút thu hồi trước khi tiếp tục.
10. Drone được sạc (từng phần) khi ở trên xe tải: khi xe di chuyển hoặc khi xe dừng.
11. Drone KHÔNG được sạc trong khi đang bay (sortie).
12. Khách hàng có cửa sổ thời gian mềm [e_i, l_i], áp dụng cho thời điểm **bắt đầu** phục vụ, đúng như định nghĩa của Solomon. Đến sớm thì chờ; bắt đầu phục vụ sau l_i thì bị tính tardiness.

### 3. Các tập hợp

- **C** = {1, ..., n}: tập khách hàng
- **F** = {n+1, ..., n+f}: tập điểm linh hoạt phóng/thu hồi
- **V** = {0} ∪ C ∪ F: tất cả các nút; 0 = depot
- **K** = {1, ..., M}: tập cặp xe tải-drone
- **C^D** = {i ∈ C : d_i ≤ Q^D và i đủ điều kiện bay drone}: tập khách hàng drone-eligible

### 4. Tham số

#### 4.1 Tham số khách hàng
Với mỗi khách hàng i ∈ C:
- **d_i**: nhu cầu (kg), lấy từ Solomon
- **s_i^T**: thời gian phục vụ bằng xe tải tại khách hàng i (trường `service_time`), lấy từ Solomon: 90 phút với họ C, 10 phút với họ R và RC
- **s_i^D**: thời gian phục vụ bằng drone tại khách hàng i (1.5 phút, trường `service_drone`)
- **e_i**: thời điểm bắt đầu phục vụ sớm nhất (ready time), lấy từ Solomon
- **l_i**: thời điểm bắt đầu phục vụ muộn nhất mong muốn (due date), lấy từ Solomon
- **w_i** ≥ 0: trọng số tardiness

Với depot và điểm linh hoạt: s_i^T = s_i^D = 0.

#### 4.2 Tham số phương tiện
- **M**: số cặp xe tải-drone (trường `fleet_size`, = 25 như trong file Solomon)
- **Q^T**: sức chứa xe tải, lấy từ Solomon: 200 kg (C1, R1, RC1), 700 kg (C2), 1000 kg (R2, RC2)
- **Q^D**: tải trọng drone (= drone_payload_cap = 30 kg)
- **B_max**: dung lượng pin tối đa (chuẩn hóa về 1.0 = 3.9688 kWh)
- **B_min**: mức pin an toàn tối thiểu (= 0.2)
- **B_k^0**: pin ban đầu của drone k (= B_max)
- **rho_s**: tốc độ sạc đầu vào khi xe dừng (= 1/(60 × 0.81) ≈ 0.02058 mỗi phút)
- **rho_m**: tốc độ sạc đầu vào khi xe di chuyển, drone trên xe (= rho_s). Pin nhận được η_c × rho = 1/60 mỗi phút, tức 1C
- **eta_c**: hiệu suất sạc và pin (= 0.81 trong benchmark)
- **ℓ** (ell): thời gian chuẩn bị phóng (= 1.0)
- **r**: thời gian thu hồi (= 1.0)

#### 4.3 Thời gian di chuyển và năng lượng
- **v_truck** = 1.0 đơn vị/phút: tốc độ xe tải (30 km/h)
- **v_drone** = 1.8 đơn vị/phút: tốc độ drone (15 m/s)
- **τ^T_{ig}** = dist_truck(i,g) / v_truck: thời gian di chuyển xe tải
  - Biến thể A: dist_truck(i,g) = detour_factor × euclidean(i,g) = euclidean(i,g), như Solomon
  - Biến thể B: dist_truck(i,g) như biến thể A, nhưng xe tải không tới được khách hàng forced_drone
- **τ^D_{ij}** = euclidean(i,j) / v_drone: thời gian bay drone
- **E^T_{ig}** = truck_energy_rate × dist_truck(i,g): năng lượng xe tải, với truck_energy_rate ≈ 0.1121 pin mỗi đơn vị khoảng cách (0.89 kWh/km)
- **P_0** = 1/29 ≈ 0.03448: công suất cơ sở drone, tính bằng pin mỗi phút (không tải)
- **α** = (1/18 − 1/29)/30 ≈ 0.000702: mức tăng công suất trên mỗi kg tải
- **P_hover** = 1/29 ≈ 0.03448: công suất bay lơ lửng
- **E_{L/R}**: năng lượng phóng/thu hồi (đơn giản hóa: 0 trong benchmark, đã tính trong thời gian sortie)

#### 4.4 Mô hình năng lượng drone

Cho một segment hợp tác (phóng tại i, phục vụ khách hàng j, thu hồi tại g):

```
E^D_{ijg} = (P_0 + α × d_j) × τ^D_{ij}    # bay có tải i → j
           + P_0 × τ^D_{jg}                  # bay không tải j → g
           + P_hover × H^D                    # chờ lơ lửng
           + E_{L/R}                           # năng lượng phóng/thu hồi
```

#### 4.5 Chất lượng dịch vụ
- **eps_L**: tổng tardiness có trọng số tối đa cho phép

### 5. Biểu diễn lời giải

Một lời giải X bao gồm, cho mỗi cặp k:
- Tuyến xe tải: R_k = (v_{k,0}, v_{k,1}, ..., v_{k,H_k}), với v_{k,0} = v_{k,H_k} = 0
- Loại segment: u_{k,h} ∈ {0, 1}. 0 = xe tải thuần, 1 = hợp tác (chuyến bay drone)
- Phân công drone: j_{k,h} cho các segment hợp tác
- Kế hoạch sạc: q_{k,h} (lượng sạc), c_{k,h} (thời gian dừng để sạc)

### 6. Tính thời gian

#### 6.1 Xe tải tại điểm dừng
```
D_{k,h} = max(A_{k,h}, e_{v_{k,h}}) + σ_{k,h} + c_{k,h}
```
trong đó σ_{k,h} = s^T_{v_{k,h}} nếu xe tải phục vụ khách hàng tại đó, 0 nếu ngược lại.

#### 6.2 Segment xe tải thuần (u_{k,h} = 0)
```
A_{k,h+1} = D_{k,h} + τ^T_{v_{k,h}, v_{k,h+1}}
```

#### 6.3 Segment hợp tác (u_{k,h} = 1)
Nút phóng i = v_{k,h}, khách hàng drone j = j_{k,h}, nút thu hồi g = v_{k,h+1}.

```
A_j^D = D_{k,h} + ℓ + τ^D_{ij}              # drone đến khách hàng
S_j^D = max(A_j^D, e_j)                      # drone bắt đầu phục vụ
C_j   = S_j^D + s_j^D                        # hoàn thành phục vụ

Δ^D = ℓ + τ^D_{ij} + max(0, e_j - A_j^D) + s_j^D + τ^D_{jg}
Δ^T = τ^T_{ig}

W^T  = max(0, Δ^D - Δ^T)                     # xe tải chờ drone
H^D  = max(0, Δ^T - Δ^D)                     # drone bay lơ lửng chờ xe tải

A_{k,h+1} = D_{k,h} + max(Δ^T, Δ^D) + r
```

### 7. Động lực học pin

```
B_{k,0}   = B_k^0                            # pin ban đầu

# Lượng sạc giới hạn bởi:
0 ≤ q_{k,h} ≤ η_c × [ρ_s × c_{k,h} + (1 - u_{k,h}) × ρ_m × τ^T]

# Không vượt quá max:
B_{k,h} + q_{k,h} ≤ B_max

# Phải đủ pin trước khi phóng:
B_{k,h} + q_{k,h} ≥ E^D + B_min   (nếu u_{k,h} = 1)

# Cập nhật:
B_{k,h+1} = B_{k,h} + q_{k,h} - u_{k,h} × E^D

# Giới hạn:
B_min ≤ B_{k,h} ≤ B_max   với mọi k, h
```

### 8. Cửa sổ thời gian mềm

```
L_i = max(0, S_i - l_i)                      # độ trễ
L_total = Σ_{i ∈ C} w_i × L_i               # tổng tardiness có trọng số
L_total ≤ eps_L                              # ràng buộc
```

S_i là thời điểm bắt đầu phục vụ: max(A_{k,h}, e_i) nếu xe tải phục vụ, S_i^D nếu drone phục vụ. Solomon quy định cửa sổ cho thời điểm bắt đầu phục vụ. Nếu tính trễ lúc hoàn thành thì nhiều file C1 vô nghiệm ngay từ dữ liệu vì thời gian phục vụ 90 phút dài hơn cửa sổ.

### 9. Mục tiêu

```
f_1(X) = T_max = max_{k ∈ K} A_{k, H_k}    # tối thiểu hóa makespan
f_2(X) = E_truck + E_drone / η_c            # tối thiểu hóa tổng năng lượng hệ thống

min (f_1, f_2)   thỏa mãn tất cả ràng buộc trên
```

Đầu ra: xấp xỉ mặt trận Pareto (tập các lời giải không bị trội).

### 10. Chi tiết Biến thể B

Trong biến thể B, các khách hàng được đánh dấu `forced_drone: true` không có cạnh xe tải: mọi đường bộ tới họ đều bị cắt. Họ BẮT BUỘC phải được phục vụ bằng drone. Xe tải không thể ghé thăm họ. Thuật toán phải đảm bảo các khách hàng này được phân công vào chuyến bay drone.

Mỗi instance có 15 khách hàng như vậy, chọn ngẫu nhiên đều trong các khách hàng drone-eligible, với seed lấy theo tên instance.

### 11. Đơn vị và nguồn tham số

Dữ liệu khách hàng là 56 instance 100 khách hàng gốc của Solomon (1987), bản phát hành trên trang SINTEF TOP, lưu không sửa trong `data/solomon/`. Tọa độ, nhu cầu, cửa sổ thời gian, thời gian phục vụ xe tải, sức chứa và số xe được chép nguyên từ các file đó. Biến thể A và B đều giữ nguyên các số này; chỉ phần drone là thêm vào.

Đơn vị: 1 đơn vị thời gian = 1 phút, 1 đơn vị khoảng cách = 0.5 km (vùng 50 × 50 km), nhu cầu tính bằng kg, năng lượng tính bằng số pin đầy (1.0 = 3.9688 kWh). File Solomon ngầm định xe chạy 1 đơn vị khoảng cách mỗi đơn vị thời gian, và 30 km/h đúng bằng 0.5 km mỗi phút, nên không phải co giãn số nào của Solomon. Muốn so sánh số liệu của `f_2` theo kWh thì nhân với 3.9688.

| Tham số | Giá trị | Nguồn |
|---|---|---|
| Tọa độ, d_i, e_i, l_i, s_i^T, Q^T, M | theo từng file | Solomon 1987 |
| Tốc độ xe tải | 30 km/h | Zhen et al. 2022; van Steenbergen et al. 2023 (Nepal, Palu) |
| Tốc độ drone | 15 m/s | DJI FlyCart 30, tốc độ dùng để đo tầm bay |
| Tải trọng drone | 30 kg | DJI FlyCart 30, pin đôi |
| Pin | 2 × 1984.4 Wh | DJI DB2000 |
| Thời gian lơ lửng | 29 phút không tải, 18 phút với 30 kg | DJI FlyCart 30 |
| Công suất bay bằng và lơ lửng | bằng nhau | Dorling et al. 2017; tầm bay DJI 28 km và 16 km ở 15 m/s cho 31 và 18 phút |
| B_min | 0.2 | Độ xả 0.8: Dukkanci et al. 2021; Tamke & Buscher |
| Sạc | 1C, cả khi xe dừng và khi xe chạy | DJI (1.0C ở 5–15 °C); Tamke & Buscher |
| η_c | 0.81 | Stolaroff et al. 2018: pin 90%, sạc 90% |
| Phóng và thu hồi | 1 phút | Ha et al. theo Murray & Chu 2015 |
| s_i^D | 1.5 phút | Tamke & Buscher (90 giây) |
| Năng lượng xe tải | 0.10 L/km × 8.9 kWh/L | Zhen et al. 2022; AFDC; Stolaroff et al. 2018 (van NV200, 10.2 km/L) |
| Hệ số đường vòng | 1.0 | Solomon dùng khoảng cách Euclid |

Khách hàng là drone-eligible khi nhu cầu không quá 30 kg và có ít nhất một điểm phóng (depot, điểm linh hoạt hoặc khách hàng khác) đủ gần để bay đi có tải và về không tải trong phần pin dùng được.

**Giả định, không có số đo thực tế:** quy đổi 1 đơn vị khoảng cách = 0.5 km được suy ra từ tốc độ 30 km/h và giả định 1 đơn vị thời gian = 1 phút, vì Solomon không gán đơn vị; thời gian phục vụ và độ dài ngày làm việc của Solomon (ví dụ C2 kéo dài 56.5 giờ) không phải số liệu cứu trợ; 10 điểm linh hoạt và việc chọn 15 khách hàng bắt buộc drone là ngẫu nhiên, không có số đo về phân bố thực tế; `f_2` cộng kWh nhiên liệu với kWh điện.
