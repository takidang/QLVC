# D5 – dữ liệu thử giao diện (AC9)

CSDL thử: nạp dữ liệu demo (`python -m seed.demo`): có 6 phụ xe PX01…PX06 ở TP.HCM, tuyến demo lương phụ xe 300.000 đ. CSDL demo cũ: chạy `--ngay-moi` sẽ thêm phụ xe; lương phụ xe tuyến cũ là 0, Quản lý nhập ở ca b. Đăng nhập `dieuphoi`, `quanly`, `ketoan`, một tài xế demo. Ảnh lưu cùng thư mục, tên `01-…png` theo thứ tự ca.

| Ca | Ai | Làm | Thấy | Ảnh |
|---|---|---|---|---|
| a | Điều phối | Menu **Phụ xe** → Thêm phụ xe, SĐT trùng PX01 (0913000000) | Lỗi dưới ô SĐT "đã có phụ xe khác"; đổi SĐT thì lưu được, có cột Kho gốc, Nhận chuyến "Sẵn sàng" | 01, 02 |
| b | Điều phối rồi Quản lý | Tuyến → Sửa T01 | Điều phối: ô "Lương phụ xe mỗi chuyến – Quản lý nhập" bị khóa. Quản lý: sửa được, lưu 300.000 | 03, 04 |
| c | Điều phối | Lập chuyến T01 (TP.HCM → Cần Thơ, 4 giờ 30) có đơn, mở chi tiết, **chưa** gán phụ xe | Khối Phụ xe: "chưa có", ⚠ "Chuyến lái 4 giờ 30, quá mốc tuyến gần 4 giờ: phải có phụ xe (BR-103)"; bấm Chốt → lỗi BR-103 | 05 |
| d | Điều phối | Ô Phụ xe: mở danh sách | Người đúng kho đầu khả dụng; người ở kho khác / trùng chuyến / đang nghỉ "không dùng được" kèm lý do (BR-75, 17, 105); người vừa xong ở kho đầu có ★ đứng đầu | 06 |
| e | Điều phối | Gán phụ xe rồi Chốt | Dòng "Phụ xe: … · lương phụ xe 300.000 đ (đã trừ trong lãi dự kiến)"; lãi dự kiến giảm 300.000; chốt được | 07 |
| f | Điều phối | Chuyến chốt rồi: **Bỏ phụ xe** | Lỗi BR-103 (chuyến xa chỉ đổi người); **Đổi** sang người khác được | 08 |
| g | Điều phối | Chuyến gần (chỉ tới Tiền Giang / Long An) không phụ xe → Chốt | Chốt được, ⚠ "Chuyến gần không có phụ xe…" vẫn hiện; lịch sử chuyến ghi "Chốt chuyến gần không có phụ xe" | 09 |
| h | Điều phối | Menu Phụ xe → **Nghỉ** một người, quay lại ô Phụ xe của chuyến | Người đó "đang nghỉ (BR-105)"; bấm **Sẵn sàng** thì chọn lại được | 10 |
| i | Điều phối | Chuyến **Đang chạy** có phụ xe → **Phụ xe rời chuyến giữa đường**, chọn kho, lý do | Dòng "đã rời chuyến lúc HH:MM"; không còn ô gán / đổi; phụ xe ở menu Phụ xe là "Nghỉ từ …" | 11 |
| j | Tài xế | Mở chuyến có phụ xe | Dòng "Phụ xe Tên · SĐT" (bấm gọi được); sau ca i dòng này mất | 12 |
| k | Kế toán | Quyết toán chuyến ở ca e (đã hoàn thành) | Dòng "Lương phụ xe … (đã chốt) − 300.000"; lãi đã trừ | 13 |
| l | Kế toán | Quyết toán chuyến ở ca i | Ô "Lương phụ xe thực trả" + "Lý do"; để trống thì nút Quyết toán khóa, ghi chú nhắc; nhập xong quyết toán được, dòng "(nhập tay) – lý do" | 14, 15 |
