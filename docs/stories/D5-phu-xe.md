# D5: Phụ xe (đợt 2 phần Kiệt, nghiệp vụ 0.6)

- **Trạng thái:** Hoàn thành – 08/12/2026, 9/9 AC đạt. PR #137 gộp `dev` 08/12; Tài review hai lần, thử giao diện 12 ca và thử lại bản sửa. Duyệt 07/12, Kiệt: "mình làm hết đi rồi để tài review lại test lại bằng tay và logic", chọn "Duyệt cả ba"
- **Tác nhân:** Quản lý (danh mục, lương), Điều phối (danh mục, gán phụ xe, nghỉ / sẵn sàng hộ), Kế toán (lương phụ xe khi quyết toán)
- **Đặc tả:** `docs/nghiep-vu.md` 0.6: nhóm L (BR-103…108), BR-17, 51, 52, 75, 84 (phần phụ xe), CFG-05, CFG-15; UC-43
- **Ca test:** `docs/ca-test-br-0.6.md`, cột Story = D5: TC6-BR52-01, BR103-01, 02, BR104-01, BR105-01, BR106-01, BR107-01, BR108-01
- **Quy tắc nghiệp vụ liên quan:** BR-17, 51, 52, 75, 84, 103, 104, 105, 106, 107, 108
- **Người làm:** Kiệt (Tài review, thử giao diện)

## Mô tả ngắn
Công ty có danh mục phụ xe (không bằng lái, không tài khoản). Điều phối gán tối đa một phụ xe cho chuyến, lọc như tài xế trừ giờ lái. Tuyến dài hơn mốc tuyến gần (CFG-15, 4 giờ lái) phải có phụ xe mới chốt được. Lương phụ xe theo tuyến, chép lúc chốt, trừ vào lãi.

