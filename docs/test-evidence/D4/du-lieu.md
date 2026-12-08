# D4 – dữ liệu thử giao diện (AC9, AC15)

CSDL thử: nạp dữ liệu demo (`python -m seed.demo`) rồi đăng nhập `dieuphoi` và một tài xế demo. Ảnh chụp lưu cùng thư mục này, đặt tên `01-…png` theo thứ tự ca.

## AC9 (PR A #134) – ô chọn tài xế

| Ca | Làm | Thấy | Ảnh |
|---|---|---|---|
| a | Chuyến → Lập chuyến, chọn tuyến, giờ, xe | Ô tài xế hiện "còn X giờ YY lái", người không đạt nằm dưới kèm lý do (BR-18, 75, 84…) | 01, 01b, 01c |
| b | Chọn người có ⚠ (chưa quen tuyến / giờ làm việc) rồi Lưu | Hộp hỏi lại "… Vẫn xếp …?"; Hủy thì không lập, Vẫn xếp thì lập, thông báo kèm cảnh báo | 02, 03 |
| c | Mở chuyến vừa lập | Dòng cảnh báo giờ (BR-19 / 111 / 110) trong khung tổng quan | 04 |

## AC15 (PR B) – nhận / nghỉ, từ chối, sửa giờ lái, xe chờ

| Ca | Làm | Thấy | Ảnh |
|---|---|---|---|
| d | Tài xế kết thúc một chuyến (UC-18), về "Chuyến của tôi" trong 30 phút | Khối "Xong chuyến …. Bạn chạy tiếp hay nghỉ?" + hạn trả lời; bấm **Chạy tiếp** thì khối biến mất | 05 |
| e | Như d nhưng bấm **Nghỉ** (hoặc để quá 30 phút) | "Bạn đang nghỉ, tự hết lúc …" + nút **Sẵn sàng nhận chuyến**; bấm thì khối biến mất | 06 |
| f | Điều phối lập chuyến từ kho tài xế vừa xong (tài xế đã Chạy tiếp) | Ô tài xế: dòng đầu "★ Gợi ý (sớm nhất HH:MM): …"; tài xế đang nghỉ thì nằm dưới với lý do "đang nghỉ … (BR-87)" | 07, 08 |
| g | Tài xế mở chuyến **Chờ chạy**, bấm **Từ chối chuyến**, để trống lý do | Nút Gửi bị khóa; nhập "Ốm" rồi gửi → "Bạn đã báo từ chối…, chờ Điều phối" | 09, 10 |
| h | Điều phối: chuông thông báo, mở chuyến đó | Thông báo "… từ chối chuyến …"; khối từ chối có lý do, ô "Tài xế thay" (đã chọn sẵn người đầu); bấm **Xác nhận, đổi tài xế** → tài xế đổi, khối biến mất | 11–13 |
| i | Chuyến Đang lập / Chờ chạy khác: **Ghi từ chối hộ tài xế** + lý do → **Không chấp nhận lý do** | Khối hiện "(qua điện thoại)"; bác xong tài xế giữ nguyên | 14, 15 |
| j | Mở chuyến đã hoàn thành → **Sửa giờ lái thật** | Dòng "Giờ lái dự kiến … · giờ lái thật …"; lưu số mới + lý do → "(Điều phối đã sửa)" | 16 |
| k | Menu **Xe chờ** | Bảng xe đứng ở kho: đã chờ bao lâu, đơn chờ ở kho, kho gần (tuyến) · đơn chờ · chi phí chạy rỗng; không có mốc giờ | 17 |
| l | Mở chuyến Đang lập đi tới kho có đơn chờ chiều về | Dòng "Kho cuối đang có N đơn chờ ghép chở về theo tuyến về (BR-101)" | 18 |

## Kết quả (Tài thử 07/12/2026, review #134)

- Ca d–l (AC15): đạt hết.
- Ca a–c (AC9): logic đạt. Ảnh 01: hộp Lập chuyến tràn ngang, nút "Lập chuyến" ra ngoài màn hình (khung 1440 px). Sửa `89ef657` (`.hai-cot > * { min-width: 0 }`, `select { max-width: 100% }`): hai nút đã vào hộp (ảnh 01b) nhưng ô chọn tài xế vẫn tràn khoảng 290 px vì `select` nằm trong label dạng grid. Sửa tiếp `085bda4` (`select { min-width: 0 }`): ảnh 01c (Tài chụp sau bản sửa cuối) hai cột vừa hộp, ô chọn tài xế không tràn, nút Lập chuyến trong hộp.
- Ngoài D4: lý do "đang ở đang trên đường (chuyến khác)" là lỗi chữ có từ D1.
