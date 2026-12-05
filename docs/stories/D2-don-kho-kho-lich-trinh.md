# D2: Đơn kho → kho, giá cặp kho, lịch trình theo kho, tải theo đoạn (đợt 1, nghiệp vụ 0.6)

- **Trạng thái:** Đang làm · duyệt 05/12/2026, Kiệt: "duyệt" – 13 AC, 9 quyết định như đề xuất; trung chuyển giữ như đặc tả (không có tuyến nối thẳng thì từ chối, hướng phát triển)
- **Tác nhân:** Điều phối (tạo, sửa đơn, ghép, chốt), Quản lý (bảng giá), Tài xế (xem lịch trình), Khách (tra cứu)
- **Đặc tả:** `docs/nghiep-vu.md` 0.6: mục 2 (Đơn hàng, Lộ trình dừng, Tải theo đoạn, Tuyến nối thẳng), 2.1 (Cước, Phút dừng tại kho, Giờ tới kho, Giờ rời kho, Hoàn thành dự kiến, Tải khi rời kho k), 3 (CFG-08, 11, 18), 4: BR-01…06, 20, 31, 34, 48, 63, 67, 112; 12 kịch bản K1, K2, K3, K12; 13.3 (ảnh hưởng T11)
- **Ca test:** `docs/ca-test-br-0.6.md` (bản Tài duyệt), 22 ca cột Story = D2
- **Quy tắc nghiệp vụ liên quan:** sửa BR-01, 02, 03, 04, 31, 48, 63; bỏ BR-05; thêm phần nghỉ của BR-20; BR-06, 34, 67 tính theo lịch trình mới; BR-112 phần ghi và tra cứu (phần quét lấy ở D3)
- **Người làm:** Kiệt (Kiệt nhận cả phần ghi cho Tài ở 13.4; Tài review PR)
- **Nhánh:** `kiet/d2-don-kho-kho`, tách từ nhánh D1 vì cần cột của migration D1. Gộp D1 trước rồi mới gộp D2

## Mô tả ngắn
Khách mang hàng tới **kho gửi**, người nhận tới **kho nhận** lấy hàng: đơn không còn địa chỉ, tọa độ, khung giờ lấy. Cước tra theo **cặp kho**. Chỉ tạo được đơn khi có **tuyến nối thẳng** đi qua kho gửi rồi kho nhận. Lịch trình chuyến tính theo **kho**: mỗi kho có việc là **một** điểm dừng (giao trước, nhận sau), phút dừng 20′ + 5′ cho mỗi việc thêm, lái liên tục quá 4 giờ thì tự cộng 15′ nghỉ. Tải kiểm **từng đoạn** lúc rời kho thay cho cộng tổng. Điều phối ghi được "kho đã nhận hàng lúc …"; khách tra cứu thấy dòng này.

