# PRISM-HGS so với các baseline — bộ chính, 24 instance × 10 seed × 60 s

Thư mục kết quả: `results/main10`. Sinh bởi `scripts/summarize.py`.

- Instance: 24; seed: 1, 2, 3, 4, 5, 6, 7, 8, 9, 10; thuật toán: PRISM-HGS, NSGA-II, NSGA-III, MOEA/D.
- Front tham chiếu của mỗi instance = các điểm không bị trội trong hợp mọi lần chạy của mọi thuật toán. HV: mỗi mục tiêu co về [0, 1] từ điểm lý tưởng của front tham chiếu tới giá trị tệ nhất mọi lần chạy tìm thấy, điểm tham chiếu (1.1, 1.1) (`docs/evaluation.md`). Cao hơn là tốt hơn, tối đa 1.21.
- IGD+ và ε (cộng) so với front tham chiếu, mục tiêu co theo khoảng [lý tưởng, nadir] của front tham chiếu. Thấp hơn là tốt hơn. Trung bình chỉ trên các lần chạy có lời giải khả thi.
- Ký hiệu cạnh baseline: `+` PRISM-HGS tốt hơn có ý nghĩa (Wilcoxon rank-sum hai phía, α = 0.05, theo HV), `−` kém hơn có ý nghĩa, `≈` không khác biệt có ý nghĩa.

## HV theo instance (trung bình ± độ lệch chuẩn; (k/n) = số lần chạy có lời giải khả thi)