## Quyết định (Kiệt duyệt 07/12/2026)
1. Phụ xe là bảng riêng `phu_xe` (không phải `nguoi_dung`); vị trí, lịch, đợt làm việc, nhận / nghỉ dùng lại hàm của tài xế (D1, D4) với đối tượng `PHU_XE`. Nhận / nghỉ chỉ do Điều phối bấm (phụ xe không có tài khoản); không có câu hỏi "chạy tiếp hay nghỉ".
2. Lương phụ xe là cột của tuyến (`dm_luong_phu_xe`, Quản lý nhập, mặc định 0), chép sang `chuyen.luong_phu_xe_chot` lúc chốt nếu có phụ xe (BR-106).
3. BR-103 "giờ lái theo đoạn xe thật chạy" = giờ lái kế hoạch từ kho đầu tới kho cuối của chuyến (theo kho cuối đã chọn), không tính đoạn bãi.
4. BR-107 giữa đường: Điều phối bấm "Phụ xe rời chuyến" trên chuyến đang chạy (lý do, kho rời), phụ xe chuyển sang nghỉ, vị trí = kho đó; khi quyết toán Kế toán nhập lương phụ xe thực trả kèm lý do (mặc định = lương đã chốt).
5. (Thêm khi làm, không đổi nghiệp vụ) Chạy rỗng (0 đơn) và chuyến điều xe không xét BR-103 / 108 (không bốc xếp, giao nhận). Gán phụ xe không ghi lịch sử trạng thái chuyến (lịch sử chỉ ghi đổi trạng thái); lịch sử ghi khi chốt chuyến gần không phụ xe, khi phụ xe rời giữa đường, khi bấm Nghỉ / Sẵn sàng (`doi_tuong = PHU_XE`). Bỏ phụ xe của chuyến đã chốt: chỉ khi chuyến gần (BR-103), lương phụ xe đã chốt về trống. Đổi phụ xe của chuyến đã chốt giữ lương đã chốt (Quản lý sửa lương tuyến sau khi chốt không đổi số này); chỉ khi chuyến đã chốt chưa có phụ xe mà gán mới thì lấy lương theo tuyến lúc gán. "Phụ xe rời chuyến" chỉ chọn kho trên lộ trình của chuyến (giao diện liệt kê các điểm dừng; máy chủ trả 422 BR-107 với kho ngoài tuyến). (Review #137)

## Tiêu chí chấp nhận

| Mã | Tiêu chí (kiểm được) | Loại | Quy tắc |
|---|---|---|---|
| D5-AC1 | Danh mục phụ xe (UC-43): Quản lý, Điều phối thêm / sửa / ngừng; SĐT trùng → 409; không có nút xóa; ngừng khi còn chuyến chưa xong → 422 (TC6-BR104-01); Tài xế, Kế toán → 403 | API | BR-104 |
| D5-AC2 | Lương phụ xe: tuyến có `dm_luong_phu_xe` (chỉ Quản lý sửa); chốt chép vào chuyến khi có phụ xe. Lãi dự kiến C01 có phụ xe 300.000 = 3.337.000 (TC6-BR52-01); không phụ xe = 3.637.000 (TC6-BR106-01) | Logic | BR-52, 106 |
| D5-AC3 | Gán phụ xe (chuyến `LAP` / `DA_CHOT`), tối đa 1: danh sách phụ xe khả dụng có lý do loại – ngừng làm, không ở kho đầu (Dũng ở TP.HCM cho T01-V từ Cần Thơ → `BR-75`), trùng lịch / chưa đủ 2 giờ (`BR-17`, biên đúng 120′ ✔), đợt quá 14 giờ (`BR-84`), đang nghỉ (`BR-105`) (TC6-BR105-01); không xét giờ lái | API | BR-17, 75, 84, 105 |
| D5-AC4 | Phụ xe cũ vừa xong ở đúng kho đầu được gợi ý (★, sắp trước); Điều phối bấm "Nghỉ" / "Sẵn sàng" hộ phụ xe (ghi lịch sử); người nghỉ bị loại; nghỉ tự hết sau `CFG-32` giờ | API | BR-105 |
| D5-AC5 | Đổi / bỏ phụ xe được khi chuyến chưa chạy (kiểm lại AC3); chuyến đang chạy gán / đổi → 422 (TC6-BR107-01). "Phụ xe rời chuyến" giữa đường: lý do bắt buộc, phụ xe sang nghỉ, vị trí = kho rời | API | BR-107 |
| D5-AC6 | Chốt: chuyến > `CFG-15` (4 giờ lái) không phụ xe → 422 `BR-103`; đúng 4 giờ ✔ kèm nhắc, ghi ai chốt; 4 giờ 01 ✖ (TC6-BR103-01); T01 kết thúc ở Tiền Giang (2 giờ) không phụ xe ✔ (TC6-BR103-02). Thêm `CFG-15` = 4 | Logic + API | BR-103 |
| D5-AC7 | Chuyến gần > 10 đơn không phụ xe: chốt trả gợi ý thêm phụ xe (không chặn); đúng 10 đơn không gợi ý (TC6-BR108-01) | Logic + API | BR-108 |
| D5-AC8 | Lãi chuyến thực tế, quyết toán, báo cáo trừ lương phụ xe; Kế toán sửa lương phụ xe thực trả khi quyết toán (lý do bắt buộc) cho ca rời giữa đường | API | BR-51, 107 |
| D5-AC9 | Giao diện: danh mục phụ xe (menu Danh mục), lương phụ xe ở form tuyến, ô chọn phụ xe trong chi tiết chuyến (lý do loại, ★ gợi ý), nghỉ / sẵn sàng hộ, phụ xe rời chuyến, cảnh báo chốt BR-103 / 108, tên phụ xe ở màn tài xế; seed demo có phụ xe | UI | BR-103…108 |

## Ghi chú triển khai
- Migration `2026_12_08_0900-f6c3a9e1d274_d5_phu_xe.py` (file dùng chung, Kiệt báo Tài): bảng `phu_xe`; `tuyen.dm_luong_phu_xe`; `chuyen.phu_xe_id`, `phu_xe_roi_luc`, `luong_phu_xe_chot`; `quyet_toan.luong_phu_xe`, `ly_do_luong_phu_xe_tay`; CFG-15 = 4.
- Backend: `app/domain/phu_xe.py` (BR-103, 105, 108 thuần); `app/modules/danh_muc/phu_xe/` (UC-43, nghỉ / sẵn sàng hộ); `app/modules/chuyen/phu_xe.py` (lọc, gán, rời chuyến, kiểm khi chốt); `vi_tri.py` thêm đối tượng `PHU_XE` (chuyến phụ xe đã rời không giữ người); `service.py` chốt gọi kiểm phụ xe, lãi dự kiến cộng lương phụ xe (`dinh_muc_luong`); quyết toán, báo cáo thêm `luong_phu_xe`; tuyến: `dm_luong_phu_xe` chỉ Quản lý (403); màn tài xế có `ten_phu_xe`.
- Frontend: menu Danh mục → Phụ xe (`PhuXeDanhSach.tsx`), khối Phụ xe trong chi tiết chuyến (`PhuXeChuyen.tsx`), ô lương phụ xe ở form tuyến, lương phụ xe tay ở Quyết toán, dòng phụ xe ở màn tài xế.
- Seed demo: 6 phụ xe ở TP.HCM, lương phụ xe tuyến 300.000; chuyến gán phụ xe khả dụng đầu tiên trước khi chốt; đêm đưa phụ xe về TP.HCM như xe, tài xế. Dũng (TP.HCM), Lộc (Cần Thơ) của kịch bản nằm trong dữ liệu test.
- Test cũ viết lại (luật mới BR-103): C01 của `lap_c01` gán phụ xe Dũng như K2; fixture `kb` UC-13 có phụ xe Dũng, Lộc; e2e gán phụ xe trước khi ghép; UC-07 thêm CFG-15; UC-24 thêm `luong_phu_xe: 0`.
- Test: `tests/unit/test_d5_phu_xe.py` (14), `tests/api/test_d5_phu_xe.py` (22), `tests/api/test_d5_quyet_toan.py` (2).
- Lệnh: `cd backend && .venv/Scripts/python -m pytest tests/unit/test_d5_phu_xe.py tests/api/test_d5_phu_xe.py tests/api/test_d5_quyet_toan.py`
- Tài liệu đã sửa cùng nhánh: `api.md`, `so-do.md` (ERD), `use-cases.md` (UC-43), `test-evidence/D5/du-lieu.md`.

## Truy vết và kết quả

| AC | Loại | Test / Bằng chứng | Kết quả | Ngày |
|---|---|---|---|---|
| D5-AC1 | API | `test_d5_phu_xe.py::test_d5_ac1_them_sua_ngung`, `_trung_sdt_cccd_ma`, `_ngung_khi_con_chuyen`, `_phan_quyen` | Đạt | 07/12/2026 |
| D5-AC2 | Logic | `test_d5_phu_xe.py::test_d5_ac2_chi_quan_ly_nhap_luong`, `_lai_du_kien_tru_luong_phu_xe` (3.337.000 / 3.637.000) | Đạt | 07/12/2026 |
| D5-AC3 | API | `test_d5_phu_xe.py::test_d5_ac3_khong_o_kho_dau`, `_chua_du_2_gio_va_goi_y` (12:29 ✖ / 12:30 ✔), `_dot_qua_14_gio`, `_ngung_khong_hien_va_khong_gan` | Đạt | 07/12/2026 |
| D5-AC4 | API | `test_d5_phu_xe.py::test_d5_ac4_nghi_san_sang_ho`, `test_d5_ac3_chua_du_2_gio_va_goi_y` (★); `tests/unit/test_d5_phu_xe.py::test_d5_ac4_dang_nghi` (biên 24 giờ) | Đạt | 07/12/2026 |
| D5-AC5 | API | `test_d5_phu_xe.py::test_d5_ac5_khong_gan_khi_dang_chay`, `_doi_bo_khi_da_chot`, `_phu_xe_roi_giua_duong` | Đạt | 07/12/2026 |
| D5-AC6 | Logic + API | `tests/unit/test_d5_phu_xe.py::test_d5_ac6_*` (240 ✔ / 241 ✖); `test_d5_phu_xe.py::test_d5_ac6_chot_tren_moc_can_phu_xe`, `_chuyen_gan_chot_duoc_ghi_ai_chot`, `_chot_kiem_lai_phu_xe`, `_ac7_phan_quyen` | Đạt | 07/12/2026 |
| D5-AC7 | Logic + API | `tests/unit/test_d5_phu_xe.py::test_d5_ac7_goi_y_tren_10_don` (11 / 10); `test_d5_ac6_chuyen_gan_chot_duoc_ghi_ai_chot` (1 đơn không gợi ý) | Đạt | 07/12/2026 |
| D5-AC8 | API | `test_d5_quyet_toan.py::test_d5_ac8_quyet_toan_tru_luong_phu_xe` (lãi 290.000, báo cáo tháng), `_phu_xe_roi_giua_duong_nhap_tay` (422 `BR-107`, 440.000, nhật ký) | Đạt | 07/12/2026 |
| D5-AC9 | UI | `test-evidence/D5/du-lieu.md` ca a–l; `test_d5_phu_xe.py::test_d5_ac9_tai_xe_thay_ten_phu_xe` (API màn tài xế) | Đạt: Tài thử 12 ca a–l (ảnh 01–15); bản sửa review #137 (khối phụ xe nút không giãn, rời chuyến chỉ ở kho trên lộ trình, form hai cột) thử lại ảnh `kiem-lai-01…04` | 08/12/2026 |
