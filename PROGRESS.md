# PROGRESS — phiên làm việc đêm 15→16/11/2026

> Phiên mới: đọc file này trước, làm tiếp từ mục "Đang làm / Việc tiếp theo".
> Không push lên remote. Baseline (`truck_drone/algorithms.py`, `encoding.py`) không được sửa.

## Báo cáo ngắn

_(bản nháp lúc 00:25; sẽ cập nhật cuối phiên)_

- **Kết quả chính (v1, đã kiểm chứng):** 24 instance (C101, C105, C201, C205, R101, R105, R201, R205, RC101, RC105, RC201, RC205; biến thể A và B) × 5 seed × 60 s mỗi lần chạy, cùng máy, 6 worker. PRISM-HGS v1 có HV cao nhất trên cả 24/24 instance. Wilcoxon rank-sum (α = 0.05) cho 23 thắng, 1 hòa, 0 thua với cả NSGA-II, NSGA-III và MOEA/D; trận hòa là C201_B (PRISM-HGS chỉ khả thi 2/5 seed, baseline 0–1/5). HV trung bình 1.073 so với 0.313 / 0.317 / 0.246. Tỉ lệ có lời giải khả thi 117/120 so với 107 / 104 / 97. Mỗi front trung bình 11.7 điểm so với 2.0–2.4.
- **Kiểm chứng:** validator độc lập replay lại mọi lời giải (1371 của PRISM-HGS, 692 của baseline), 0 lỗi. 41 unit test pass.
- **Lưu ý:** PRISM-HGS làm ít lần đánh giá hơn nhiều (20k so với 113–135k) vì mỗi bước đắt hơn; ngân sách bằng nhau là thời gian. Cấu hình v1 được chọn trên 6 instance nằm trong bộ chính (seed 1–3, 30 s), xem vòng 0.
- Chi tiết: `results/summary.md`.

## Trạng thái

