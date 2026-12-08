# Báo cáo kiểm thử theo tiêu chí chấp nhận

> Sinh từ bảng "Truy vết" của các story trong `docs/stories/` (lệnh `story report` của skill `story-flow`), chỉ lấy số liệu từ story, không ước lượng. Cập nhật 08/12/2026 theo `dev` (sau khi nghiệp vụ 0.6, story D1–D7, lên `main` ở #143). Story còn **Nháp** (chưa duyệt tiêu chí) không tính. Chuỗi truy vết: use case → tiêu chí chấp nhận (AC) → test case → bằng chứng; mỗi AC loại Logic / API có test tự động, loại UI có ảnh chụp trong `docs/test-evidence/`.

## Tổng hợp

- **45 story**, **455 tiêu chí** (AC): **455 đạt**, **0 chưa kiểm**, **0 không đạt**.
- Story hoàn thành: 45/45.
- Test tự động: backend 1405 passed trên máy Kiệt (bản #142, gồm E2E trọn vòng), #144 thêm 3 test; frontend vitest 30 passed; CI (backend, frontend, quét bí mật) xanh ở #142, #143, #144.
- Kiểm thử khám phá trước khi lên `main`: `docs/test-evidence/kiem-thu-kham-pha/bao-cao-2026-12-08.md` (trọn vòng 0.6 trên giao diện 4 vai trò, phá thử D1–D7 36 ca, chạy lại bộ 26/11).

## Theo loại tiêu chí

| Loại | Số AC | Đạt | Chưa kiểm | Không đạt |
|---|---|---|---|---|
| API | 341 | 341 | 0 | 0 |
| UI | 54 | 54 | 0 | 0 |
| Logic | 38 | 38 | 0 | 0 |
| Logic + API | 13 | 13 | 0 | 0 |
| Dữ liệu | 7 | 7 | 0 | 0 |
| Dữ liệu + API | 1 | 1 | 0 | 0 |
| Tài liệu | 1 | 1 | 0 | 0 |

## Theo use case

| Mã | Tên | Số AC | Đạt | Chưa kiểm | Không đạt | Story |
|---|---|---|---|---|---|---|
| UC-01 | Đăng nhập / đăng xuất | 12 | 12 | 0 | 0 | Hoàn thành |
| UC-02 | Quản lý người dùng và vai trò | 11 | 11 | 0 | 0 | Hoàn thành |
| UC-03 | Quản lý xe | 13 | 13 | 0 | 0 | Hoàn thành |
| UC-04 | Quản lý tài xế | 10 | 10 | 0 | 0 | Hoàn thành |
| UC-05 | Quản lý tuyến và nút | 9 | 9 | 0 | 0 | Hoàn thành |
| UC-06 | Quản lý khách hàng | 6 | 6 | 0 | 0 | Hoàn thành |
| UC-07 | Quản lý bảng giá và cấu hình | 9 | 9 | 0 | 0 | Hoàn thành |
| UC-08 | Tạo đơn hàng | 11 | 11 | 0 | 0 | Hoàn thành |
| UC-10 | Sửa / hủy đơn | 12 | 12 | 0 | 0 | Hoàn thành |
| UC-11 | Lập chuyến | 12 | 12 | 0 | 0 | Hoàn thành |
| UC-12 | Gán / đổi xe và tài xế | 5 | 5 | 0 | 0 | Hoàn thành |
| UC-13 | Ghép / gỡ đơn khỏi chuyến | 13 | 13 | 0 | 0 | Hoàn thành |
| UC-15 | Chốt / mở chốt chuyến | 11 | 11 | 0 | 0 | Hoàn thành |
| UC-16 | Hủy chuyến | 10 | 10 | 0 | 0 | Hoàn thành |
| UC-17 | Xem chuyến được giao | 10 | 10 | 0 | 0 | Hoàn thành |
| UC-18 | Bắt đầu / kết thúc chuyến | 12 | 12 | 0 | 0 | Hoàn thành |
| UC-19 | Quét mã lấy hàng / báo không lấy được | 15 | 15 | 0 | 0 | Hoàn thành |
| UC-20 | Quét mã giao hàng / báo giao không được | 16 | 16 | 0 | 0 | Hoàn thành |
| UC-21 | Ghi chi phí | 14 | 14 | 0 | 0 | Hoàn thành |
| UC-22 | Xử lý đơn thất bại | 12 | 12 | 0 | 0 | Hoàn thành |
| UC-23 | Cấp / sửa / thu hồi tạm ứng | 14 | 14 | 0 | 0 | Hoàn thành |
| UC-24 | Quyết toán chuyến | 14 | 14 | 0 | 0 | Hoàn thành |
| UC-25 | Công nợ – xem nợ theo khách, đánh dấu đã thu | 10 | 10 | 0 | 0 | Hoàn thành |
| UC-26 | Báo cáo lãi lỗ theo chuyến / xe / tháng | 8 | 8 | 0 | 0 | Hoàn thành |
| UC-27 | Bảng cảnh báo cho Điều phối | 8 | 8 | 0 | 0 | Hoàn thành |
| UC-28 | Tra cứu đơn | 7 | 7 | 0 | 0 | Hoàn thành |
| UC-30 | Dự đoán nguy cơ trễ chuyến | 10 | 10 | 0 | 0 | Hoàn thành |
| UC-32 | Theo dõi chuyến | 16 | 16 | 0 | 0 | Hoàn thành |
| UC-33 | Báo sự cố | 9 | 9 | 0 | 0 | Hoàn thành |
| UC-34 | Hiệu suất xe theo tháng | 7 | 7 | 0 | 0 | Hoàn thành |
| UC-35 | Đổi mật khẩu của chính mình | 5 | 5 | 0 | 0 | Hoàn thành |
| UC-36 | Tìm kiếm chung | 5 | 5 | 0 | 0 | Hoàn thành |
| UC-37 | Thông báo theo vai trò | 5 | 5 | 0 | 0 | Hoàn thành |
| UC-38 | Tổng quan hôm nay | 6 | 6 | 0 | 0 | Hoàn thành |
| UC-39 | Hồ sơ cá nhân và ảnh đại diện | 7 | 7 | 0 | 0 | Hoàn thành |
| D1 | Kho, tuyến về, vị trí xe và người | 14 | 14 | 0 | 0 | Hoàn thành |
| D2 | Đơn kho → kho, giá cặp kho, lịch trình theo kho, tải theo đoạn | 13 | 13 | 0 | 0 | Hoàn thành |
| D3 | Tới/rời kho, quét theo kho, tải hiện tại, thêm đơn khi xe ở kho | 16 | 16 | 0 | 0 | Hoàn thành |
| D4 | Giờ lái 24 giờ, đợt làm việc, giờ làm việc, bộ lọc tài xế | 15 | 15 | 0 | 0 | Hoàn thành |
| D5 | Phụ xe | 9 | 9 | 0 | 0 | Hoàn thành |
| D6 | Hàng thất bại dỡ tại kho, giao lại, trả hàng bằng chuyến về, doanh thu | 10 | 10 | 0 | 0 | Hoàn thành |
| D7 | Quyền Quản lý toàn quyền trừ bốn việc | 6 | 6 | 0 | 0 | Hoàn thành |
| DEMO | Dữ liệu mẫu cho buổi demo | 7 | 7 | 0 | 0 | Hoàn thành |
| E2E | Chạy trọn vòng từ tạo đơn đến quyết toán | 6 | 6 | 0 | 0 | Hoàn thành |
| GD | Menu tài khoản, trang Tài khoản và Cài đặt | 5 | 5 | 0 | 0 | Hoàn thành |

## Việc còn mở

Không còn tiêu chí nào chưa kiểm.

## Lỗi còn mở

Không có tiêu chí nào ở trạng thái "không đạt". Các điểm dưới đây nằm ngoài tiêu chí, phát hiện khi kiểm thử khám phá 08/12 (#141) và khi review #142, #144. Không điểm nào chặn lên `main`:

| Nguồn | Điểm | Mức |
|---|---|---|
| 08/12 mục 3 | Màn tài xế của đơn trả: người liên hệ, số điện thoại bước lấy / giao bị đảo | Nên sửa |
| 08/12 mục 5 | `npm audit`: react-router 2 lỗ hổng mức high (chủ yếu SSR, dự án là SPA) | Nên sửa, cần hỏi trước khi nâng package |
| Review #142 | Đơn trả bị giao không được ở kho gửi không còn lối ra (có từ D6) | Có thì tốt |
| Review #142 | Hộp thoại "Giao lại đơn …" mà nút ghi "Ghép lại" | Có thì tốt |
| Review #144 | 360 px: số lớn ở hàng ô số liệu Tổng quan đè sang ô bên | Có thì tốt |
| Review #144 | Bảng lãi lỗ theo chuyến chưa ghi chú phần doanh thu ghi sau | Có thì tốt |
| 08/12 mục 6–10 | Tràn ngang 11–12 px ở chi tiết chuyến (Pixel 1440), quyết toán chuyến chỉ chở đơn trả ghi "Chuyến chạy rỗng", hạn đơn trả không hiện năm, dữ liệu demo thiếu tài xế rảnh buổi chiều, script phá thử cũ hỏng vì API D2 | Có thì tốt |
| 26/11 TR-09 | `X-Forwarded-For` giả né được giới hạn tra cứu | Chỉ khi triển khai (Render) |

Đã sửa sau kiểm thử 08/12: mục 1 (giao lại khi hàng ở kho nhận, #142), mục 4 (hủy đơn đã lấy, #142), mục 2 (lương phụ xe trong lãi lỗ, #144).
