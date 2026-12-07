# D4: Giờ lái 24 giờ, đợt làm việc, giờ làm việc, bộ lọc tài xế (đợt 2 phần Kiệt, nghiệp vụ 0.6)

- **Trạng thái:** Đang làm – duyệt 07/12/2026, Kiệt: "ko bỏ nghiệp vụ dc" rồi "oke duyệt" (không cắt BR nào; 15 AC; 2 PR). PR A (AC1–AC9), PR B (AC10–AC15)
- **Tác nhân:** Điều phối (lập chuyến, đổi xe / tài xế, chốt), Quản lý (như Điều phối), Tài xế (bắt đầu chuyến)
- **Đặc tả:** `docs/nghiep-vu.md` 0.6: mục 2.1 (giờ lái thật, giờ làm việc, quen tuyến), mục 3 (CFG-07, 19, 28…32), 4 (BR-18, 19, 66, 83…87, 101, 110, 111); kịch bản K6, K7, K8
- **Ca test:** `docs/ca-test-br-0.6.md`, cột Story = D4: TC6-BR18-01…03, BR19-01, 02, BR66-01, BR83-01, 02, BR84-01…03, BR87-01, BR110-01…03, BR111-01, 02, BR85-01, BR86-01, BR101-01
- **Quy tắc nghiệp vụ liên quan:** BR-18 (sửa), 19 (sửa), 66, 83, 84, 85, 86 (trừ tự đăng ký ⏳), 87, 101, 110, 111
- **Người làm:** Kiệt (13.4 đợt 2 phần Kiệt; Tài review PR)
- **Nhánh:** PR A `kiet/d4-gio-lai-bo-loc` tách từ `dev` 07/12; PR B tách từ PR A

## Mô tả ngắn
Khi lập chuyến, đổi tài xế, chốt và bắt đầu, hệ thống kiểm giờ lái theo **24 giờ liên tiếp** (không còn theo ngày lịch), dùng **giờ lái thật** với chuyến đã xong, và chặn **đợt làm việc** quá 14 giờ. Giờ làm việc quá 12 giờ / 24 giờ, quá 48 giờ / tuần hay cả tuần chưa nghỉ liền 24 giờ thì chỉ **cảnh báo**. Danh sách chọn tài xế hiện cả người không đạt kèm lý do, sắp người quen tuyến và còn nhiều giờ lái lên trước. Xong chuyến, tài xế trả lời chạy tiếp hay nghỉ; tài xế cũ chạy tiếp được gợi ý sẵn; tài xế từ chối được chuyến xếp bắt buộc khi có lý do; Điều phối sửa được giờ lái thật và xem xe chờ.

