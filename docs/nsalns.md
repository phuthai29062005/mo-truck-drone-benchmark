# NSALNS (Peng et al., 2025): cài lại trên mô hình này

Nguồn: Y. Peng, C. Zhang, A. Tanksale, D. Z. Yu (2025). *Multi-objective optimization for
time-dependent vehicle routing problem with drones.* Expert Systems with Applications 291,
128503. doi:10.1016/j.eswa.2025.128503. Đọc từ toàn văn trên ScienceDirect: mục 4, Algorithm 1
và mục 5.1.

Code: `truck_drone/nsalns.py`. Chạy: `scripts/run_experiments.py --algorithms NSALNS`.
Test: `tests/test_nsalns.py`.

## Giữ đúng như bài báo

| Thành phần | Bài báo | Ở đây |
|---|---|---|
| Đội xe | m xe tải, mỗi xe 1 drone | m = `fleet_size` của instance (25) |
| Chuyến bay | 1 khách mỗi chuyến, cất ở một điểm dừng, hạ ở điểm dừng kế tiếp (hoặc depot) | Giống |
| Khởi tạo | K-means thành m cụm, một tỉ lệ khách đi drone, đặt điểm cất/hạ theo tham lam, hai drone không chung một khoảng (Hình 3–4) | Giống |
| Toán tử | 4 cặp: di chuyển 1 khách trong tuyến, đổi chỗ 2 khách xe tải, dời khối cất–giao–hạ, cân bằng số khách giữa các tuyến (Hình 5–8) | Giống |
| Chọn toán tử | Quay bánh xe, trọng số theo Eq. (25), xác suất theo Eq. (26) | Giống |
| Điểm toán tử | β = 18, 12, 7, 3 | Giống |
| Chấp nhận | Eq. (27), p_ω = 0.15 | Giống (xem điều chỉnh 3) |
| Kết quả | Tập S các nghiệm được chấp nhận, lọc không trội | Giống, chỉ giữ nghiệm khả thi |

## Phải điều chỉnh, vì mô hình của bài báo không có cửa sổ thời gian, pin và điểm hạ linh hoạt

1. **Thứ tự trong cụm:** sắp theo due time, không ngẫu nhiên như bài báo. Thứ tự ngẫu nhiên gần như
   không bao giờ thoả ε_L.
2. **Kiểm tra ràng buộc lúc khởi tạo:** bài báo kiểm tra tải và "thêm sub-route" khi vượt. Ở đây
   kiểm tra cả cửa sổ thời gian: tuyến bị trễ nhường từng khách xe tải sang (tuyến, vị trí) làm giảm
   tổng độ trễ nhiều nhất mà không gây thiếu pin hay quá tải.
3. **Đặt drone:** bài báo lấy điểm cất/hạ gần nhất vì drone luôn đủ pin. Ở đây chỉ nhận vị trí mà
   chuyến bay đủ pin và không làm tuyến trễ thêm; khách không bắt buộc đi drone mà không có vị trí
   như vậy thì ở lại xe tải. Khách chỉ-drone (biến thể B) được xếp theo
   (thiếu pin, trễ thêm, quãng vòng).
4. **Chấp nhận:** bài báo sửa mọi láng giềng thành khả thi trước khi xét chấp nhận. Cửa sổ thời gian
   và pin không sửa được theo cách đó, nên khi đang khả thi, láng giềng không khả thi bị loại (điểm β4).
   Khi lời giải ban đầu chưa khả thi, thuật toán chỉ nhận láng giềng có vi phạm nhỏ hơn.
5. **Đánh giá:** mọi lời giải đi qua `Problem.simulate`, cùng simulator và cùng luật so sánh theo
   vi phạm với các thuật toán khác.
6. **Dừng:** theo ngân sách thời gian thực giống mọi thuật toán khác, không theo 2000 vòng như bài báo.
7. **Điểm hạ linh hoạt:** không dùng, vì phương pháp không có bước nào cho chúng.

## Giá trị bài báo không cho (giả định)

- ξ (hệ số cập nhật trọng số, bài báo chỉ ghi ξ ∈ (0,1)) = 0.1, theo hệ số phản ứng của
  Ropke & Pisinger (2006), là ALNS mà bài báo dựa vào.
- Tỉ lệ khách đi drone lúc khởi tạo (bài báo ghi "a certain proportion") = 0.3 số khách đủ điều kiện.
  Bước 3 có thể giữ lại một phần trên xe tải.

## Hệ quả cần nói rõ khi báo cáo

- Không toán tử nào đổi chế độ phục vụ (xe tải ↔ drone) hoặc giảm số tuyến, đúng như bài báo. Vì vậy
  số tuyến và tập khách đi drone gần như cố định sau khởi tạo.
- Ở một số instance biến thể B, khởi tạo chưa khả thi và tìm kiếm không phải lúc nào cũng sửa được.