## Quyết định (Kiệt duyệt 05/12/2026)
1. **Xóa cột cũ bằng migration mới** (13.3): đơn bỏ `dia_chi_lay`, `lat_lay`, `lng_lay`, `lay_tu`, `lay_den`, `dia_chi_giao`, `lat_giao`, `lng_giao`, `dia_chi_giu`, `lat_giu`, `lng_giu` (nơi giữ hàng 0.6 luôn là kho hoặc trên xe). Downgrade thêm lại cột, trống được.
2. **Giữ tên API** `nut_lay_id`, `nut_giao_id` (như quyết định 4 của D1), giao diện ghi "Kho gửi", "Kho nhận". Giữ người gửi (`nguoi_lien_he_lay`, `sdt_lay`) và người nhận (`nguoi_nhan`, `sdt_nhan`): người tới kho gửi, kho nhận; tra cứu BR-59 vẫn dùng SĐT như cũ.
3. **Bảng giá theo cặp kho:** `kho_lay_id`, `kho_giao_id` thành bắt buộc, bỏ `tinh_lay`, `tinh_giao`. Migration điền kho từ tỉnh (kho đang dùng cùng khu vực); dòng giá không khớp kho nào thì **xóa** (không dùng được ở 0.6). Kho vẫn giữ cột `tinh` làm khu vực.
4. **Tuyến nối thẳng** (BR-31): tạo đơn và sửa kho của đơn phải có ít nhất một tuyến **đang hoạt động** có kho gửi đứng trước kho nhận; không có → 422 `BR-31` "chưa có tuyến từ … tới …".
5. **Lịch trình** (BR-63, mục 2.1): giờ tới kho đầu = khởi hành + phút của kho đó; kho sau = giờ rời kho trước + chênh phút trên tuyến (+ nghỉ nếu có); giờ rời = giờ tới + `CFG-08` + (n − 1) × `CFG-11`. ETA giao và ETA nhận của đơn = **giờ tới** kho. Hoàn thành dự kiến = giờ rời kho cuối có việc (giữ cách D1: kết thúc = hoàn thành + `CFG-05`).
6. **Nghỉ BR-20:** dừng ở kho ≥ `CFG-18` (15′) thì ngắt lái liên tục; lái liên tục vượt mốc liên tục của `CFG-07` (4 giờ) thì cộng `CFG-18` phút nghỉ **ngay tại mốc 4 giờ**, mỗi lần vượt cộng một lần. Đọc 4 giờ từ phần cuối `CFG-07` (D4 đổi dạng tham số thì sửa cách đọc).
7. **Thêm tham số** `CFG-11` = 5, `CFG-18` = 15 (migration nạp, trang Cấu hình sửa được).
8. **BR-112:** Điều phối ghi "kho nhận lúc" + "người nhận tại kho" lúc tạo đơn hoặc sau đó (`POST /api/don/{id}/kho-nhan-hang`, giờ không được ở tương lai, chỉ khi đơn chưa lấy). Chi tiết chuyến `LAP`, `DA_CHOT` có danh sách cảnh báo "đơn … chưa ghi kho đã nhận hàng"; **chốt vẫn được**. Tra cứu trả thêm "Kho X đã nhận hàng lúc …", không trả tên người nhận. Phần bắt chọn lý do lúc quét lấy làm ở D3.
9. **Không đổi màn tài xế ngoài lịch trình:** màn tài xế hiện điểm dừng theo kho (gộp việc), bỏ địa chỉ, khung giờ.

## Tiêu chí chấp nhận

