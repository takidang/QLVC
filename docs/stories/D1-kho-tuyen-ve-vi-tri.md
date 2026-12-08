# D1: Kho, tuyến về, vị trí xe và người (đợt 1, phần Kiệt, nghiệp vụ 0.6)

- **Trạng thái:** Hoàn thành 06/12/2026 – 14/14 AC đạt (PR #128 gộp `dev`; Tài review, thử AC14) · duyệt 05/12/2026, Kiệt: "duyệt" – 14 AC, 8 quyết định như đề xuất. Bảng "Migration chung" báo Tài kiểm phần cột của Tài
- **Tác nhân:** Quản lý, Điều phối (danh mục, lập chuyến, chỉnh vị trí); Tài xế (bắt đầu, kết thúc chuyến điều xe)
- **Đặc tả:** `docs/nghiep-vu.md` 0.6: mục 1 (A9, A11), 2 (Kho, Bãi, Tuyến về, Giờ khởi hành, Kho cuối chuyến, Nơi giữ hàng), 2.1 (Được chạy tiếp từ, Khoảng chiếm, Định mức của chuyến), 3 (CFG-05, 27), 4 nhóm I (BR-74…78), BR-16, 17, 22, 23, 26, 60, 64, 68, 71; 12 kịch bản K6, K9 (định mức), K10 (sự cố); 13.4 chia việc
- **Quy tắc nghiệp vụ liên quan:** BR-74, 75, 76, 77, 78; sửa BR-16, 17, 22, 23, 26 (khung giờ, giờ rời bãi), 60, 64, 68, 71
- **Người làm:** Kiệt. Tài làm song song lịch trình, tải theo đoạn, đơn kho → kho (story riêng của Tài)

## Mô tả ngắn
Nút trên tuyến trở thành **kho** có địa chỉ; có một **bãi**; tuyến có **tuyến về**. Mỗi xe và mỗi tài xế có **vị trí** suy ra từ các chuyến, nên chuyến sau phải bắt đầu đúng kho xe và người đang đứng; xong chuyến **xe cách 30 phút, người cách 2 giờ** mới chạy tiếp. Xe đi tới kho hoặc bãi khác luôn bằng một chuyến (kể cả **chuyến điều xe** rỗng), không "nhảy" vị trí. Story này cũng làm **migration chung của cả đợt 1**, gồm cột cho phần của Tài.

## Quyết định (Kiệt duyệt 05/12/2026)
1. **Một migration cho cả đợt 1** (13.4). Chỉ **thêm** cột, bảng; không xóa cột cũ (Tài xóa sau bằng migration riêng).
2. **Bãi** là một bảng `bai` đúng như thuật ngữ ở `nghiep-vu.md` mục 2: tên, kho gắn (TP.HCM), phút và km tới kho đó. Hiện chỉ có một bãi (A11). Không thêm tham số cấu hình.
3. **Vị trí không lưu cứng**, tính lại mỗi lần từ: chuyến gần nhất (khác `HUY`) có giờ bắt đầu trước thời điểm xét → kho cuối, hoặc nơi dừng nếu kết thúc do sự cố; sau đó có lần chỉnh tay thì lấy lần chỉnh tay; chưa có gì thì **kho gốc** của xe, tài xế (hoặc bãi nếu kho gốc để trống và có bãi).
4. **Kho đầu, kho cuối lưu vào chuyến.** Kho đầu = vị trí xe lúc khởi hành (không bắt buộc là kho đầu tuyến). Kho cuối theo mục 2 "Kho cuối chuyến": **mặc định kho giao xa nhất** của các đơn hiệu lực; lúc chốt Điều phối **chọn được kho xa hơn** trên tuyến; chuyến 0 đơn **bắt buộc chọn** (BR-23). Dữ liệu cũ: migration điền kho đầu, kho cuối = nút đầu, cuối của tuyến.
5. **Chuyến điều xe** (`loai = DIEU_XE`) không có tuyến, không có đơn: nhập nơi đến (kho hoặc bãi), phút, km, lý do; đi qua cùng vòng đời `LAP → DA_CHOT → DANG_CHAY → HOAN_THANH → DA_QUYET_TOAN` để có km, chi phí, quyết toán như chuyến thường. `tuyen_id` vì vậy cho phép trống, có ràng buộc: `TUYEN` thì bắt buộc có tuyến.
6. **Cờ `DUT_CHUOI` không lưu**, tính khi đọc chuyến (BR-78).
7. **Định mức của chuyến theo đoạn chạy** (mục 2.1) làm ở story này vì cần kho đầu, kho cuối, bãi.
8. **Kho** theo mục 2: tên, khu vực (dùng cột `tinh` sẵn có), địa chỉ, tọa độ, dùng/ngừng; **mỗi khu vực một kho đang dùng**: thêm hoặc mở lại kho trùng khu vực với kho đang dùng → 409. Kiểm ở API, không đặt ràng buộc CSDL để migration không vỡ với dữ liệu cũ.

## Migration chung (Tài kiểm danh sách cột phần của Tài)

| Bảng | Thêm | Dùng cho |
|---|---|---|
| `nut` | `dia_chi` (300, trống được), `trang_thai` (`HOAT_DONG`/`NGUNG`); dữ liệu cũ `loai` → `KHO` | Kiệt: kho |
| `bai` (bảng mới) | `ten`, `nut_id` (kho gắn), `phut_den_kho`, `km_den_kho`; nạp một dòng gắn kho TP.HCM nếu có | Kiệt: bãi (A11) |
| `tuyen` | `tuyen_ve_id` (FK `tuyen`, trống được, hai chiều trỏ nhau) | Kiệt: tuyến về |
| `xe`, `tai_xe` | `kho_goc_id` (FK `nut`, trống được; trống = ở bãi) | Kiệt: vị trí ban đầu |
| `chuyen` | `loai` (`TUYEN`/`DIEU_XE`, mặc định `TUYEN`), `nut_dau_id`, `nut_cuoi_id`, `tu_bai` (bool), `den_bai` (bool, chuyến điều xe), `phut_du_kien`, `km_du_kien` (chuyến điều xe), `nut_dung_id` (sự cố), `hoan_thanh_du_kien`; `tuyen_id` thành trống được + ràng buộc theo `loai` | Kiệt: BR-74…77, 68, kho cuối (BR-23) |
| `dieu_chinh_vi_tri` (bảng mới) | `doi_tuong` (`XE`/`TAI_XE`), `doi_tuong_id`, `nut_id` (trống = bãi), `ly_do`, `nguoi_id`, `luc` (giờ máy chủ) | Kiệt: BR-77 |
| `don_hang` | `kho_nhan_hang_luc`, `nguoi_nhan_tai_kho` (BR-112); `chieu_tra` (bool, BR-90); `xe_giu_id` (FK `xe`, hàng trên xe sự cố, BR-68, 69) | Tài và việc chung |
| `bang_gia` | `kho_lay_id`, `kho_giao_id` (FK `nut`, trống được) | Tài: cước cặp kho (BR-48) |
| `cau_hinh` | Nạp `CFG-05` = 120, `CFG-27` = 30, `CFG-33` = 30, `CFG-34` = 120 | Kiệt |

`kho_gui`, `kho_nhan` của đơn **dùng lại** `nut_lay_id`, `nut_giao_id` (đã có). Cột cho phụ xe, giờ làm việc: migration đợt 2 của Kiệt.

## Tiêu chí chấp nhận

| Mã | Tiêu chí (kiểm được) | Loại | Quy tắc |
|---|---|---|---|
| D1-AC1 | Migration: `alembic upgrade head` trên CSDL có dữ liệu 0.5 chạy được; nút cũ thành `KHO`; chuyến cũ có kho đầu, kho cuối = nút đầu, cuối tuyến; `alembic downgrade -1` rồi `upgrade` lại được; `alembic check` không lệch models; toàn bộ test cũ vẫn chạy | Dữ liệu | — |
| D1-AC2 | Kho: thêm, sửa có địa chỉ, khu vực; thêm hoặc mở lại kho trùng khu vực với kho đang dùng → 409. Ngừng kho hoặc tuyến khi còn **đơn chưa xong** (khác `DA_GIAO`, `TRA_HANG`, `HUY`) có kho gửi, kho nhận hoặc nơi giữ là kho đó, hoặc còn **chuyến chưa chạy xong** (`LAP`, `DA_CHOT`, `DANG_CHAY`) đi qua → 422 `BR-60`; không còn thì → 200 | API | BR-60 |
| D1-AC3 | Tuyến về (hàm thuần): từ T01 (0/0, 60/50, 120/75, 210/135, 270/170) sinh T01-V đúng mục 12 (Cần Thơ 0/0, Vĩnh Long 60/35, Tiền Giang 150/95, Long An 210/120, TP.HCM 270/170); điểm nghỉ giữ theo kho; tuyến 1 kho → lỗi; kết quả vẫn qua kiểm cấu trúc, BR-66, BR-20 | Logic | — |
| D1-AC4 | `POST /api/tuyen/{id}/tuyen-ve` (mã, tên, định mức nhập riêng; bỏ trống thì chép từ tuyến đi) → 201, hai tuyến trỏ nhau; gọi lần hai → 409; mã trùng → 409; Kế toán, Tài xế → 403 | API | BR-57 |
| D1-AC5 | Vị trí (hàm thuần): chưa có chuyến → kho gốc (trống thì bãi); sau chuyến → kho cuối; chuyến `HUY` bỏ qua; kết thúc do sự cố → nơi dừng; chỉnh tay sau chuyến cuối → nơi chỉnh; chuyến đang chạy → "đang trên đường"; xét đúng thời điểm (chuyến bắt đầu sau thời điểm xét không tính) | Logic | BR-74, 75, 77 |
| D1-AC6 | BR-74, 75 khi lập chuyến và đổi xe/người: kho đầu khác vị trí xe → 422 `BR-74`; khác vị trí tài xế → 422 `BR-75`; kiểm **cả phía sau**: chèn chuyến vào trước một chuyến có sẵn mà kho cuối khác kho đầu chuyến sau → 422; xe ở bãi: kho đầu phải là kho gắn bãi, `tu_bai` = true, xe bị chiếm từ giờ rời bãi; danh sách xe, tài xế khả dụng hiện lý do "đang ở …" | API | BR-74, 75 |
| D1-AC7 | BR-76 (K6, chỉ xét xe và tài xế; phụ xe ở đợt 2): X1 xong 12:00 ở Cần Thơ. T01-V với An: 13:59 ✖ `BR-17`, 14:00 ✔. Đổi tài xế sang Hòa (ở Cần Thơ, rảnh): X1 12:29 ✖ `BR-16`, 12:30 ✔. Khoảng chiếm nửa mở. Lúc bắt đầu dùng giờ hoàn thành **thật**: C01 xong 12:30 thì T01-V của An bắt đầu 14:00 ✖, 14:30 ✔ | Logic | BR-16, 17, 64, 76 |
| D1-AC8 | Chuyến điều xe: từ vị trí hiện tại tới kho khác hoặc bãi, nhập phút, km, lý do → lập được, chốt, tài xế bắt đầu và kết thúc (km + ảnh) như chuyến thường; ghép đơn vào chuyến điều xe → 422; sau khi xong vị trí xe, tài xế = nơi đến; phút ≤ 0 hoặc km < 0 → 400 | API | BR-77 |
| D1-AC9 | Chỉnh vị trí tay: Điều phối, Quản lý ghi nơi mới + lý do (bắt buộc) → lưu lịch sử người, giờ máy chủ, nơi cũ, nơi mới; khi xe hoặc người đang có chuyến `DANG_CHAY` → 422; Tài xế, Kế toán → 403 | API | BR-77 |
| D1-AC10 | Đứt chuỗi: hủy chuyến trước, kết thúc do sự cố, chỉnh vị trí làm chuyến sau không khớp → thao tác **vẫn được**, chuyến sau có cờ `DUT_CHUOI` trong danh sách và chi tiết; chốt hoặc bắt đầu chuyến có cờ → 422 `BR-78`; đổi xe/người cho khớp → cờ mất | API | BR-78 |
| D1-AC11 | Kết thúc do sự cố bắt buộc chọn nơi dừng (kho) → vị trí xe, tài xế = nơi đó; đơn đã lấy có nơi giữ "trên xe X"; lập chuyến `TUYEN` cho xe còn hàng "trên xe" → 422; chuyến điều xe về kho → được | API | BR-68, 69 |
| D1-AC12 | BR-26: bắt đầu trong [dự kiến − 30′, dự kiến + 120′] được; ngoài khung cần Điều phối xác nhận (lý do); đi từ bãi tính theo giờ rời bãi (K6: khởi hành 06:00, bãi 30′: 04:59 cần xác nhận, 05:00 ✔, 07:30 ✔, 07:31 cần xác nhận) | API | BR-26 |
| D1-AC13 | Kho cuối và định mức lúc chốt: kho cuối mặc định = kho giao xa nhất (C01 có đơn giao Tiền Giang và Cần Thơ → Cần Thơ; chỉ có đơn giao Tiền Giang → Tiền Giang); chọn kho xa hơn trên tuyến → được; chọn kho gần hơn kho giao xa nhất → 422; chuyến 0 đơn không chọn kho cuối → 422 `BR-23`. Định mức (K9): T01 kết thúc ở Tiền Giang → dầu 243.000, cầu đường 89.000, bốc xếp 250.000; 0 đơn → bốc xếp 0; đi từ bãi 10 km chạy hết → dầu 583.000, cầu đường 212.000; tạm ứng 582.000 ✔, 582.001 ✖ `BR-53` | Logic | BR-23, 53, 71 |
| D1-AC14 | Giao diện: trang Kho (địa chỉ, ngừng); trang Tuyến có nút "Tạo tuyến về"; Lập chuyến hiện vị trí xe, tài xế và lý do bị loại; chuyến có cờ `DUT_CHUOI` hiện cờ; hộp thoại chỉnh vị trí; lập chuyến điều xe. Ảnh `docs/test-evidence/D1/`, Tài xác nhận | UI | NFR-USA-02 |

## Rủi ro đã biết
- BR-74 làm nhiều test cũ đỏ: fixture lập nhiều chuyến cho cùng một xe từ TP.HCM mà không có chuyến về. Sửa fixture (kho gốc, chuyến về hoặc chỉnh vị trí), **không** nới quy tắc.
- Dữ liệu demo `qlvc_demo3` không dùng tiếp; `seed/demo.py` viết lại ở story dữ liệu demo sau đợt 1.

## Ghi chú triển khai
- File đã đổi:
  - Migration `backend/alembic/versions/2026_12_05_1500-e6c62089bf9e_d1_kho_tuyen_ve_vi_tri.py`; models `danh_muc.py` (`Nut.dia_chi`, `trang_thai`; bảng `bai`; `Tuyen.tuyen_ve_id`; `kho_goc_id` của xe, tài xế; `BangGia.kho_lay_id`, `kho_giao_id`), `van_hanh.py` (cột chuyến 0.6, cột đơn cho Tài, bảng `dieu_chinh_vi_tri`).
  - Quy tắc thuần: `app/domain/vi_tri.py` (vị trí, kho cuối, định mức theo đoạn), `app/domain/tuyen.py` (`dao_tuyen`).
  - Chuyến: `app/modules/chuyen/vi_tri.py` (vị trí từ CSDL, kiểm nối chuyến hai phía), `vi_tri_router.py` (`/api/vi-tri`), `service.py` (khoảng chiếm riêng xe/người, kho đầu theo vị trí, kho cuối và định mức lúc chốt, chuyến điều xe, `cho-bat-dau`, cờ `DUT_CHUOI`), `theo_doi.py` (nơi dừng, hàng trên xe), `toi/service.py` (khung giờ bắt đầu, kiểm lúc bắt đầu theo giờ thật).
  - Danh mục: `nut/router.py`, `tuyen/{router,schemas,service}.py`, `xe/`, `tai_xe/` (kho gốc). Khác: `goi_y/service.py` (thời gian chuyến cho mô hình trễ = hoàn thành − khởi hành), `bao_cao`, `quyet_toan` (chịu chuyến không tuyến), `seed/demo.py`, `docs/api.md`.
  - Giao diện: chọn nơi dừng khi kết thúc do sự cố, chọn kho cuối khi chốt, nhãn cờ "Đứt chuỗi"; trang Kho (`NutDanhSach.tsx`: địa chỉ, trạng thái, Ngừng/Mở lại; menu "Nút" đổi thành "Kho"); nút "Tạo tuyến về" (`TuyenDanhSach.tsx`); ô chọn xe, tài xế khi lập chuyến hiện nơi đứng và lý do BR-74, 75 (máy chủ trả thêm `vi_tri`, xét nơi đứng ngay trong danh sách khả dụng); hộp thoại Điều xe và Chỉnh vị trí ở màn Chuyến (`DieuXeViTri.tsx`, `api/viTri.ts`).
  - Tài liệu: `so-do.md` (ERD: bãi, chỉnh vị trí, cột kho của chuyến, xe, tài xế, đơn, bảng giá), `use-cases.md` (UC-05 có kho, UC-11 nơi đứng, thêm UC-47).
- Test đã viết: `tests/unit/test_d1_vi_tri.py` (16 ca), `tests/api/test_d1_kho_vi_tri.py` (27 ca, thêm 403 cho sửa/ngừng kho, điều xe, dỡ hàng, chờ bắt đầu; ô chọn có nơi đứng; tạm ứng theo định mức đoạn TC6-BR53-01; điều xe từ bãi). Test cũ chỉnh theo 0.6: kho gốc trong kịch bản (`tests/conftest.py::dat_kho_goc`), CFG-05 120′, tuyến về T01-V trong kịch bản UC-13, khung giờ bắt đầu UC-18, nơi dừng khi kết thúc do sự cố (UC-22, 32), giờ chồng lịch (UC-27, 32), mô hình trễ (UC-30).
- Lệnh chạy test: `cd backend; .venv\Scripts\python -m pytest`
- Lệch đặc tả và cách xử lý:
  - "Chuyến chưa chạy" ở BR-60 hiểu là gồm cả chuyến đang chạy.
  - Chuyến điều xe lập xong ở `DA_CHOT` luôn (không có đơn để ghép; lịch sử ghi đủ `LAP → DA_CHOT`), định mức và lương 0; ghép đơn vào chuyến điều xe → 409 `BR-09` (AC8 ghi 422).
  - Tài xế đứng ở kho gắn bãi được nhận xe ở bãi.
  - Dữ liệu demo: mỗi sáng xe, tài xế về TP.HCM bằng chỉnh vị trí có lý do (cách tạm); story dữ liệu demo sau đợt 1 thay bằng chuyến về thật.

## Truy vết và kết quả

| AC | Loại | Test / Bằng chứng | Kết quả | Ngày |
|---|---|---|---|---|
| D1-AC1 | Dữ liệu | Chạy trên bản sao `qlvc_demo3` (28 chuyến cũ điền kho đầu/cuối, có bãi TP.HCM), `downgrade -1` rồi `upgrade`, `alembic check` không lệch; test dựng CSDL bằng migration | Đạt | 05/12/2026 |
| D1-AC2 | API | `test_d1_ac2_kho_dia_chi_va_moi_khu_vuc_mot_kho`, `test_d1_ac2_ngung_kho_tuyen_con_viec_bi_chan` | Đạt | 05/12/2026 |
| D1-AC3 | Logic | `tests/unit/test_d1_vi_tri.py::test_d1_ac3_*` (3 ca) | Đạt | 05/12/2026 |
| D1-AC4 | API | `test_d1_ac4_tao_tuyen_ve`, `test_d1_ac4_phan_quyen` (2 vai trò) | Đạt | 05/12/2026 |
| D1-AC5 | Logic | `tests/unit/test_d1_vi_tri.py::test_d1_ac5_*` (7 ca) | Đạt | 05/12/2026 |
| D1-AC6 | API | `test_d1_ac6_xe_khong_o_kho_dau_bi_chan`, `test_d1_ac6_kiem_ca_chuyen_ke_tiep`, `test_d1_ac6_xe_o_bai_di_tu_bai` | Đạt | 05/12/2026 |
| D1-AC7 | Logic | `test_d1_ac7_nguoi_cach_2_gio_xe_cach_30_phut`, `test_d1_ac7_doi_nguoi_thi_xe_chi_cho_30_phut`, `test_d1_ac7_luc_bat_dau_dung_gio_hoan_thanh_that` (số theo kịch bản chạy rỗng: hoàn thành 10:30); review #128: chuyến trước kết thúc do sự cố vẫn phải cách đủ (BR-76 không ngoại lệ) – `test_d1_ac7_ket_thuc_do_su_co_van_cach_2_gio`, `test_d1_ac7_luc_bat_dau_dung_gio_hoan_thanh_that[True]` | Đạt | 06/12/2026 |
| D1-AC8 | API | `test_d1_ac8_chuyen_dieu_xe`, `test_d1_ac8_du_lieu_sai` (3 ca), `test_d1_ac8_dieu_xe_tu_bai_tai_xe_o_kho_gan_bai` | Đạt (ghép → 409, xem lệch đặc tả) | 05/12/2026 |
| D1-AC9 | API | `test_d1_ac9_chinh_vi_tri`, `test_d1_ac9_phan_quyen` (2 vai trò) | Đạt | 05/12/2026 |
| D1-AC10 | API | `test_d1_ac10_huy_chuyen_truoc_thi_chuyen_sau_dut_chuoi` | Đạt | 05/12/2026 |
| D1-AC11 | API | `test_d1_ac11_su_co_chon_noi_dung_hang_tren_xe`; review #128: dỡ ở kho ngoài tuyến, mở lại chuyến (Điều phối, tài xế) không lỗi 500 – `test_d1_ac11_do_hang_o_kho_ngoai_tuyen_van_mo_duoc_chuyen` | Đạt | 06/12/2026 |
| D1-AC12 | API | `test_d1_ac12_khung_gio_bat_dau`, UC-18 `test_uc18_ac2_*` | Đạt | 05/12/2026 |
| D1-AC13 | Logic | `tests/unit/test_d1_vi_tri.py::test_d1_ac13_*` (6 ca, số K9), `test_d1_ac13_kho_cuoi_luc_chot` | Đạt | 05/12/2026 |
| D1-AC14 | UI | Tài thử lúc review #128: 14 ảnh và dữ liệu thử ở `docs/test-evidence/D1/` (`du-lieu.md`, 9 bước đều đạt); máy chủ có `test_d1_ac14_kha_dung_hien_vi_tri_va_ly_do`, `test_d1_phan_quyen_api_moi` | Đạt | 06/12/2026 |
