# PRISM-HGS — mô tả thuật toán (đúng với code trong `truck_drone/prism/`)

**PRISM-HGS** = Pareto Resource-constrained Split with Integrated Set-partitioning
Master, inside Hybrid Genetic Search. Thuật toán đề xuất cho bài toán truck–drone
đa mục tiêu (makespan, năng lượng) với điểm hẹn linh hoạt, sạc từng phần và cửa sổ
thời gian mềm (`docs/problem_specification.md`).

Mục này mô tả phiên bản cuối **v4** (`PrismHGS` với tham số mặc định; tag `best-v4`;
`config/experiment_v4.json`). v4 = v3 + bước spread (mục 3). Các tham số mặc định và cấu hình
thí nghiệm nằm trong `config/experiment.json`. Lịch sử thử nghiệm và các thành phần đã
thử rồi bỏ nằm trong `PROGRESS.md`.

## 1. Biểu diễn

Một cá thể là **một danh sách route** (mỗi route là dãy khách theo thứ tự), không phải
giant tour. Mọi toán tử làm việc trực tiếp trên danh sách route; không tách lại tour.
Quyết định truck hay drone, điểm hạ và lượng sạc **không** nằm trong nhiễm sắc thể: bộ
giải mã quyết định chúng cho từng route.

## 2. Giải mã

### 2.1 Giải mã tham lam (`Decoder.build_route`)
Đi lần lượt các khách của route. Khách drone-eligible được bay nếu drone đến được
khách kế tiếp làm điểm đón (D-C) với năng lượng ở trường hợp xấu nhất (phóng rất muộn,
lơ lửng tối đa) nằm trong phần pin dùng được. Khách forced (biến thể B) phải bay:

```
for f in điểm linh hoạt theo dist(v, f) + dist(j, f) tăng dần:
    if bay được v → j → f (trường hợp xấu nhất): hạ ở f
nếu không có: F jump — truck chạy tới một trong 3 điểm linh hoạt gần j nhất (s),
    rồi drone bay s → j → khách kế (nếu là điểm dừng của truck) hoặc → một điểm linh hoạt
nếu vẫn không có: giữ lựa chọn cũ, simulator sẽ phạt vi phạm pin
```
Sau đó simulator tính thời gian sạc tối thiểu.

### 2.2 Route DP (`route_dp.RouteDP`)
Với một route cố định thứ tự `π[0..n-1]`:

```
nhãn ℓ = (A: giờ sẵn sàng rời điểm dừng, B: pin, E: năng lượng, L: tổng trễ, cha)
trạng thái (p, v): đã xong p khách đầu, truck đứng ở v (depot, khách, điểm linh hoạt)

states[0][depot] = {(0, B_max, 0, 0)}
for p = 0 .. n-1:
    for mỗi trạng thái (p, v):
        giữ tối đa S nhãn (thin: một nhãn mỗi ô ε; luôn giữ min-L và max-B)
        for mỗi nhãn ℓ:
            j = π[p]
            T:   nếu j không forced: truck đi v→j (sạc khi chạy), phục vụ j  → (p+1, j)
            nếu j drone-eligible:
              với mỗi điểm phóng s ∈ {v} ∪ (k_F điểm linh hoạt gần nhất, nếu v không phải điểm linh hoạt):
                D-C: drone s→j→π[p+1], truck s→π[p+1] rồi phục vụ π[p+1]   → (p+2, π[p+1])
                     (π[p+1] không được là khách forced)
                D-F: drone s→j→f, truck s→f, f ∈ k_F điểm gần nhất (+ depot nếu p = n-1) → (p+1, f)
              mỗi sortie: sạc tối thiểu khi dừng (chia đôi như simulator); bỏ nếu pin < B_min
        bỏ nhãn có L > ε_L; chèn vào trạng thái đích nếu không bị trội
mọi nhãn cuối: truck về depot; trả về các (T, E, L, phương án) không bị trội
```

Trội: cùng trạng thái, `A ≤, B ≥, E ≤, L ≤`. An toàn vì (i) rời sớm không đến muộn hơn
(chỉ có chờ tới ready time) và (ii) rời sớm không tốn pin hơn: trong `flight`, rời sớm
làm drone chờ khách mở cửa lâu hơn (không tính năng lượng) và làm thời gian lơ lửng
`H = max(0, Δ^T − Δ^D)` giảm.

