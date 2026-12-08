# Ca test theo quy tắc nghiệp vụ – bản 0.6

> Người làm: **Kiệt** · Nguồn: `docs/nghiep-vu.md` bản 0.6 (mục 2.1 công thức, mục 3 tham số, mục 4 quy tắc, mục 12 kịch bản K1–K13) · Ngày: 05/12/2026 · Trạng thái: **Tài đã duyệt, sửa 05/12** (mục 7).
> Bổ sung cho `docs/ca-test-br.md` (bản 0.5). Ca của quy tắc **không đổi** ở 0.6 vẫn theo file cũ; file này chỉ có quy tắc **mới hoặc sửa**, và mục 3 liệt kê test cũ phải viết lại.
> Mục đích: mỗi story 0.6 viết test **đúng theo ca ở đây**, để test mới không đánh nhau với test cũ.

## 1. Yêu cầu (giữ như bản 0.5)

- Quy tắc **Chặn**: ít nhất 1 ca ✔ và 1 ca ✖. **Cảnh báo / Gợi ý**: 1 ca có, 1 ca không. **Công thức**: 1 ca = tính đúng số, ưu tiên biên.
- Mỗi ca **chỉ vi phạm đúng một quy tắc**.
- Biên theo đúng chữ của quy tắc (≤, <, khoảng nửa mở `[a, b)`).
- Mỗi API có phân quyền: thêm 1 ca **403** (sai vai trò) và, nếu có chủ sở hữu, 1 ca **không phải của mình**.
- Dùng dữ liệu **mục 12** (`nghiep-vu.md`): T01, T01-V, T02, X1, X2, An, Bình, Hòa, Phúc, phụ xe Dũng, Lộc, đơn Đ1…Đ10, `CFG-05` 120′, `CFG-27` 30′, `CFG-08` 20′, `CFG-11` 5′.

## 2. Quy ước cột

| Cột | Ghi gì |
|---|---|
| Mã ca | `TC6-BRxx-nn` (6 = bản 0.6, không trùng mã bản 0.5) |
| Loại | ✔ đạt · ✖ bị chặn · ⚠ cảnh báo/gợi ý · = tính đúng số |
| Mức | **U** hàm thuần · **A** API + CSDL · **E** giao diện |
| Story | Story sẽ chứa test: **D1** kho, tuyến về, vị trí (Kiệt đang làm), **D2** kho → kho, lịch trình, tải; **D3** tại kho, thêm đơn; **D4** tài xế, giờ lái; **D5** phụ xe; **D6** hàng thất bại, trả hàng, doanh thu; **D7** quyền Quản lý; ⏳ chuyến riêng |
| Có test | ✅ test đã lên `dev` và chạy đạt · ⬜ chưa. Test mới ở nhánh hay trên máy chưa tính |

## 3. Test cũ phải viết lại (nguồn xung đột)

Khi làm story nào thì sửa đúng nhóm test cũ của story đó, **trong cùng PR**, theo ca ở mục 4. Không xóa test để cho xanh; test cũ kiểm quy tắc đã bỏ thì đổi sang kiểm quy tắc mới thay thế.

| Test cũ | Đang kiểm (0.5) | 0.6 đổi thành | Story |
|---|---|---|---|
| `unit/test_uc13_lich_trinh.py`, `api/test_uc13_ghep_don.py` (lịch trình, BR-05, BR-63) | Mỗi đơn 2 điểm × 20′; trong nút **lấy trước giao sau**; khung giờ lấy | Mỗi kho 1 điểm, 20′ + 5′/việc thêm; **giao trước nhận sau**; bỏ khung giờ (TC6-BR63-*) | D2 |
| `api/test_uc13_ghep_don.py`, `test_uc10_sua_huy_don.py`, `test_uc12_doi_xe_tai_xe.py`, `unit/test_uc13_lich_trinh.py` (BR-01, 02) | Cộng **tổng** kg, m³ mọi đơn | Kiểm **từng đoạn** lúc rời kho (TC6-BR01-*) | D2 |
| `api/test_uc08_tao_don.py`, `test_uc10_sua_huy_don.py`, `test_uc17_xem_chuyen.py`, `test_uc22_*`, `unit/test_uc08_cuoc.py`, `e2e/test_tron_vong.py` (`dia_chi_*`, `lay_tu/lay_den`) | Đơn có địa chỉ, khung giờ lấy | Đơn chọn **kho gửi, kho nhận**; không địa chỉ, không khung giờ (TC6-BR31-*) | D2 |
| `api/test_uc07_*`, `test_uc08_tao_don.py`, `test_uc05_tuyen_nut.py`, `test_uc27_*`, `e2e/*` (`tinh_lay/tinh_giao`) | Giá theo **cặp tỉnh** | Giá theo **cặp kho** (TC6-BR48-*) | D2 |
| `unit/test_uc11_chuyen.py` (BR-18, BR-19), `api/test_uc07_*` (`CFG-07` = `10/48/4`) | 10 giờ/ngày lịch, **chặn** 48 giờ/tuần | 10 giờ trong **24 giờ liên tiếp**, đợt ≤ 14 giờ, giờ tuần chỉ **cảnh báo** (TC6-BR18, 19, 84) | D4 |
| `api/test_uc19_quet_lay.py` (BR-39) | Quét lấy không bắt buộc ảnh, số kiện | Bắt buộc ảnh + số kiện; chưa ghi "kho đã nhận" thì chọn lý do (TC6-BR39-*, BR112) | D3 |
| `api/test_uc20_quet_giao.py`, `test_uc22_*` (BR-36, 37, 40) | Giao thất bại: hàng ở trên xe; đếm lỗi phía khách | Dỡ **tại kho** đó, kho ký giữ; đếm mọi lần trừ sự cố xe (TC6-BR37, 40, 88) | D6 |
| `api/test_uc10_*`, `test_uc22_*` (`TRA_HANG`) | Trả hàng = kết thúc, ngoài hệ thống | Trả bằng **chuyến đúng chiều**, kho gửi ký mới `TRA_HANG` (TC6-BR90-*) | D6 |
| `api/test_uc05_*`, `unit/test_uc05_tuyen.py` (BR-66) | Tuyến ≤ 10 giờ (giới hạn lấy từ CFG-07) | Giữ ≤ 10 giờ lái; CFG-07 đổi dạng thì sửa cách đọc (TC6-BR66-01) | D4 |
| Các test dùng quyền Kế toán (`test_uc23…25`) | Quản lý chỉ xem tiền | Quản lý làm được, trừ tự duyệt khoản của mình (TC6-BR100-*) | D7 |

