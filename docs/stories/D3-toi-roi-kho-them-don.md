# D3: Tới/rời kho, quét theo kho, tải hiện tại, thêm đơn khi xe ở kho (đợt 2, nghiệp vụ 0.6)

- **Trạng thái:** Đang làm. Duyệt 06/12/2026, Kiệt: "duyệt" – 9 quyết định và 16 AC như đề xuất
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
2. **Bảng mới `diem_dung`** (migration, `models/`): `chuyen_id`, `nut_id`, `thu_tu`, `toi_luc`, `roi_luc`, GPS tới/rời, `tre_phut`, `khong_them_luc` (Điều phối bấm "Không thêm"), `ly_do_roi`. Một dòng một kho trong lộ trình, tạo lúc bắt đầu chuyến. Kiệt tự báo Tài trước khi sửa `models/`.
3. **API tài xế** (`/api/toi`): `POST /chuyen/{id}/toi-kho`, `POST /chuyen/{id}/roi-kho` (`lat`, `lng`, `ly_do` khi còn đơn chưa quét). Tới kho phải theo thứ tự lộ trình; chưa rời kho trước thì không tới kho sau (409).
4. **Quét** (`POST /api/toi/quet`) thêm trường `so_kien`; điều kiện chung: đã "Đã tới kho" ở kho của đơn và chưa rời (BR-38, BR-98), sai → 422 `BR-38`.
5. **BR-112 lý do quét lấy:** thêm nhóm lý do `ap_dung = LAY_KHO` (seed: "Kho quên ghi", "Khách gửi sát giờ chạy", "Khác"); đơn chưa có `kho_nhan_hang_luc` mà không gửi lý do → 422 `BR-112`. Có lý do → lấy được, ghi lý do vào lịch sử.
6. **Tải hiện tại BR-97** trả trong chi tiết chuyến (tài xế và Điều phối): `tren_xe` (đơn `DA_LAY`), `giu_cho` (đơn `DA_GHEP` chưa lấy, còn phía trước), `con_nhan` = tải xe − trên xe − giữ chỗ (kg và m³), `cap_nhat_luc`.
7. **BR-73:** trễ = `toi_luc` − giờ tới dự kiến của kho; > `CFG-09` (15′) thì cờ `TRE` trên điểm dừng và chuyến; lịch trình các kho sau tính lại từ giờ tới thật.
8. **Thêm đơn** (Điều phối, Quản lý): `GET /api/chuyen/{id}/goi-y-them` (đơn hợp BR-79/81 kèm cước thêm, phút trễ, đơn có thể trễ hạn; sắp: sát hạn → không thêm điểm dừng → cước cao; trống < `CFG-26` thì ghi "không nên ghé"); `POST /api/chuyen/{id}/them-don` (`don_id`, `ly_do` bắt buộc khi có cảnh báo trễ); `POST /api/chuyen/{id}/khong-them`. Khóa dòng chuyến (`SELECT … FOR UPDATE`) để hai người thêm cùng lúc không vượt tải (BR-99).
9. **Không làm:** thêm đơn khi xe đang giữa hai kho (hướng phát triển, 13.4); trung chuyển.

## Tiêu chí chấp nhận

| Mã | Tiêu chí (kiểm được) | Loại | Quy tắc |
|---|---|---|---|
| D3-AC1 | Migration bảng `diem_dung` + nhóm lý do `LAY_KHO`: `upgrade`, `downgrade -1`, `upgrade` chạy được; `alembic check` không lệch. Bắt đầu chuyến tạo đủ điểm dừng theo lộ trình | Dữ liệu | — |
| D3-AC2 | Tới/rời kho ghi giờ máy chủ + GPS (gửi giờ → 400); tới sai thứ tự hoặc chưa rời kho trước → 409; tài xế khác chuyến → 403/404; Điều phối gọi → 403 | API | BR-98 |
| D3-AC3 | Quét đơn của kho khác hoặc chưa bấm "Đã tới kho" → 422 `BR-38` (TC6-BR38-01) | API | BR-38 |
| D3-AC4 | Giao trước nhận: ở kho còn đơn giao chưa xử lý mà quét lấy → 422 (TC6-BR98-02); xử lý xong giao (giao hoặc thất bại) → lấy được | API | BR-98 |
| D3-AC5 | Quét lấy: 0 ảnh → 422; số kiện khác đơn (Đ1 2 kiện, gửi 1) → 422 `BR-39`; đúng số kiện + 1 ảnh → `DA_LAY`; "không lấy được" + lý do → `THAT_BAI` (TC6-BR39-01). Biên: số kiện = số kiện đơn ✔, ±1 ✖ | API | BR-39 |
| D3-AC6 | Đơn chưa ghi kho đã nhận hàng: quét lấy không lý do → 422 `BR-112`; lý do `LAY_KHO` → 200; lý do sai nhóm → 422; đơn đã ghi → không cần lý do (TC6-BR112-02) | API | BR-112 |
| D3-AC7 | Rời kho còn đơn lấy/giao của kho này chưa quét, không lý do → 422 `BR-98`; có lý do → rời được, ghi lý do (TC6-BR98-01) | API | BR-98 |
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
(điền khi `story dev D3`)

## Truy vết

| AC | Loại | Test/Bằng chứng | Kết quả | Ngày |
|---|---|---|---|---|