| Instance | PRISM-HGS | NSGA-II | NSGA-III | MOEA/D |
|---|---|---|---|---|
| C101_A | **1.205 ± 0.001 (10/10)** | 0.627 ± 0.061 (10/10) + | 0.639 ± 0.058 (10/10) + | 0.539 ± 0.088 (10/10) + |
| C101_B | **1.201 ± 0.007 (10/10)** | 0.136 ± 0.133 (6/10) + | 0.086 ± 0.142 (3/10) + | 0.167 ± 0.149 (6/10) + |
| C105_A | **1.194 ± 0.008 (10/10)** | 0.447 ± 0.049 (10/10) + | 0.456 ± 0.072 (10/10) + | 0.288 ± 0.033 (10/10) + |
| C105_B | **1.196 ± 0.008 (10/10)** | 0.172 ± 0.128 (7/10) + | 0.124 ± 0.131 (5/10) + | 0.161 ± 0.106 (8/10) + |
| C201_A | **1.206 ± 0.001 (10/10)** | 0.546 ± 0.195 (10/10) + | 0.515 ± 0.218 (10/10) + | 0.435 ± 0.182 (10/10) + |
| C201_B | **1.180 ± 0.024 (10/10)** | 0.033 ± 0.076 (2/10) + | 0.030 ± 0.052 (3/10) + | 0.000 ± 0.000 (0/10) + |
| C205_A | **1.061 ± 0.045 (10/10)** | 0.530 ± 0.084 (10/10) + | 0.561 ± 0.070 (10/10) + | 0.295 ± 0.055 (10/10) + |
| C205_B | **1.158 ± 0.030 (10/10)** | 0.403 ± 0.231 (8/10) + | 0.363 ± 0.208 (8/10) + | 0.199 ± 0.156 (8/10) + |
| R101_A | **1.103 ± 0.043 (10/10)** | 0.266 ± 0.055 (10/10) + | 0.253 ± 0.047 (10/10) + | 0.189 ± 0.063 (10/10) + |
| R101_B | **1.144 ± 0.026 (10/10)** | 0.270 ± 0.056 (10/10) + | 0.272 ± 0.051 (10/10) + | 0.191 ± 0.064 (10/10) + |
| R105_A | **1.018 ± 0.051 (10/10)** | 0.275 ± 0.094 (10/10) + | 0.335 ± 0.092 (10/10) + | 0.218 ± 0.071 (10/10) + |
| R105_B | **1.059 ± 0.041 (10/10)** | 0.237 ± 0.099 (9/10) + | 0.270 ± 0.104 (9/10) + | 0.086 ± 0.130 (4/10) + |
| R201_A | **1.117 ± 0.072 (10/10)** | 0.489 ± 0.051 (10/10) + | 0.498 ± 0.043 (10/10) + | 0.484 ± 0.060 (10/10) + |
| R201_B | **1.121 ± 0.055 (10/10)** | 0.588 ± 0.044 (10/10) + | 0.568 ± 0.041 (10/10) + | 0.580 ± 0.050 (10/10) + |
| R205_A | **0.970 ± 0.048 (10/10)** | 0.713 ± 0.046 (10/10) + | 0.737 ± 0.032 (10/10) + | 0.770 ± 0.038 (10/10) + |
| R205_B | **0.940 ± 0.067 (10/10)** | 0.338 ± 0.058 (10/10) + | 0.344 ± 0.068 (10/10) + | 0.315 ± 0.132 (9/10) + |
| RC101_A | **1.104 ± 0.031 (10/10)** | 0.540 ± 0.078 (10/10) + | 0.497 ± 0.061 (10/10) + | 0.341 ± 0.075 (10/10) + |
| RC101_B | **1.150 ± 0.032 (10/10)** | 0.377 ± 0.089 (10/10) + | 0.396 ± 0.091 (10/10) + | 0.247 ± 0.147 (8/10) + |
| RC105_A | **1.172 ± 0.026 (10/10)** | 0.532 ± 0.070 (10/10) + | 0.516 ± 0.062 (10/10) + | 0.500 ± 0.038 (10/10) + |
| RC105_B | **1.138 ± 0.030 (10/10)** | 0.089 ± 0.131 (4/10) + | 0.104 ± 0.136 (4/10) + | 0.072 ± 0.152 (2/10) + |
| RC201_A | **1.133 ± 0.040 (10/10)** | 0.584 ± 0.039 (10/10) + | 0.571 ± 0.083 (10/10) + | 0.526 ± 0.093 (10/10) + |
| RC201_B | **0.926 ± 0.338 (9/10)** | 0.077 ± 0.143 (3/10) + | 0.147 ± 0.168 (5/10) + | 0.079 ± 0.169 (2/10) + |
| RC205_A | **1.126 ± 0.039 (10/10)** | 0.408 ± 0.047 (10/10) + | 0.429 ± 0.087 (10/10) + | 0.443 ± 0.066 (10/10) + |
| RC205_B | **1.141 ± 0.032 (10/10)** | 0.346 ± 0.102 (10/10) + | 0.326 ± 0.068 (10/10) + | 0.265 ± 0.233 (6/10) + |

## Thắng / hòa / thua của PRISM-HGS (Wilcoxon rank-sum trên HV, α = 0.05)

| So với | Thắng | Hòa | Thua |
|---|---|---|---|
| NSGA-II | 24 | 0 | 0 |
| NSGA-III | 24 | 0 | 0 |
| MOEA/D | 24 | 0 | 0 |

## Trung bình theo họ và biến thể