Sẽ đổi ở D1 (Kiệt đang làm, chưa lên `dev`; story khác không làm lại): kho gốc trong kịch bản (`tests/conftest.py::dat_kho_goc`), `CFG-05` 120′ (UC-11, 13, 27, 30, 32), tuyến về T01-V (UC-13), khung giờ bắt đầu (UC-18), nơi dừng khi sự cố (UC-22, 32).

## 4. Danh sách ca

### Nhóm A – Kho, tuyến, ghép đơn

| Mã ca | BR | Loại | Dữ liệu (mục 12) | Thao tác | Kết quả mong đợi | Mức | Story | Có test |
|---|---|---|---|---|---|---|---|---|
| TC6-BR01-01 | BR-01 | ✔ | C01 có Đ1, Đ4; thêm LA→CT 1.200, TG→CT 2.000 (K3) | Ghép | Rời kho: 2.600 → 3.800 → **5.000** (biên) | U | D2 | ⬜ |
| TC6-BR01-02 | BR-01 | ✖ | Như trên, TG→CT 2.001 kg | Ghép | 422 `BR-01`, rời Tiền Giang 5.001 | U | D2 | ⬜ |
| TC6-BR01-03 | BR-01 | ✖ | C01 có Đ1, Đ4 | Ghép Đ6 (2.500) | 422 `BR-01`, rời TP.HCM 5.100 | U | D2 | ⬜ |
| TC6-BR02-01 | BR-02 | ✖ | Như BR01-01, đổi m³ để một đoạn vượt 20 m³ | Ghép | 422 `BR-02` ở đúng đoạn đó | U | D2 | ⬜ |
| TC6-BR03-01 | BR-03 | ✖ | Đơn có kho không thuộc T01 (Bình Dương) | Ghép vào C01 | 422 `BR-03` | U | D2 | ⬜ |
| TC6-BR04-01 | BR-04 | ✖ | Đơn VL → LA | Ghép vào C01 (T01) | 422 `BR-04` ngược chiều | U | D2 | ⬜ |
| TC6-BR06-01 | BR-06 | ✖ | C01 có Đ1, Đ4 | Ghép Đ3 (hạn 10:00) | 422 `BR-06`, tới Vĩnh Long 10:20 | U | D2 | ⬜ |
| TC6-BR06-02 | BR-06 | ✔ | C01 có Đ1, Đ4, Đ2 | Ghép Đ8 | Được, tới Cần Thơ 11:45 ≤ hạn Đ2 12:00 | U | D2 | ⬜ |
| TC6-BR09-01 | BR-09 | ✖ | Chuyến điều xe (`DA_CHOT`) | Ghép Đ1 | 409 `BR-09` | A | D1 | ⬜ |
| TC6-BR60-01 | BR-60 | ✖ | Kho Tiền Giang còn Đ4 chưa giao | Ngừng kho | 422 `BR-60` | A | D1 | ⬜ |
| TC6-BR60-02 | BR-60 | ✔ | Kho không còn đơn, chuyến | Ngừng kho | 200 | A | D1 | ⬜ |
| TC6-BR60-03 | BR-60 | ✖ | T01 có chuyến `LAP` | Ngừng tuyến | 422 `BR-60` | A | D1 | ⬜ |
| TC6-KHO-01 | Kho (mục 2) | ✖ | Đã có kho "Tây Ninh" đang dùng | Thêm kho cùng khu vực (khác hoa thường) | 409 `KHO_TRUNG_KHU_VUC` | A | D1 | ⬜ |
| TC6-KHO-02 | Kho | ✔ | Kho cũ đã ngừng | Thêm kho cùng khu vực | 201; mở lại kho cũ → 409 | A | D1 | ⬜ |
| TC6-TV-01 | Tuyến về | = | T01 | Tạo T01-V | Kho ngược; phút 0/60/150/210/270; điểm nghỉ giữ theo kho | U | D1 | ⬜ |
| TC6-TV-02 | Tuyến về | ✖ | T01 đã có tuyến về / tuyến 1 kho / mã trùng | Tạo lần nữa | 409 `DA_CO_TUYEN_VE` / lỗi cấu trúc / 409 | A | D1 | ⬜ |
| TC6-TV-03 | Tuyến về | ✖ | Kế toán, Tài xế | Tạo | 403 | A | D1 | ⬜ |

