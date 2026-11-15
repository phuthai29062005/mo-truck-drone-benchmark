# PRISM-HGS v4 so với các baseline — bộ chính, 24 instance × 10 seed × 60 s

Thư mục kết quả: `results/main10_v4`. Sinh bởi `scripts/summarize.py`.

- Instance: 24; seed: 1, 2, 3, 4, 5, 6, 7, 8, 9, 10; thuật toán: PRISM-HGS, NSGA-II, NSGA-III, MOEA/D.
- Front tham chiếu của mỗi instance = các điểm không bị trội trong hợp mọi lần chạy của mọi thuật toán. HV: mỗi mục tiêu co về [0, 1] từ điểm lý tưởng của front tham chiếu tới giá trị tệ nhất mọi lần chạy tìm thấy, điểm tham chiếu (1.1, 1.1) (`docs/evaluation.md`). Cao hơn là tốt hơn, tối đa 1.21.
- IGD+ và ε (cộng) so với front tham chiếu, mục tiêu co theo khoảng [lý tưởng, nadir] của front tham chiếu. Thấp hơn là tốt hơn. Trung bình chỉ trên các lần chạy có lời giải khả thi.
- Ký hiệu cạnh baseline: `+` PRISM-HGS tốt hơn có ý nghĩa (Wilcoxon rank-sum hai phía, α = 0.05, theo HV), `−` kém hơn có ý nghĩa, `≈` không khác biệt có ý nghĩa.

## HV theo instance (trung bình ± độ lệch chuẩn; (k/n) = số lần chạy có lời giải khả thi)

