# Lộ trình thử tay #150 (`test` → `main`) – Kiệt

Bản thử: nhánh `test` 32d6a51 (gồm #144, #146, #148, #151 react-router 7.18.7). CSDL thử `qlvc_thu_tay_1112`: tạo trắng, `alembic upgrade head`, `python -m seed.demo` sáng 11/12/2026. Bảy nhóm ca trong mô tả #150 nằm trong P1–P9.

> **Dữ liệu theo seed 11/12** (đọc lại từ CSDL lúc 11:00). Nạp seed lại thì mã chuyến, mã đơn, giờ có thể khác: cập nhật mục "Dữ liệu có sẵn" trước khi thử.
>
> **Đơn A–F chưa có sẵn.** Bạn tự tạo ở P1 theo bảng "Đơn tự tạo", vì tạo đơn cũng là một chức năng cần thử. Hệ thống sinh mã `DH-xxxxxx`: chép mã thật vào cột "Mã thật" để các bước sau dùng.

## P0. Chuẩn bị

- Địa chỉ http://127.0.0.1:5173, mật khẩu chung `demo12345`.
- Cửa sổ A: Chrome thường 1440 px (Điều phối, Kế toán, Quản lý). Cửa sổ B: ẩn danh, F12 → điện thoại 390 px (Tài xế).
- Một ảnh JPG/PNG dưới 500 KB (ảnh đồng hồ, hàng, hóa đơn).
- Ảnh lưu vào `2026-12-10-kiet/`, tên theo mã ca, ví dụ `P3-14-giao-khong-duoc.png`. Lỗi ghi: màn, bước, thấy gì, đúng ra.

### Tài khoản

| Vai trò | Đăng nhập | Ghi chú |
|---|---|---|
| Điều phối | `dieuphoi` | |
| Kế toán | `ketoan` | |
| Quản lý | `quanly` | |
| Tài xế chuyến đi | `taixe05` | Đặng Hữu Nam |
| Tài xế chuyến về | `taixe03` | Lê Quốc Dũng |
| Tài xế khác (P11) | `taixe01` | Nguyễn Văn An, chuyến id 19 |
| Đổi mật khẩu (P9-04) | `taixe04` | Phạm Thị Hoa |

Phụ xe (không có tài khoản): PX01 Võ Văn Dũng, PX02 Huỳnh Tấn Lộc, PX03 Ngô Minh Tâm.

### Dữ liệu có sẵn

| Việc | Dữ liệu |
|---|---|
| Chuyến đi | **CH-261211-06** (id 20), Đang lập, T03 TP.HCM – Bình Dương – Đồng Nai, xe 51C-204.44 (8 tấn), `taixe05`, khởi hành 11:50 (bắt đầu được khoảng 11:20–13:50), đã có sẵn đơn DH-A26AJ4 (TP.HCM → Đồng Nai, 700 kg, 7 kiện, Anh Phát) |
| Định mức T03 | Dầu 400.000, Cầu đường 100.000, Bốc xếp 200.000, lương tài xế 400.000, phụ xe 300.000 |
| Chuyến về | Chưa có (CH-261211-07 đã Hủy). Lập mới ở P5: T03-V, xe 51C-203.33, `taixe03` |
| Chuyến đang chạy (bản đồ) | CH-261211-03 (T01), CH-261211-04 (T02) |
| Chuyến xem tiền | CH-261211-02 Đã quyết toán, CH-261211-01 Hoàn thành |
| Đơn sai tuyến (chặn ghép) | DH-B37RX6 (TP.HCM → Cần Thơ), DH-DLHKWT (TP.HCM → Tiền Giang) |
| Đơn thất bại có sẵn | DH-BKJG6U, DH-4BDAEL |

### Đơn tự tạo (P1, P3)

Điều phối → Đơn hàng → **Tạo đơn**. Mọi đơn: Hạn giao **12/12/2026 17:00**. "Kho đã nhận hàng": Kho nhận lúc **11/12/2026 09:00**, Người nhận tại kho **Thủ kho Hải** (riêng đơn C bỏ trống để thử cảnh báo BR-112).

| Đơn | Khách hàng | Mô tả hàng | Kg | m³ | Số kiện | Kho gửi | Người gửi / SĐT gửi | Kho nhận | Người nhận / SĐT nhận | Mã thật |
|---|---|---|---|---|---|---|---|---|---|---|
| A | Cty TNHH Gia Dụng Phương Nam | Nồi cơm điện | 300 | 1.2 | 3 | TP.HCM | Anh Gửi A / 0921000001 | Bình Dương | Chị A / 0911000001 | |
| B | Cty May mặc Sài Gòn Xanh | Áo thun | 400 | 1.6 | 4 | TP.HCM | Cô Gửi B / 0921000002 | Đồng Nai | Anh B / 0911000002 | |
| C | Cty Dược phẩm An Khang | Thùng thuốc | 200 | 0.8 | 2 | TP.HCM | Anh Gửi C / 0921000003 | Đồng Nai | Chị C / 0911000003 | |
| D | Cửa hàng Điện máy Thành Đạt | Quạt đứng | 300 | 1.2 | 3 | Bình Dương | Anh Gửi D / 0921000004 | Đồng Nai | Anh D / 0911000004 | |
| E (P3-06) | Cty CP Nông Sản Miền Tây | Gạo | 100 | 0.4 | 1 | TP.HCM | Anh Gửi E / 0921000005 | Đồng Nai | Chị E / 0911000005 | |
| F (P3-08) | HTX Trái cây Cái Bè | Trái cây | 100 | 0.4 | 1 | TP.HCM | Anh Gửi F / 0921000006 | Đồng Nai | Anh F / 0911000006 | |

### Giá trị nhập khác

| Chỗ | Nhập |
|---|---|
| Tạm ứng (P2) | Vượt định mức: **800.000**; hợp lệ: **500.000**, hình thức Tiền mặt |
| Km bắt đầu (P3-02, P3-03) | Xem số km đồng hồ hiện tại của xe trên màn bắt đầu: P3-02 nhập (số đó − 100), P3-03 nhập (số đó + 10) |
| Chi phí (P3-09) | Loại chi Dầu, 350.000 đ, 15 lít, ghi chú "Đổ dầu Thủ Đức", ảnh hóa đơn |
| Sự cố (P3-10) | Loại Kẹt xe, ghi chú "Kẹt cầu Đồng Nai 20 phút" |
| Giao hàng (P3-12, P3-17) | Tên người nhận: Chị A / Anh D, ký vào ô chữ ký, ảnh |
| Giao không được B (P3-15) | Tình trạng "Kho nhận đóng cửa, khách không tới lấy", người kho ký giữ **Thủ kho Minh**, ký |
| Giao không được C (P3-16) | Tình trạng "Thùng móp, khách từ chối", người ký giữ Thủ kho Minh, ký |
| Làm hộ (P4-01) | Lý do "Tài xế mất sóng, xác nhận qua điện thoại", tên người nhận Chị E, ảnh |
| Nhập hộ chi (P4-02) | Cầu đường 40.000 đ, lý do "Tài xế quên nhập, gửi ảnh qua Zalo", ảnh |
| Kết thúc chuyến (P4-03) | Km = km bắt đầu + 70, ảnh đồng hồ |
| Chuyến về (P5-06) | Tuyến T03-V, xe 51C-203.33, tài xế Lê Quốc Dũng, khởi hành = giờ lúc đó + 10 phút |

## Lỗi tìm thấy

| # | Màn / bước | Thấy gì | Đúng ra | Mức |
|---|---|---|---|---|
| L1 | Điều phối, chi tiết chuyến đã chốt quá khung giờ bắt đầu (BR-26) | Không có nút cho bắt đầu ngoài khung; chỉ có API `POST /api/chuyen/{id}/cho-bat-dau` (tìm 21:00 10/12) | Có nút + ô lý do trên chi tiết chuyến | Chặn khi tài xế trễ quá 2 giờ |
| | | | | |

## P1. Điều phối: tạo đơn, ghép, chốt (`dieuphoi`, 1440 px)

| Mã | Làm | Mong đợi | Kết quả | Ảnh |
|---|---|---|---|---|
| P1-01 | Tạo đơn theo dòng A nhưng bỏ trống "SĐT nhận" → Lưu đơn | Báo lỗi ở ô thiếu, không tạo đơn | | |
| P1-02 | Như A, Hạn giao 09/12/2026 08:00 → Lưu đơn | Báo lỗi hạn giao | | |
| P1-03 | Tạo đơn A đúng bảng | Có mã `DH-…`, Chờ ghép, ô cước hiện số trước khi lưu | | |
| P1-04 | Tạo đơn B | Như trên | | |
| P1-05 | Tạo đơn C (bỏ trống "Kho đã nhận hàng") | Như trên | | |
| P1-06 | Tạo đơn D (kho → kho Bình Dương → Đồng Nai) | Như trên | | |
| P1-07 | Bấm mở Phiếu của A | Phiếu có mã QR, mã đơn | | |
| P1-08 | Chuyến → mở CH-261211-06 | Chi tiết chuyến Đang lập, đã có DH-A26AJ4 | | |
| P1-09 | Thêm đơn DH-B37RX6 | Bị chặn kèm mã BR (sai tuyến) | | |
| P1-10 | Thêm A, B, C, D (dùng gợi ý ghép) | Lịch trình TP.HCM lấy A, B, C, DH-A26AJ4 → Bình Dương giao A, lấy D → Đồng Nai giao B, C, D, DH-A26AJ4; tải, lãi dự kiến cập nhật | | |
| P1-11 | Đổi xe: mở danh sách xe | Xe không hợp lệ bị loại kèm lý do (BR-74 sai vị trí, BR-16 trùng lịch) → bấm Hủy | | |
| P1-12 | Gán phụ xe PX01 Võ Văn Dũng | Tên phụ xe hiện trên chuyến | | |
| P1-13 | Chốt (có cảnh báo C chưa ghi kho nhận hàng; lãi âm thì Vẫn chốt) | Đã chốt | | |
| P1-14 | Mở CH-261211-03 | Bản đồ, vị trí xe, trễ / đúng giờ | | |

## P2. Kế toán: tạm ứng (`ketoan`)

| Mã | Làm | Mong đợi | Kết quả | Ảnh |
|---|---|---|---|---|
| P2-01 | Tạm ứng → Chuyến CH-261211-06, số tiền 800.000 → Lưu | Bị chặn, báo vượt định mức | | |
| P2-02 | Số tiền 500.000, Tiền mặt → Lưu | Tạm ứng hiệu lực, có trong danh sách | | |

## P3. Tài xế chạy chuyến đi (`taixe05`, 390 px)

| Mã | Làm | Mong đợi | Kết quả | Ảnh |
|---|---|---|---|---|
| P3-01 | Chuyến của tôi → CH-261211-06 | Lịch trình 3 kho, người liên hệ, SĐT, hạn giao, phụ xe Võ Văn Dũng | | |
| P3-02 | Bắt đầu, km nhỏ hơn đồng hồ hiện tại | Bị chặn (BR-70) | | |
| P3-03a | Bắt đầu, km đúng + ảnh (sau 19:30) | Bị chặn BR-26: ngoài khung giờ, cần Điều phối xác nhận | | |
| P3-03b | Điều phối xác nhận cho bắt đầu, lý do "Thử tay 11/12". **Chưa có nút (L1): nhắn Claude gọi API thay** | Lịch sử chuyến có "Cho bắt đầu ngoài khung giờ: Thử tay 11/12" | | |
| P3-03c | Tài xế bấm Bắt đầu lại, km đúng + ảnh | Đang chạy | | |
| P3-04 | Tới kho TP.HCM, lấy A, nhập 2 kiện | Bị chặn (BR-39) | | |
| P3-05 | Lấy A đúng 3 kiện + ảnh; lấy B, DH-A26AJ4 | Đã lấy, tải trên xe tăng | | |
| P3-05b | Lấy C (chưa ghi kho nhận hàng) | Bắt chọn lý do (BR-112), chọn xong lấy được | | |
| P3-06 | (Điều phối) tạo đơn E, thêm vào chuyến khi xe còn ở TP.HCM | Ghép được | | |
| P3-07 | Lấy E → Rời kho | Rời kho được | | |
| P3-08 | (Điều phối) tạo đơn F, thử thêm vào chuyến | Bị chặn: xe đã rời kho lấy (BR-81) | | |
| P3-09 | Ghi chi phí theo bảng | Khoản chi hiện trong chuyến | | |
| P3-10 | Báo sự cố theo bảng | Điều phối có thông báo, chuyến có sự cố | | |
| P3-11 | Tới Bình Dương, thử lấy D trước khi giao A | Bị chặn: giao trước nhận sau (BR-98) | | |
| P3-12 | Giao A: ảnh, tên Chị A, chữ ký | A Đã giao | | |
| P3-13 | Lấy D → Rời kho → tới Đồng Nai | Xe ở Đồng Nai | | |
| P3-14 | B → Giao không được, bỏ trống tình trạng và người ký giữ | Bị chặn, báo thiếu (BR-88) | | |
| P3-15 | B: điền theo bảng | B Thất bại, hàng dỡ tại kho | | |
| P3-16 | C: Giao không được theo bảng | C Thất bại | | |
| P3-17 | Giao D (Anh D), giao DH-A26AJ4 (Anh Phát) | Đã giao | | |
| P3-18 | Kết thúc chuyến khi E còn trên xe | Bị chặn kèm mã đơn E (BR-28) | | |

## P4. Quản lý: làm hộ (`quanly`)

| Mã | Làm | Mong đợi | Kết quả | Ảnh |
|---|---|---|---|---|
| P4-01 | Chi tiết CH-261211-06 → xác nhận giao hộ E theo bảng | E Đã giao; dòng thời gian ghi "xác nhận hộ" kèm người | | |
| P4-02 | Quyết toán → CH-261211-06 → Nhập hộ theo bảng | Khoản ghi "Nhập hộ bởi …" | | |
| P4-03 | (Tài xế) Rời kho → Kết thúc chuyến theo bảng | Hoàn thành | | |

## P5. Đơn thất bại, chuyến về

| Mã | Làm | Mong đợi | Kết quả | Ảnh |
|---|---|---|---|---|
| P5-01 | (Điều phối) Đơn hàng → khối đơn thất bại | B, C "Ở kho nhận", lần 1/3, có nút xử lý | | |
| P5-02 | C → Giao lại | Bị chặn: hàng ở kho nhận, dùng Kho nhận lại (#142) | | |
| P5-03 | C → Kho vẫn từ chối, nhập lý do | Lần 2/3 | | |
| P5-04 | Thử Hủy đơn C | Bị chặn: đơn đã lấy (BR-34) | | |
| P5-05 | B → Trả hàng | B đổi chiều Đồng Nai → TP.HCM, Chờ ghép | | |
| P5-06 | Chuyến → Lập chuyến: T03-V, xe 51C-203.33, Lê Quốc Dũng, khởi hành = bây giờ + 10 phút | Lập được | | |
| P5-07 | Ghép B | Gợi ý ghép "trả về kho gửi, không hạn"; bảng đơn ghi "không hạn" | | |
| P5-08 | Chốt | Đã chốt | | |
| P5-09 | (`taixe03`, 390 px) mở chuyến về | Điểm nhận Đồng Nai gọi Anh B (người nhận cũ); điểm giao TP.HCM gọi Cô Gửi B, ghi "Trả hàng về kho gửi, không hạn" | | |
| P5-10 | Bắt đầu → tới Đồng Nai → lấy B → Rời kho → tới TP.HCM | Điểm giao không có nút "Giao không được" | | |
| P5-11 | Giao B → Rời kho → Kết thúc | B Trả hàng, chuyến Hoàn thành | | |
| P5-12 | (Điều phối) mở lại chuyến đi | Lịch trình chuyến đi không hiện hạn của B | | |

## P6. Tiền

| Mã | Làm | Mong đợi | Kết quả | Ảnh |
|---|---|---|---|---|
| P6-01 | (`quanly`) Quyết toán chuyến đi, thử duyệt khoản mình nhập hộ | Bị chặn (BR-100) | | |
| P6-02 | (`ketoan`) duyệt dầu, cầu đường; thử duyệt số lớn hơn số khai | Số lớn hơn bị chặn (BR-55) | | |
| P6-03 | Xem bảng chuyến đi | Doanh thu = A + D + E + DH-A26AJ4; B, C "0 – giao thất bại"; chênh lệch tạm ứng có gợi ý | | |
| P6-04 | Quyết toán | Đã quyết toán, số khóa | | |
| P6-05 | Quyết toán chuyến về | Dòng "0 – trả hàng về kho gửi", không "Chuyến chạy rỗng" | | |
| P6-06 | (Điều phối) C → Kho nhận lại khi chưa có ảnh, chữ ký | Bị chặn: cần ảnh biên nhận hoặc chữ ký | | |
| P6-07 | Ghi đủ (ảnh hoặc chữ ký + tên) | C Đã giao | | |
| P6-08 | (Kế toán) mở lại quyết toán chuyến đi | Dòng "Doanh thu ghi sau" của C; lãi đã khóa giữ nguyên | | |
| P6-09 | Công nợ; đánh dấu đã thu A | Có A, C, D, E, DH-A26AJ4, không có B; A Đã thu | | |

## P7. Quản lý: tổng quan, báo cáo

| Mã | Làm | Mong đợi | Kết quả | Ảnh |
|---|---|---|---|---|
| P7-01 | Tổng quan hôm nay | Số chuyến, đơn, đúng giờ, doanh thu khớp | | |
| P7-02 | Lãi lỗ tháng 12 | Có lương phụ xe, có phần ghi sau | | |
| P7-03 | Báo cáo lãi lỗ theo chuyến, theo xe, hiệu suất xe | Khớp quyết toán | | |
| P7-04 | Dự đoán trễ (AI) | Có nội dung, không lỗi | | |
| P7-05 | Thu về 360 px | Ô số không đè, không cuộn ngang | | |

## P8. Khách tra cứu (ẩn danh, không đăng nhập)

| Mã | Làm | Mong đợi | Kết quả | Ảnh |
|---|---|---|---|---|
| P8-01 | `/tra-cuu`: mã A + `0001` | Trạng thái A, không lộ địa chỉ, cước, SĐT đầy đủ | | |
| P8-02 | Mã A + `9999` | "Không tìm thấy đơn…" (thông báo chung) | | |
| P8-03 | Bỏ trống 4 số | Báo nhập đúng 4 chữ số | | |

## P9. Phần chung (mỗi vai trò một lượt)

| Mã | Làm | Mong đợi | Kết quả | Ảnh |
|---|---|---|---|---|
| P9-01 | Tìm kiếm mã đơn A, mã chuyến | Ra đúng, bấm mở đúng trang | | |
| P9-02 | Chuông thông báo | Có thông báo sự cố P3-10; bấm thì đã đọc | | |
| P9-03 | Hồ sơ: sửa SĐT, lưu | Lưu được | | |
| P9-04 | Đổi mật khẩu `taixe04` → đăng nhập mật khẩu mới → đổi lại `demo12345` | Mật khẩu cũ không vào, mới vào được | | |
| P9-05 | Cài đặt: thường ↔ Pixel, sáng ↔ tối, cỡ chữ, giảm chuyển động | Đổi ngay; không có "Con trỏ đi theo"; chuyển trang không có đàn con trỏ | | |
| P9-06 | Đang nhập form tạo đơn → F5 | Vẫn đăng nhập, đúng trang (ghi lại nếu mất dữ liệu đang nhập) | | |
| P9-07 | Đăng xuất → đăng nhập lại | Về trang đầu của vai trò | | |

## P10. Giao diện (1440 và 390 px × kiểu thường và Pixel)

Kiểm mỗi màn: không cuộn ngang, chữ không đè, nút bấm được, bảng không tràn. Nghi ngờ thì Console: `document.documentElement.scrollWidth > innerWidth` (`true` là cuộn ngang).

| Vai trò | Màn | 1440 thường | 1440 Pixel | 390 thường | 390 Pixel |
|---|---|---|---|---|---|
| Điều phối | Chuyến, chi tiết chuyến | | | | |
| Điều phối | Đơn hàng, Khách hàng, Xe chờ | | | | |
| Điều phối | Xe, Tài xế, Phụ xe, Kho, Tuyến | | | | |
| Kế toán | Tổng quan, Tạm ứng, Quyết toán, Công nợ, Chi phí cố định xe | | | | |
| Quản lý | Tổng quan, Người dùng, Bảng giá, Cấu hình | | | | |
| Tài xế | Chuyến của tôi, chi tiết chuyến | | | | |
| Chung | Tra cứu, Cài đặt, Hồ sơ | | | | |

## P11. Phân quyền

| Mã | Làm | Mong đợi | Kết quả | Ảnh |
|---|---|---|---|---|
| P11-01 | `taixe05` gõ `/dieu-phoi/chuyen` | Bị chuyển về trang tài xế | | |
| P11-02 | `taixe05` mở `/tai-xe/chuyen/19` (chuyến của An) | "Không tìm thấy" | | |
| P11-03 | `ketoan` gõ `/quan-ly/nguoi-dung` | Không vào được | | |
| P11-04 | Đăng xuất, gõ `/ke-toan/quyet-toan` | Về trang đăng nhập | | |

## Kết luận

Duyệt #150 khi P1–P7 chạy trọn không có lỗi chặn (mất dữ liệu, sai tiền, kẹt không đi tiếp, lỗi 500) và P10 không có màn cuộn ngang. Lỗi thẩm mỹ ghi lại, sửa sau.

| Ngày thử | Người | Đạt / tổng | Lỗi chặn | Lỗi nhỏ | Kết luận |
|---|---|---|---|---|---|
| | Kiệt | | | | |