Tham số: `k_F = 3`, `S = 16`; route dài hơn 15 khách dùng `k_F = 2`, `S = 8`. Có cache
theo route (tuple khách). Đã kiểm tra: mọi phương án DP trả ra khớp
`Problem.simulate(schedule=True)` (0 sai lệch), và front DP luôn phủ phương án tham lam.

### 2.3 Outer Split (`route_dp.OuterSplit`)
Ghép front của các route: `(T, E, L) ⊕ (t, e, l) = (max(T, t), E + e, L + l)`, bỏ
tổ hợp có `L > ε_L`, giữ các tổ hợp không bị trội (tối đa 64, rải đều theo makespan).
Kết quả là front các lời giải đầy đủ của **cùng một tập route**.

### 2.4 Giải mã có cổng (`FrontDecoder`, `gate=True`)
```
x ← giải mã tham lam(routes)
if x không khả thi: return x                   # giai đoạn tìm khả thi vẫn nhanh
F ← Outer Split(Route DP(r) cho mỗi route r)
cá thể trả về ← phần tử ít năng lượng nhất của F
mọi phần tử khác của F không bị archive trội → đưa vào archive
```

## 3. Vòng lặp chính (`prism_hgs.PrismHGS.run`)

```
P ← 100 cá thể: thứ tự theo due time (có nhiễu) hoặc ngẫu nhiên,
     chèn từng khách vào 25 route rỗng bằng tw_insert
archive ← các cá thể khả thi không bị trội của P
while còn ngân sách (thời gian hoặc số lần giải mã):
    r ← U(0, 1)
    if r < 0.2:   ALNS:  cha ← tournament(P); phá q ∈ [5, 15] khách (ngẫu nhiên hoặc
                         liên quan, chọn thích nghi); sửa bằng tw_insert; con thay kẻ thua
    elif r < 0.3: Gap:   từ một đầu mút của khe HV lớn nhất trong archive, phá–sửa như ALNS;
                         con chỉ vào archive
    elif r < 0.35: Spread: từ lời giải makespan nhỏ nhất của archive (mục bên dưới);
                         con chỉ vào archive
    else:         HGS:   cha ← tournament(P); với xác suất 0.3 lai SREX với cha thứ hai;
                         đột biến relocate / swap / 2-opt* (chọn thích nghi); con thay kẻ thua
    mỗi con được giải mã (mục 2.4) và đưa vào archive
    mỗi 1000 bước: ε-SP master
return archive
```

- **tw_insert**: chèn tham lam với chi phí = tăng quãng đường + 10 × tăng trễ (mô phỏng
  chỉ truck) + 1000 × quá tải + 10⁵ × (số khách forced của route mà drone không còn tới
  được sau khi chèn). "Tới được" kiểm tra đúng quy tắc của bộ giải mã: phóng từ điểm
  dừng ngay trước nếu đó là điểm truck ghé (không phải khách forced), nếu không thì từ
  một trong 3 điểm linh hoạt gần khách; hạ ở điểm dừng ngay sau nếu truck ghé, hoặc ở
  một trong 3 điểm linh hoạt gần khách; năng lượng ở trường hợp xấu nhất.
- **Spread** (`spread_step`, thêm ở vòng 4): lấy lời giải có makespan nhỏ nhất của archive;
  thêm một route rỗng nếu số route < số truck; chọn route có giờ về depot muộn nhất (chỉ
  tính truck, có chờ ready time); bỏ ngẫu nhiên q ∈ [5, 15] khách của route đó; chèn lại bằng
  `minmax_insert`: chi phí của `tw_insert` + 100 × max(0, giờ về depot của route sau khi chèn
  − giờ về depot muộn nhất của các route khác). Lý do: lời giải ít năng lượng chỉ dùng 3–4
  truck; biểu diễn bỏ route rỗng và `tw_insert` tối thiểu quãng đường, nên trước v4 không
  toán tử nào mở thêm truck, và đầu makespan nhỏ của front không tới được.