| Instance | PRISM-HGS | NSGA-II | NSGA-III | MOEA/D |
|---|---|---|---|---|
| C101_A | **1.205 ± 0.001 (10/10)** | 0.627 ± 0.061 (10/10) + | 0.639 ± 0.058 (10/10) + | 0.539 ± 0.088 (10/10) + |
| C101_B | **1.199 ± 0.013 (10/10)** | 0.128 ± 0.125 (6/10) + | 0.080 ± 0.133 (3/10) + | 0.149 ± 0.140 (6/10) + |
| C105_A | **1.198 ± 0.006 (10/10)** | 0.435 ± 0.051 (10/10) + | 0.445 ± 0.075 (10/10) + | 0.279 ± 0.033 (10/10) + |
| C105_B | **1.196 ± 0.009 (10/10)** | 0.172 ± 0.127 (7/10) + | 0.123 ± 0.131 (5/10) + | 0.161 ± 0.106 (8/10) + |
| C201_A | **1.206 ± 0.001 (10/10)** | 0.546 ± 0.195 (10/10) + | 0.515 ± 0.218 (10/10) + | 0.435 ± 0.182 (10/10) + |
| C201_B | **1.194 ± 0.006 (10/10)** | 0.033 ± 0.076 (2/10) + | 0.030 ± 0.052 (3/10) + | 0.000 ± 0.000 (0/10) + |
| C205_A | **1.190 ± 0.002 (10/10)** | 0.530 ± 0.084 (10/10) + | 0.562 ± 0.070 (10/10) + | 0.295 ± 0.055 (10/10) + |
| C205_B | **1.180 ± 0.007 (10/10)** | 0.371 ± 0.208 (8/10) + | 0.340 ± 0.191 (8/10) + | 0.186 ± 0.141 (8/10) + |
| R101_A | **1.122 ± 0.054 (10/10)** | 0.274 ± 0.057 (10/10) + | 0.260 ± 0.049 (10/10) + | 0.193 ± 0.065 (10/10) + |
| R101_B | **1.129 ± 0.035 (10/10)** | 0.212 ± 0.044 (10/10) + | 0.215 ± 0.040 (10/10) + | 0.150 ± 0.052 (10/10) + |
| R105_A | **1.045 ± 0.074 (10/10)** | 0.261 ± 0.090 (10/10) + | 0.318 ± 0.088 (10/10) + | 0.207 ± 0.067 (10/10) + |
| R105_B | **1.001 ± 0.043 (10/10)** | 0.215 ± 0.093 (9/10) + | 0.246 ± 0.098 (9/10) + | 0.078 ± 0.117 (4/10) + |
| R201_A | **1.103 ± 0.062 (10/10)** | 0.415 ± 0.041 (10/10) + | 0.422 ± 0.037 (10/10) + | 0.409 ± 0.052 (10/10) + |
| R201_B | **1.145 ± 0.031 (10/10)** | 0.595 ± 0.045 (10/10) + | 0.575 ± 0.042 (10/10) + | 0.588 ± 0.050 (10/10) + |
| R205_A | **1.118 ± 0.077 (10/10)** | 0.705 ± 0.046 (10/10) + | 0.728 ± 0.032 (10/10) + | 0.760 ± 0.038 (10/10) + |
| R205_B | **1.082 ± 0.055 (10/10)** | 0.334 ± 0.057 (10/10) + | 0.339 ± 0.067 (10/10) + | 0.310 ± 0.130 (9/10) + |
| RC101_A | **1.133 ± 0.029 (10/10)** | 0.552 ± 0.080 (10/10) + | 0.507 ± 0.064 (10/10) + | 0.347 ± 0.077 (10/10) + |
| RC101_B | **1.158 ± 0.027 (10/10)** | 0.381 ± 0.090 (10/10) + | 0.400 ± 0.092 (10/10) + | 0.250 ± 0.148 (8/10) + |
| RC105_A | **1.177 ± 0.019 (10/10)** | 0.528 ± 0.070 (10/10) + | 0.512 ± 0.062 (10/10) + | 0.497 ± 0.037 (10/10) + |
| RC105_B | **1.111 ± 0.023 (10/10)** | 0.088 ± 0.128 (4/10) + | 0.102 ± 0.134 (4/10) + | 0.070 ± 0.149 (2/10) + |
| RC201_A | **1.137 ± 0.047 (10/10)** | 0.544 ± 0.036 (10/10) + | 0.531 ± 0.077 (10/10) + | 0.489 ± 0.090 (10/10) + |
| RC201_B | **0.979 ± 0.353 (9/10)** | 0.070 ± 0.132 (3/10) + | 0.135 ± 0.154 (5/10) + | 0.073 ± 0.155 (2/10) + |
| RC205_A | **1.128 ± 0.046 (10/10)** | 0.404 ± 0.047 (10/10) + | 0.426 ± 0.085 (10/10) + | 0.439 ± 0.065 (10/10) + |
| RC205_B | **1.157 ± 0.039 (10/10)** | 0.347 ± 0.102 (10/10) + | 0.327 ± 0.068 (10/10) + | 0.266 ± 0.234 (6/10) + |

## Thắng / hòa / thua của PRISM-HGS (Wilcoxon rank-sum trên HV, α = 0.05)

| So với | Thắng | Hòa | Thua |
|---|---|---|---|
| NSGA-II | 24 | 0 | 0 |
| NSGA-III | 24 | 0 | 0 |
| MOEA/D | 24 | 0 | 0 |

## Trung bình theo họ và biến thể