### Nhóm B – Xe, tài xế (đổi ở 0.6)

| Mã ca | BR | Loại | Dữ liệu | Thao tác | Kết quả mong đợi | Mức | Story | Có test |
|---|---|---|---|---|---|---|---|---|
| TC6-BR12-01 | BR-12 | ✖ | Xe đăng kiểm hết 22/10, chuyến 19:00 rỗng hoàn thành 23:30 | Ghép đơn làm hoàn thành 00:10 23/10 | 422 `BR-12` (so **ngày hoàn thành**) | A | D1 | ⬜ |
| TC6-BR16-01 | BR-16 | ✖ | X1 hoàn thành 10:30 (rỗng) ở Cần Thơ | Lập T01-V cho X1 lúc 10:59 (tài xế khác) | 422 `BR-16`, xe rảnh từ 11:00 | A | D1 | ⬜ |
| TC6-BR16-02 | BR-16 | ✔ | Như trên | 11:00 | 201 (biên nửa mở) | A | D1 | ⬜ |
| TC6-BR17-01 | BR-17 | ✖ | An hoàn thành 10:30 | T01-V của An lúc 12:29 | 422 `BR-17`, người rảnh từ 12:30 | A | D1 | ⬜ |
| TC6-BR17-02 | BR-17 | ✔ | Như trên | 12:30 | 201 | A | D1 | ⬜ |
| TC6-BR18-01 | BR-18 | ✔ | An lái C01 + T01-V (540′) | Chuyến 270′ lúc 05:00 hôm sau | Được: 24 giờ gần nhất đúng 600′ | U | D4 | ⬜ |
| TC6-BR18-02 | BR-18 | ✖ | Như trên | 04:59 | ✖ 601′ | U | D4 | ⬜ |
| TC6-BR18-03 | BR-18 | ✔ | C01, T01-V **đã chạy xong đúng giờ** | Xếp chuyến 05:00 | Vẫn ✔ (không đổi theo lúc xếp) | U | D4 | ⬜ |
| TC6-BR19-01 | BR-19 | ⚠ | Tài xế làm việc 48 giờ 01 phút trong tuần | Xếp chuyến | Cảnh báo, **vẫn xếp được** (0.5 chặn) | A | D4 | ⬜ |
| TC6-BR19-02 | BR-19 | ⚠ | Đúng 48 giờ 00 | Xếp chuyến | Không cảnh báo (biên ≤) | U | D4 | ⬜ |
| TC6-BR20-01 | BR-20 | = | T01-V nhận ở Cần Thơ, chạy thẳng 270′ | Tính lịch | Cộng 15′ nghỉ: xong **19:25** | U | D2 | ⬜ |
| TC6-BR20-02 | BR-20 | = | C01 (dừng LA, TG 20′ ≥ 15′) | Tính lịch | Không cộng nghỉ; liên tục lâu nhất 150′ | U | D2 | ⬜ |
| TC6-BR110-01 | BR-110 | ⚠ | Hòa chưa chạy T01, T01-V trong 90 ngày | Danh sách tài xế | "Chưa quen tuyến", vẫn chọn được; Hòa xếp sau người quen tuyến | A | D4 | ⬜ |
| TC6-BR110-02 | BR-110 | = | Lần chạy cuối đúng 90 / 91 ngày lịch trước | Danh sách | 90 ✔ quen, 91 ⚠ | U | D4 | ⬜ |
| TC6-BR110-03 | BR-110 | ✖ | Bình ở TP.HCM; Phúc hạng B | Danh sách cho chuyến từ Cần Thơ | Hiện kèm lý do "không ở Cần Thơ", "hạng B" | A | D4 | ⬜ |

### Nhóm C – Vòng đời chuyến

