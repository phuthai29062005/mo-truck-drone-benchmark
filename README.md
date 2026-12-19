# Bộ Benchmark cho Bài toán Định tuyến Xe tải-Drone Đa mục tiêu

**Định tuyến xe tải-drone đa mục tiêu với điểm hẹn linh hoạt, sạc từng phần và cửa sổ thời gian mềm**

## Nhánh `algo/epsilon-amosa-alns`

Nhánh này bổ sung **ε-AMOSA-ALNS**, chuyển thể từ Zhang, Pan và Gen (2026),
*A robust bi-objective optimization model and heuristic solution for truck-drone collaboration
in humanitarian logistics under truck travel time uncertainty*. Cả hai bài toán đều định tuyến phối hợp
xe tải–drone với hai mục tiêu. Bài báo xét bất định thời gian xe tải, nhiều drone trên mỗi xe và
nhiều khách mỗi chuyến bay. Bản chuyển thể dùng thời gian tất định, một drone mỗi xe và một khách
mỗi chuyến, với các mục tiêu và ràng buộc từ simulator của benchmark.
[Bài báo trên Swarm and Evolutionary Computation](https://doi.org/10.1016/j.swevo.2026.102309)

Chạy thử một seed cho mỗi biến thể A và B bằng PowerShell.

```powershell
python scripts/run_experiments.py --config config/experiment_v4.json --algorithms EPS-AMOSA-ALNS --instances R101_A R101_B --seeds 1 --workers 1 --out results/epsilon-amosa-alns-smoke
python scripts/validate_results.py results/epsilon-amosa-alns-smoke
```

Chạy toàn bộ cấu hình v4.

```powershell
python scripts/run_experiments.py --config config/experiment_v4.json --algorithms EPS-AMOSA-ALNS --out results/epsilon-amosa-alns-v4
```

### Chạy cả 112 instance trên Kaggle

Tải `kaggle-epsilon-amosa-alns.zip` lên Kaggle dưới dạng Dataset rồi gắn Dataset vào
Notebook dùng CPU. Dán ô sau để chạy cả hai biến thể A/B của 56 bộ Solomon, seed 1–5 và
60 giây mỗi seed. Thuật toán chỉ dùng thư viện chuẩn Python.
[Tài liệu Kaggle Notebooks](https://www.kaggle.com/docs/notebooks)

```bash
%%bash
set -euo pipefail
BUDGET=60
WORKERS=$(nproc)
ZIP=$(find /kaggle/input -type f -name kaggle-epsilon-amosa-alns.zip -print -quit)
if [[ -n "$ZIP" ]]; then
  unzip -oq "$ZIP" -d /tmp
  RUNNER=/tmp/mo-truck-drone-kaggle/scripts/run_kaggle.sh
else
  RUNNER=$(find /kaggle/input -type f -path '*/scripts/run_kaggle.sh' -print -quit)
fi
bash "${RUNNER:?Hay gan Dataset cua goi benchmark vao Notebook}" \
  "/kaggle/working/eps_amosa_${BUDGET}s" "$BUDGET" "$WORKERS"
```

Mỗi worker là một tiến trình CPU xử lý một seed tại một thời điểm. Với 4 worker, phần
560 lượt tìm kiếm cần khoảng 2 giờ 20 phút, cộng chi phí khởi tạo và ghi kết quả.
Có thể đặt `WORKERS=4` để chỉ định số tiến trình, hoặc `BUDGET=120` để cấp 120 giây mỗi
seed và tự động ghi sang thư mục riêng. Chạy lại cùng lệnh với cùng thư mục kết quả
để tiếp tục từ các JSON đã ghi. Nếu sang phiên Kaggle mới, khôi phục thư mục kết quả
đã lưu vào `/kaggle/working` trước khi tiếp tục.

File `/kaggle/working/eps_amosa_60s/hv_summary.csv` có 112 dòng dữ liệu, gồm HV mỗi seed,
trung bình, phương sai mẫu (mẫu số 4), độ lệch chuẩn và cột hiển thị trung bình ± phương sai.
HV dùng chung thang chuẩn hóa cho 5 seed của từng instance, tính từ các mặt trận khả thi mà
5 seed đó tìm được, với điểm tham chiếu chuẩn hóa (1.1, 1.1). Lượt đã hoàn thành với mặt
trận rỗng có HV bằng 0. Bước xuất CSV báo lỗi nếu thiếu JSON hoặc trộn kết quả khác ngân sách.
Chọn **Save & Run All** trên Kaggle để lưu CSV và các JSON vào Output của phiên bản Notebook.
[Tài liệu lưu Output](https://www.kaggle.com/docs/notebooks)

Mỗi lần chạy ghi JSON vào `<out>/EPS-AMOSA-ALNS/<instance>_s<seed>.json`. Kết quả có trạng thái
`no_feasible_solution` khi hết thời gian mà thuật toán chưa tìm được nghiệm khả thi.
`validate_results.py` phát lại các mặt trận có nghiệm. Xem trường `status` trong JSON để kiểm tra
các lần chạy có mặt trận rỗng.

Phần công khai của bài 2026 mô tả việc kết hợp ε-dominance, AMOSA và ALNS. Bản chuyển thể dùng
quy tắc chấp nhận theo quan hệ trội với trạng thái hiện tại và kho lưu trữ dựa trên AMOSA gốc.
Các toán tử và tham số dưới đây được chọn cho benchmark này.
[Bài báo 2026](https://doi.org/10.1016/j.swevo.2026.102309)
[AMOSA gốc](https://www.iitp.ac.in/~sriparna/papers/amosa.pdf)

- Khởi tạo bằng thứ tự hạn giao và phân xe từ bộ mã hóa chung. Mỗi vòng ALNS loại ngẫu nhiên,
  loại theo mức gần nhau hoặc loại theo trễ và thiếu pin. Bước chèn lại ưu tiên khách chỉ đi drone,
  thử cả hai chế độ với khách đủ điều kiện, và xét kho cùng hai điểm linh hoạt gần nhất.
- Simulator tính pin, sạc từng phần, thời điểm phục vụ và tải trọng cho mỗi lịch. Bước chèn so sánh
  vi phạm trước rồi dùng trọng số 25% hoặc 75% cho makespan đã chuẩn hóa. Trọng số chọn toán tử
  cập nhật theo kết quả. Nhiệt độ giảm theo ngân sách chạy.
- Kho lưu trữ dùng ô ε có bề rộng bằng 1% giá trị của từng mục tiêu ở nghiệm đầu, với mốc chuẩn tối thiểu 1.
  Nó giữ các nghiệm khả thi và xuất cả tuyến cùng mặt trận Pareto xấp xỉ. Tham số này độc lập với
  `eps_L` trong cấu hình benchmark.

## Các nhánh benchmark

| Nhánh | Thuật toán |
|---|---|
| `algo/prism-hgs` | PRISM-HGS (thuật toán chính) |
| `algo/nsga2` | NSGA-II |
| `algo/nsga3` | NSGA-III |
| `algo/moead` | MOEA/D |
| `algo/nsalns` | NSALNS (Peng et al., 2025) |
| `algo/epsilon-amosa-alns` | ε-AMOSA-ALNS (chuyển thể từ Zhang et al., 2026) |

Runner trên nhánh này cũng hỗ trợ `--algorithms NSALNS` để chạy baseline Peng et al. (2025).
[Mô tả NSALNS](docs/nsalns.md)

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