| Nhóm | Chỉ số | PRISM-HGS | NSGA-II | NSGA-III | MOEA/D |
|---|---|---|---|---|---|
| C1_A | HV | 1.202 | 0.531 | 0.542 | 0.409 |
| C1_A | IGD+ | 0.091 | 31.803 | 33.073 | 40.245 |
| C1_B | HV | 1.197 | 0.150 | 0.102 | 0.155 |
| C1_B | IGD+ | 0.351 | 54.090 | 42.077 | 47.017 |
| C2_A | HV | 1.198 | 0.538 | 0.538 | 0.365 |
| C2_A | IGD+ | 0.079 | 40.122 | 39.431 | 50.875 |
| C2_B | HV | 1.187 | 0.202 | 0.185 | 0.093 |
| C2_B | IGD+ | 0.083 | 8.558 | 8.682 | 14.141 |
| R1_A | HV | 1.084 | 0.267 | 0.289 | 0.200 |
| R1_A | IGD+ | 0.148 | 2.143 | 2.041 | 2.364 |
| R1_B | HV | 1.065 | 0.214 | 0.231 | 0.114 |
| R1_B | IGD+ | 0.144 | 2.261 | 2.180 | 2.579 |
| R2_A | HV | 1.111 | 0.560 | 0.575 | 0.585 |
| R2_A | IGD+ | 3.085 | 24.630 | 24.219 | 24.479 |
| R2_B | HV | 1.113 | 0.464 | 0.457 | 0.449 |
| R2_B | IGD+ | 0.412 | 6.039 | 6.219 | 6.162 |
| RC1_A | HV | 1.155 | 0.540 | 0.510 | 0.422 |
| RC1_A | IGD+ | 0.204 | 5.974 | 6.408 | 6.491 |
| RC1_B | HV | 1.134 | 0.234 | 0.251 | 0.160 |
| RC1_B | IGD+ | 0.186 | 5.343 | 5.163 | 5.030 |
| RC2_A | HV | 1.133 | 0.474 | 0.479 | 0.464 |
| RC2_A | IGD+ | 0.716 | 10.453 | 10.301 | 10.417 |
| RC2_B | HV | 1.068 | 0.209 | 0.231 | 0.169 |
| RC2_B | IGD+ | 1.108 | 25.144 | 23.746 | 21.889 |
| Tất cả | HV | 1.137 | 0.365 | 0.366 | 0.299 |
| Tất cả | IGD+ | 0.548 | 17.496 | 16.115 | 19.934 |

## Chỉ số khác (trên tất cả instance và seed)

| Thuật toán | Tỉ lệ khả thi | ε (cộng) | #ND | Thời gian chạy (s) | Số lần đánh giá | Điểm vượt giờ đóng depot |
|---|---|---|---|---|---|---|
| PRISM-HGS | 239/240 | 0.679 | 13.0 | 60.0 | 17,478 | 12 |
| NSGA-II | 209/240 | 17.819 | 2.5 | 60.0 | 118,818 | 13 |
| NSGA-III | 207/240 | 16.440 | 2.4 | 60.0 | 118,053 | 15 |
| MOEA/D | 193/240 | 20.263 | 2.1 | 60.0 | 141,653 | 3 |

## Makespan nhỏ nhất và năng lượng nhỏ nhất (trung bình qua seed, chỉ các lần chạy khả thi)

| Instance | PRISM-HGS T_min / E_min | NSGA-II T_min / E_min | NSGA-III T_min / E_min | MOEA/D T_min / E_min |
|---|---|---|---|---|
| C101_A | 1066.5 / 90.34 | 1081.0 / 209.58 | 1075.3 / 213.46 | 1078.0 / 234.92 |
| C101_B | 1066.5 / 107.08 | 1076.3 / 283.56 | 1076.6 / 270.66 | 1084.5 / 268.34 |
| C105_A | 994.5 / 90.33 | 1075.6 / 196.21 | 1067.2 / 204.84 | 1076.7 / 256.00 |
| C105_B | 994.5 / 94.25 | 1074.3 / 271.35 | 1085.6 / 263.63 | 1080.5 / 285.40 |
| C201_A | 3133.0 / 61.15 | 3152.7 / 203.06 | 3160.0 / 200.83 | 3155.4 / 235.61 |
| C201_B | 3133.0 / 73.71 | 3174.6 / 225.33 | 3168.5 / 239.88 | – |
| C205_A | 2973.0 / 61.35 | 3025.6 / 177.64 | 3018.0 / 174.49 | 3038.4 / 239.66 |
| C205_B | 2973.0 / 68.34 | 3044.9 / 215.98 | 3061.0 / 214.97 | 3061.3 / 305.57 |
| R101_A | 207.5 / 151.40 | 219.1 / 193.00 | 219.1 / 194.38 | 219.1 / 200.09 |
| R101_B | 207.5 / 159.82 | 219.1 / 210.31 | 219.1 / 210.25 | 219.4 / 217.73 |
| R105_A | 194.6 / 132.32 | 199.5 / 183.94 | 199.5 / 179.32 | 199.5 / 188.06 |
| R105_B | 198.4 / 140.73 | 212.7 / 209.52 | 212.0 / 205.13 | 213.0 / 215.67 |
| R201_A | 856.5 / 114.86 | 868.9 / 186.61 | 868.9 / 185.54 | 868.9 / 187.08 |
| R201_B | 856.5 / 125.49 | 869.3 / 208.99 | 868.7 / 213.54 | 869.1 / 210.52 |
| R205_A | 762.7 / 105.32 | 759.1 / 183.99 | 759.1 / 180.01 | 759.2 / 174.33 |
| R205_B | 767.1 / 106.52 | 759.1 / 201.22 | 759.2 / 200.61 | 759.4 / 199.89 |
| RC101_A | 210.0 / 165.78 | 210.0 / 212.06 | 209.9 / 215.69 | 210.0 / 228.31 |
| RC101_B | 210.4 / 174.08 | 210.3 / 251.76 | 210.0 / 249.92 | 213.2 / 256.21 |
| RC105_A | 221.2 / 149.84 | 226.4 / 233.57 | 225.7 / 239.23 | 227.9 / 234.12 |
| RC105_B | 222.6 / 155.63 | 227.6 / 267.62 | 228.0 / 261.82 | 225.8 / 250.02 |
| RC201_A | 836.9 / 134.07 | 839.6 / 221.88 | 839.6 / 223.82 | 839.6 / 230.43 |
| RC201_B | 837.2 / 149.92 | 845.6 / 286.47 | 848.2 / 275.72 | 844.2 / 262.48 |
| RC205_A | 899.2 / 130.73 | 899.2 / 228.61 | 899.2 / 225.46 | 899.2 / 224.13 |
| RC205_B | 899.2 / 134.67 | 899.2 / 269.12 | 899.2 / 272.80 | 899.2 / 253.53 |