| Mã ca | BR | Loại | Dữ liệu | Thao tác | Kết quả mong đợi | Mức | Story | Có test |
|---|---|---|---|---|---|---|---|---|
| TC6-BR23-01 | BR-23 | ✖ | Chuyến 0 đơn, đã xác nhận chạy rỗng | Chốt không chọn kho cuối | 422 `BR-23` | U+A | D1 | ⬜ |
| TC6-BR23-02 | BR-23 | = | C01 có đơn giao TG và CT | Chốt không chọn | Kho cuối = Cần Thơ (giao xa nhất) | U | D1 | ⬜ |
| TC6-BR23-03 | BR-23 | ✖ | C01 chỉ giao TG | Chốt chọn Long An | 422 `KHO_CUOI_SAI` (gần hơn) | A | D1 | ⬜ |
| TC6-BR26-01 | BR-26 | ✔/✖ | Dự kiến 08:00 | Bắt đầu 07:29 / 07:30 / 10:00 / 10:01 | ✖ / ✔ / ✔ / ✖ (cần Điều phối) | A | D1 | ⬜ |
| TC6-BR26-02 | BR-26 | ✔/✖ | Đi từ bãi 30′, khởi hành 06:00 | Bắt đầu 04:59 / 05:00 / 07:30 / 07:31 | ✖ / ✔ / ✔ / ✖ | A | D1 | ⬜ |
| TC6-BR26-03 | BR-26 | ✔ | Ngoài khung, Điều phối đã cho phép | Bắt đầu | Được | A | D1 | ⬜ |
| TC6-BR28-01 | BR-28 | ✖ | Còn đơn `DA_LAY` | Kết thúc | 422 (xe phải trống) | A | D6 | ⬜ |
| TC6-BR68-01 | BR-68 | ✖ | Chuyến `DANG_CHAY` | Kết thúc do sự cố không có nơi dừng | 400 | A | D1 | ⬜ |
| TC6-BR68-02 | BR-68 | = | Đ1 `DA_LAY`, dừng ở Vĩnh Long | Kết thúc do sự cố | X1 ở Vĩnh Long; Đ1 "trên xe X1" | A | D1 | ⬜ |
| TC6-BR68-03 | BR-68 | ✖ | X1 còn hàng trên xe | Lập chuyến tuyến cho X1 | 422 `BR-68`; chuyến điều xe về kho thì được | A | D1 | ⬜ |
| TC6-BR71-01 | BR-71 | = | T01 kết thúc ở Tiền Giang, có đơn | Chốt | Dầu 243.000, cầu đường 89.000, bốc xếp 250.000 = 582.000 | U | D1 | ⬜ |
| TC6-BR71-02 | BR-71 | = | Như trên, 0 đơn | Chốt | Bốc xếp 0, cộng 332.000 | U | D1 | ⬜ |
| TC6-BR71-03 | BR-71 | = | T01 chạy hết, đi từ bãi 10 km | Chốt | Dầu 583.000, cầu đường 212.000 | U | D1 | ⬜ |
| TC6-BR53-01 | BR-53 | ✔/✖ | Định mức chuyến 582.000 | Tạm ứng 582.000 / 582.001 | ✔ / 422 `BR-53` | A | D1 | ⬜ |

### Nhóm D – Đơn hàng

| Mã ca | BR | Loại | Dữ liệu | Thao tác | Kết quả mong đợi | Mức | Story | Có test |
|---|---|---|---|---|---|---|---|---|
| TC6-BR31-01 | BR-31 | ✔ | Kho gửi HCM, kho nhận CT, có tuyến T01 | Tạo đơn | 201, không có địa chỉ, khung giờ | A | D2 | ⬜ |
| TC6-BR31-02 | BR-31 | ✖ | Kho gửi = kho nhận | Tạo đơn | 422 | U | D2 | ⬜ |
| TC6-BR31-03 | BR-31 | ✖ | Đồng Nai → Cần Thơ, chỉ có T01, T03 | Tạo đơn | 422, "chưa có tuyến"; lập tuyến xuyên thì ✔ | A | D2 | ⬜ |
| TC6-BR34-01 | BR-34 | = | C01 có Đ1, Đ4, Đ2; Đ4 là việc duy nhất ở Tiền Giang | Hủy Đ4 (`DA_GHEP`) | Tiền Giang ra khỏi lộ trình: rời TP.HCM 06:20, Long An 07:20–07:40, tới Cần Thơ 11:10, hoàn thành 11:35 | A | D2 | ⬜ |
| TC6-BR36-01 | BR-36 | ✔ | Đ1 `THAT_BAI` đã lấy, nơi giữ kho Cần Thơ | Giao lại | `CHO_GHEP`, điểm lấy mới = kho Cần Thơ, cước giữ 2.997.000 (BR-69) | A | D6 | ⬜ |
| TC6-BR69-01 | BR-69 | ✖ | Đ1 nơi giữ "trên xe X1 (sự cố)" | Chọn giao lại hoặc trả | 422, phải dỡ ở kho trước | A | D6 | ⬜ |
| TC6-BR37-01 | BR-37 | ✖ | Đ1 bị từ chối 3 lần (`KHACH`, `VAN_CHUYEN`, `KHACH`) | Đề nghị giao lại lần 4 | 422, chỉ còn trả hàng | A | D6 | ⬜ |
| TC6-BR37-02 | BR-37 | = | Một lần lý do `SU_CO_XE` | Đếm | Không tính | U | D6 | ⬜ |
| TC6-BR37-03 | BR-37 | ✔ | Đ1 bị từ chối 2 lần | Đề nghị kho nhận lại lần 3 | Được | A | D6 | ⬜ |
| TC6-BR48-01 | BR-48 | = | Đ1 HCM → CT, 6 m³ | Tạo đơn | Cước 2.997.000 theo **cặp kho** | U | D2 | ⬜ |
| TC6-BR48-02 | BR-48 | ✖ | Đ7 CT → Cà Mau | Tạo đơn | 422 `BR-48` | A | D2 | ⬜ |
| TC6-BR112-01 | BR-112 | ⚠ | Đơn chưa ghi "kho nhận lúc" | Chốt chuyến | Cảnh báo, chốt được | A | D2 | ⬜ |
| TC6-BR112-02 | BR-112 | ✖/✔ | Như trên | Quét lấy không chọn / có chọn lý do | 422 / 200 | A | D3 | ⬜ |
| TC6-BR112-03 | BR-112 | = | Đơn đã ghi | Khách tra cứu | Thấy "Kho X đã nhận hàng lúc …", **không** thấy tên người nhận | A | D2 | ⬜ |

