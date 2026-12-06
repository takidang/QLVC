# Dữ liệu thử giao diện D2-AC13

Tài thử lúc review PR #129, ngày 06/12/2026 khoảng 13:10. Chạy trên CSDL thử riêng (không phải CSDL demo): `alembic upgrade head`, rồi `python -m seed.demo`. Ảnh chụp bằng Playwright, khung 1440×900; màn tài xế khung 390×844; ảnh hộp thoại được nới chiều cao để thấy trọn hộp thoại.

| # | Màn (vai trò) | Làm gì | Kết quả đúng | Ảnh | Kết quả |
|---|---|---|---|---|---|
| 1 | Đơn hàng (Điều phối) | Mở danh sách | Cột "Kho gửi → kho nhận". Đơn chưa lên xe mà chưa ghi kho nhận hàng có dòng "kho chưa ghi nhận hàng" | `01-danh-sach-don.png` | Đạt |
| 2 | Đơn hàng → Tạo đơn | Khách thứ nhất, 500 kg, 2 m³, 3 kiện, kho TP.HCM → kho Cần Thơ (không lưu) | Chọn kho gửi, kho nhận (không còn địa chỉ, bản đồ, khung giờ). Có mục "Kho đã nhận hàng". Cước lấy theo cặp kho | `02-tao-don-chon-kho.png` | Đạt: "Cước: 866.000 đ (KL tính cước 666 kg × 1.300 đ/kg …)", đúng giá TP.HCM → Cần Thơ ở ảnh 8 |
| 3 | Đơn hàng → Sửa DH-PEZRYW | Kho nhận lúc 06/12 12:30, người nhận tại kho "Thủ kho Lan" → Lưu | Kho gửi, kho nhận bị khóa. Lưu được, dòng "kho chưa ghi nhận hàng" của đơn mất | `03-sua-don-ghi-kho-nhan-hang.png`, `04-sua-don-da-luu.png` | Đạt: "Đã sửa đơn DH-PEZRYW, cước 533.000 đ" |
| 4 | Phiếu đơn DH-TBG6LF | Mở phiếu | Phiếu in kho gửi, kho nhận, giờ kho nhận hàng | `05-phieu-don-in-kho.png` | Đạt: "Kho nhận: Kho Đồng Nai", "Kho gửi: Kho TP.HCM", "Kho nhận hàng 18:35 5/12/26" |
| 5 | Chi tiết CH-261206-03 (T01, đang chạy) | Mở chi tiết | Lịch trình gộp theo kho: giờ tới, dừng, rời, việc nhận/giao từng đơn | `06-chi-tiet-chuyen-lich-trinh-theo-kho.png` | Đạt: "Kho TP.HCM 10:10, dừng 25′ · rời 10:35", "Kho Long An 11:35, dừng 20′ · rời 11:55", "4 kho" |
| 6 | Chi tiết CH-261206-06 (T03, đang lập) | Ghép đơn DH-JPFRPS (TP.HCM → Bình Dương, chưa ghi kho nhận hàng) | Cảnh báo BR-112. Lịch trình thêm kho Bình Dương | `07-canh-bao-kho-chua-nhan-hang.png` | Đạt: "Kho chưa ghi nhận hàng: DH-JPFRPS (BR-112, chốt vẫn được)". TP.HCM 14:40 dừng 25′ rời 15:05 → Bình Dương 15:55 dừng 20′ rời 16:15 → Đồng Nai 17:15 dừng 20′ rời 17:35 |
| 7 | Bảng giá (Quản lý) | Mở trang | Giá theo cặp kho gửi → kho nhận | `08-bang-gia-cap-kho.png` | Đạt: 13 mức giá, migration chuyển đủ giá cũ sang cặp kho |
| 8 | Chuyến của tôi (tài xế `taixe`) | Mở CH-261206-03 | Mỗi kho một dòng đầu (giờ tới, dừng, rời, số việc), các việc của kho nằm dưới | `09-tai-xe-lich-trinh-theo-kho.png` | Đạt: "10:10 · Kho TP.HCM, dừng 25′ · rời 10:35 · 2 việc" |
| 9 | Tra cứu (không đăng nhập) | DH-TBG6LF, 4 số cuối 9378 | Hiện "Kho X đã nhận hàng lúc …", không hiện tên người nhận | `10-tra-cuu-kho-da-nhan-hang.png` | Đạt: "Kho TP.HCM đã nhận hàng lúc 18:35 05/12/2026" |