## Quyết định (Kiệt duyệt 07/12/2026)
1. **Không cắt nghiệp vụ** (Kiệt: "ko bỏ nghiệp vụ dc"). Chỉ phần **tài xế tự đăng ký** của BR-86 không làm vì `nghiep-vu.md` đã ghi ⏳ (đợt 3 "khi kịp", 13.4). Chia 2 PR: **PR A** = AC1–AC9 (giờ lái, đợt, giờ làm việc, bộ lọc); **PR B** = AC10–AC15 (sửa giờ lái thật, nhận / nghỉ, gợi ý tài xế cũ, từ chối, xe chờ).
2. **CFG-07 đổi dạng** `10/48/4` → `10/4` (giờ lái trong 24 giờ / liên tục); 48 giờ chuyển sang `CFG-29` (giờ làm việc). Migration dữ liệu: đổi giá trị đang là `10/48/4` (người đã sửa thì giữ số đầu, số cuối), thêm `CFG-19` 12, `CFG-28` 12, `CFG-29` 48, `CFG-30` 90, `CFG-31` 14, `CFG-32` 24. Nơi đọc CFG-07 (`tham_so_dung`, `KhungChuyen.gio_ngay`, BR-66 lưu tuyến) đọc theo dạng mới.
3. **Đoạn lái của một chuyến** (dùng cho BR-18): lấy các đoạn xe chạy từ lịch trình (giữa hai kho, đã cắt nghỉ BR-20). Chuyến chưa chạy: theo khởi hành dự kiến. Chuyến đã xong: dời theo giờ bắt đầu thật, phần dư (giờ lái thật − dự kiến) rải đều từ bắt đầu tới kết thúc thật (mục 2.1). Chuyến đang chạy: dời theo giờ bắt đầu thật, chưa có phần dư. Hàm thuần trong `domain/`.
4. **BR-18 kiểm 24 giờ trượt:** chỉ cần xét các cửa sổ 24 giờ bắt đầu ở đầu một đoạn lái hoặc kết thúc ở cuối một đoạn lái, chạm chuyến mới. Tổng phút lái trong cửa sổ > `CFG-07` × 60 thì vi phạm. Dùng Decimal / phút nguyên, không làm tròn.
5. **BR-84 đợt làm việc:** các chuyến của người (tài xế) xếp theo giờ bắt đầu; hai chuyến liền nhau cách **dưới** `CFG-19` giờ thì chung đợt. Đợt = bắt đầu chuyến đầu → **hoàn thành** chuyến cuối (giờ thật nếu đã có, không cộng CFG-05; K7: 06:00–19:25 = 13 giờ 25). Đợt có chuyến mới > `CFG-31` giờ thì chặn. Kiểm ở danh sách / lập, đổi tài xế, chốt, bắt đầu (bắt đầu dùng giờ bấm làm giờ bắt đầu thật).
6. **Giờ làm việc (BR-111) không lưu cột mới:** tính lại từ bắt đầu → hoàn thành (thật nếu có, không thì dự kiến) mỗi lần xét. Trả **cảnh báo** riêng (`canh_bao`), không vào `ly_do` (lý do chặn). BR-19 cũ (chặn 48 giờ lái / tuần) bỏ; tuần vẫn Thứ Hai 00:00 → hết Chủ Nhật giờ VN.
7. **BR-110 danh sách:** mỗi tài xế thêm `canh_bao` (chưa quen tuyến, giờ làm việc), `phut_lai_con` (còn bao nhiêu phút lái trong 24 giờ quanh chuyến), `quen_tuyen`. Sắp: khả dụng trước → quen tuyến → còn nhiều giờ lái → tên. Quen tuyến = đã **hoàn thành** ≥ 1 chuyến trên tuyến đó hoặc tuyến về của nó, ngày hoàn thành (ngày lịch VN) cách ngày khởi hành chuyến mới ≤ `CFG-30` ngày.
8. **Xác nhận cảnh báo:** máy chủ không bắt cờ xác nhận (cảnh báo không chặn); giao diện hỏi lại khi chọn người có cảnh báo. Lập / đổi tài xế trả kèm `canh_bao` để Điều phối thấy.
9. **Test cũ phải sửa:** `unit/test_uc11_chuyen.py` (BR-18 theo ngày, BR-19 chặn tuần), `api/test_uc07_*` (CFG-07, danh sách CFG), `api/test_uc11_*`, `test_uc12_*` (lý do BR-18/19), `api/test_uc05_*` (BR-66 đọc CFG-07), có thể `test_uc18_*` (bắt đầu).
10. **Hết nghỉ (BR-85):** tài xế bấm "Sẵn sàng nhận chuyến" (Điều phối bấm hộ được, ghi "qua điện thoại"), hoặc tự hết khi đã nghỉ liền `CFG-32` (24) giờ kể từ lúc xong chuyến. Trạng thái tài xế tính ra: **đang chạy** (có chuyến `DANG_CHAY`), **nghỉ** (trả lời nghỉ, quá `CFG-20` không trả lời, hoặc hết giờ lái), **sẵn sàng** (còn lại). Người nghỉ hiện trong danh sách kèm lý do "đang nghỉ" (BR-87 "không nghỉ").
11. **"Kho gần" ở màn xe chờ (BR-101):** các kho là điểm cuối của tuyến bắt đầu từ kho xe đang đứng (kể cả tuyến về). Chi phí chạy rỗng = định mức dầu + cầu đường của tuyến đó (chuyến 0 đơn, cách tính như K9). Không tự đặt mốc giờ.
12. **Migration PR B** (file dùng chung, Kiệt báo Tài trước): cột trả lời chạy tiếp / nghỉ và giờ trả lời, lịch sử từ chối (lý do, "qua điện thoại", người xác nhận), giờ lái đã sửa và lý do sửa.

## Tiêu chí chấp nhận