| Nhóm | Chỉ số | PRISM-HGS | NSGA-II | NSGA-III | MOEA/D |
|---|---|---|---|---|---|
| C1_A | HV | 1.200 | 0.537 | 0.547 | 0.413 |
| C1_A | IGD+ | 0.080 | 31.065 | 32.273 | 39.082 |
| C1_B | HV | 1.198 | 0.154 | 0.105 | 0.164 |
| C1_B | IGD+ | 0.332 | 55.305 | 45.044 | 49.757 |
| C2_A | HV | 1.134 | 0.538 | 0.538 | 0.365 |
| C2_A | IGD+ | 0.051 | 39.972 | 39.284 | 50.687 |
| C2_B | HV | 1.169 | 0.218 | 0.196 | 0.099 |
| C2_B | IGD+ | 3.486 | 61.682 | 85.859 | 21.409 |
| R1_A | HV | 1.061 | 0.270 | 0.294 | 0.203 |
| R1_A | IGD+ | 0.148 | 2.007 | 1.919 | 2.223 |
| R1_B | HV | 1.102 | 0.254 | 0.271 | 0.139 |
| R1_B | IGD+ | 0.135 | 2.615 | 2.533 | 3.136 |
| R2_A | HV | 1.044 | 0.601 | 0.617 | 0.627 |
| R2_A | IGD+ | 0.287 | 3.877 | 3.798 | 3.837 |
| R2_B | HV | 1.030 | 0.463 | 0.456 | 0.448 |
| R2_B | IGD+ | 0.240 | 2.649 | 2.761 | 2.769 |
| RC1_A | HV | 1.138 | 0.536 | 0.506 | 0.420 |
| RC1_A | IGD+ | 0.157 | 6.440 | 6.890 | 6.675 |
| RC1_B | HV | 1.144 | 0.233 | 0.250 | 0.160 |
| RC1_B | IGD+ | 0.170 | 4.846 | 4.652 | 4.057 |
| RC2_A | HV | 1.130 | 0.496 | 0.500 | 0.484 |
| RC2_A | IGD+ | 0.561 | 8.868 | 8.672 | 8.684 |
| RC2_B | HV | 1.034 | 0.211 | 0.236 | 0.172 |
| RC2_B | IGD+ | 0.490 | 11.239 | 10.397 | 9.756 |
| Tất cả | HV | 1.115 | 0.376 | 0.376 | 0.308 |
| Tất cả | IGD+ | 0.512 | 16.732 | 16.840 | 17.134 |

## Chỉ số khác (trên tất cả instance và seed)

| Thuật toán | Tỉ lệ khả thi | ε (cộng) | #ND | Thời gian chạy (s) | Số lần đánh giá | Điểm vượt giờ đóng depot |
|---|---|---|---|---|---|---|
| PRISM-HGS | 239/240 | 0.648 | 12.0 | 60.0 | 18,216 | 23 |
| NSGA-II | 209/240 | 17.059 | 2.5 | 60.0 | 118,818 | 13 |
| NSGA-III | 207/240 | 17.169 | 2.4 | 60.0 | 118,053 | 15 |
| MOEA/D | 193/240 | 17.466 | 2.1 | 60.0 | 141,653 | 3 |

## Makespan nhỏ nhất và năng lượng nhỏ nhất (trung bình qua seed, chỉ các lần chạy khả thi)