### Nhóm E – Tại kho, quét mã

| Mã ca | BR | Loại | Dữ liệu | Thao tác | Kết quả mong đợi | Mức | Story | Có test |
|---|---|---|---|---|---|---|---|---|
| TC6-BR38-01 | BR-38 | ✖ | Xe đang ở Tiền Giang | Quét đơn của kho Cần Thơ | 422 | A | D3 | ⬜ |
| TC6-BR39-01 | BR-39 | ✖ | Đ1 2 kiện | Quét lấy khai 1 kiện / không ảnh | 422 | A | D3 | ⬜ |
| TC6-BR42-01 | BR-42 | ✖/✔ | Đ1 tại kho Cần Thơ | Báo giao không được thiếu lý do / thiếu ảnh / lý do `VAN_CHUYEN` + ảnh | 422 / 422 / `THAT_BAI`, lưu phía `VAN_CHUYEN` | A | D6 | ⬜ |
| TC6-BR40-01 | BR-40 | = | Đơn trả (`chieu_tra`) | Quét giao ở kho gửi | `TRA_HANG`, không `DA_GIAO`, không phải thu | A | D6 | ⬜ |
| TC6-BR97-01 | BR-97 | = | C01 chỉ có Đ1, Đ4, rời TP.HCM 2.600; giao Đ4 ở TG | Sau quét giao | Trên xe 1.800, hiện đủ 3 số (trên xe, giữ chỗ, còn nhận) | A | D3 | ⬜ |
| TC6-BR98-01 | BR-98 | ✖ | Tại TG còn đơn chưa quét, chưa báo lý do | Rời kho | 422 | A | D3 | ⬜ |
| TC6-BR98-02 | BR-98 | ✖ | Tại TG | Quét nhận trước khi giao xong | 422 (giao trước nhận sau) | A | D3 | ⬜ |

### Nhóm F – Tiền

| Mã ca | BR | Loại | Dữ liệu | Thao tác | Kết quả mong đợi | Mức | Story | Có test |
|---|---|---|---|---|---|---|---|---|
| TC6-BR50-01 | BR-50 | = | K13: Đ2, Đ4, Đ9 giao, Đ1 từ chối | Quyết toán C01 | Doanh thu 3.140.000, lãi 1.190.000 | A | D6 | ⬜ |
| TC6-BR52-01 | BR-52 | = | C01 có phụ xe 300.000 | Lãi dự kiến | 3.337.000 (BR-51 trừ thêm lương phụ xe) | U | D5 | ⬜ |
| TC6-BR106-01 | BR-106 | = | C01 không phụ xe (chỉ tính số, bỏ qua BR-103) | Lãi dự kiến | 3.637.000, không trừ lương phụ xe | U | D5 | ⬜ |
| TC6-BR55-01 | BR-55 | ✔ | Đ1 thất bại chưa xử lý | Quyết toán C01 | Được (không chờ) | A | D6 | ⬜ |
| TC6-BR89-01 | BR-89 | ✖/✔ | Đ1 ở kho CT | Điều phối ghi "kho nhận lại" thiếu ảnh và chữ ký / thiếu tên / đủ | 422 / 422 / `DA_GIAO` | A | D6 | ⬜ |
| TC6-BR89-02 | BR-89 | ✖ | Như trên | Tài xế ghi | 403 | A | D6 | ⬜ |
| TC6-BR113-01 | BR-113 | = | C01 đã quyết toán, kho nhận lại Đ1 23/10 | Xem lãi | Hiện 4.187.000; số khóa 1.190.000; chênh lệch tạm ứng −50.000 | A | D6 | ⬜ |
| TC6-BR113-02 | BR-113 | = | C01 đã quyết toán, kho nhận lại 02/11 | Báo cáo tháng | Tháng 10 không đổi; tháng 11 +2.997.000 | A | D6 | ⬜ |
| TC6-BR113-03 | BR-113 | = | C01 **chưa** quyết toán, nhận lại 02/11 | Quyết toán | Tính thẳng, vào tháng 10, không có dòng ghi sau | A | D6 | ⬜ |

### Nhóm G – Phân quyền