| Mã | Tiêu chí (kiểm được) | Loại | Quy tắc |
|---|---|---|---|
| D4-AC1 | Migration CFG: `10/48/4` → `10/4`, thêm CFG-19, 28…32 đúng giá trị; `upgrade`, `downgrade -1`, `upgrade`, `alembic check` không lệch; `PUT` CFG-07 nhận `10/4`, từ chối `10/48/4` và `0/4` (400). BR-66: tuyến đúng 600′ lái lưu được, 601′ → 422 (TC6-BR66-01) | Dữ liệu + API | BR-66 |
| D4-AC2 | BR-18 trong 24 giờ liên tiếp: An đã lái C01 + T01-V (540′), chuyến T01 270′ khởi hành 05:00 hôm sau ✔ (cửa sổ nặng nhất đúng 600′), 04:59 ✖ 601′ `BR-18` (TC6-BR18-01, 02); chuyến qua nửa đêm không còn chia theo ngày lịch | Logic | BR-18 |
| D4-AC3 | Giờ lái thật (BR-83): bắt đầu 06:00, kết thúc 12:25 → max(270, 385 − 90) = 295′; kết thúc 11:50 → 270′ (TC6-BR83-01, 02). C01, T01-V đã chạy xong đúng giờ thì biên 05:00 / 04:59 của AC2 không đổi (TC6-BR18-03); C01 trễ (295′) thì 25′ dư rải 06:00–12:25 | Logic | BR-18, 83 |
| D4-AC4 | Đợt làm việc (BR-84): An 06:00–19:25 (13 giờ 25) → chuyến kế 07:25 hôm sau ✔, 07:24 ✖ (TC6-BR84-01); T01-V khởi hành 14:35 → đợt đúng 14 giờ ✔, 14:36 ✖ (TC6-BR84-02); T02/T02-V 160′ cách 2 giờ: chuyến thứ 4 ✖ dù mới lái 8 giờ (TC6-BR84-03) | Logic | BR-84 |
| D4-AC5 | BR-84 kiểm cả lúc chốt và bắt đầu: C01 thật xong 12:40, An bắt đầu T01-V lúc 14:40 → 422 `BR-84` (đợt 14 giờ 05, K6); chốt chuyến làm đợt quá 14 giờ → 422 | API | BR-84 |
| D4-AC6 | Giờ làm việc chỉ cảnh báo (BR-19, 111): trong 24 giờ đúng 12 giờ không cảnh báo, 12 giờ 01 cảnh báo (TC6-BR111-01); tuần đúng 48 giờ không, 48 giờ 01 cảnh báo (TC6-BR19-01, 02); cả tuần chưa có nghỉ liền 24 giờ 00 → cảnh báo, có → không, 23 giờ 59 → cảnh báo (TC6-BR111-02). Có cảnh báo vẫn lập / chốt được; không còn lỗi chặn `BR-19` | Logic + API | BR-19, 111 |
| D4-AC7 | Danh sách tài xế (BR-110), chuyến từ Cần Thơ: Hòa ✔; Bình hiện kèm lý do "không ở Cần Thơ"; Phúc kèm "không ở Cần Thơ" và "hạng B" (TC6-BR110-03). Hòa chưa chạy T01, T01-V trong 90 ngày → cảnh báo "chưa quen tuyến", vẫn chọn được, xếp sau người quen tuyến (TC6-BR110-01); hoàn thành đúng 90 ngày lịch trước → quen, 91 → chưa quen (TC6-BR110-02). Sắp khả dụng → quen tuyến → còn nhiều giờ lái → tên; có `phut_lai_con` | API | BR-110 |
| D4-AC8 | Xếp bắt buộc không vượt bộ lọc (BR-87 phần chặn): lập chuyến / đổi tài xế với người đã đủ 10 giờ lái → 422 `BR-18` (TC6-BR87-01), đợt quá 14 giờ → 422 `BR-84`. Tài xế, Kế toán gọi danh sách / lập / đổi → 403 | API | BR-87 |
| D4-AC9 | Giao diện: ô chọn tài xế khi lập chuyến và đổi xe / tài xế hiện lý do (mờ, không chọn được), cảnh báo (màu khác, chọn được, hỏi lại trước khi lưu), số giờ lái còn lại; kết quả lập / đổi hiện cảnh báo giờ làm việc | UI | BR-110, 111 |
| D4-AC10 | Điều phối (Quản lý) sửa giờ lái thật của chuyến đã xong: thiếu lý do → 422, có lý do → lưu, ghi lịch sử; BR-18 / BR-84 dùng số đã sửa (C01 sửa 295′ → 270′ thì biên AC2 trở lại 05:00 ✔); chuyến chưa xong → 422; Tài xế, Kế toán → 403 | API | BR-83 |
| D4-AC11 | Nhận / nghỉ: xong chuyến thì tài xế có câu hỏi "chạy tiếp hay nghỉ"; trả lời "chạy tiếp" ở phút 29 → sẵn sàng, không trả lời 30′ (`CFG-20`) → nghỉ (TC6-BR85-01; biên 30′ đúng → nghỉ); hết giờ lái (BR-18) → không hỏi, nghỉ. Nghỉ hết khi bấm "Sẵn sàng" (tài xế, hoặc Điều phối bấm hộ ghi "qua điện thoại") hoặc đã nghỉ 24 giờ (`CFG-32`: 23 giờ 59 vẫn nghỉ). Tài xế khác trả lời thay → 404 | Logic + API | BR-85 |
| D4-AC12 | Gợi ý tài xế cũ: lập T01-V từ Cần Thơ, An "chạy tiếp" và đạt điều kiện → danh sách đánh dấu gợi ý An, sớm nhất 14:00; An nghỉ → không gợi ý, An hiện lý do "đang nghỉ" (TC6-BR86-01); Điều phối vẫn chọn người khác được | API | BR-86, 87 |
| D4-AC13 | Từ chối (BR-87): tài xế được xếp vào chuyến chưa chạy từ chối không lý do → 422, có lý do → chờ Điều phối xác nhận; xác nhận → chuyến bỏ tài xế, ghi lịch sử; Điều phối ghi từ chối hộ → ghi "qua điện thoại"; chuyến đang chạy → 422; tài xế khác → 404. Không ai đạt bộ lọc → danh sách rỗng hiện "xe chờ" | API | BR-87 |
| D4-AC14 | Xe chờ (BR-101): X1 ở Cần Thơ không có chuyến kế, không đơn về → màn xe chờ hiện đã chờ bao lâu, đơn chờ ghép ở kho đó và kho gần (quyết định 11), chi phí chạy rỗng từng kho; không có mốc giờ (TC6-BR101-01). Chốt chuyến đi trả kèm số đơn chờ chiều về. Tài xế, Kế toán → 403 | API | BR-101 |
| D4-AC15 | Giao diện AC10–AC14: màn tài xế hỏi chạy tiếp / nghỉ, nút "Sẵn sàng", nút từ chối có lý do; Điều phối: sửa giờ lái thật, gợi ý tài xế cũ, xác nhận / ghi hộ từ chối, màn xe chờ, hàng chờ chiều về khi chốt | UI | BR-83, 85, 86, 87, 101 |

