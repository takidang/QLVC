# D7 – dữ liệu thử giao diện (AC6)

CSDL thử: dữ liệu demo (`python -m seed.demo`). Đăng nhập `quanly`, `ketoan`, `dieuphoi` và tài xế của một chuyến đang chạy. Ảnh lưu cùng thư mục, tên `01-…png` theo thứ tự ca.

| Ca | Ai | Làm | Thấy | Ảnh |
|---|---|---|---|---|
| a | Quản lý | Mở menu | Nhóm Tài chính có **Chi phí cố định xe**, **Công nợ**, **Quyết toán**, **Tạm ứng** (không còn chỉ xem) | 01 |
| b | Quản lý | Tạm ứng: cấp cho một chuyến đã chốt, sửa số, thu hồi | Làm được như Kế toán | 02 |
| c | Quản lý | Công nợ: đánh dấu đã thu một khoản | Khoản sang tab Đã thu | 03 |
| d | Quản lý | Quyết toán → chuyến hoàn thành → **Nhập chi phí hộ**: bỏ trống ảnh, rồi bỏ trống lý do | Báo thiếu ảnh / thiếu lý do, không gửi | 04 |
| e | Quản lý | Nhập đủ (Cầu đường 45.000, ghi chú, lý do "tài xế mất điện thoại", 1 ảnh) | Khoản mới "Chờ duyệt"; dòng đó **không có nút Xét**, hiện "Bạn nhập hộ, người khác duyệt" | 05 |
| f | Kế toán | Mở cùng chuyến | Khoản ca e có nút **Xét**, duyệt được | 06 |
| g | Kế toán rồi Quản lý | Kế toán nhập hộ một khoản; Quản lý mở | Kế toán không thấy nút Xét ở khoản đó; Quản lý thấy và duyệt được | 07 |
| h | Quản lý | Duyệt hết, **quyết toán** chuyến | Quyết toán được; chuyến sang Đã quyết toán, không còn nút Nhập hộ / Xét | 08 |
| i | Quản lý | Lập chuyến với xe hết đăng kiểm / tài xế quá giờ lái; ghép quá tải | Bị chặn y như Điều phối (BR-12, BR-18, BR-01) | 09 |
| j | Điều phối / Quản lý | Chi tiết chuyến đang chạy → **Xác nhận hộ**: chọn đơn chờ lấy, bỏ trống ảnh | Báo cần ảnh, không gửi | 10 |
| k | Điều phối / Quản lý | Ghi lý do "điện thoại tài xế hỏng", 1 ảnh → **Xác nhận lấy hộ** | Đơn thành Đã lấy; dòng thời gian: "Quét lấy đơn … · xác nhận hộ: điện thoại tài xế hỏng", kèm tên người xác nhận | 11 |
| l | Điều phối / Quản lý | Xác nhận hộ đơn đó lần nữa (giờ là giao): nhập tên người nhận, ảnh → **Xác nhận giao hộ** | Đơn Đã giao; Kế toán → Công nợ có khoản của đơn này | 12 |
| m | Quản lý | Người dùng → khóa Quản lý cuối cùng đang hoạt động | Lỗi "Phải còn ít nhất một Quản lý đang hoạt động" | 13 |