| Mã ca | BR | Loại | Dữ liệu | Thao tác | Kết quả mong đợi | Mức | Story | Có test |
|---|---|---|---|---|---|---|---|---|
| TC6-BR57-01 | BR-57 | ✖ | Kế toán, Tài xế | Gọi API mới của D1: điều xe, dỡ hàng, cho phép bắt đầu, sửa/ngừng kho | 403 | A | D1 | ⬜ |
| TC6-BR100-01 | BR-100 | ✔ | Quản lý | Tạm ứng, quyết toán | Được | A | D7 | ⬜ |
| TC6-BR100-02 | BR-100 | ✖ | Quản lý tạo khoản chi | Tự duyệt khoản đó | 403 | A | D7 | ⬜ |
| TC6-BR100-03 | BR-100 | ✖ | Quản lý | Vượt quá tải, quá giờ lái | Vẫn bị chặn như mọi người | A | D7 | ⬜ |

### Nhóm H – Thời gian, lịch trình

| Mã ca | BR | Loại | Dữ liệu | Thao tác | Kết quả mong đợi | Mức | Story | Có test |
|---|---|---|---|---|---|---|---|---|
| TC6-BR63-01 | BR-63 | = | C01 có Đ1, Đ4, Đ2 (K2) | Tính lịch trình | 4 điểm dừng: HCM 06:00 (25′), LA 07:25 (20′), TG 08:45 (20′), CT 11:35 (25′), hoàn thành 12:00; Vĩnh Long đi qua | U | D2 | ⬜ |
| TC6-BR63-02 | BR-63 | = | Kho có 1 giao, 1 nhận | Thứ tự | Giao trước, nhận sau | U | D2 | ⬜ |
| TC6-BR63-03 | BR-63 | = | 10 đơn cùng kho | Phút dừng | 20 + 9 × 5 = 65′ (0.5: 200′) | U | D2 | ⬜ |
| TC6-BR64-01 | BR-64 | = | C01 (K2) | Khoảng chiếm | Xe [06:00, 12:30), người [06:00, 14:00) | U | D1 | ⬜ |
| TC6-BR73-01 | BR-73 | ⚠ | C01 tới Tiền Giang 09:00 / 09:01 (ETA 08:45) | Bấm "Đã tới kho" | Trễ 15′ không cờ / 16′ gắn cờ (quá `CFG-09`) | U | D3 | ⬜ |
| TC6-BR67-01 | BR-67 | ✖ | C01 có Đ1, Đ4, Đ2 với Đ2 hạn 11:40 | Ghép Đ8 | 422, lỗi ở **Đ2** (tới 11:45) | U | D2 | ⬜ |

### Nhóm I – Vị trí, thêm đơn

| Mã ca | BR | Loại | Dữ liệu | Thao tác | Kết quả mong đợi | Mức | Story | Có test |
|---|---|---|---|---|---|---|---|---|
| TC6-BR74-01 | BR-74 | ✖ | X1, An ở TP.HCM | Lập T01-V (từ Cần Thơ) | 422 `BR-74`, "đang ở kho TP.HCM" | A | D1 | ⬜ |
| TC6-BR74-02 | BR-74 | ✖ | X1 có chuyến 12:00 từ TP.HCM | Chèn chuyến 01:00 kết thúc ở Cần Thơ | 422 `BR-74` (kiểm phía sau) | A | D1 | ⬜ |
| TC6-BR74-03 | BR-74 | = | Xe không kho gốc, có bãi | Lập T01 | `tu_bai`, kho đầu TP.HCM, chiếm từ 05:30 | A | D1 | ⬜ |
| TC6-BR75-01 | BR-75 | ✖ | X4 (xe thêm cho ca này) ở Cần Thơ, An ở TP.HCM | Lập T01-V | 422 `BR-75` | A | D1 | ⬜ |
| TC6-BR76-01 | BR-76 | ✖/✔ | C01 xong **thật** 12:30 | T01-V của An bắt đầu 14:29 / 14:30 | ✖ `BR-17` / ✔ | A | D1 | ⬜ |
| TC6-BR77-01 | BR-77 | = | Chuyến điều xe X1 về Cần Thơ | Sau chuyến | X1 ở Cần Thơ, lập T01-V được | A | D1 | ⬜ |
| TC6-BR77-02 | BR-77 | ✖ | Chỉnh vị trí khi đang `DANG_CHAY` / lý do trống | Chỉnh | 422 `BR-77` / 400 | A | D1 | ⬜ |
| TC6-BR78-01 | BR-78 | ⚠ | C01 → T01-V; hủy C01 | Xem T01-V | Cờ `DUT_CHUOI`; chốt → 422; đổi xe, người đúng chỗ → hết cờ | A | D1 | ⬜ |
| TC6-BR79-01 | BR-79 | ✖ | Trên xe 3.900, trống 1.100 | Thêm đơn 1.101 kg | 422 | U | D3 | ⬜ |
| TC6-BR79-02 | BR-79 | ✖ | Kho nhận Hà Tiên / kho lấy đã qua | Thêm đơn | 422 | U | D3 | ⬜ |
| TC6-BR80-01 | BR-80 | ✖/✔ | Tại TG, chưa giao Đ4 / đã giao | Thêm Đ9 | ✖ chỉ xem trước / ✔ rời 09:10, tới CT 11:40 | A | D3 | ⬜ |
| TC6-BR80-02 | BR-80 | = | Giao xong 09:05, không phản hồi | Rời kho 09:14 / 09:15 | ✖ / ✔ | A | D3 | ⬜ |
| TC6-BR81-01 | BR-81 | ✖/✔ | Rời kho 1 với 4.500, lộ trình 1→3→4 | Thêm đơn 2→4 500 / 600 kg | ✔ / ✖ (không tính chỗ sẽ trống) | U | D3 | ⬜ |
| TC6-BR82-01 | BR-82 | ⚠ | Thêm Đ10 làm tới CT 12:00 / 12:01 | Gợi ý | Không cảnh báo / cảnh báo Đ2 có thể trễ, vẫn thêm được khi ghi lý do | A | D3 | ⬜ |
| TC6-BR99-01 | BR-99 | = | Đơn 2→4 đã thêm (TC6-BR81-01), xe bấm tới kho 3 mà chưa xử lý ở kho 2 | Tới kho 3 | Đơn về `CHO_GHEP`, kho 2 ra khỏi lộ trình, báo Điều phối | A | D3 | ⬜ |
| TC6-BR99-02 | BR-99 | ✖ | Trống 1.100; hai Điều phối cùng thêm đơn 900 kg | Người sau bấm | 422 `BR-79` (kiểm lại lúc bấm) | A | D3 | ⬜ |
| TC6-BR99-03 | BR-99 | ✖/✔ | Đơn thêm đã `DA_LAY` / còn `DA_GHEP` | Gỡ | 422 / được | A | D3 | ⬜ |