| Instance | PRISM-HGS T_min / E_min | NSGA-II T_min / E_min | NSGA-III T_min / E_min | MOEA/D T_min / E_min |
|---|---|---|---|---|
| C101_A | 1066.5 / 90.27 | 1081.0 / 209.58 | 1075.3 / 213.46 | 1078.0 / 234.92 |
| C101_B | 1066.5 / 107.06 | 1076.3 / 283.56 | 1076.6 / 270.66 | 1084.5 / 268.34 |
| C105_A | 994.8 / 91.26 | 1075.6 / 196.21 | 1067.2 / 204.84 | 1076.7 / 256.00 |
| C105_B | 994.7 / 94.31 | 1074.3 / 271.35 | 1085.6 / 263.63 | 1080.5 / 285.40 |
| C201_A | 3133.0 / 61.01 | 3152.7 / 203.06 | 3160.0 / 200.83 | 3155.4 / 235.61 |
| C201_B | 3133.0 / 75.57 | 3174.6 / 225.33 | 3168.5 / 239.88 | – |
| C205_A | 2996.4 / 61.29 | 3025.6 / 177.64 | 3018.0 / 174.49 | 3038.4 / 239.66 |
| C205_B | 3004.1 / 68.27 | 3044.9 / 215.98 | 3061.0 / 214.97 | 3061.3 / 305.57 |
| R101_A | 207.5 / 150.29 | 219.1 / 193.00 | 219.1 / 194.38 | 219.1 / 200.09 |
| R101_B | 207.5 / 159.49 | 219.1 / 210.31 | 219.1 / 210.25 | 219.4 / 217.73 |
| R105_A | 197.3 / 131.34 | 199.5 / 183.94 | 199.5 / 179.32 | 199.5 / 188.06 |
| R105_B | 198.5 / 137.73 | 212.7 / 209.52 | 212.0 / 205.13 | 213.0 / 215.67 |
| R201_A | 859.7 / 116.16 | 868.9 / 186.61 | 868.9 / 185.54 | 868.9 / 187.08 |
| R201_B | 858.5 / 124.13 | 869.3 / 208.99 | 868.7 / 213.54 | 869.1 / 210.52 |
| R205_A | 792.4 / 107.11 | 759.1 / 183.99 | 759.1 / 180.01 | 759.2 / 174.33 |
| R205_B | 796.9 / 109.11 | 759.1 / 201.22 | 759.2 / 200.61 | 759.4 / 199.89 |
| RC101_A | 210.2 / 165.12 | 210.0 / 212.06 | 209.9 / 215.69 | 210.0 / 228.31 |
| RC101_B | 210.2 / 174.06 | 210.3 / 251.76 | 210.0 / 249.92 | 213.2 / 256.21 |
| RC105_A | 221.6 / 150.30 | 226.4 / 233.57 | 225.7 / 239.23 | 227.9 / 234.12 |
| RC105_B | 222.1 / 158.32 | 227.6 / 267.62 | 228.0 / 261.82 | 225.8 / 250.02 |
| RC201_A | 840.6 / 138.93 | 839.6 / 221.88 | 839.6 / 223.82 | 839.6 / 230.43 |
| RC201_B | 843.5 / 152.67 | 845.6 / 286.47 | 848.2 / 275.72 | 844.2 / 262.48 |
| RC205_A | 899.2 / 132.64 | 899.2 / 228.61 | 899.2 / 225.46 | 899.2 / 224.13 |
| RC205_B | 899.2 / 135.85 | 899.2 / 269.12 | 899.2 / 272.80 | 899.2 / 253.53 |

## Hình Pareto front

Mỗi thuật toán vẽ front của lần chạy có HV trung vị (không chọn seed tốt nhất). Đường xám là front tham chiếu.

![C101_B](figures/main10/pareto_C101_B.png)

![R101_A](figures/main10/pareto_R101_A.png)

![RC105_B](figures/main10/pareto_RC105_B.png)

![C201_A](figures/main10/pareto_C201_A.png)

![C201_B](figures/main10/pareto_C201_B.png)

![R201_B](figures/main10/pareto_R201_B.png)

![RC201_B](figures/main10/pareto_RC201_B.png)

## Hội tụ của PRISM-HGS

HV (cùng chuẩn hóa như bảng trên) của archive theo thời gian, trung bình các seed. Baseline không ghi lịch sử nên không có trong hình.

![hội tụ](figures/main10/convergence_prism.png)

## Ghi chú trung thực về kết quả trên

