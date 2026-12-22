# D3: Tới/rời kho, quét theo kho, tải hiện tại, thêm đơn khi xe ở kho (đợt 2, nghiệp vụ 0.6)

- **Trạng thái:** Hoàn thành – 07/12/2026, 16/16 AC đạt. PR A #131 (AC1–AC9) gộp `dev` 06/12, PR B #133 (AC10–AC16) gộp `dev` 07/12; Tài review hai lần, thử tay AC16 (8 ca)
- **Tác nhân:** Tài xế (tới kho, rời kho, quét), Điều phối (xem tải, thêm đơn, "Không thêm", gỡ đơn thêm), Quản lý (như Điều phối)
- **Đặc tả:** `docs/nghiep-vu.md` 0.6: mục 3 (CFG-09, 12, 26), 4 Nhóm I: BR-38, 39, 73, 79…82, 97…99, 112 (phần quét lấy); kịch bản K4, K5
- **Ca test:** `docs/ca-test-br-0.6.md`, 18 ca cột Story = D3 (TC6-BR112-02, BR38-01, BR39-01, BR97-01, BR98-01, 02, BR73-01, BR79-01, 02, BR80-01, 02, BR81-01, BR82-01, BR99-01, 02, 03)
- **Quy tắc nghiệp vụ liên quan:** BR-38, 39 (sửa), 73 (sửa), 79, 80, 81, 82, 97, 98, 99, 112 (phần quét lấy)
- **Người làm:** Kiệt (phần 13.4 ghi cho Tài, Kiệt nhận; Tài review PR)
- **Nhánh:** `kiet/d3-toi-roi-kho`, tách từ `dev` sau khi D1 (#128), D2 (#129) đã gộp

## Mô tả ngắn
Xe tới kho thì tài xế bấm **"Đã tới kho"**, xong việc bấm **"Rời kho"** (giờ máy chủ, GPS). Ở kho chỉ quét được đơn của kho đó, **giao trước nhận sau**; quét lấy phải có ảnh và đúng số kiện; đơn chưa ghi "kho đã nhận hàng" thì phải chọn lý do. Tải trên xe trừ ngay khi giao, hiện 3 số. Trễ tính từ lúc tới kho. Khi xe đang đứng ở kho, Điều phối được **thêm đơn** còn chỗ, theo gợi ý, có giới hạn chờ 10′.

## Quyết định đề xuất (Kiệt duyệt)
1. **Chia 2 PR** (cùng story, tránh PR quá lớn, hợp limit): **PR A** = AC1–AC9 (tới/rời kho, quét, tải, trễ); **PR B** = AC10–AC16 (thêm đơn). PR B tách từ PR A.
2. **Bảng mới `diem_dung`** (migration, `models/`): `chuyen_id`, `nut_id`, `thu_tu`, `gio_du_kien`, `toi_luc`, `roi_luc`, GPS tới/rời, `tre_phut`, `khong_them_luc` (Điều phối bấm "Không thêm"). ~~`ly_do_roi`~~ bỏ theo quyết định 10. Một dòng một kho trong lộ trình, tạo lúc bắt đầu chuyến. Kiệt tự báo Tài trước khi sửa `models/`.
3. **API tài xế** (`/api/toi`): `POST /chuyen/{id}/toi-kho` (`nut_id`, `lat`, `lng`), `POST /chuyen/{id}/roi-kho` (`lat`, `lng`). Tới kho phải theo thứ tự lộ trình; chưa rời kho trước thì không tới kho sau (409).
4. **Quét** (`POST /api/toi/quet`) thêm trường `so_kien`; điều kiện chung: đã "Đã tới kho" ở kho của đơn và chưa rời (BR-38, BR-98), sai → 422 `BR-38`.
5. **BR-112 lý do quét lấy:** thêm nhóm lý do `ap_dung = LAY_KHO` (seed: "Kho quên ghi", "Khách gửi sát giờ chạy", "Khác"); đơn chưa có `kho_nhan_hang_luc` mà không gửi lý do → 422 `BR-112`. Có lý do → lấy được, ghi lý do vào lịch sử.
6. **Tải hiện tại BR-97** trả trong chi tiết chuyến (tài xế và Điều phối): `tren_xe` (đơn `DA_LAY`), `giu_cho` (đơn `DA_GHEP` chưa lấy, còn phía trước), `con_nhan` = tải xe − trên xe − giữ chỗ (kg và m³), `cap_nhat_luc`.
7. **BR-73:** trễ = `toi_luc` − giờ tới dự kiến của kho; > `CFG-09` (15′) thì cờ `TRE` trên điểm dừng và chuyến; lịch trình các kho sau tính lại từ giờ tới thật. Chuyến có điểm dừng chỉ tính trễ theo kho (cờ, số "Trễ X′" ở bảng chuyến và bảng cảnh báo); giờ quét không tính. Chuyến chạy trước khi nâng CSDL chưa có điểm dừng: tạo lúc bấm "Đã tới kho" lần đầu (sửa theo review #131).
8. **Thêm đơn** (Điều phối, Quản lý): `GET /api/chuyen/{id}/goi-y-them` (đơn hợp BR-79/81 kèm cước thêm, phút trễ, đơn có thể trễ hạn; sắp: sát hạn → không thêm điểm dừng → cước cao; trống < `CFG-26` thì ghi "không nên ghé"); `POST /api/chuyen/{id}/them-don` (`don_id`, `ly_do` bắt buộc khi có cảnh báo trễ); `POST /api/chuyen/{id}/khong-them`. Khóa dòng chuyến (`SELECT … FOR UPDATE`) để hai người thêm cùng lúc không vượt tải (BR-99).
9. **Không làm:** thêm đơn khi xe đang giữa hai kho (hướng phát triển, 13.4); trung chuyển; dời giờ kho sau theo giờ rời kho thật khi xe đứng ở kho lâu (BR-73 chỉ tính trễ từ giờ tới; Tài góp ý review #131, ghi hướng phát triển ở 13.4).
10. **(06/12, Kiệt chọn "Báo từng đơn")** Rời kho khi còn đơn chưa quét: **không** nhập một lý do chung rồi rời, vì rời xong đơn đó không quét được nữa (BR-38) mà kết thúc chuyến lại bắt mọi đơn có kết quả (BR-28) → chuyến kẹt. Thay bằng: chặn rời (422 `BR-98`, nêu mã đơn) tới khi mọi đơn của kho đã quét hoặc đã báo "không lấy / giao được" kèm lý do (luồng UC-19, 20 có sẵn). Khớp chữ BR-98 "chưa quét và chưa báo lý do". AC7 sửa theo.
11. **Quét lấy lưu ảnh** (BR-39 0.6) thay UC-19 quyết định 7 (`LAY` gửi kèm ảnh thì bỏ qua).
12. **Giao diện tài xế đi cùng PR A** (một phần AC16): không có thì sau khi gộp PR A màn tài xế không quét được (quét cần "Đã tới kho", ảnh, số kiện).
13. **Test cũ UC-19, 20** kiểm luồng quét, không kiểm kho: fixture tắt bước kiểm kho (`_o_kho`) và cho đơn đã ghi kho nhận hàng; luật kho có test riêng ở `test_d3_toi_roi_kho.py`, E2E chạy đủ tới / rời kho thật.
14. **(06/12, PR B, Kiệt đồng ý) Giờ sau khi thêm / gỡ / bỏ kho:** lịch trình tính lại từ giờ khởi hành dự kiến với đơn hiện có; kho chưa tới cập nhật `gio_du_kien` theo lịch mới (phần lùi do Điều phối chủ động thêm đơn không tính là trễ; K4: thêm Đ9 thì Cần Thơ 11:40, tới 11:40 không cờ). Kho đã tới giữ nguyên.
15. **(06/12) Chờ Điều phối 10′ (BR-80) chỉ ở kho có đơn giao**, tính từ lúc xử lý xong đơn giao cuối ở kho; kho chỉ có việc nhận không bắt chờ.
16. **(06/12) Bỏ kho (BR-99) chỉ cho kho mà việc còn lại toàn là nhận đơn thêm khi đang chạy**; đơn ghép từ lúc lập vẫn bắt tới đúng thứ tự (409). Màn tài xế có nút "Không ghé kho X" (hỏi lại). Đơn thêm nhận ra qua lịch sử trạng thái `→ DA_GHEP` có lý do bắt đầu "Thêm khi xe đang chạy". Gỡ khi đang chạy cũng chỉ cho đơn thêm.
17. **(06/12) Kho lấy ở phía trước mà kho đó có đơn giao: thêm được ngay** (tải tính theo đoạn); BR-80 chỉ chặn khi kho lấy là kho xe đang đứng và còn đơn giao chưa xử lý. Không kiểm lại giấy tờ, trùng lịch theo giờ kết thúc mới khi đang chạy (chuyến đã chạy, chỉ cập nhật kết thúc dự kiến).

## Tiêu chí chấp nhận

| Mã | Tiêu chí (kiểm được) | Loại | Quy tắc |
|---|---|---|---|
| D3-AC1 | Migration bảng `diem_dung` + nhóm lý do `LAY_KHO`: `upgrade`, `downgrade -1`, `upgrade` chạy được; `alembic check` không lệch. Bắt đầu chuyến tạo đủ điểm dừng theo lộ trình | Dữ liệu | — |
| D3-AC2 | Tới/rời kho ghi giờ máy chủ + GPS (gửi giờ → 400); tới sai thứ tự hoặc chưa rời kho trước → 409; tài xế khác chuyến → 403/404; Điều phối gọi → 403 | API | BR-98 |
| D3-AC3 | Quét đơn của kho khác hoặc chưa bấm "Đã tới kho" → 422 `BR-38` (TC6-BR38-01) | API | BR-38 |
| D3-AC4 | Giao trước nhận: ở kho còn đơn giao chưa xử lý mà quét lấy → 422 (TC6-BR98-02); xử lý xong giao (giao hoặc thất bại) → lấy được | API | BR-98 |
| D3-AC5 | Quét lấy: 0 ảnh → 422; số kiện khác đơn (Đ1 2 kiện, gửi 1) → 422 `BR-39`; đúng số kiện + 1 ảnh → `DA_LAY`; "không lấy được" + lý do → `THAT_BAI` (TC6-BR39-01). Biên: số kiện = số kiện đơn ✔, ±1 ✖ | API | BR-39 |
| D3-AC6 | Đơn chưa ghi kho đã nhận hàng: quét lấy không lý do → 422 `BR-112`; lý do `LAY_KHO` → 200; lý do sai nhóm → 422; đơn đã ghi → không cần lý do (TC6-BR112-02) | API | BR-112 |
| D3-AC7 | Rời kho còn đơn lấy/giao của kho này chưa quét và chưa báo không lấy / giao được → 422 `BR-98`, nêu mã đơn; quét hoặc báo (lý do, ảnh) xong → rời được (TC6-BR98-01; sửa 06/12 theo quyết định 10) | API | BR-98 |
| D3-AC8 | Tải hiện tại: giao Đ4 ở Tiền Giang xong thì trên xe trừ ngay (TC6-BR97-01, trên xe 1.800); trả đủ 3 số kg + m³ và `cap_nhat_luc` | Logic + API | BR-97 |
| D3-AC9 | Trễ: giờ tới dự kiến TG 08:45, tới 09:00 → không cờ (biên 15′); 09:01 → cờ `TRE`; giờ các kho sau lùi theo (TC6-BR73-01) | Logic + API | BR-73 |
| D3-AC10 | Điều kiện thêm (BR-79): trống 1.100, đơn 1.101 → 422, 1.100 → ✔ (TC6-BR79-01); kho nhận không có trong lộ trình (Hà Tiên) → 422; kho lấy đã qua (Long An) → 422; đơn không `CHO_GHEP` → 422 (TC6-BR79-02). Kiểm chỗ trên **mọi đoạn** đơn đi qua | Logic + API | BR-79 |
| D3-AC11 | Kho có hàng giao (K4): trước khi xử lý xong giao Đ4 → gợi ý chỉ xem, thêm → 422 `BR-80`; giao xong thêm Đ9 900 kg ✔, tải rời 3.900, TG dừng 25′, rời 09:10, tới CT 11:40 (TC6-BR80-01) | Logic + API | BR-80 |
| D3-AC12 | Chờ Điều phối (K5): giao xong 09:05, có đơn phù hợp, không phản hồi → rời 09:14 → 422, 09:15 → ✔ (biên `CFG-12`); bấm "Không thêm" 09:08 → rời 09:08 ✔; không có đơn phù hợp → rời ngay; đã thêm đơn lấy ở kho này → phải quét lấy xong mới rời (TC6-BR80-02) | API | BR-80 |
| D3-AC13 | Kho phía trước chưa có trong lộ trình: chỉ thêm khi xe còn đứng ở kho trước, dùng chỗ trống hiện tại: rời kho 1 với 4.500/5.000, lộ trình 1→3→4, đơn 2→4 500 ✔, 600 ✖ (TC6-BR81-01) | Logic + API | BR-81 |
| D3-AC14 | Gợi ý (K4): thêm Đ10 VL → CT: tới CT 12:00 → không cảnh báo (biên hạn Đ2); 12:01 → cảnh báo Đ2 có thể trễ, thêm không lý do → 422, có lý do → ✔; trống < `CFG-26` → ghi "không nên ghé"; thứ tự sắp đúng (TC6-BR82-01) | Logic + API | BR-82 |
| D3-AC15 | BR-99: xe tới kho 3 mà đơn thêm 2→4 chưa xử lý ở kho 2 → đơn về `CHO_GHEP`, bỏ điểm dừng kho 2, thông báo Điều phối (TC6-BR99-01); hai Điều phối cùng thêm 900 kg → người sau 422 `BR-79` (TC6-BR99-02); gỡ đơn thêm `DA_GHEP` ✔, `DA_LAY` → 422 (TC6-BR99-03). Tài xế, Kế toán gọi thêm/gỡ → 403 | API | BR-99 |
| D3-AC16 | Giao diện: màn tài xế có nút "Đã tới kho" / "Rời kho" (hỏi lý do khi còn đơn chưa quét), 3 số tải; quét lấy có ô số kiện, bắt ảnh, chọn lý do BR-112; màn chi tiết chuyến của Điều phối có tải hiện tại, cờ trễ, khung "Thêm đơn" (gợi ý, "Không thêm", lý do khi cảnh báo trễ) | UI | BR-73, 79…82, 97, 98, 112 |

Test cũ phải sửa: `tests/api/test_uc19_quet_lay.py`, `test_uc20_*` (quét cần tới kho trước), `test_uc17_*`/`18` (bắt đầu chuyến tạo điểm dừng), e2e.

## Ghi chú triển khai
**PR A (AC1–AC9, 06/12/2026)**, nhánh `kiet/d3-toi-roi-kho`:
- Migration `c3a9e5d71f20_d3_diem_dung`: bảng `diem_dung`, 3 lý do `LAY_KHO` (`app/domain/ly_do.py` `LY_DO_LAY_KHO`). Model `DiemDungKho` (`models/van_hanh.py`).
- `modules/chuyen/diem_dung.py` (mới): tạo điểm dừng lúc bắt đầu, tới / rời kho, đơn còn chờ ở kho, giờ tới mới, tải hiện tại. `toi/service.py`, `toi/router.py`: `bat_dau` tạo điểm dừng; API `toi-kho`, `roi-kho`; chi tiết có `diem_dung`, `tai_hien_tai`. `quet/service.py`: `_o_kho` (BR-38, 98), quét lấy cần ảnh + `so_kien` (BR-39), lý do `LAY_KHO` (BR-112), lưu ảnh lấy. `chuyen/theo_doi.py`: chi tiết Điều phối có `diem_dung`, `tai_hien_tai`; cờ `TRE`, `ket_thuc_dang_chay` theo độ trễ ở kho. `danh_muc/ly_do`: lọc `LAY_KHO`.
- Seed demo: tài xế bấm tới / rời kho, khai số kiện khi lấy.
- Giao diện tài xế: khối Kho ("Đã tới kho" / "Rời kho", trễ, ba số tải); khối Lấy hàng chỉ hiện khi đang ở kho, có số kiện, ảnh bắt buộc, lý do khi máy chủ báo BR-112 (`khoDangDung.ts` + 4 test vitest).
- Tài liệu: `api.md` (API mới, quét, ly-do, chi tiết chuyến), `so-do.md` (bảng `DIEM_DUNG`).
- Sửa theo review #131: `theo_doi.py` chuyến có điểm dừng thì cờ `TRE` và `tre_phut` chỉ theo kho; `canh_bao._chuyen_tre` dùng `tre_phut` của bảng chuyến; `diem_dung.toi_kho` tạo điểm dừng cho chuyến cũ chưa có. Màn tài xế: dòng đầu kho trong lịch trình và "Việc kế tiếp" lấy giờ theo điểm dừng (`gioKho`: giờ thật, chưa tới thì lùi theo trễ), khớp "Dự kiến tới" ở khối Kho; nút giao / báo không được chỉ hiện ở kho xe đang đứng (BR-38); lỗi rời kho chỉ hiện câu chính (đã liệt kê mã đơn), không lặp mỗi đơn một dòng.
- Test: `tests/api/test_d3_toi_roi_kho.py` (32), UC-18-AC1 kiểm tạo điểm dừng; sửa UC-19 (helper gửi ảnh + số kiện, danh mục 15 lý do, ảnh lấy được lưu), E2E (tới / rời 3 kho, BR-38 trước khi tới, BR-98 khi rời, lý do BR-112). Toàn bộ backend 1248 passed (sau sửa review #131); frontend `tsc`, vitest 25/25 (thêm 3 test `gioKho`), build đạt.

**PR B (AC10–AC16, 06/12/2026)**, nhánh `kiet/d3-them-don`:
- `modules/chuyen/them_don.py` (mới): vị trí xe (BR-99), xét một đơn (BR-79 còn chỗ theo đoạn, kho lấy / nhận; BR-81 kho lấy chưa có thì thêm điểm dừng; BR-82 phút lùi kho cuối, đơn có thể trễ hạn so với trước khi thêm), gợi ý sắp sát hạn → không thêm điểm dừng → cước cao, `dong_bo` (giờ dự kiến kho chưa tới, thêm / bỏ điểm dừng, kết thúc dự kiến; quyết định 14), `cho_toi` (BR-80, quyết định 15), `bo_qua_duoc` / `bo_kho` (BR-99, quyết định 16), API `goi-y-them`, `them-don`, `go-don-them`, `khong-them` (khóa dòng chuyến).
- `diem_dung.py`: `toi_kho` cho bỏ kho chỉ còn nhận đơn thêm; `roi_kho` chặn `BR-80` khi đang chờ Điều phối; `ra_diem` thêm `bo_qua_duoc`. `CFG-12`, `CFG-26` vào `domain/cau_hinh.py` + migration dữ liệu `a7d4b2e91c35` (không đổi bảng).
- Thông báo Điều phối: `CHO_THEM_DON` (xe đang chờ xét thêm đơn), `DON_BO_KHO` (đơn về chờ ghép vì xe không ghé kho).
- Giao diện: chi tiết chuyến Điều phối có khối "Kho và thêm đơn" (điểm dừng, giờ tới mới, trễ, tải hiện tại, gợi ý, Thêm / lý do khi cảnh báo trễ, Không thêm, gỡ đơn thêm) – `ThemDon.tsx`; màn tài xế có nút "Không ghé kho X, tới kho Y" (hỏi lại).
- Tài liệu: `api.md` (4 API mới, tới / rời kho), `nghiep-vu.md` 13.4 (hướng phát triển). Quyết định 14–17.
- Test: `tests/api/test_d3_them_don.py` (17; làm hỏng chờ BR-80, kiểm tải, bắt lý do → đỏ), UC-07-AC6 thêm 2 CFG. Toàn bộ backend 1265 passed; migration upgrade / downgrade / upgrade, `alembic check` không lệch; frontend `tsc`, lint, vitest 25/25, build đạt.

## Truy vết

| AC | Loại | Test/Bằng chứng | Kết quả | Ngày |
|---|---|---|---|---|
| D3-AC1 | Dữ liệu | CSDL thử riêng: `upgrade head` → 3 lý do `LAY_KHO` → `downgrade -1` (hết bảng `diem_dung`, hết lý do) → `upgrade head` → `alembic check` "No new upgrade operations"; `test_d3_ac1_diem_dung_theo_lich_trinh` (TP.HCM 06:00, Long An 07:25, Tiền Giang 08:45, Cần Thơ 11:35; Vĩnh Long không có), `test_uc18_ac1_bat_dau_hop_le` (bắt đầu qua API tạo điểm dừng) | Đạt | 06/12/2026 |
| D3-AC2 | API | `test_d3_ac2_toi_roi_ghi_gio_may_chu_va_gps`, `test_d3_ac2_gui_gio_hoac_gps_sai` (3 ca → 400), `test_d3_ac2_sai_thu_tu` (409), `test_d3_ac2_nguoi_khac_va_vai_tro` (tài xế khác 404; DP, QL, KT 403), `test_d3_ac2_chuyen_khong_dang_chay` | Đạt | 06/12/2026 |
| D3-AC3 | API | `test_d3_ac3_quet_theo_kho_dang_dung`, `test_d3_ac3_xe_o_tien_giang_quet_don_can_tho` (TC6-BR38-01); E2E bước 7 | Đạt | 06/12/2026 |
| D3-AC4 | API | `test_d3_ac4_giao_truoc_nhan_sau` (TC6-BR98-02), `test_d3_ac4_giao_xong_thi_lay_duoc` | Đạt | 06/12/2026 |
| D3-AC5 | API | `test_d3_ac5_quet_lay_sai` (0 ảnh, 1, 3 kiện, không nhập → 422 `BR-39`), `test_d3_ac5_quet_lay_dung_so_kien_luu_anh` (2 kiện ✔, không lấy được → `THAT_BAI`) | Đạt | 06/12/2026 |
| D3-AC6 | API | `test_d3_ac6_chua_ghi_kho_nhan_can_ly_do` (thiếu, nhóm `LAY`, `GIAO`, id không có → 422), `test_d3_ac6_co_ly_do_thi_lay_duoc`, `test_d3_ac6_da_ghi_thi_khong_can_ly_do` (TC6-BR112-02) | Đạt | 06/12/2026 |
| D3-AC7 | API | `test_d3_ac7_roi_kho_con_don_chua_xu_ly` (TC6-BR98-01), `test_d3_ac7_roi_kho_lay_con_don`; E2E bước 9 | Đạt | 06/12/2026 |
| D3-AC8 | Logic + API | `test_d3_ac8_tai_hien_tai_tru_ngay` (TC6-BR97-01: 1.800 kg trên xe, còn nhận 3.200 kg / 14 m³, Điều phối thấy cùng số), `test_d3_ac8_chuyen_chua_chay_khong_co_tai_hien_tai` | Đạt | 06/12/2026 |
| D3-AC9 | Logic + API | `test_d3_ac9_tre_tu_gio_toi_kho` (TC6-BR73-01: 09:00 trễ 15′ không cờ, Cần Thơ 11:50; 09:01 cờ `TRE`, Cần Thơ 11:51); `test_d3_ac9_quet_giao_muon_khong_tinh_tre` (lượt quét thật: tới TG 08:45, giao Đ4 09:05 → không cờ, trễ 0, không có trong bảng cảnh báo; tới 09:01 → cờ, trễ 16′); `test_d3_chuyen_cu_chua_co_diem_dung`; `test_d3_ac9_canh_bao_lay_kho_tre_nhat` (TP.HCM trễ 30′, Long An sớm 5′ → bảng cảnh báo ghi 30; sửa 22/12) | Đạt | 06/12/2026, 22/12/2026 |
| D3-AC10 | Logic + API | `test_d3_ac10_con_cho_tren_moi_doan` (TC6-BR79-01: trống 1.100, đơn 1.101 → 422 không gợi ý, 1.100 ✔), `test_d3_ac10_kho_va_trang_thai` (TC6-BR79-02: Hà Tiên, Vĩnh Long chưa có điểm dừng, Long An đã qua, đơn không `CHO_GHEP` → 422 `BR-79`) | Đạt | 06/12/2026 |
| D3-AC11 | Logic + API | `test_d3_ac11_giao_xong_moi_them` (TC6-BR80-01: chưa giao Đ4 → gợi ý chỉ xem, thêm 422 `BR-80`; giao xong thêm Đ9 ✔, Tiền Giang dừng 25′ rời 09:10, Cần Thơ 11:40 không tính trễ, trên xe + giữ chỗ 3.900) | Đạt | 06/12/2026 |
| D3-AC12 | API | `test_d3_ac12_cho_dieu_phoi_toi_da` (TC6-BR80-02: 09:14 → 422, 09:15 ✔), `test_d3_ac12_khong_them_thi_roi_ngay` (thông báo `CHO_THEM_DON`, "Không thêm" 09:08 → rời 09:08), `test_d3_ac12_khong_co_don_phu_hop_thi_roi_ngay`, `test_d3_ac12_da_them_thi_nhan_xong_moi_roi` | Đạt | 06/12/2026 |
| D3-AC13 | Logic + API | `test_d3_ac13_kho_phia_truoc_chua_co` (TC6-BR81-01: rời TP.HCM 4.500, đơn Long An → CT 500 ✔ thêm điểm dừng Long An, 600 → 422) | Đạt | 06/12/2026 |
| D3-AC14 | Logic + API | `test_d3_ac14_canh_bao_tre_han` (TC6-BR82-01: Đ10 VL → CT +20′, tới CT 12:00 không cảnh báo; 12:01 cảnh báo Đ2, không lý do 422 `BR-82`, có lý do ✔ ghi lịch sử), `test_d3_ac14_thu_tu_va_khong_nen_ghe` (sắp sát hạn → không thêm điểm dừng → cước cao; trống 4% → "không nên ghé") | Đạt | 06/12/2026 |
| D3-AC15 | API | `test_d3_ac15_bo_kho_chua_ghe` (TC6-BR99-01: bỏ Long An, đơn về `CHO_GHEP`, điểm dừng bỏ, thông báo `DON_BO_KHO`), `test_d3_ac15_hai_dieu_phoi_cung_them` (TC6-BR99-02), `test_d3_ac15_go_don_them` (TC6-BR99-03: `DA_GHEP` ✔, `DA_LAY` và đơn gốc 422), `test_d3_ac15_giua_hai_kho_va_vai_tro` (giữa hai kho 422 `BR-99`; tài xế, Kế toán 403) | Đạt | 06/12/2026 |
| D3-AC16 | UI | Tài thử lúc review #133: 9 ảnh và dữ liệu thử ở `docs/test-evidence/D3/` (`du-lieu.md`, 9/9 đạt); sửa theo review: khối "Kho và thêm đơn" tự tải gợi ý và chi tiết chuyến (danh sách điểm dừng) mỗi 15 giây, bảng gợi ý không ngắt dòng | Đạt | 07/12/2026 |