### Nhóm J – Phân công, giờ làm

| Mã ca | BR | Loại | Dữ liệu | Thao tác | Kết quả mong đợi | Mức | Story | Có test |
|---|---|---|---|---|---|---|---|---|
| TC6-BR83-01 | BR-83 | = | C01 bắt đầu 06:00, kết thúc 12:25 | Giờ lái thật | max(270, 385 − 90) = 295′ | U | D4 | ⬜ |
| TC6-BR83-02 | BR-83 | = | Kết thúc 11:50 | Giờ lái thật | 270′ (không thấp hơn dự kiến) | U | D4 | ⬜ |
| TC6-BR84-01 | BR-84 | ✔/✖ | An 06:00–19:25 (13 giờ 25) | Chuyến kế 07:25 / 07:24 hôm sau | ✔ / ✖ | U | D4 | ⬜ |
| TC6-BR84-02 | BR-84 | ✔/✖ | T01-V khởi hành 14:35 / 14:36 | Đợt | 14 giờ ✔ / 14 giờ 01 ✖ | U | D4 | ⬜ |
| TC6-BR84-03 | BR-84 | ✖ | T02/T02-V 160′, cách 2 giờ | Chuyến thứ 4 | ✖ (đợt 16 giờ 40), dù lái 8 giờ | U | D4 | ⬜ |
| TC6-BR85-01 | BR-85 | = | An không trả lời trong 30′ / trả lời "chạy tiếp" ở phút 29 | Trạng thái | Nghỉ / sẵn sàng | A | D4 | ⬜ |
| TC6-BR86-01 | BR-86 | ⚠ | An "chạy tiếp" / nghỉ (K8) | Lập T01-V từ Cần Thơ | Gợi ý sẵn An, sớm nhất 14:00 / không gợi ý An | A | D4 | ⬜ |
| TC6-BR101-01 | BR-101 | ⚠ | X1 ở Cần Thơ, không có đơn về | Xem xe chờ | Hiện xe chờ bao lâu, hàng ở kho gần, chi phí chạy rỗng; không tự đặt mốc giờ | A | D4 | ⬜ |
| TC6-BR87-01 | BR-87 | ✖ | Hòa đã đủ 10 giờ lái | Xếp bắt buộc | 422 (không vượt bộ lọc) | A | D4 | ⬜ |
| TC6-BR111-01 | BR-111 | ⚠ | Giờ làm 12 giờ / 12 giờ 01 trong 24 giờ | Xếp | Không cảnh báo / cảnh báo, vẫn xếp | A | D4 | ⬜ |
| TC6-BR111-02 | BR-111 | ⚠ | Cả tuần chưa có nghỉ liền 24 giờ 00 / có | Xếp | Cảnh báo / không | A | D4 | ⬜ |

### Nhóm L – Phụ xe

| Mã ca | BR | Loại | Dữ liệu | Thao tác | Kết quả mong đợi | Mức | Story | Có test |
|---|---|---|---|---|---|---|---|---|
| TC6-BR103-01 | BR-103 | ✔/✖ | Chuyến đúng 4 giờ / 4 giờ 01 lái, không phụ xe | Chốt | ✔ (nhắc) / ✖ | U | D5 | ⬜ |
| TC6-BR103-02 | BR-103 | ✔ | T01 kết thúc ở Tiền Giang (2 giờ), không phụ xe | Chốt | Được | A | D5 | ⬜ |
| TC6-BR104-01 | BR-104 | ✖ | Phụ xe mới trùng SĐT Dũng / ngừng Dũng khi còn chuyến chưa xong | Lưu | 409 / 422 | A | D5 | ⬜ |
| TC6-BR105-01 | BR-105 | ✖ | Dũng ở TP.HCM / chưa đủ 2 giờ | Gán vào T01-V từ Cần Thơ | 422 `BR-75` / `BR-17` | A | D5 | ⬜ |
| TC6-BR107-01 | BR-107 | ✖ | C01 đang chạy | Gán thêm Lộc | 422 (không đổi phụ xe giữa chuyến) | A | D5 | ⬜ |
| TC6-BR108-01 | BR-108 | ⚠ | Chuyến gần 11 / 10 đơn, không phụ xe | Chốt | Gợi ý / không gợi ý | U | D5 | ⬜ |