- Bảng trên gộp seed 1–5 (`results/v3`, baseline từ `results/v1`) và seed 6–10 (`results/main_extra`, chạy 03:47–05:02 ngày 16/11). Cùng code, cùng cấu hình, cùng máy (Apple M4 Pro, 6 worker). Bản 5 seed cũ giữ ở `results/summary_main5.md`.
- PRISM-HGS **không** có lời giải khả thi ở 1/240 lần chạy (RC201_B seed 10).
- Chuẩn hóa HV phụ thuộc mọi lần chạy trong thư mục, nên số ở đây khác nhẹ bản 5 seed (1.115 so với 1.120); thứ hạng không đổi.
- **Điểm yếu: đầu makespan nhỏ của front.** Ở R205_A/B, mọi lần chạy PRISM-HGS có makespan nhỏ nhất ≥ 784 phút, trong khi baseline đạt 759 phút. HV vẫn thắng vì PRISM-HGS tiết kiệm năng lượng hơn nhiều (E_min thấp hơn 35–45%). Trong thí nghiệm rộng 112 instance, hiện tượng này xảy ra ở 32 instance (chủ yếu R1 cửa sổ rộng R109–R112, R2, RC2), có chỗ chênh lớn: R211_A 682 so với 521, RC208_A 624 so với 484. Nghĩa là PRISM-HGS thắng nhờ phần ít năng lượng của front, còn phần makespan nhỏ thì baseline đôi khi tốt hơn.
- PRISM-HGS làm khoảng 18k lần giải mã trong 60 s so với 118–142k của baseline; ngân sách bằng nhau là thời gian thực.
- Cấu hình v1 được chọn trên 6 instance nằm trong bộ chính (vòng 0, seed 1–3, 30 s). Các vòng sau chỉ chọn trên instance ngoài bộ chính.
- Validator độc lập (`scripts/validate_results.py`) replay mọi lời giải trong các front: 0 lỗi.

## Thí nghiệm rộng: 112 instance × 5 seed × 30 s

Chi tiết: `results/summary_all112.md` (thư mục `results/all112`).

| So với | Thắng | Hòa | Thua |
|---|---|---|---|
| NSGA-II | 110 | 2 | 0 |
| NSGA-III | 111 | 1 | 0 |
| MOEA/D | 110 | 2 | 0 |

HV trung bình 1.059 so với 0.316 / 0.312 / 0.299. Lần chạy có lời giải khả thi: 558/560 so với 494 / 490 / 451. Hòa ở RC206_B và RC208_A. Có 179/9520 điểm Pareto của PRISM-HGS (1.9%) về depot sau giờ đóng depot của Solomon (muộn tối đa 33.5 phút); mô hình hiện không coi giờ đóng là ràng buộc cứng (câu hỏi mở, xem `PROGRESS.md`).

## Độ nhạy theo ε_L (`results/sens_eps{25,50,100}`)

C101_A, R201_A, RC101_A; PRISM-HGS và NSGA-II; 3 seed; 30 s. PRISM-HGS có HV cao hơn ở cả 9 tổ hợp (R201_A: 0.86 / 0.95 / 1.05 so với 0.09 / 0.15 / 0.16 với ε_L = 25 / 50 / 100). Với 3 seed, rank-sum không thể có p < 0.05 (p nhỏ nhất 0.1), nên đây chỉ là xu hướng.

## Ablation (10 instance ngoài bộ chính, seed 1–3, 30 s; `results/ablation`)

| Biến thể | HV |
|---|---|
| Bản đầy đủ (v3) | 0.948 |
| bỏ Route DP | 0.669 |
| bỏ bước Gap | 0.582 |
| bỏ xử lý khách forced (F jump + phạt) | 0.847 |
| bỏ ε-SP | 0.939 |
| bỏ ALNS | 0.967 (R202_B chỉ khả thi 1/3) |
| bỏ lai SREX | 0.967; với seed 1–6: 0.852 so với 0.859, không khác biệt |

## Các phiên bản trên bộ chính (seed 1–5)

| Phiên bản | Thay đổi | W/T/L với mỗi baseline | Khả thi |
|---|---|---|---|
| v1 (`best-v1`) | Route DP có cổng + Outer Split | 23/1/0 | 117/120 |
| v2 (`best-v2`) | + F jump và phạt khách forced không tới được | 24/0/0 | 120/120 |
| v3 (`best-v3`, bản cuối) | cá thể = lời giải ít năng lượng nhất của front DP | 24/0/0 | 120/120 |

HV chỉ giữa các phiên bản PRISM-HGS: v1 0.864, v2 0.896, v3 0.914. v3 so với v2: 1 thắng, 22 hòa, 1 thua.