## Ghi chú triển khai
- File đã đổi:
- Test đã viết:
- Lệnh chạy test:
- Lệch đặc tả (nếu có) và đã sửa `docs/` chưa:

## Truy vết và kết quả

| AC | Loại | Test / Bằng chứng | Kết quả | Ngày |
|---|---|---|---|---|
| D4-AC1 | Dữ liệu + API | | CHƯA KIỂM | |
| D4-AC2 | Logic | | CHƯA KIỂM | |
| D4-AC3 | Logic | | CHƯA KIỂM | |
| D4-AC4 | Logic | | CHƯA KIỂM | |
| D4-AC5 | API | | CHƯA KIỂM | |
| D4-AC6 | Logic + API | | CHƯA KIỂM | |
| D4-AC7 | API | | CHƯA KIỂM | |
| D4-AC8 | API | | CHƯA KIỂM | |
| D4-AC9 | UI | | CHƯA KIỂM | |
| D4-AC10 | API | | CHƯA KIỂM | |
| D4-AC11 | Logic + API | | CHƯA KIỂM | |
| D4-AC12 | API | | CHƯA KIỂM | |
| D4-AC13 | API | | CHƯA KIỂM | |
| D4-AC14 | API | | CHƯA KIỂM | |
| D4-AC15 | UI | | CHƯA KIỂM | |
