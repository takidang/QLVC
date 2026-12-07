# Dữ liệu thử giao diện D3-AC16

Tài thử lúc review PR #133, ngày 07/12/2026. Chạy trên CSDL thử riêng (không phải CSDL demo): `alembic upgrade head`, rồi `python -m seed.demo` (seed 07/12). Chuyến CH-261207-03 (TP.HCM → Long An → Vĩnh Long → Cần Thơ, xe 51C-201.11), tạo thêm 4 đơn chờ ghép: Vĩnh Long → Cần Thơ, Tiền Giang → Cần Thơ, Tiền Giang → Vĩnh Long, Long An → Vĩnh Long hạn 12:20. Điều phối khung 1440 px, tài xế khung 390 px.

Ảnh chụp trước commit sửa review (khối tự tải gợi ý mỗi 15 giây, bảng không ngắt dòng), nên ảnh 7 có được sau khi tải lại trang và cột Hàng còn xuống dòng.

PR A đã có giao diện tài xế cho AC16: "Đã tới kho" / "Rời kho", ba số tải, quét lấy có số kiện, ảnh, lý do BR-112. Phần đó được thử ở các ca dưới (ảnh 5, 8).

| # | Màn (vai trò) | Làm gì | Kết quả đúng | Ảnh | Kết quả |
|---|---|---|---|---|---|
| 1 | Chi tiết CH-261207-03 (Điều phối) | Xe ở kho Long An (tới 09:36, trễ 21′), mở khối "Kho và thêm đơn" | Điểm dừng, giờ dự kiến, cờ trễ, tải hiện tại; bảng gợi ý có cước thêm, "Kho cuối +X′"; đơn lấy ở kho chưa có trong lộ trình ghi "thêm điểm dừng" (BR-79, 81, 82, 97) | `01-dieu-phoi-goi-y-them.png` | Đạt: "Trên xe 3.900 kg · 11 m³ · Giữ chỗ 0 kg · Còn nhận 1.100 kg · 9 m³"; DH-LMCS5B Tiền Giang → Cần Thơ "thêm điểm dừng", "Kho cuối +20′" |
| 2 | Như trên | Thêm DH-LMCS5B (Tiền Giang → Cần Thơ) | Lộ trình có Kho Tiền Giang, giờ các kho sau lùi đúng số phút; giữ chỗ tăng; đơn vào "Đơn đã thêm khi đang chạy" có nút Gỡ | `02-them-don-them-diem-dung.png` | Đạt: Tiền Giang 10:56; Vĩnh Long 12:26 → 12:46, Cần Thơ 13:46 → 14:06 (+20′); giữ chỗ 0 → 200 kg |
| 3 | Như trên | Gỡ DH-LMCS5B | Điểm dừng Tiền Giang mất, giờ và tải về như cũ (BR-99) | `03-go-don-mat-diem-dung.png` | Đạt: Vĩnh Long 12:26, Cần Thơ 13:46, giữ chỗ 0 kg |
| 4 | Như trên | Bấm Thêm DH-F55UD4 (Long An → Vĩnh Long, hạn 12:20, tới 12:31) | Có cảnh báo trễ hạn thì hiện ô "Lý do ghé", nút Thêm khóa tới khi nhập lý do (BR-82) | `04-canh-bao-tre-hoi-ly-do.png` | Đạt: nhập lý do thì thêm được, đơn sang `DA_GHEP` |
| 5 | Chuyến của tôi (tài xế) | Rời Long An, kho kế là Tiền Giang (chỉ có đơn vừa thêm) | Nút "Không ghé Tiền Giang, tới Vĩnh Long", bấm thì hỏi lại; đồng ý thì tới thẳng Vĩnh Long, đơn về `CHO_GHEP`, Điều phối có thông báo (BR-99) | `05-tai-xe-khong-ghe-kho.png` | Đạt: "Không ghé kho Tiền Giang? Đơn nhận ở đó trả về Điều phối xếp chuyến khác."; thông báo "Đơn … về chờ ghép, cần xếp chuyến khác" |
| 6 | Chi tiết chuyến (Điều phối) | Xe ở Vĩnh Long, chưa giao DH-2S92WJ | Đơn lấy ở kho này chỉ xem, nút Thêm khóa (BR-80) | `06-chua-giao-xong-them-khoa.png` | Đạt: "Kho còn đơn giao chưa xử lý (DH-2S92WJ): đơn lấy ở kho này chỉ xem trước, giao xong mới thêm (BR-80)." |
| 7 | Như trên | Tài xế giao xong DH-2S92WJ, tải lại trang | Dòng xe đang chờ và nút "Không thêm"; nút Thêm mở (BR-80) | `07-dieu-phoi-xe-dang-cho.png` | Đạt: "Tài xế đang chờ Điều phối xét thêm đơn, tự rời được lúc 10:41 (BR-80)." |
| 8 | Chuyến của tôi (tài xế) | Bấm Rời kho khi Điều phối chưa xét | Báo đang chờ, nêu giờ rời được (BR-80, CFG-12 10′) | `08-tai-xe-roi-kho-phai-cho.png` | Đạt: "Đang chờ Điều phối xét thêm đơn, rời được lúc 10:41 hoặc khi Điều phối bấm "Không thêm" (BR-80)" |
| 9 | Chi tiết chuyến (Điều phối) | Bấm "Không thêm" | Dòng chờ mất; tài xế rời kho được ngay | `09-khong-them.png` | Đạt |