### Nhóm L2 – Kho từ chối, trả hàng

| Mã ca | BR | Loại | Dữ liệu | Thao tác | Kết quả mong đợi | Mức | Story | Có test |
|---|---|---|---|---|---|---|---|---|
| TC6-BR88-01 | BR-88 | ✖/✔ | Kho CT từ chối Đ1 vì hư | Báo không giao được thiếu chữ ký kho / đủ | 422 / `THAT_BAI`, nơi giữ kho CT, trừ tải | A | D6 | ⬜ |
| TC6-BR90-01 | BR-90 | = | Đ1 trả về TP.HCM | Ghép T01-V, quét ở kho TP.HCM | `TRA_HANG`, cước 0 | A | D6 | ⬜ |
| TC6-BR90-02 | BR-90 | ✖ | Đơn từ tuyến xuyên, chưa có tuyến ngược | Chọn trả | 422, gợi ý tạo tuyến về | A | D6 | ⬜ |
| TC6-BR90-03 | BR-90 | ✖ | Đ1 `DA_LAY`, còn trên xe | Điều phối chọn trả (khách đòi) | 422, xe vẫn giao tới kho nhận | A | D6 | ⬜ |

### Nhóm N – Báo cáo

| Mã ca | BR | Loại | Dữ liệu | Thao tác | Kết quả mong đợi | Mức | Story | Có test |
|---|---|---|---|---|---|---|---|---|
| TC6-BR109-01 | BR-109 | = | K13 (C01 thêm Đ9, Đ1 bị từ chối vẫn chở tới Cần Thơ) | Xem chuyến | Lấp đầy theo km (2.600 × 50 + 3.800 × 25 + 3.900 × 95) / (5.000 × 170) = 595.500 / 850.000 ≈ **70,06 %**; km rỗng 0; 1 đơn thêm dọc đường, cước thêm 900.000 | U | D6 | ⬜ |

## 5. Độ phủ

| Nhóm | Số ca | Thuộc D1 (Kiệt đang làm) | Đã có test trên `dev` |
|---|---|---|---|
| A Kho, tuyến, ghép | 17 | 9 | 0 |
| B Xe, tài xế | 15 | 5 | 0 |
| C Vòng đời chuyến | 14 | 13 | 0 |
| D Đơn hàng | 14 | 0 | 0 |
| E Tại kho | 7 | 0 | 0 |
| F Tiền | 9 | 0 | 0 |
| G Phân quyền | 4 | 1 | 0 |
| H Lịch trình | 6 | 1 | 0 |
| I Vị trí, thêm đơn | 17 | 8 | 0 |
| J Phân công, giờ làm | 11 | 0 | 0 |
| L Phụ xe | 6 | 0 | 0 |
| L2 Kho từ chối, trả hàng | 4 | 0 | 0 |
| N Báo cáo | 1 | 0 | 0 |
| **Cộng** | **125** | **37** | **0** |

Chuyến riêng (⏳, BR-93…96, 102) chưa viết ca, làm khi tới đợt 3.

## 6. Xong khi
- Mỗi story 0.6 có test cho đúng các ca của mình, tên test chứa mã ca hoặc mã AC.
- Test cũ ở mục 3 đã viết lại trong PR của story tương ứng; không còn test nào kiểm quy tắc 0.5 đã bỏ.
- Cột "Có test" toàn ✅ trước khi đưa `dev` lên `test`.

## 7. Tài duyệt (05/12/2026)

- Cột "Có test": nhánh `kiet/d1-kho-tuyen-ve-vi-tri` trên GitHub mới có story, chưa có code, nên các ca D1 đổi ✅ thành ⬜. Khi PR D1 gộp vào `dev` thì đánh lại ✅.
- Thêm ca cho quy tắc mới hoặc sửa ở 0.6 mà chưa có ca (CLAUDE.md: mọi quy tắc nghiệp vụ đều phải có test): BR-34, 36, 42, 69, 73, 86, 99, 101, 104, 106, 109; thêm ca "không cảnh báo" cho BR-19, ca ✔ cho BR-37, ca "trả lời trong 30′" cho BR-85.
- TC6-BR51-01 đổi thành TC6-BR52-01 (lãi **dự kiến** là BR-52); TC6-BR37-01 đổi loại từ = sang ✖.
- Ghi rõ dữ liệu: TC6-BR97-01 (C01 chỉ có Đ1, Đ4), TC6-BR113-02 (C01 đã quyết toán), TC6-BR75-01 (X4 là xe thêm), TC6-BR90-03 (Điều phối chọn trả, khách không gọi API).
- Số mới tính tay: TC6-BR34-01 (11:10, 11:35), TC6-BR106-01 (3.637.000), TC6-BR109-01 (70,06 %).
