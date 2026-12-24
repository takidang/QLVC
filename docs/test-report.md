# Báo cáo kiểm thử theo tiêu chí chấp nhận

> Sinh từ bảng "Truy vết" của các story trong `docs/stories/` (lệnh `story report` của skill `story-flow`), chỉ lấy số liệu từ story, không ước lượng. Cập nhật 10/12/2026 theo `dev` (sau #146: sửa lỗi còn lại của kiểm thử 08/12, D6 thêm AC11). Story còn **Nháp** (chưa duyệt tiêu chí) không tính. Chuỗi truy vết: use case → tiêu chí chấp nhận (AC) → test case → bằng chứng; mỗi AC loại Logic / API có test tự động, loại UI có ảnh chụp trong `docs/test-evidence/`.

## Tổng hợp

- **45 story**, **456 tiêu chí** (AC): **456 đạt**, **0 chưa kiểm**, **0 không đạt**.
- Story hoàn thành: 45/45.
- Test tự động: backend 1409 passed (bản #146, gồm E2E trọn vòng); frontend vitest 30 passed; CI (backend, frontend, quét bí mật) xanh ở #142, #143, #144, #146.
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
| API + UI | 1 | 1 | 0 | 0 |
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
| D6 | Hàng thất bại dỡ tại kho, giao lại, trả hàng bằng chuyến về, doanh thu | 11 | 11 | 0 | 0 | Hoàn thành |
| D7 | Quyền Quản lý toàn quyền trừ bốn việc | 6 | 6 | 0 | 0 | Hoàn thành |
| DEMO | Dữ liệu mẫu cho buổi demo | 7 | 7 | 0 | 0 | Hoàn thành |
| E2E | Chạy trọn vòng từ tạo đơn đến quyết toán | 6 | 6 | 0 | 0 | Hoàn thành |
| GD | Menu tài khoản, trang Tài khoản và Cài đặt | 5 | 5 | 0 | 0 | Hoàn thành |

## Việc còn mở

Không còn tiêu chí nào chưa kiểm.

## Lỗi còn mở

Không có tiêu chí nào ở trạng thái "không đạt". Các điểm dưới đây nằm ngoài tiêu chí, phát hiện khi kiểm thử khám phá 08/12 (#141), thử tay #150 (10–11/12) và khi review #142, #144, #146, #153. Không điểm nào chặn lên `main`:

| Nguồn | Điểm | Mức |
|---|---|---|
| Review #144 | Bảng lãi lỗ theo chuyến chưa ghi chú phần doanh thu ghi sau | Có thì tốt |
| 08/12 mục 9–10 | Dữ liệu demo thiếu tài xế rảnh buổi chiều (lúc demo dùng chuyến Đang lập có sẵn), script phá thử cũ hỏng vì API D2 | Có thì tốt |
| Review #153 | Cờ "đã cho bắt đầu ngoài giờ" không xóa khi mở chốt rồi chốt lại | Có thì tốt |
| 26/11 TR-09 | `X-Forwarded-For` giả né được giới hạn tra cứu | Đã sửa 11/12 khi chuẩn bị triển khai: lấy IP proxy thêm vào (`SO_PROXY`), test `test_ip_sau_proxy_khach_gia_header_van_bi_chan` |
| 20/12 thử trên Render | `SO_PROXY=1` lấy nhầm IP proxy: sai 13 lần không bị chặn, mạng khác bị chặn lây | Đã sửa 20/12: `SO_PROXY=3` trên Render, thử lại đạt (`docs/test-evidence/UC-28/du-lieu.md`) |
| Kiệt rà `dev` 22/12 | Khung "Cần chú ý" ghi "Trễ -5′" khi chuyến trễ ở kho trước rồi tới sớm kho sau | Đã sửa 22/12: bảng cảnh báo lấy số phút của kho trễ nhiều nhất, test `test_uc27_ac2_co_tre_lay_luot_tre_nhat`, `test_d3_ac9_canh_bao_lay_kho_tre_nhat` (hỏng khi bỏ phần sửa) |
| Kiệt rà `dev` 22/12 | Chi tiết chuyến: bấm sang chuyến khác, lúc đang tải vẫn hiện và bấm được nút của chuyến cũ; ô lý do BR-26 còn nguyên | Đã sửa 22/12: phần bên phải mờ và khóa tới khi tải xong, xóa ô lý do, tải hỏng thì hiện màn lỗi; thử trên trình duyệt (API làm chậm 6 giây) |
| Góp ý #119 | Khối "Xe & tài xế" ở 1440 px (Pixel): biển số đè lên số kg | Đã sửa 22/12: cột biển số rộng theo chữ, khối hẹp thì 2 cột; đo 1280, 1440, 1920 px cả hai giao diện |

Đã sửa sau kiểm thử 08/12: mục 1 (giao lại khi hàng ở kho nhận, #142), mục 4 (hủy đơn đã lấy, #142), mục 2 (lương phụ xe trong lãi lỗ, #144); mục 3, 6, 7, 8, đơn trả giao không được ở kho gửi (chặn, BR-90), nút "Giao lại", 360 px số đè ô (#146, Kiệt thử lại 5 ca trên CSDL thử 10/12). Sau đó: mục 5 (react-router-dom 7.18.7, #151), test kiểm tên người liên hệ đơn trả (#148); sau thử tay #150: nút "Cho bắt đầu ngoài giờ" (#153), ô lý do "Kho vẫn từ chối" thay hộp trình duyệt (#154).
