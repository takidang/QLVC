# D6 – dữ liệu thử giao diện (AC10)

CSDL thử: dữ liệu demo (`python -m seed.demo`) có tuyến T01 TP.HCM → Cần Thơ và tuyến về T01-V. Đăng nhập `dieuphoi`, `ketoan`, `quanly` và tài xế của chuyến đang chạy. Lý do giao không được mới có "Thiếu kiện so với phiếu", "Giao sai hàng" (phía vận chuyển); "Hàng hư hỏng" đổi sang phía vận chuyển. Ảnh lưu cùng thư mục, tên `01-…png` theo thứ tự ca.

| Ca | Ai | Làm | Thấy | Ảnh |
|---|---|---|---|---|
| a | Tài xế | Chuyến đang chạy, tới kho Cần Thơ, đơn Đ1 → **Giao không được**, chọn "Hàng hư hỏng", chụp ảnh, **bỏ trống** tình trạng / người ký | Form có thêm "Tình trạng hàng", "Tên người của kho ký giữ", ô ký; báo thiếu (BR-88), không gửi | 01 |
| b | Tài xế | Ghi đủ tình trạng, tên, ký → gửi | Đơn "Đã báo giao không được"; **Rời kho** được; kết thúc chuyến được dù Đ1 thất bại (xe trống) | 02 |
| c | Tài xế | Còn một đơn **Đã lấy** chưa giao → Kết thúc chuyến | Lỗi BR-28 kèm mã đơn | 03 |
| d | Điều phối | Đơn hàng → khối **Đơn thất bại cần xử lý** (ngay lúc chuyến ca b còn chạy) | Đ1: Hàng "Ở kho nhận", "Lần giao không được 1/3", nút **Kho nhận lại**, **Kho vẫn từ chối**, **Giao lại**, **Trả hàng** (không còn "Chờ chuyến kết thúc") | 04 |
| e | Điều phối | **Kho vẫn từ chối**, nhập lý do | Số lần thành 2/3; lần 3 nữa thì mọi nút trừ Trả hàng bị khóa, rê chuột thấy BR-37 | 05, 06 |
| f | Điều phối | Đơn khác ở kho nhận → **Kho nhận lại**: bấm lưu khi chưa có ảnh, chữ ký, tên | Báo "cần ảnh biên nhận hoặc chữ ký"; đủ thì đơn thành Đã giao, biến khỏi danh sách | 07, 08 |
| g | Điều phối | **Giao lại** một đơn ở kho nhận | Ô "Kho giữ hàng" đã chọn sẵn kho Cần Thơ, bị khóa; lưu → đơn Chờ ghép, cước giữ nguyên | 09 |
| h | Điều phối | **Trả hàng** khi tuyến T01-V đang **Ngừng** (Tuyến → sửa T01-V) | Lỗi BR-90 "Chưa có tuyến … tạo tuyến về trước" kèm liên kết **Tạo tuyến về** mở trang Tuyến | 10 |
| i | Điều phối | Bật lại T01-V → **Trả hàng** | Đơn đổi chiều, Chờ ghép; lập chuyến T01-V từ Cần Thơ, ghép được đơn này (lấy ở Cần Thơ, giao TP.HCM) | 11, 12 |
| j | Tài xế | Chạy chuyến T01-V: quét lấy ở Cần Thơ, quét giao ở TP.HCM | Đơn thành **Trả hàng**; không sinh công nợ (Kế toán → Công nợ không có đơn này) | 13 |
| k | Kế toán | Quyết toán chuyến ca b khi Đ1 còn thất bại | Quyết toán được; doanh thu chỉ các đơn đã giao | 14 |
| l | Điều phối rồi Kế toán | Sau ca k: Điều phối **Kho nhận lại** Đ1; Kế toán mở lại Quyết toán chuyến đó | Số đã khóa giữ nguyên; thêm dòng "Doanh thu ghi sau: đơn …, kho nhận lại …" và "Lãi chuyến hiển thị (đã khóa + ghi sau)" | 15 |
| m | Quản lý | Báo cáo lãi lỗ theo tháng gồm tháng ca l | Ghi sau cộng vào tháng kho nhận lại (nếu khác tháng chuyến chạy thì tháng cũ không đổi) | 16 |