### Đã xong
- [x] Đọc repo: README, docs/*, model.py, encoding.py, algorithms.py, truck_drone/prism/*, scripts/*, tests/*.
- [x] Test hiện có: `test_baselines.py` 15/15 pass; 6 script test dạng in ra (alns, build_route, can_fly, master, population, srex) chạy không lỗi.
- [x] Đo tốc độ: NSGA-II ~0.4 ms/đánh giá, PRISM-HGS ~1.1 ms/bước (R101_A, C101_B).
- [x] Thêm ngân sách `time_limit` / `max_evaluations` và lịch sử archive (mỗi 5 s) cho `PrismHGS`.
- [x] `scripts/run_experiments.py`: runner resumable, mỗi (thuật toán, instance, seed) ghi 1 file JSON ngay khi xong.
- [x] `config/experiment.json`: cấu hình chuẩn của thí nghiệm chính.
- [x] 22:52 khởi chạy baseline v1 (NSGA-II, NSGA-III, MOEA/D; 24 instance × 5 seed × 60 s; 6 worker), log `logs/baselines_v1.log`, kết quả `results/v1/`.

- [x] 19 unit test mới (`tests/test_core.py`): mỗi khách đúng 1 lần, tải, pin, ε_L, khách forced, đồng bộ rendezvous, sạc khi dừng, makespan/energy tính tay, dominance, archive, HV (tính tay + Monte Carlo), IGD+, ε, spacing, validator độc lập trên front thật. 7 test Route DP (`tests/test_route_dp.py`). Tổng 41 test pass.
- [x] Route DP + Outer Split (`truck_drone/prism/route_dp.py`), `FrontDecoder` (`decoder.py`). Khớp simulator 0 sai lệch trên 1093 phương án (4 instance); luôn phủ phương án tham lam; tốt hơn hẳn ở 136/172 route.
- [x] `scripts/summarize.py` (bảng, Wilcoxon, hình), `scripts/quick_compare.py` (so nhanh khi phát triển).

### Đang làm
- Ablation bản cuối (`results/ablation/`, `logs/ablation.log`, 10 instance ngoài bộ chính × 3 seed × 30 s).
- Thí nghiệm rộng 112 instance × 5 seed × 30 s: baseline đang chạy (`results/all112/`, `logs/baselines_all112.log`, 1680 job, ~2h20, bắt đầu 00:35). PRISM-HGS bản cuối chạy sau.
- Vòng 2 (`results/dev4/`): chọn cá thể theo năng lượng, cột Route DP trong ε-SP, quần thể 50; trên C103_A, R103_A, RC103_A, C204_A, R204_A, RC204_A, C102_B, R102_B.

### Kết quả bộ chính
- v1 (`results/v1/`): 23 thắng / 1 hòa / 0 thua với mỗi baseline. Validator: 0 lỗi.
- v2 (`results/v2/`, baseline dùng lại từ v1 qua `results/v2cmp/`): **24 thắng / 0 hòa / 0 thua** với mỗi baseline; khả thi 120/120; v2 so với v1: 2 thắng (C201_B, R105_B), 22 hòa, 0 thua. Validator: 0 lỗi.
- **v3 = bản cuối** (`results/v3/`, `results/v3cmp/`, tag `best-v3`): 24/0/0 với mỗi baseline; khả thi 120/120; HV trung bình 1.120 so với 0.314 / 0.317 / 0.248. v3 so với v2: 1 thắng (C105_B), 22 hòa, 1 thua (RC101_A); so với v1: 3 thắng, 19 hòa, 2 thua (R101_B, RC101_A). HV chỉ giữa các phiên bản PRISM: v1 0.864, v2 0.896, v3 0.914. Nghĩa là cải tiến của vòng 2 trên bộ chính nhỏ, gần như trong nhiễu. Validator: 0 lỗi (1448 lời giải). `results/summary.md` = bản v3.

### Thí nghiệm rộng (`results/all112/`, `results/summary_all112.md`)
- 112 instance × 5 seed × 30 s, 6 worker; baseline chạy 00:35–02:50, PRISM-HGS bản cuối (mặc định = v3) 02:55–03:41.
- Wilcoxon (α = 0.05) trên HV: thắng / hòa / thua của PRISM-HGS = 110/2/0 với NSGA-II, 111/1/0 với NSGA-III, 110/2/0 với MOEA/D. Hòa ở RC206_B (PRISM-HGS khả thi 3/5, baseline 2/5) và RC208_A.
- HV trung bình 1.059 so với 0.316 / 0.312 / 0.299. Khả thi 558/560 so với 494 / 490 / 451. #ND 17.1 so với 2.8–3.7. Validator: 0 lỗi trên 1993 front.
- Điểm Pareto về depot sau giờ đóng: PRISM-HGS 179/9520 (1.9%, muộn tối đa 33.5 phút, phần lớn R1/RC1), NSGA-II 54/1776, NSGA-III 36/1807, MOEA/D 19/1273.

### Độ nhạy theo ε_L (`results/sens_eps{25,50,100}/`)
- C101_A, R201_A, RC101_A; PRISM-HGS và NSGA-II; 3 seed; 30 s. HV của PRISM-HGS cao hơn NSGA-II ở cả 9 tổ hợp (ví dụ R201_A: 0.86 / 0.95 / 1.05 so với 0.09 / 0.15 / 0.16 với ε_L = 25 / 50 / 100). Với 3 seed, Wilcoxon rank-sum không thể đạt p < 0.05 (p nhỏ nhất = 0.1), nên không có kết luận thống kê.

### Seed 6–10 cho bộ chính
- Xong 05:02 (`results/main_extra/`, 480 job, 0 lỗi; validator 0 lỗi). Bảng 10 seed: `results/main10/` (symlink tới `v3`/`v1` + `main_extra`), `results/summary.md`; bản 5 seed giữ ở `results/summary_main5.md`.
- 10 seed: **24/0/0** với mỗi baseline; HV 1.115 so với 0.376 / 0.376 / 0.308; khả thi 239/240 (RC201_B seed 10 không khả thi) so với 209 / 207 / 193.
- Phát hiện khi soát số liệu: PRISM-HGS không tới được đầu makespan nhỏ ở R205_A/B (≥ 784 so với 759 phút) và ở 32/112 instance của thí nghiệm rộng (R109–R112, R2, RC2; ví dụ R211_A 682 so với 521). HV vẫn thắng nhờ phần ít năng lượng.

### Dọn code (nhánh `prism-clean`, worktree ở scratchpad; merge sau khi v3 chạy xong vì runner nạp lại code cho mỗi job)
- Mặc định của `PrismHGS` = cấu hình cuối (v3). Bỏ các tuỳ chọn đã đo và loại: polish lời giải vào archive, cổng "battery", polish cuối, cột Route DP trong ε-SP (code của chúng còn trong lịch sử git, commit `b178d5b` trở về trước).
- Kiểm tra: cùng tuỳ chọn, cùng ngân sách 2500–4000 lần giải mã, archive trùng khớp hoàn toàn với code cũ trên R101_A, C101_B, RC201_B, R101_B; mặc định mới cho đúng kết quả của cấu hình v3. 41 test pass.

### Việc tiếp theo
1. Unit test: khả thi lời giải, hàm mục tiêu, dominance, HV / IGD+ / epsilon / spacing.
2. Route DP (decoder Pareto theo nhãn) thay `build_route` tham lam; kiểm tra khớp simulator.
3. Chạy PRISM-HGS v1 cùng cấu hình; `scripts/summarize.py` → `results/summary.md` + hình.
4. Vòng cải tiến, tag `best-vN`.
5. `docs/algorithm.md`.

### Lệnh để tiếp tục
```bash
# baseline (bỏ qua job đã có file kết quả)
nohup env PYTHONPATH=. python scripts/run_experiments.py --algorithms NSGA-II NSGA-III MOEA/D --out results/v1 > logs/baselines_v1.log 2>&1 &
# thuật toán đề xuất
nohup env PYTHONPATH=. python scripts/run_experiments.py --algorithms PRISM-HGS --out results/v1 > logs/prism_v1.log 2>&1 &
# test
PYTHONPATH=. python -m unittest discover -s tests -p "test_*.py"
```

## Tóm tắt mô hình (đọc từ code, `truck_drone/model.py`)

- **Dữ liệu:** 56 file Solomon 100 khách gốc (`data/solomon/`), mỗi file 2 biến thể → 112 instance trong `instances/`. Không có Homberger trong repo.
- **Đội xe:** M = 25 cặp truck–drone (`fleet_size` của Solomon). Mỗi truck mang 1 drone, mỗi sortie phục vụ 1 khách, phóng ở điểm dừng h, thu hồi ở điểm dừng h+1 (depot, khách hoặc 1 trong 10 điểm linh hoạt).
- **Thời gian:** truck 1 đơn vị/phút = 30 km/h (1 đơn vị = 0.5 km), khoảng cách Euclid (detour 1.0). Drone 1.8 đơn vị/phút = 15 m/s. Phóng 1 phút, thu hồi 1 phút. Thời gian phục vụ truck theo Solomon (90 phút họ C, 10 phút R/RC), drone 1.5 phút. Đến sớm thì chờ ready time.
- **Đồng bộ:** segment hợp tác kéo dài max(Δ^T, Δ^D) + r; truck chờ drone (W^T) hoặc drone lơ lửng chờ truck (H^D).
- **Năng lượng drone:** (P0 + α·d_j)·τ_out + P0·τ_back + P_hover·H; P0 = P_hover = 1/29 pin/phút, α = (1/18 − 1/29)/30 (DJI FlyCart 30: 29 phút không tải, 18 phút với 30 kg). Pin chuẩn hóa 1.0 = 3.97 kWh, B_min = 0.2.
- **Sạc từng phần:** 1C (pin nhận 1/60 mỗi phút), cả khi xe chạy (drone trên xe) và khi xe dừng thêm thời gian sạc c; η_c = 0.81. Không sạc trong lúc phục vụ, chờ cửa sổ hay sortie. Simulator (`schedule=True`) tự tính thời gian sạc tối thiểu bằng chia đôi (vì hover tăng khi phóng muộn).
- **Cửa sổ mềm:** trễ tính lúc bắt đầu phục vụ (định nghĩa Solomon), ràng buộc Σ trễ ≤ ε_L = 50 phút.
- **Tải:** tải truck gồm cả hàng của drone, ≤ Q^T theo Solomon. Drone ≤ 30 kg.
- **Mục tiêu:** f1 = makespan = max thời điểm về depot; f2 = E_truck + E_drone/η_c, E_truck = 0.89 kWh/km (0.10 L/km diesel × 8.9 kWh/L), đơn vị "số pin đầy".
- **Biến thể A:** Solomon nguyên vẹn. **Biến thể B:** 15 khách drone-eligible chọn ngẫu nhiên (seed = tên instance) bị cắt mọi đường bộ, chỉ drone phục vụ được.
- **Định dạng instance:** JSON (`docs/input_format.md`): depot, customers (id, x, y, demand, ready_time, due_time, service_time, service_drone, drone_eligible, forced_drone), flexible_sites, drone_params, truck_capacity, fleet_size, variant, horizon.

## Đánh giá độ thực tế của mô hình

Phần lớn tham số đã được dò nguồn kỹ ở các phiên trước (bảng nguồn trong `docs/problem_specification.md` §11). Kết luận đêm nay:

| Khía cạnh | Đánh giá | Hành động |
|---|---|---|
| Năng lượng drone theo tải | Tuyến tính theo tải, hiệu chỉnh từ 2 điểm đo DJI. Không phụ thuộc tốc độ vì drone bay tốc độ cố định 15 m/s. Hợp lý. | Giữ |
| Công suất bay bằng = lơ lửng | Theo Dorling 2017 và tầm bay DJI. Hợp lý ở tốc độ thấp. | Giữ |
| Sạc từng phần 1C, η = 0.81 | Có nguồn (DJI, Stolaroff 2018). Không sạc trong lúc chờ cửa sổ → bảo thủ. | Giữ, ghi là giả định |
| Đồng bộ rendezvous | Có thời gian phóng/thu hồi, chờ hai chiều. Hợp lý. | Giữ |
| Drone không tốn năng lượng khi chờ ready time và khi phục vụ 1.5 phút | Ngầm giả định drone hạ cánh ở khách. FlyCart 30 có cả chế độ hạ cánh và thả bằng tời (lơ lửng). Chưa có nguồn quyết định chế độ nào. | Giữ, ghi là giả định cần kiểm chứng |
| Cửa sổ mềm, trễ lúc bắt đầu phục vụ | Đúng định nghĩa Solomon. Tính lúc hoàn thành thì 5/9 file C1 vô nghiệm. | Giữ |
| Tốc độ truck 30 km/h, Euclid | Bằng tốc độ ngầm của Solomon; detour 1.0 do người dùng chốt ngày 09/11. | Giữ |
| Không ép giờ đóng cửa depot (horizon) | Solomon VRPTW có giờ đóng depot. Ở đây chỉ mô tả, không ràng buộc. Đo trên bộ chính (v2 + baseline): PRISM-HGS 8 điểm Pareto về depot muộn 0.8–20.3 phút (R101_B, RC101_A/B, RC105_B), baseline 13 điểm muộn 0.4–8.6 phút; đều ở họ R1/RC1 (horizon 230/240) và ở đầu ít năng lượng của front. | **Câu hỏi cho người dùng:** có ép giờ đóng depot thành ràng buộc cứng không? Không tự sửa vì đổi định nghĩa bài toán. |
| f2 cộng kWh diesel với kWh điện | Đã ghi trong spec. Là lựa chọn mô hình, không sai số liệu. | Giữ |
| Thời gian phục vụ C = 90 phút | Số của Solomon, không phải số liệu cứu trợ. | Giữ |

**Khác biệt so với mô tả trong yêu cầu đêm nay:** yêu cầu viết "Type A = truck detour factor, Type B = một số cạnh truck bị xoá". Trong repo: A = Solomon nguyên vẹn (detour 1.0, người dùng chốt), B = 15 khách bị cắt toàn bộ cạnh truck (xoá cạnh theo nút). Tôi giữ định nghĩa của repo vì người dùng đã chốt nó ngày 09/11; ghi lại ở đây để người dùng xem lại.

### Vòng 2 — trên C103_A, R103_A, RC103_A, C204_A, R204_A, RC204_A, C102_B, R102_B (ngoài bộ chính), 30 s (`results/dev4/`)

| Cấu hình (so với v2) | HV trung bình seed 1–2 | seed 1–4 |
|---|---|---|
| v2 | 0.833 | 0.831 |
| **cá thể = lời giải ít năng lượng nhất của front Route DP** (thay vì ngẫu nhiên) | 0.889 | **0.886** |
| quần thể 50 | 0.870 | 0.844 |
| năng lượng + quần thể 50 | – | 0.857 |
| cột Route DP trong ε-SP | 0.758 | – (bỏ) |

- **Chọn v3 = v2 + chọn theo năng lượng** (`config/experiment_v3.json`). Thắng ở C103_A, C204_A, R204_A, RC103_A, RC204_A; thua nhẹ ở C102_B, R102_B, R103_A.
- v3 chạy bộ chính với 2 worker vì thí nghiệm rộng đang dùng 6 worker; tổng tải 8 tiến trình như lúc chạy baseline của bộ chính.

### Ablation bản cuối (v3) — 10 instance ngoài bộ chính (C103_A, R103_A, RC103_A, C204_A, R204_A, RC204_A, C102_B, R102_B, RC102_B, R202_B), seed 1–3, 30 s (`results/ablation/`)

| Cấu hình | HV trung bình | Ghi chú |
|---|---|---|
| đầy đủ | 0.948 | |
| bỏ Route DP | 0.669 | thành phần quan trọng nhất cùng Gap |
| bỏ bước Gap | 0.582 | |
| bỏ xử lý khách forced (jump + phạt) | 0.847 | R202_B khả thi 1/3 |
| bỏ ε-SP | 0.939 | đóng góp nhỏ, trong nhiễu |
| bỏ ALNS | 0.967 | cao hơn một chút nhưng R202_B khả thi 1/3 → giữ ALNS |
| bỏ lai SREX | 0.967 | cao hơn, không mất khả thi |

### Vòng 3 — bỏ lai SREX?
- Giả thuyết: với ngân sách thời gian, SREX tốn bước mà ít tạo con tốt (khớp ghi nhận cũ: lai OX/SREX không giúp ở lớp bài toán này).
- Xác nhận với seed 1–6 (cùng 10 instance): HV 0.852 (bỏ lai) so với 0.859 (đầy đủ); Wilcoxon theo instance 0 thắng / 10 hòa / 0 thua; Wilcoxon theo cặp trên trung bình từng instance p = 0.92. Lợi thế ở seed 1–3 là nhiễu. **Không đổi, giữ v3.**
- **Dừng vòng cải tiến** (đã 4 vòng 0–3, và v3 vượt baseline rõ ràng trên bộ chính). Mở lại ở vòng 4 vì phát hiện điểm yếu ở đầu makespan (05:05).

### Vòng 4 — đầu makespan nhỏ của front (05:05–)
- **Phát hiện:** khi soát bảng T_min, mọi lần chạy PRISM-HGS có makespan nhỏ nhất cao hơn baseline ở R205_A/B (≥ 784 so với 759 phút) và ở 32/112 instance của thí nghiệm rộng (R109–R112, R2, RC2; R211_A 682 so với 521, RC208_A 624 so với 484).
- **Nguyên nhân:** lời giải của PRISM-HGS chỉ dùng 3–4 truck (ít quãng đường nên ít năng lượng), baseline dùng cả 25. Biểu diễn bỏ route rỗng và `tw_insert` tối thiểu quãng đường, nên không toán tử nào mở thêm truck. Makespan = route dài nhất, nên không giảm được.
- **Sửa (`spread_step`, `minmax_insert`):** một phần nhỏ số bước bắt đầu từ lời giải makespan nhỏ nhất của archive, thêm một route rỗng nếu còn truck, bỏ q ∈ [5, 15] khách khỏi route dài nhất (giờ về depot khi chỉ có truck) và chèn lại với chi phí như `tw_insert` cộng 100 × (phần giờ về depot của route vượt quá route dài nhất còn lại). Con chỉ vào archive, như bước Gap. Mặc định tắt (`spread_rate = 0`), nên v3 không đổi.
- **Thử nhanh (1 seed, 20 s):** R211_A T_min 729 → 627, R205_A 792 → 758. Lần thử đầu không có tác dụng vì chưa thêm route rỗng.
- **Dev:** 10 instance ngoài bộ chính (R211_A, RC208_A, R112_A, R206_B, RC206_A, R109_A, C103_A, RC103_A, C102_B, R202_B), seed 1–6, 30 s (`results/dev5/`). Lưu ý: các instance này nằm trong thí nghiệm rộng 112.

| Cấu hình | HV trung bình | thắng / thua có ý nghĩa (rank-sum từng instance) | signed-rank trên trung bình instance |
|---|---|---|---|
| v3 | 0.758 | – | – |
| spread 0.10 | 0.873 | 4 / 0 (C102_B 0.81 → 0.57, C103_A 0.76 → 0.67, không có ý nghĩa) | p = 0.105 |
| **spread 0.05** | **0.842** | **4 / 0** (R206_B, R211_A, RC206_A, RC208_A) | **p = 0.049** |

  Ở các instance C, makespan nhỏ nhất bị cửa sổ thời gian cố định (C102_B 1067, C103_A 1014 ở mọi cấu hình), nên bước spread chỉ ăn ngân sách (ít hơn ~20% lần giải mã ở mức 0.10).
- **Chọn ứng viên v4 = v3 + spread 0.05** (`config/experiment_v4.json`): thay đổi nhỏ hơn, không làm hai instance C kém đi. Chạy xác nhận từ 05:27: bộ chính 24 × seed 1–10 × 60 s (`results/v4/`, `logs/prism_v4.log`), sau đó 112 × seed 1–5 × 30 s (`results/all112_v4/`, `logs/prism_all112_v4.log`). Baseline dùng lại (không chạy lại).
- Lưu ý công bằng: v4 chạy riêng (6 worker, chỉ PRISM-HGS), giống cách v3 và baseline chạy; 41+3 unit test chạy một lần (~9 s) lúc v4 mới bắt đầu, chỉ có thể làm v4 chậm hơn chứ không nhanh hơn.

## Thay đổi mô hình

Không sửa mô hình vật lý (simulator) đêm nay: không tìm thấy lỗi có lý do rõ ràng, và mọi tham số đều đã có nguồn. Vì vậy baseline và thuật toán đề xuất chạy trên đúng một mô hình.

## Thay đổi tham số / cấu hình

| Chỗ | Trước | Sau | Lý do |
|---|---|---|---|
| `PrismHGS` | chỉ có số thế hệ, không có ngân sách thời gian | thêm `time_limit`, `max_evaluations` | so sánh công bằng cùng ngân sách |
| Thí nghiệm | docs ghi 30 run × 600 s × 112 instance, M = 5 | đêm nay 5 seed × 60 s × 24 instance, M = 25 | 30×600 s×112×4 thuật toán ≈ 93 ngày CPU, không vừa 9 giờ; M = 5 đã lỗi thời từ khi dùng `fleet_size` |

## Quyết định thiết kế

- **Ngân sách công bằng = cùng thời gian chạy (60 s), cùng máy, cùng số worker (6).** PRISM-HGS có bước đắt (tw_insert, MILP) nên so cùng số lần đánh giá sẽ thiên vị nó; số lần đánh giá vẫn được ghi lại.
- **Tập instance chính (24):** file thứ 1 và thứ 5 của mỗi họ (C101, C105, C201, C205, R101, R105, R201, R205, RC101, RC105, RC201, RC205), cả A và B. Quy tắc chọn cố định trước khi chạy, không chọn theo kết quả.
- **Seed 1–5** cho mọi thuật toán.
- Kết quả thô (`results/`) bị `.gitignore`; chỉ commit `results/summary.md` và hình.

## Nhật ký vòng cải tiến

Thí nghiệm phát triển: R101_A, R101_B, C101_B, RC201_B, C201_B, R201_A; seed 1; 30 s; HV so nhanh bằng `scripts/quick_compare.py` (chuẩn hóa theo hợp các cấu hình so trong cùng lệnh, nên chỉ so được trong cùng một lệnh). 1 seed nên chỉ để loại phương án, không để kết luận.

### Vòng 0 — Route DP ở đâu?
- **Giả thuyết:** `build_route` chỉ cho 1 phương án mỗi route nên front của PRISM-HGS chỉ có 1 điểm trên C101/R101; Route DP cho cả front.
- **DP trong vòng lặp (mọi lần giải mã):** HV R101_A 0.08→1.02, R101_B 0.15→1.07, C101_B 0.26→1.05 (front 8–12 điểm thay vì 1). Nhưng chậm 3–17 lần; C201_B, RC201_B không tìm ra lời giải khả thi trong 30 s (bản gốc tìm ra lúc ~25 s); R201_A chỉ 789 bước.
- **DP polish (chỉ lời giải vào archive):** kém nhất (HV trung bình 0.27 so với 0.61 bản gốc), vì lời giải vào archive rất thường xuyên nên vẫn tốn thời gian mà không giúp quần thể.
- **Sửa `tw_insert` cho khách forced (truck bỏ qua, phạt 1000 nếu drone không bay được):** tệ hơn hẳn, 0/10 cá thể ban đầu khả thi trên cả 5 instance B, độ trễ ban đầu tăng 5–20 lần. Đã hoàn tác.
- **DP có cổng** (giải mã tham lam trước; chỉ chạy Route DP khi kết quả đó khả thi) + DP rẻ hơn cho route > 15 khách (k_F = 2, S = 8). 3 seed, cùng 6 instance: HV trung bình base 0.371, **gated 0.809**, DP luôn bật 0.644 (DP luôn bật không tìm ra lời giải nào trên C201_B, RC201_B ở cả 3 seed).
- **Chọn v1 = DP có cổng** (`best-v1`). Lưu ý trung thực: 6 instance phát triển này nằm trong 24 instance của bộ so sánh chính (seed 1–3, 30 s, khác ngân sách 60 s của bộ chính). Từ vòng 1 trở đi, phát triển chỉ trên instance **ngoài** bộ chính.

### Vòng 1 — trên instance ngoài bộ chính (C102_B, R102_A, R102_B, RC102_B, C202_B, R202_A; seed 1–2; 30 s)
- **Polish cuối 5% ngân sách** (Route DP k_F = 5, S = 32 trên archive): HV trung bình 0.932 so với 0.921 (C102_B −0.12, C202_B +0.17). Trong nhiễu, không dùng.
- **Cổng "battery"** (chạy DP cả khi vi phạm duy nhất của bản tham lam là pin): 0.825 so với 0.925 (C102_B 0.29 so với 1.04). Bỏ. (Một lần chạy chẩn đoán vô tình chạy trên C201_B/RC201_B/C201_A do script cũ; cũng kém hơn: 0.374 so với 0.714. Không dùng để chọn.)
- **Chẩn đoán C201_B:** mọi cá thể ban đầu thiếu pin. `nearest_flex(nguồn, khách)` xếp theo dist(nguồn,f)+dist(khách,f) nên chọn chính trạm truck đang đứng → bay khứ hồi 52 đơn vị trong khi pin dùng được ~30; khách 97 không tới được từ bất kỳ trạm nào (năng lượng tối thiểu 1.154 > 0.8), chỉ phóng được từ một khách ở gần. `tw_insert` không biết điều này.
- Hai sửa đổi (tuỳ chọn, mặc định tắt): **F jump trong giải mã tham lam** (thử mọi trạm, rồi cho truck chạy tới trạm gần khách forced trước khi phóng) và **phạt khả năng bay trong `tw_insert`** (phạt mỗi khách forced bị đẩy vào vị trí drone không tới được, kiểm tra theo đúng quy tắc của bộ giải mã). Trên quần thể ban đầu: C202_B 3/10 → 10/10 khả thi; vi phạm pin gần như hết, nhưng với phạt 1e5 độ trễ ban đầu tăng (C102_B 9/10 → 0/10). Đo bằng vòng tìm kiếm đầy đủ trên 7 instance B ngoài bộ chính (C102_B, R102_B, RC102_B, C202_B, RC202_B, R202_B, C203_B), seed 1–4, 30 s (`results/dev3/`):

| Cấu hình | HV trung bình | R202_B khả thi |
|---|---|---|
| v1 | 0.781 | 2/4 |
| + jump | 0.768 (seed 1–2) | 1/2 |
| + jump + phạt 1000 | 0.859 | 2/4 |
| **+ jump + phạt 1e5** | **0.871** | **4/4** |

  Thắng rõ ở C102_B (0.39 → 0.71/0.92), R102_B, R202_B; thua ở RC202_B (0.89 → 0.71) và C203_B (1.11 → 0.95). 4 seed chưa đủ để kiểm định từng instance.
- **Chọn v2 = v1 + jump + phạt 1e5** (`best-v2`, `config/experiment_v2.json`). Trên biến thể A không có khách forced nên v2 chạy giống hệt v1 (cùng luồng ngẫu nhiên); khác biệt chỉ đến từ số bước làm được trong 60 s.