| Mã | Tiêu chí (kiểm được) | Loại | Quy tắc |
|---|---|---|---|
| D2-AC1 | Migration: `upgrade` trên CSDL có dữ liệu D1 chạy được (bảng giá điền kho theo khu vực, dòng không khớp bị xóa; cột đơn cũ bị xóa; nạp `CFG-11`, `CFG-18`); `downgrade -1` rồi `upgrade` lại được; `alembic check` không lệch | Dữ liệu | — |
| D2-AC2 | Cước theo cặp kho (K1): Đ1 HCM → CT 1.800 kg, 6 m³ → 2.997.000; Đ3 → 2.165.000 (làm tròn lên); cặp kho không có giá (Đ7 CT → Cà Mau) → 422 `BR-48` | Logic + API | BR-46…48 |
| D2-AC3 | Tạo đơn kho → kho (TC6-BR31-01…03): chỉ cần khách, hàng, kho gửi, kho nhận, người gửi, người nhận, hạn giao → 201, phản hồi không có địa chỉ, khung giờ; kho gửi = kho nhận → 422; gửi trường địa chỉ, khung giờ cũ → 400; Đồng Nai → Cần Thơ khi chỉ có T01, T03 → 422 `BR-31` "chưa có tuyến"; lập tuyến xuyên Đồng Nai → … → Cần Thơ thì tạo được; kho ngừng → 422 | API | BR-31, 60 |
| D2-AC4 | Bảng giá theo cặp kho: thêm, sửa, xem theo kho lấy, kho giao; trùng cặp kho cùng ngày hiệu lực → 409; kho không tồn tại → 404; Điều phối, Tài xế, Kế toán → 403 khi ghi | API | BR-48, 57 |
| D2-AC5 | Lịch trình (TC6-BR63-01…03): C01 có Đ1, Đ4, Đ2 → 4 điểm dừng: TP.HCM tới 06:00 dừng 25′, Long An 07:25 20′, Tiền Giang 08:45 20′, Cần Thơ 11:35 25′; Vĩnh Long đi qua; hoàn thành 12:00. Kho có 1 giao, 1 nhận → giao trước. 10 đơn cùng kho → 65′ | Logic | BR-63 |
| D2-AC6 | Nghỉ (TC6-BR20-01, 02): T01-V khởi hành 14:00, một đơn Cần Thơ → TP.HCM: rời Cần Thơ 14:20, lái 240′ tới 18:20 thì nghỉ 15′, tới TP.HCM 19:05, dừng 20′ → hoàn thành **19:25**; C01 dừng Long An, Tiền Giang 20′ ≥ 15′ → không cộng, lái liên tục lâu nhất 150′ | Logic | BR-20 |
| D2-AC7 | Tải theo đoạn (TC6-BR01-01…03, BR02-01): K3 rời kho 2.600 → 3.800 → 5.000 ✔ (biên); 2.001 kg ✖ `BR-01` nêu kho Tiền Giang, 5.001 kg; thêm Đ6 vào chuyến có Đ1, Đ4 ✖ `BR-01` rời TP.HCM 5.100; một đoạn vượt 20 m³ ✖ `BR-02` nêu đúng kho | Logic | BR-01, 02 |
| D2-AC8 | Ghép theo kho (TC6-BR03, 04, 06, 67): kho không thuộc tuyến ✖ `BR-03`; VL → LA trên T01 ✖ `BR-04`; Đ3 hạn 10:00 tới Vĩnh Long 10:20 ✖ `BR-06`; Đ8 vào chuyến đủ ba đơn ✔ (Cần Thơ 11:45 ≤ 12:00); biến thể Đ2 hạn 11:40 ✖, lỗi nêu **Đ2** | Logic + API | BR-03, 04, 06, 67 |
| D2-AC9 | Hủy đơn đổi lộ trình (TC6-BR34-01): hủy Đ4 (`DA_GHEP`, việc duy nhất ở Tiền Giang) → Tiền Giang ra khỏi lộ trình, rời TP.HCM 06:20, Long An 07:20–07:40, tới Cần Thơ 11:10, hoàn thành 11:35 | API | BR-34, 63 |
| D2-AC10 | Kho đã nhận hàng (TC6-BR112-01, 03): ghi kho nhận lúc + người nhận → lưu; giờ tương lai → 422; đơn đã lấy → 409; Tài xế, Kế toán → 403. Chốt chuyến có đơn chưa ghi → chi tiết có cảnh báo, **chốt được**. Khách tra cứu đơn đã ghi thấy "Kho X đã nhận hàng lúc …", phản hồi không có tên người nhận tại kho | API | BR-112, 59 |
| D2-AC11 | Test cũ (mục 3 của file ca test, nhóm D2) viết lại theo 0.6, không xóa để cho xanh: UC-05, 07, 08, 10, 12, 13, 17, 18, 22, 27, e2e, unit cước và lịch trình; toàn bộ test đạt | Logic | — |
| D2-AC12 | Dữ liệu demo theo kho → kho: đơn chọn kho, giá cặp kho, có đơn đã ghi kho nhận hàng; lệnh nạp chạy được trên CSDL mới | Dữ liệu | — |
| D2-AC13 | Giao diện: form tạo, sửa đơn chọn kho gửi, kho nhận (bỏ địa chỉ, bản đồ, khung giờ), có ô "kho đã nhận hàng"; phiếu đơn in kho; trang Bảng giá theo cặp kho; chi tiết chuyến và màn tài xế hiện lịch trình theo kho (giờ tới, dừng, việc giao/nhận), cảnh báo BR-112. Ảnh `docs/test-evidence/D2/` | UI | NFR-USA-02 |

## Rủi ro đã biết
- Xóa cột đơn chạm khoảng 40 file (13.3). Làm một lượt theo thứ tự: migration, models, domain, service, test, seed, giao diện.
- Số giờ ở AC6 lấy đúng ca TC6-BR20-01; nếu tính tay ra khác thì dừng, hỏi trước khi sửa ca test.
- Nhánh chồng lên D1: D1 sửa theo review thì kéo lại vào D2.

## Ghi chú triển khai
(điền khi làm)

## Truy vết và kết quả

| AC | Loại | Test / Bằng chứng | Kết quả | Ngày |
|---|---|---|---|---|