- **Thay thế**: con thay cá thể thua trong tournament nếu tốt hơn (vi phạm thấp hơn; khi
  cả hai khả thi thì phải trội).
- **ε-SP master** (`master.RoutePool`): pool = mọi route của các lời giải vào archive. Chọn
  τ trong các makespan của archive và trung điểm của chúng; giải set partitioning
  `min Σ E_r x_r` với phủ đúng 1 lần, `Σ x_r ≤ M`, `Σ L_r x_r ≤ ε_L`, chỉ các route có
  `T_r ≤ τ` (scipy `milp` / HiGHS, giới hạn 2 s). Lời giải chỉ vào archive, không vào
  quần thể (đưa vào quần thể làm kém đi, xem `PROGRESS.md`).

## 4. Tham số của phiên bản cuối

| Tham số | Giá trị |
|---|---|
| Kích thước quần thể | 100 |
| Tỉ lệ bước ALNS / Gap / Spread / HGS | 0.2 / 0.1 / 0.05 / 0.65 |
| Phạt vượt route dài nhất trong `minmax_insert` | 100 |
| Xác suất lai SREX trong bước HGS | 0.3 |
| q (số khách bị phá) | 5–15 |
| Trọng số trễ trong tw_insert | 10 |
| Phạt khách forced không tới được | 10⁵ |
| ε-SP | mỗi 1000 bước, giới hạn 2 s |
| Route DP | k_F = 3, S = 16; route > 15 khách: k_F = 2, S = 8; Outer Split giữ ≤ 64 tổ hợp |
| Cổng DP | chỉ khi giải mã tham lam khả thi |
| Cá thể từ front DP | ít năng lượng nhất |
| Ngân sách | thời gian (60 s ở thí nghiệm chính) |

## 5. Đóng góp của từng thành phần (ablation)

10 instance ngoài bộ thí nghiệm chính, seed 1–3, 30 s (`PROGRESS.md`):
bỏ Route DP 0.948 → 0.669; bỏ bước Gap → 0.582; bỏ xử lý khách forced → 0.847
(R202_B chỉ khả thi 1/3); bỏ ε-SP → 0.939; bỏ ALNS → 0.967 nhưng R202_B chỉ khả thi
1/3; bỏ lai SREX → 0.967 ở seed 1–3, nhưng với seed 1–6 thì 0.852 so với 0.859
(không khác biệt). Route DP và bước Gap là hai thành phần quyết định; ε-SP và lai SREX
đóng góp không phân biệt được với nhiễu ở ngân sách này.

Bước spread (v4): trên 10 instance ngoài bộ chính có nhiều instance cửa sổ rộng (`results/dev5`,
seed 1–6, 30 s), HV 0.842 so với 0.758 khi không có nó (4 thắng, 0 thua theo rank-sum
từng instance). Trên bộ chính, 10 seed, v4 so với v3: 5 thắng, 18 hòa, 1 thua (R105_B).

## 6. Những gì đã thử và bỏ

| Thử | Kết quả | Vì sao bỏ |
|---|---|---|
| Route DP ở mọi lần giải mã | tốt ở cửa sổ hẹp, không tìm ra lời giải ở C201_B, RC201_B | quá chậm với route dài |
| Route DP chỉ cho lời giải vào archive | HV 0.27 so với 0.61 | vẫn tốn thời gian, không giúp quần thể |
| Polish cuối 5% ngân sách | +0.01 HV | trong nhiễu |
| Cổng "battery" | 0.825 so với 0.925 | kém hơn |
| Cột Route DP trong ε-SP | 0.758 so với 0.833 | kém hơn |
| Quần thể 50 | 0.844 so với 0.831 | trong nhiễu |
| Bỏ lai SREX | 0.852 so với 0.859 | không khác biệt |
| Spread 10% (thay vì 5%) | 0.873 so với 0.842 (v3: 0.758) | cùng 4 thắng / 0 thua với v3, nhưng C102_B và C103_A kém đi (không có ý nghĩa); chọn mức nhỏ hơn |

## 7. Danh sách thay đổi mô hình và tham số

Xem `PROGRESS.md`, mục "Thay đổi mô hình" và "Thay đổi tham số / cấu hình".
