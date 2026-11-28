# Định dạng Đầu vào

Mỗi instance là một file JSON. Dưới đây là schema kèm mô tả các trường.

## Schema JSON

```json
{
  "name": "C101",                    // Tên instance (kiểu Solomon)
  "n_customers": 100,               // Số lượng khách hàng
  "variant": "A_natural" | "B_forced",  // Loại biến thể
  "depot": {
    "x": 40,                         // Tọa độ x của depot
    "y": 50                          // Tọa độ y của depot
  },
  "truck_capacity": 200,            // Q^T: tải trọng tối đa xe tải (từ Solomon)
  "fleet_size": 25,                 // M: số cặp xe tải-drone (từ Solomon)
  "horizon": 1236,                  // Giờ đóng cửa kho của Solomon (chỉ mang tính mô tả)

  "customers": [                     // Mảng n_customers đối tượng
    {
      "id": 1,                       // ID khách hàng (đánh số từ 1)
      "x": 45,                       // Tọa độ x
      "y": 68,                       // Tọa độ y
      "demand": 10,                  // d_i: nhu cầu (kg)
      "ready_time": 912,            // e_i: thời điểm bắt đầu phục vụ sớm nhất (phút)
      "due_time": 967,              // l_i: thời điểm bắt đầu phục vụ muộn nhất mong muốn (phút)
      "service_time": 90,           // s_i^T: phục vụ bằng xe tải (phút)
      "service_drone": 1.5,         // s_i^D: phục vụ bằng drone (phút)
      "drone_eligible": true,       // true nếu khách hàng thuộc C^D
      "truck_only": false,          // true nếu khách hàng BẮT BUỘC phục vụ bằng xe tải
      "forced_drone": false         // true nếu cạnh xe tải bị loại (chỉ biến thể B)
    }
    // ... (100 khách hàng)
  ],

  "flexible_sites": [               // Các điểm phóng/thu hồi linh hoạt F
    {
      "id": "F1",                    // ID điểm
      "x": 35.2,                     // Tọa độ x
      "y": 67.8                      // Tọa độ y
    }
    // ... (~10 điểm)
  ],

  "drone_params": {                  // Tham số drone và sạc
    "drone_speed": 1.8,             // v_drone (đơn vị khoảng cách / phút, = 15 m/s)
    "truck_speed": 1.0,             // v_truck (đơn vị khoảng cách / phút, = 30 km/h)
    "battery_max": 1.0,             // B_max (1.0 = 3.9688 kWh)
    "battery_min": 0.2,             // B_min (dự trữ an toàn)
    "charge_rate_stopped": 0.02058, // ρ_s (pin / phút, đầu vào)
    "charge_rate_moving": 0.02058,  // ρ_m (pin / phút, đầu vào)
    "eta_c": 0.81,                  // η_c: pin nhận được η_c × ρ
    "launch_time": 1.0,             // ℓ (phút)
    "recovery_time": 1.0,           // r (phút)
    "drone_payload_cap": 30,        // Q^D (kg)
    "P0": 0.03448,                  // Công suất cơ sở drone (pin / phút, không tải)
    "alpha": 0.000702,              // Mức tăng công suất trên mỗi kg
    "hover_power": 0.03448,         // P_hover (pin / phút)
    "detour_factor": 1.0,           // Khoảng cách xe tải = detour_factor × Euclidean
    "truck_energy_rate": 0.1121,    // Năng lượng xe tải (pin / đơn vị khoảng cách)
    "forced_drone_pct": 0.15        // Tỉ lệ khách hàng bắt buộc drone (biến thể B)
  },

  "drone_eligible_set": [4, 7, ...],   // Danh sách ID khách hàng drone-eligible
  "forced_drone_only": [4, 7, ...]     // Danh sách ID khách hàng chỉ drone (biến thể B)
}
```

## Tính khoảng cách và thời gian

```python
import math

def euclidean(a, b):
    return math.sqrt((a["x"] - b["x"])**2 + (a["y"] - b["y"])**2)

# Thời gian di chuyển xe tải giữa nút i và g:
def truck_time(node_i, node_g, params):
    dist = params["detour_factor"] * euclidean(node_i, node_g)
    return dist / params["truck_speed"]

# Thời gian bay drone giữa nút i và j:
def drone_time(node_i, node_j, params):
    dist = euclidean(node_i, node_j)
    return dist / params["drone_speed"]

# Năng lượng chuyến bay drone (phóng tại i, phục vụ j, thu hồi tại g):
def drone_energy(node_i, node_j, node_g, demand_j, hover_time, params):
    dist_ij = euclidean(node_i, node_j)
    dist_jg = euclidean(node_j, node_g)
    t_ij = dist_ij / params["drone_speed"]
    t_jg = dist_jg / params["drone_speed"]
    energy = (params["P0"] + params["alpha"] * demand_j) * t_ij  # có tải
    energy += params["P0"] * t_jg                                 # không tải
    energy += params["hover_power"] * hover_time                  # lơ lửng
    return energy

# Năng lượng xe tải (tỉ lệ với khoảng cách):
def truck_energy(node_i, node_g, params):
    return params["truck_energy_rate"] * params["detour_factor"] * euclidean(node_i, node_g)
```

## Tham số bổ sung (không có trong file instance)

Đây là các tham số mức thí nghiệm do người chạy thuật toán thiết lập:

| Tham số | Ký hiệu | Mặc định | Mô tả |
|---------|----------|----------|-------|
| Số cặp | M | theo instance (`fleet_size` = 25) | Số cặp xe tải-drone |
| Giới hạn tardiness | eps_L | 50.0 | Tổng tardiness có trọng số tối đa |
| Trọng số tardiness | w_i | 1.0 | Trọng số mỗi khách hàng (đồng nhất) |
| Hiệu suất sạc | η_c | theo instance (0.81) | Chỉ đặt khác khi thí nghiệm độ nhạy |
| Pin ban đầu | B_k^0 | 1.0 | = B_max |

## Biến thể B: khách hàng bắt buộc drone

Trong các instance biến thể B, khách hàng có `forced_drone: true` **không có cạnh xe tải**. Xe tải không thể ghé thăm các khách hàng này. Họ phải được:
1. Phân công vào chuyến bay drone, VÀ
2. Drone phải được phóng từ và thu hồi tại các nút xe tải có thể tiếp cận.

Nếu thuật toán của bạn biểu diễn tuyến xe tải dạng hoán vị, khách hàng forced-drone KHÔNG ĐƯỢC xuất hiện trong tuyến xe tải. Họ chỉ xuất hiện dưới dạng phân công drone j_{k,h}.
