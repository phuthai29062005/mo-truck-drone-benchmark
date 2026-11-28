# Bộ Benchmark cho Bài toán Định tuyến Xe tải-Drone Đa mục tiêu

**Định tuyến xe tải-drone đa mục tiêu với điểm hẹn linh hoạt, sạc từng phần và cửa sổ thời gian mềm**

## Nhánh này: NSGA-II

Repo được chia thành 5 nhánh, mỗi nhánh một thuật toán. Mô hình, dữ liệu, simulator
(`truck_drone/model.py`, `truck_drone/encoding.py`) và các script đánh giá giống nhau ở cả 5 nhánh.

| Nhánh | Thuật toán |
|---|---|
| `algo/prism-hgs` | PRISM-HGS (thuật toán chính) |
| `algo/nsga2` | NSGA-II |
| `algo/nsga3` | NSGA-III |
| `algo/moead` | MOEA/D |
| `algo/nsalns` | NSALNS (Peng et al., 2025) |

Nhánh này chứa **NSGA-II**: `truck_drone/nsga2.py`. Mô tả chi tiết: [docs/baseline_implementation.md](docs/baseline_implementation.md).

Nguồn: Deb, Pratap, Agarwal, Meyarivan (2002), doi:10.1109/4235.996017.

```bash
python3 -m truck_drone instances/R101_A.json --time-limit 60
PYTHONPATH=. python3 scripts/run_experiments.py --config config/experiment_v4.json \
  --algorithms NSGA-II --out results/run1
python3 -m unittest discover -s tests -v
```

## Tổng quan bài toán

- **M** cặp xe tải-drone; mỗi xe tải mang chính xác một drone
- Mỗi chuyến bay drone phục vụ đúng 1 khách hàng; phóng tại điểm dừng h, thu hồi tại điểm dừng h+1
- Điểm thu hồi: kho hàng (depot), khách hàng, hoặc điểm linh hoạt (flexible site)
- Sạc từng phần: trên xe tải đang di chuyển (tốc độ rho_m) hoặc khi xe dừng (tốc độ rho_s, tốn thêm thời gian dừng)
- Cửa sổ thời gian mềm: tổng trễ có trọng số là ràng buộc (L_total <= eps_L), không phải mục tiêu
- **Mục tiêu**: tối thiểu hóa makespan T_max VÀ tối thiểu hóa tổng năng lượng hệ thống E_system
- **Đầu ra**: xấp xỉ mặt trận Pareto

## Cấu trúc thư mục

```
mo-truck-drone-benchmark/
  README.md                    # File này
  docs/
    problem_specification.md   # Mô hình toán học đầy đủ
    input_format.md            # Định dạng đầu vào JSON
    output_format.md           # Định dạng đầu ra cho mặt trận Pareto
    algorithms.md              # Các thuật toán so sánh kèm tài liệu tham khảo
    evaluation.md              # Chỉ số đánh giá và quy trình thực nghiệm
  data/solomon/                # 56 file gốc của Solomon, không sửa
  instances/                   # 112 bộ test (56 cơ sở x 2 biến thể)
    C101_A.json ... RC208_B.json
  scripts/
    evaluate.py                # Tính HV, IGD+, epsilon indicator
    validate_solution.py       # Kiểm tra tính khả thi của lời giải
    generate_instances.py      # Dựng bộ test từ data/solomon (để tái tạo)
```

## Bộ test

56 instance gốc của Solomon (1987) với 100 khách hàng, chia thành 6 loại, mỗi loại có 2 biến thể:

| Loại | Số lượng | Phân bố không gian | Cửa sổ thời gian |
|------|----------|--------------------|--------------------|
| C1 (C101-C109) | 9 | Cụm (Clustered) | Hẹp (Tight) |
| C2 (C201-C208) | 8 | Cụm (Clustered) | Rộng (Wide) |
| R1 (R101-R112) | 12 | Ngẫu nhiên (Random) | Hẹp (Tight) |
| R2 (R201-R211) | 11 | Ngẫu nhiên (Random) | Rộng (Wide) |
| RC1 (RC101-RC108) | 8 | Hỗn hợp (Mixed) | Hẹp (Tight) |
| RC2 (RC201-RC208) | 8 | Hỗn hợp (Mixed) | Rộng (Wide) |

Tọa độ, nhu cầu, cửa sổ thời gian, thời gian phục vụ, sức chứa và số xe (25) giữ nguyên như file của Solomon. Nguồn của từng tham số drone nằm ở mục 11 của `docs/problem_specification.md`.

**Biến thể A** (Solomon nguyên vẹn): xe tải tới được mọi khách hàng theo đường thẳng Euclid với tốc độ 30 km/h; drone bay với tốc độ 54 km/h.

**Biến thể B** (có khách hàng chỉ UAV tới được): như A, nhưng 15 khách hàng drone-eligible, chọn ngẫu nhiên, bị cắt đường bộ và chỉ drone phục vụ được.

## Hướng dẫn nhanh

1. Chọn một instance, ví dụ: `instances/R101_A.json`
2. Chạy thuật toán của bạn; xuất kết quả theo định dạng trong `docs/output_format.md`
3. Kiểm tra tính khả thi: `python scripts/validate_solution.py R101_A.json your_solution.json`
4. Đánh giá: `python scripts/evaluate.py --ref reference_front.json your_solution.json`

## Thuật toán so sánh

Xem `docs/algorithms.md` (ở các nhánh baseline) để biết danh sách đầy đủ kèm tài liệu tham khảo.

**Lưu ý dữ liệu:** số cặp mặc định lấy từ `fleet_size` của instance (25, như
Solomon). Tham số `--M` chỉ dùng khi muốn thí nghiệm với đội xe khác.

## Chỉ số đánh giá

Xem `docs/evaluation.md` để biết quy trình: HV, IGD+, epsilon indicator, #ND, runtime.

## Trích dẫn

Nếu bạn sử dụng bộ benchmark này, vui lòng trích dẫn:
```
[Tham khảo bài báo - sẽ cập nhật]
```

## Giấy phép

Bộ benchmark và các script đánh giá được phát hành cho mục đích nghiên cứu học thuật.
