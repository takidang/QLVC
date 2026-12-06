# Dữ liệu thử giao diện D1-AC14

Tài thử lúc review PR #128, ngày 06/12/2026 khoảng 12:55. Chạy trên CSDL thử riêng (không phải CSDL demo): `alembic upgrade head`, rồi `python -m seed.demo`. Đăng nhập `dieuphoi`. Ảnh chụp bằng Playwright, khung 1440×900; ảnh hộp thoại được nới chiều cao để thấy trọn hộp thoại.

| # | Màn | Làm gì | Kết quả đúng | Ảnh | Kết quả |
|---|---|---|---|---|---|
| 1 | Kho | Mở trang Kho | Có cột Địa chỉ, nút Sửa và Ngừng từng kho | `01-trang-kho.png` | Đạt |
| 2 | Kho → Sửa TP.HCM | Mở hộp thoại sửa | Có ô Địa chỉ, vĩ độ, kinh độ | `02-kho-sua-dia-chi.png` | Đạt |
| 3 | Kho → Ngừng TP.HCM | Bấm Ngừng, rồi bấm "Ngừng kho" | Hỏi lại trước khi ngừng. Kho còn đơn chưa xong thì bị chặn | `03a-kho-ngung-hoi-lai.png`, `03b-kho-ngung-bi-chan.png` | Đạt: báo "Kho TP.HCM còn đơn DH-HAE789 chưa xong, chưa ngừng được (BR-60)" |
| 4 | Tuyến | Thêm tuyến T04 (TP.HCM → Bình Dương, 60′, 30 km) qua API, vì dữ liệu demo tuyến nào cũng đã có tuyến về | Chỉ T04 có nút "Tạo tuyến về". Tuyến đã có tuyến về thì không có nút | `04-trang-tuyen.png` | Đạt |
| 5 | Tuyến → Tạo tuyến về T04 | Mở hộp thoại | Lộ trình đảo "Bình Dương → TP.HCM", mã gợi ý `T04-V` | `05-tao-tuyen-ve.png` | Đạt |
| 6 | Chuyến → Lập chuyến | T01, khởi hành 06/12 16:00 | Mỗi xe, tài xế có nơi đứng (kho X, đang trên đường). Cái bị loại hiện lý do BR-74, 75, 16, 17 | `06-lap-chuyen-vi-tri-ly-do.png`, `07-lap-chuyen-mo-o-chon.png` (ảnh 07 mở rộng ô chọn để thấy hết các dòng) | Đạt: chỉ 51D-307.77 (kho TP.HCM) dùng được. Ví dụ "51C-203.33 lúc 16:00 06/12 đang ở kho Đồng Nai, chuyến phải bắt đầu ở kho TP.HCM (BR-74)" |
| 7 | Chuyến → Điều xe | Xe 51D-305.55, Bình (đều đang ở kho Tiền Giang), về Bãi xe, 17:00, 45′, 20 km | Hiện "Đang ở: kho Tiền Giang". Lập xong ra chuyến điều xe đã chốt | `08-dieu-xe-nhap.png`, `09-dieu-xe-ket-qua.png` | Đạt: "Đã lập chuyến CH-261206-08 (ĐIỀU XE, 51D-305.55, Trần Minh Bình)", 17:00 → 19:45, Đã chốt |
| 8 | Chuyến → Chỉnh vị trí | Xe 51C-204.44 → Kho Cần Thơ, kèm lý do | Ghi được, hiện vị trí mới | `10-chinh-vi-tri-nhap.png`, `11-chinh-vi-tri-ket-qua.png` | Đạt: "Đã ghi: xe đang ở kho Cần Thơ" |
| 9 | Bảng chuyến, chi tiết CH-261206-06 | Chuyến T03 lúc 14:40 của 51C-204.44 (đang lập), sau khi chỉnh vị trí ở bước 8 | Có cờ "Đứt chuỗi" (BR-78) | `12-bang-chuyen-dut-chuoi.png`, `13-chi-tiet-dut-chuoi.png` | Đạt: cờ hiện ở bảng và ở chi tiết. Chi tiết chỉ hiện cờ, chưa nói vì sao đứt (xe đang ở kho Cần Thơ) |