## Hình Pareto front

Mỗi thuật toán vẽ front của lần chạy có HV trung vị (không chọn seed tốt nhất). Đường xám là front tham chiếu.

![C101_B](figures/main10_v4/pareto_C101_B.png)

![R101_A](figures/main10_v4/pareto_R101_A.png)

![RC105_B](figures/main10_v4/pareto_RC105_B.png)

![C201_A](figures/main10_v4/pareto_C201_A.png)

![C201_B](figures/main10_v4/pareto_C201_B.png)

![R205_A](figures/main10_v4/pareto_R205_A.png)

![R201_B](figures/main10_v4/pareto_R201_B.png)

![RC201_B](figures/main10_v4/pareto_RC201_B.png)

## Hội tụ của PRISM-HGS

HV (cùng chuẩn hóa như bảng trên) của archive theo thời gian, trung bình các seed. Baseline không ghi lịch sử nên không có trong hình.

![hội tụ](figures/main10_v4/convergence_prism.png)

## Ghi chú trung thực

- PRISM-HGS ở đây là **v4** (v3 + bước spread, `spread_rate = 0.05`, vòng 4 trong `PROGRESS.md`), chạy 05:27–06:05 ngày 16/11 (`results/v4`). Baseline là các lần chạy đã có (seed 1–5 trong `results/v1`, seed 6–10 trong `results/main_extra`), không chạy lại. Cùng code baseline, cùng máy (Apple M4 Pro), cùng 6 worker, cùng 60 s mỗi lần chạy.
- So sánh v3 (10 seed) với baseline: `results/summary_v3_main10.md`, cũng 24/0/0. Bản 5 seed: `results/summary_main5.md`.
- PRISM-HGS **không** có lời giải khả thi ở 1/240 lần chạy (RC201_B seed 10, ở cả v3 và v4).
- Chuẩn hóa HV phụ thuộc mọi lần chạy trong thư mục so sánh, nên con số HV ở các bản summary khác nhau không so trực tiếp được với nhau.
- **v4 so với v3** (cùng 24 instance, 10 seed, HV chuẩn hóa chung giữa hai bản): rank-sum từng instance 5 thắng (C205_A, C205_B, R205_A, R205_B, RC201_A), 18 hòa, 1 thua (R105_B: 0.872 so với 0.939); signed-rank trên trung bình từng instance p = 0.016; HV trung bình 0.975 so với 0.936.
- **Đầu makespan:** ở v3, mọi lần chạy PRISM-HGS trên R205_A/B có makespan nhỏ nhất ≥ 784 phút, baseline đạt 759. Ở v4, makespan nhỏ nhất trung bình qua seed là 762.7 và 767.1 (baseline 759.1). Không còn instance nào trong bộ chính mà baseline tìm được makespan thấp hơn mọi lần chạy PRISM-HGS. Trung bình qua seed, baseline vẫn nhỉnh hơn ở R205 (khoảng 4–8 phút).
- PRISM-HGS làm khoảng 17k lần giải mã trong 60 s, so với 118–142k của baseline.
- Cấu hình v1 được chọn trên 6 instance nằm trong bộ chính (vòng 0). Các vòng 1–4 chọn trên instance ngoài bộ chính, nhưng những instance đó nằm trong thí nghiệm rộng 112.
- Validator độc lập replay mọi lời giải: 0 lỗi (v4: 3107 lời giải trên 239 front).

## Độ nhạy theo ε_L (`results/sens_eps{25,50,100}`, bản v3)

C101_A, R201_A, RC101_A; PRISM-HGS và NSGA-II; 3 seed; 30 s. PRISM-HGS có HV cao hơn ở cả 9 tổ hợp (R201_A: 0.86 / 0.95 / 1.05 so với 0.09 / 0.15 / 0.16 với ε_L = 25 / 50 / 100). Với 3 seed, rank-sum không thể cho p < 0.05 (p nhỏ nhất là 0.1), nên đây chỉ là xu hướng, chưa phải kết luận thống kê.

## Ablation (bản v3; 10 instance ngoài bộ chính, seed 1–3, 30 s; `results/ablation`)

| Biến thể | HV |
|---|---|
| Bản đầy đủ (v3) | 0.948 |
| bỏ Route DP | 0.669 |
| bỏ bước Gap | 0.582 |
| bỏ xử lý khách forced (F jump + phạt) | 0.847 |
| bỏ ε-SP | 0.939 |
| bỏ ALNS | 0.967 (R202_B chỉ khả thi 1/3) |
| bỏ lai SREX | 0.967; với seed 1–6: 0.852 so với 0.859, không khác biệt |

Bước spread (vòng 4) được đo riêng: trên 10 instance dev, seed 1–6, HV 0.842 so với 0.758 khi không có nó (`results/dev5`).

## Các phiên bản

| Phiên bản | Thay đổi | W/T/L với mỗi baseline (bộ chính) |
|---|---|---|
| v1 (`best-v1`) | Route DP có cổng + Outer Split | 23/1/0 (5 seed) |
| v2 (`best-v2`) | + F jump và phạt khách forced không tới được | 24/0/0 (5 seed) |
| v3 (`best-v3`) | cá thể = lời giải ít năng lượng nhất của front DP | 24/0/0 (5 và 10 seed) |
| v4 (`best-v4`, bản cuối) | + bước spread 5% | 24/0/0 (10 seed) |

## Thí nghiệm rộng: 112 instance × 5 seed × 30 s

Chi tiết v4: `results/summary_all112_v4.md` (`results/all112_v4`; baseline dùng lại từ `results/all112`). Bản v3: `results/summary_all112.md`.

| So với | Thắng | Hòa | Thua |
|---|---|---|---|
| NSGA-II | 110 | 2 | 0 |
| NSGA-III | 111 | 1 | 0 |
| MOEA/D | 110 | 2 | 0 |

HV trung bình 1.095 so với 0.306 / 0.303 / 0.290. Lần chạy khả thi: 558/560 so với 494 / 490 / 451. Hòa ở C104_A (với NSGA-II và MOEA/D) và RC206_B (PRISM-HGS khả thi 3/5). Có 15 instance mà baseline có makespan nhỏ nhất thấp hơn mọi lần chạy PRISM-HGS (v3: 32), ví dụ R211_A 589 so với 521, RC208_A 545 so với 484, R112_A 161 so với 137. v4 so với v3: 12 thắng, 99 hòa, 1 thua (R110_A). 152/10225 điểm Pareto về depot sau giờ đóng depot (mô hình không coi là ràng buộc cứng).
