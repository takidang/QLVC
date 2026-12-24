# Đặc tả API

> Phiên bản 0.2 · 15/10/2026 · Nhóm 8 (cập nhật theo nghiệp vụ 0.5). Khớp `docs/use-cases.md` (UC-01…34), `docs/nghiep-vu.md` (BR, trạng thái), `docs/kien-truc.md` (lỗi, phân quyền).
> Tài liệu này là **hợp đồng** để chia việc frontend/backend. Khi code xong, chi tiết từng trường xem ở OpenAPI do FastAPI sinh tại `/docs`; nếu hai nơi lệch nhau thì sửa file này trong cùng commit.
> Bỏ ở 0.2 (theo nghiệp vụ 0.5): `POST /api/don/{id}/xac-nhan` và `?xac_nhan=true` (UC-09), `PUT /api/chuyen/{id}/diem-dung` (UC-14), `POST /api/toi/chuyen/{id}/xuat-phat` (BR-27), `POST /api/don/{id}/dieu-chinh-cuoc` (UC-31), `POST /api/chuyen/{id}/goi-y-ghep` (UC-29), `POST /api/tam-ung/{id}/duyet`, `/tu-choi`.

---

## 1. Quy ước chung

- Tiền tố `/api`. JSON, tên trường `snake_case` không dấu. Upload file dùng `multipart/form-data`.
- Đăng nhập bằng cookie `access_token` (httpOnly). Không gửi token trong URL.
- Vai trò: **QL** Quản lý, **DP** Điều phối, **TX** Tài xế, **KT** Kế toán, **CK** công khai (không đăng nhập). QL được làm mọi việc của DP và (D7, BR-100) của KT, trừ bốn việc: vượt quy tắc an toàn, quét thay tài xế, tự duyệt khoản mình nhập hộ, sửa chuyến đã quyết toán / xóa lịch sử.
- Danh sách: `?trang=1&so_dong=20`, trả `{ "du_lieu": [...], "tong": 123 }`.
- Lỗi: `{ "ma", "thong_diep", "chi_tiet" }`, mã HTTP theo `kien-truc.md` mục 7. Vi phạm nghiệp vụ là **422** kèm mọi mã BR vi phạm; sai trạng thái hoặc xung đột là **409**.
- Tiền là số nguyên đồng; thời gian ISO 8601 có múi giờ.
- **Không có endpoint xóa** xe, tài xế, tuyến, khách, đơn: chuyển `NGUNG` hoặc `HUY` (BR-60, BR-34).
- Chuyển trạng thái dùng `POST /.../<hanh-dong>` (ví dụ `/chot`, `/huy`), không cho `PATCH` trường `trang_thai`.
- Khai báo route: đường dẫn cố định đặt **trước** đường dẫn có tham số cùng tiền tố, ví dụ `GET /api/chuyen/xe-kha-dung` trước `GET /api/chuyen/{id}`; nếu không FastAPI hiểu `xe-kha-dung` là `{id}`. Mỗi cặp như vậy có một test gọi đúng route cố định.

---

## 2. Danh sách endpoint

### 2.1 Xác thực, người dùng, cấu hình

| Phương thức | Đường dẫn | Vai trò | UC | BR / ghi chú |
|---|---|---|---|---|
| POST | `/api/auth/dang-nhap` | CK | UC-01 | Đặt cookie; giới hạn tần suất; trả `{id, ho_ten, vai_tro, co_anh_dai_dien}` |
| POST | `/api/auth/dang-xuat` | Mọi vai trò | UC-01 | Xóa cookie |
| GET | `/api/auth/toi` | Mọi vai trò | UC-01, UC-39 | Thông tin, vai trò và cờ `co_anh_dai_dien` của người đang đăng nhập |
| GET | `/api/auth/ho-so` | Mọi vai trò | UC-39 | Hồ sơ chỉ xem của chính mình: `{id, ten_dang_nhap, ho_ten, vai_tro, trang_thai, co_anh_dai_dien, tai_xe}` (`tai_xe`: `{sdt, so_gplx, hang_gplx, han_gplx}` nếu là tài xế, `null` với vai trò khác). Không có `PATCH`/`PUT /ho-so` (405) |
| PUT | `/api/auth/anh-dai-dien` | Mọi vai trò | UC-39 | multipart field `anh` (1 file): JPEG/PNG theo byte đầu, ≤ 500 KB (sai loại / rỗng → 400, > 500 KB → 413); tên file do máy chủ sinh, đổi lần sau xóa file cũ sau khi commit; trường lạ trong form bị bỏ qua; trả hồ sơ như `GET /api/auth/ho-so` |
| DELETE | `/api/auth/anh-dai-dien` | Mọi vai trò | UC-39 | Xóa ảnh đại diện và file lưu của chính mình → 204 (chưa có ảnh vẫn 204) |
| GET | `/api/auth/anh-dai-dien` | Mọi vai trò | UC-39 | Trả ảnh đại diện của chính người gọi theo cookie (`Content-Type` theo đuôi đã kiểm, `X-Content-Type-Options: nosniff`, `Cache-Control: private, no-cache`); chưa có hoặc file mất → 404 |
| PUT | `/api/auth/mat-khau` | Mọi vai trò | UC-35 | `{mat_khau_cu, mat_khau_moi}` (mới 8–200 ký tự) → 204; chỉ của chính mình, trường lạ → 400. Sai mật khẩu cũ → 422 `SAI_MAT_KHAU_CU` (không dùng 401) và **tính như một lần đăng nhập sai**: 5 lần liên tiếp khóa 15 phút (429 `KHOA_TAM`, đăng nhập cũng bị khóa); mới trùng cũ → 422 `MAT_KHAU_TRUNG`. Đổi đúng thì xóa bộ đếm; phiên đang dùng vẫn còn hạn |
| GET, POST | `/api/nguoi-dung` | QL | UC-02 | BR-57; `?vai_tro=&trang_thai=&tim=&trang=&so_dong=`; POST chỉ tạo `QUAN_LY`/`DIEU_PHOI`/`KE_TOAN` (tài xế tạo ở UC-04); trùng tên đăng nhập → 409 |
| PATCH | `/api/nguoi-dung/{id}` | QL | UC-02 | `ten_dang_nhap`, `ho_ten`, `vai_tro`, `trang_thai` (khóa/mở, mở thì xóa khóa tạm); không nhận `mat_khau`. 409: đổi vai trò/trạng thái tài khoản tài xế (làm ở UC-04), tự đổi vai trò/trạng thái của mình, khóa/hạ Quản lý hoạt động cuối cùng |
| PUT | `/api/nguoi-dung/{id}/mat-khau` | QL | UC-02 | `{mat_khau}` 8–200 ký tự → 204; xóa bộ đếm sai và khóa tạm; mọi vai trò kể cả tài xế |
| GET | `/api/cau-hinh` | QL | UC-07 | Danh sách CFG-xx (gồm CFG-08…10) |
| GET | `/api/cau-hinh/ngay-bao-truoc` | Mọi vai trò | UC-27 | CFG-02 cho giao diện tô cam giấy tờ |
| PUT | `/api/cau-hinh/{ma}` | QL | UC-07 | Ghi người sửa, thời điểm D4: CFG-07 dạng `24 giờ/liên tục` (vd `10/4`; `10/48/4` → 400); thêm CFG-19, 28…32. |
| GET, POST | `/api/bang-gia` | QL | UC-07, D2 | BR-48 (0.6): giá theo cặp kho `{kho_lay_id, kho_giao_id, don_gia_kg, cuoc_toi_thieu, hieu_luc_tu}`; trả thêm `ten_kho_lay`, `ten_kho_giao`, danh sách kèm cờ `dang_ap_dung`, `tim` theo tên kho; kho không có → 404, kho lấy = kho giao → 422 `BR-48`; trùng cặp kho + ngày → 409. Bỏ `tinh_lay`, `tinh_giao` và `GET /api/bang-gia/ten-tinh` (D2) |
| PATCH | `/api/bang-gia/{id}` | QL | UC-07 | Không ảnh hưởng đơn đã tạo (BR-32) |

### 2.2 Danh mục: xe, tài xế, nút, tuyến, khách

| Phương thức | Đường dẫn | Vai trò | UC | BR / ghi chú |
|---|---|---|---|---|
| GET | `/api/xe` | DP, KT | UC-03 | `?trang_thai=&tim=&trang=&so_dong=`; KT chỉ xem (chọn xe nhập chi phí cố định) |
| POST | `/api/xe` | DP | UC-03 | Gồm `dinh_muc_lit_100km`, `km_dong_ho` (km chỉ nhập lúc tạo); xe mới `HOAT_DONG`; biển số trùng → 409; khối lượng toàn bộ < tải trọng → 422 |
| GET | `/api/xe/{id}` | DP, KT | UC-03 | |
| PATCH | `/api/xe/{id}` | DP | UC-03 | Mọi trường trừ `km_dong_ho` (gửi lên → 400, BR-70); `trang_thai` `HOAT_DONG`/`NGUNG` (BR-11); không xóa (BR-60) |
| GET, PUT | `/api/xe/{id}/chi-phi-co-dinh/{thang}` | KT | UC-03 | `{so_tien}`; tháng dạng `YYYY-MM`; ghi `NHAT_KY_TIEN` |
| GET | `/api/tai-xe` | DP, KT | UC-04 | KT chỉ xem (quyết toán lương, hiệu suất) |
| POST | `/api/tai-xe` | DP | UC-04 | Tạo kèm tài khoản vai trò TX |
| GET | `/api/tai-xe/{id}` | DP, KT | UC-04 | KT chỉ xem |
| PATCH | `/api/tai-xe/{id}` | DP | UC-04 | BR-60 |
| GET, POST | `/api/phu-xe` | DP (QL) | UC-43 (D5) | BR-104: `{ma, ho_ten, sdt, cccd, ngay_vao_lam, kho_goc_id?}`; không bằng lái, không tài khoản; trùng SĐT / CCCD / mã → 409 `SDT_TRUNG` / `CCCD_TRUNG` / `MA_TRUNG`; `?trang_thai=&tim=` |
| GET, PATCH | `/api/phu-xe/{id}` | DP (QL) | UC-43 (D5) | Không xóa, chỉ `trang_thai: NGUNG`; còn chuyến `LAP`/`DA_CHOT`/`DANG_CHAY` → 422 `BR-104` |
| POST | `/api/phu-xe/{id}/nghi`, `/san-sang` | DP (QL) | D5 | BR-105: Điều phối bấm hộ, ghi lịch sử (`doi_tuong = PHU_XE`); nghỉ tự hết sau CFG-32 giờ |
| GET, POST | `/api/nut` | DP | UC-05 | Tỉnh hoặc kho, có tọa độ; tìm theo tên hoặc tỉnh |
| PATCH | `/api/nut/{id}` | DP | UC-05 | Sửa tên, tọa độ; nút đã có đơn thì không đổi tỉnh (422). 0.6 (story D1): mọi nút là kho, có `dia_chi`, `trang_thai`; mỗi khu vực (cột `tinh`) một kho đang dùng (409 `KHO_TRUNG_KHU_VUC`); ngừng khi còn đơn chưa xong hoặc chuyến chưa chạy xong qua kho → 422 `BR-60` |
| GET, POST | `/api/tuyen` | DP | UC-05 | Body gồm danh sách nút có thứ tự (phút, km, điểm nghỉ), định mức, lương khoán; BR-66 chặn > 10 giờ; trả kèm cảnh báo BR-20. D5: `dm_luong_phu_xe` (mặc định 0) chỉ Quản lý gửi được, Điều phối gửi → 403 (cả PATCH, tạo tuyến về) |
| GET, PATCH | `/api/tuyen/{id}` | DP | UC-05 | BR-60, BR-66; thay danh sách nút chỉ khi tuyến chưa có chuyến (khác `HUY`), không thì 409. 0.6: trả `tuyen_ve_id`; ngừng tuyến còn chuyến `LAP`/`DA_CHOT`/`DANG_CHAY` → 422 `BR-60` |
| POST | `/api/tuyen/{id}/tuyen-ve` | DP | D1 | `{ma, ten, dm_*?}`: tạo tuyến về (kho ngược, phút/km tính lại, định mức bỏ trống thì chép); hai tuyến trỏ nhau; đã có → 409 `DA_CO_TUYEN_VE`; mã trùng → 409 |
| GET | `/api/khach-hang` | DP, KT | UC-06 | `?trang_thai=&tim=&trang=&so_dong=`; tìm theo tên hoặc SĐT; KT chỉ xem (công nợ UC-25) |
| POST | `/api/khach-hang` | DP | UC-06 | SĐT chuẩn hóa về `0` + 9–10 số (BR-59) |
| GET | `/api/khach-hang/{id}` | DP, KT | UC-06 | |
| PATCH | `/api/khach-hang/{id}` | DP | UC-06 | `trang_thai` `HOAT_DONG`/`NGUNG`; không xóa (BR-60) |
| GET | `/api/canh-bao` | DP (QL) | UC-27 | Không tham số (tham số lạ → 400). Trả `{cau_hinh: {ngay_bao_truoc, nguong_tre_phut, gio_cho_ghep}, giay_to, chuyen_tre, su_co_mo, don_sap_qua_han, thieu_gps, so_viec}`. `giay_to` `[{doi_tuong: XE\|TAI_XE, id, ten, loai: DANG_KIEM\|BAO_HIEM\|GPLX, han, con_ngay, het_han}]`: xe, tài xế `HOAT_DONG` có hạn ≤ hôm nay + CFG-02 (BR-21), hạn gần trước. `chuyen_tre` `[{chuyen_id, ma_chuyen, bien_so, ten_tai_xe, tre_phut, ket_thuc_dang_chay, chong}]`: chuyến `DANG_CHAY` có cờ `TRE` hoặc `CHONG_LICH` (cách tính UC-32, BR-73); `tre_phut`: có cờ `TRE` thì là số phút của kho trễ nhiều nhất (kho làm bật cờ, luôn dương), chỉ chồng lịch thì như bảng chuyến (kho tới gần nhất, âm là sớm). `su_co_mo` `[{su_co_id, chuyen_id, ma_chuyen, bien_so, ten_tai_xe, loai, ghi_chu, luc}]`, cũ trước. `don_sap_qua_han` `[{don_id, ma_don, ten_khach, tinh_lay, tinh_giao, han_giao, con_phut, qua_han}]`: đơn `CHO_GHEP` còn dưới CFG-10 giờ tới hạn (gồm đã quá hạn). `thieu_gps` `[{chuyen_id, ma_chuyen, ten_tai_xe, so_luot, luc_gan_nhat}]`: lượt quét thiếu GPS (BR-43) của chuyến đang chạy hoặc kết thúc trong 24 giờ |

### 2.3 Đơn hàng

| Phương thức | Đường dẫn | Vai trò | UC | BR / ghi chú |
|---|---|---|---|---|
| POST | `/api/don/tinh-cuoc` | DP | UC-08 | Tính thử, không lưu (BR-46…48) |
| POST | `/api/don` | DP | UC-08, D2 | Đơn kho → kho (0.6): `{khach_hang_id, mo_ta?, kg, m3, so_kien, nut_lay_id (kho gửi), nguoi_lien_he_lay?, sdt_lay, nut_giao_id (kho nhận), nguoi_nhan, sdt_nhan, han_giao, kho_nhan_hang_luc?, nguoi_nhan_tai_kho?}`; không còn địa chỉ, tọa độ, khung giờ lấy (gửi → 400). Kho gửi = kho nhận, hạn ≤ lúc tạo → 422 `BR-31`; kho ngừng → 422 `BR-60`; không có tuyến đang hoạt động đi qua kho gửi rồi kho nhận → 422 `BR-31` "Chưa có tuyến …"; giờ kho nhận hàng ở tương lai → 422 `BR-112`. Tạo `CHO_GHEP`, chốt cước ngay theo giá cặp kho (BR-32, 48); thiếu giá → 422 `BR-48`. Đơn trả thêm `ten_kho_lay`, `ten_kho_giao`, `kho_nhan_hang_luc`, `nguoi_nhan_tai_kho` |
| POST | `/api/don/{id}/kho-nhan-hang` | DP (QL) | D2 | BR-112: `{kho_nhan_hang_luc, nguoi_nhan_tai_kho}`; chỉ khi `CHO_GHEP`/`DA_GHEP` (khác → 409 `BR-112`); giờ ở tương lai → 422 `BR-112` |
| GET | `/api/don` | DP, KT | UC-08 | Lọc `trang_thai`, `khach_hang_id`, `tu`, `den`, `sap_qua_han`. Mỗi đơn kèm `trang_thai_chuyen` (chuyến đang ghép, null nếu chưa ghép) để giao diện ẩn Sửa / Hủy khi chuyến không còn `LAP` (UC-10, BR-33, 34) |
| GET | `/api/don/{id}` | DP, KT | — | Kèm lịch sử trạng thái, các lần ghép, đã lấy hàng hay chưa |
| PATCH | `/api/don/{id}` | DP | UC-10 | BR-33: chỉ khi `CHO_GHEP`/`DA_GHEP` (đơn đang ghép: chuyến phải `LAP`, không thì 409 `BR-33`); gửi trường nào sửa trường đó, không sửa khách, kho gửi / nhận, không có địa chỉ, khung giờ (→ 400); kiểm lại BR-31; tính lại cước từ bản sao giá, cước đổi thì ghi nhật ký tiền (BR-62); đang ghép thì kiểm BR-67, vi phạm → 422 `VI_PHAM_SUA` |
| POST | `/api/don/{id}/huy` | DP | UC-10, UC-22 | BR-34, cần `ly_do` (1–300 ký tự); `CHO_GHEP` → `HUY`; đơn đã có lượt quét `LAY` (giao lại sau khi lấy) → 422 `BR-34`; `DA_GHEP` ở chuyến `LAP` tự gỡ rồi hủy (gỡ làm đơn khác vi phạm → 422 `VI_PHAM_HUY`), chuyến đã chốt → 409; trạng thái khác → 409 `BR-34`. `THAT_BAI` (chuyến đã kết thúc): chưa có lượt quét `LAY` → `HUY`, đã có → 422 `BR-34` (UC-22) |
| – | ~~`/api/don/{id}/phieu`~~ | DP | UC-08, UC-19 | Bỏ endpoint (Tài chốt 04/11): phiếu gửi hàng là **trang in ở frontend** `/dieu-phoi/don/{id}/phieu`, đọc `GET /api/don/{id}`, vẽ QR bằng gói `qrcode` (QR chỉ chứa mã đơn), in bằng Ctrl+P |
| GET | `/api/don/can-xu-ly` | DP | UC-22 | Đơn `THAT_BAI` kèm `da_lay`, `so_lan_giao_tb_khach`, `nguong` (CFG-04), `ly_do_cuoi` (lý do của lần vào `THAT_BAI` gần nhất trong lịch sử trạng thái, gồm cả "Sự cố xe: …" khi kết thúc do sự cố; không có thì lấy lý do lượt quét), `cho_chuyen_xong`. **D6:** `so_lan_giao_tb_khach` đếm mọi lần giao không được phía `KHACH` + `VAN_CHUYEN` cộng số lần kho vẫn từ chối (BR-37, tên trường giữ như cũ); thêm `o_kho_nhan` (hàng đang ở kho nhận, BR-89), `tren_xe_su_co` (BR-69) |
| POST | `/api/don/{id}/ghep-lai` | DP | UC-22 | Giao lại: `THAT_BAI → CHO_GHEP` (BR-36, 37, 69); `{han_giao?, nut_giu_id?}` (0.6: nơi giữ hàng là kho); khi ghép đã hết hiệu lực (D6: giao không được thì hết ngay lúc dỡ ở kho; không lấy được thì chờ chuyến kết thúc, không thì 409 `BR-36`); đạt CFG-04 lần giao không được → 422 `BR-37`; hàng còn trên xe sự cố → 422 `BR-69`; đã lấy (có lượt quét `LAY`) thì kho giữ là kho đã ký giữ (không gửi thì dùng kho đó, gửi kho khác → 422 `BR-69`; dữ liệu cũ chưa có kho giữ thì bắt buộc gửi); kho giữ là kho nhận → 422 `BR-89` (dùng kho nhận lại hoặc trả hàng); chưa lấy gửi nơi giữ → 422 `BR-69`; hạn mới kiểm BR-31; cước giữ nguyên |
| POST | `/api/don/{id}/tra-hang` | DP | UC-22, D6 | Trả hàng (BR-90, story D6 quyết định 3): **chính đơn gốc đổi chiều** – `chieu_tra = true`, `nut_giao_goc_id` = kho nhận cũ, `nut_giao_id` = kho gửi, lấy ở kho giữ, `han_giao` = bây giờ + 365 ngày (không hạn, đơn có hạn ưu tiên), cước giữ, `THAT_BAI → CHO_GHEP`. Đơn còn `DA_LAY` trên xe → 422 `BR-90`; chưa lấy → 422 `BR-36`; trên xe sự cố → 422 `BR-69`; không có tuyến `HOAT_DONG` đi qua kho giữ rồi tới kho gửi → 422 `BR-90`, `chi_tiet[0] = {goi_y: "TAO_TUYEN_VE", nut_giu_id, nut_gui_id}`. Quét giao ở kho gửi → `TRA_HANG`, không phải thu. Đơn trả không hủy được (422 `BR-90`). Body `{ly_do?}` |
| POST | `/api/don/{id}/kho-nhan-lai` | DP | D6 | BR-89: hàng ở kho nhận (`nut_giu_id = nut_giao_id`, không phải đơn trả), kho nhận lại. Multipart `ten_nguoi_nhan`, `anh` (0–5), `chu_ky` (PNG); thiếu cả ảnh lẫn chữ ký hoặc thiếu tên → 422 `BR-89`; hàng không ở kho nhận → 422 `BR-89`; đạt ngưỡng → 422 `BR-37`. Thành công: lượt quét `GIAO` gắn vào lần ghép đã chở tới (công nợ đọc bằng chứng ở đây; người ghi ở lịch sử), ghép `DA_GIAO`, đơn `DA_GIAO`, sinh phải thu (BR-56). Chuyến đó đã quyết toán → thêm dòng `doanh_thu_ghi_sau` (BR-113), số đã khóa giữ nguyên |
| POST | `/api/don/{id}/kho-van-tu-choi` | DP | D6 | BR-37, 89: `{ly_do}` (1–300); đơn giữ `THAT_BAI`, `so_lan_kho_tu_choi + 1` (đếm vào BR-37), lịch sử ghi "Kho vẫn từ chối: …". Điều kiện như `kho-nhan-lai` |

### 2.4 Chuyến (lõi)

| Phương thức | Đường dẫn | Vai trò | UC | BR / ghi chú |
|---|---|---|---|---|
| GET | `/api/chuyen/xe-kha-dung`, `/api/chuyen/tai-xe-kha-dung` | DP | UC-11 | `?tuyen_id=&khoi_hanh=` (có múi giờ), tài xế thêm `&xe_id=` không bắt buộc để lọc BR-14. Trả **mọi** xe / tài xế kèm `vi_tri` (nơi đứng lúc rời đi, D1), `kha_dung` và `ly_do: [{ma, thong_diep}]` (xe: BR-11…13, 16, 74; tài xế: `TAI_XE_NGUNG`, BR-14, 15, 17, 18, 75, 84 khi có `xe_id`), khả dụng xếp trước. D4 (BR-110): tài xế thêm `canh_bao: [{ma, thong_diep}]` (BR-110 chưa quen tuyến, BR-111 / BR-19 giờ làm việc; không chặn), `quen_tuyen`, `phut_lai_con` (phút lái còn trong 24 giờ quanh chuyến, âm khi đã vượt BR-18); sắp khả dụng → quen tuyến → còn nhiều giờ lái → tên. **D4 PR B:** thêm `trang_thai_nhan` (`DANG_CHAY`/`SAN_SANG`/`NGHI`/`CHO_TRA_LOI` lúc chuyến bắt đầu, BR-85), người đang nghỉ có lý do `BR-87`; `goi_y` + `som_nhat` (BR-86: vừa xong ở đúng kho đầu, trả lời chạy tiếp, đạt điều kiện), gợi ý xếp ngay sau khả dụng. BR-18 xét **24 giờ liên tiếp** theo đoạn lái của lịch trình (chuyến đã xong dùng giờ lái thật BR-83); BR-19 0.6 không chặn nữa |
| POST | `/api/chuyen` | DP | UC-11 | `{tuyen_id, khoi_hanh_du_kien, xe_id, tai_xe_id}` → `LAP` (BR-22), mã `CH-yyMMdd-NN` theo ngày khởi hành. Vi phạm → 422, `ma` là BR đầu tiên, `chi_tiet` đủ mọi vi phạm; tuyến `NGUNG` → 422 `TUYEN_NGUNG`; giờ đã qua → 422 `KHOI_HANH_DA_QUA`. 0.6: kho đầu = nơi xe đứng (BR-74), tài xế cùng nơi (BR-75), xe ở bãi thì đi từ bãi; khoảng chiếm xe +`CFG-27`, người +`CFG-05` (BR-76); kiểm cả chuyến kế tiếp; xe còn hàng sau sự cố → 422 `BR-68` D4: kiểm thêm BR-84 (đợt làm việc ≤ CFG-31 giờ, nghỉ dưới CFG-19 giờ là chung đợt); kết quả 201 có `canh_bao_gio: [{ma, thong_diep}]` (BR-110 chưa quen tuyến, BR-19 / BR-111 giờ làm việc) – chỉ cảnh báo, vẫn lập. |
| POST | `/api/chuyen/dieu-xe` | DP | D1 | BR-77: `{xe_id, tai_xe_id, khoi_hanh_du_kien, den_nut_id? (trống = về bãi), phut_du_kien, km_du_kien, ly_do}`; chuyến `loai=DIEU_XE`, không tuyến, không đơn, lập xong ở `DA_CHOT` (định mức, lương 0); kiểm vị trí, trùng lịch, giờ lái |
| GET | `/api/chuyen` | DP, KT | UC-11, UC-32 | Lọc trạng thái, ngày, tuyến; `tu_khoa` (≤ 100 ký tự) khớp một phần mã chuyến, biển số, tên tài xế, không phân biệt hoa thường (UC-32-AC15). `?ngay=` trả **bảng chuyến trong ngày**: % đầy, tiến độ "đã xong/tổng điểm", cờ trễ (CFG-09), sự cố mở, đơn thất bại, chưa quyết toán | **UC-32 (đã làm):** có `ngay` thì mỗi chuyến kèm `theo_doi` `{xong, tong, ty_le_lap_day, co, chong, diem, tre_phut, vi_tri, ket_thuc_dang_chay}`; cờ `TRE` (quét trễ quá CFG-09), `SU_CO`, `THAT_BAI`, `CHUA_QUYET_TOAN`, `CHONG_LICH` (BR-73). Thêm 11/11 cho giao diện v2: `diem` là trạng thái từng điểm dừng theo thứ tự lịch trình (`XONG` / `THAT_BAI` / `DANG_TOI` / `CHUA`; điểm giao bị bỏ vì không lấy được và điểm của đơn thất bại do kết thúc sự cố tính `THAT_BAI`; `DANG_TOI` chỉ khi `DANG_CHAY`); `tre_phut` là trễ của lượt quét gần nhất so ETA kế hoạch, âm là sớm, `null` khi chưa quét; `vi_tri` `{lat, lng, luc, nut}` của lượt quét mới nhất có GPS, `null` khi chưa có (vị trí lúc quét, không theo dõi liên tục); `ket_thuc_dang_chay` là kết thúc dự kiến khi đang chạy (BR-73, cùng giá trị với chi tiết chuyến), `null` khi chuyến không `DANG_CHAY` (thêm 12/11 để bảng ngày hiện giờ mới của chuyến trễ).
| GET | `/api/chuyen/{id}` | DP, KT | UC-13, UC-32 | UC-13 đã làm tổng quan + thẻ Hàng (cùng dạng với kết quả ghép ở mục 3.1). Đủ 5 thẻ ở UC-32: tổng quan, hàng (tải, thể tích, % đầy), lịch trình (điểm dừng suy ra theo BR-63; ETA kế hoạch từ khi chốt, giờ quét thực tế, độ trễ; kết thúc dự kiến khi đang chạy theo BR-73), dòng thời gian (km, lượt quét, chi phí, sự cố), tiền | **UC-32 (đã làm):** mỗi điểm lịch trình thêm `eta_ke_hoach`, `thuc_te` (giờ quét đầu tiên), `ket_qua` (`BO` = không lấy được nên bỏ điểm giao), `tre_phut`, `lat`, `lng` (tọa độ nút, vẽ bản đồ; nút chưa có tọa độ thì null); thêm `co`, `chong`, `ket_thuc_dang_chay` (BR-73), `ket_thuc_bat_thuong`, `ly_do_ket_thuc`, `km_bat_dau`, `km_ket_thuc`, `dong_thoi_gian` (`noi_dung` là chữ tiếng Việt, không hiện mã trạng thái / mã quét), `tien` (`dinh_muc`, `luong`, `tam_ung_hieu_luc`, `doanh_thu`), `su_co`. **D2:** mỗi điểm thêm `roi` (giờ rời kho), `phut_dung`; `eta` = giờ tới kho (việc cùng kho chung giờ); thẻ Hàng là tải lớn nhất theo đoạn (mục 2.1); `chua_ghi_kho_nhan` = mã đơn đã ghép chưa ghi kho nhận hàng khi `LAP`, `DA_CHOT` (BR-112, chốt vẫn được; có cả trong kết quả ghép / chốt). **D3:** `diem_dung` (từ lúc bắt đầu chuyến, như trang tài xế; chưa có thì null), `tai_hien_tai` khi `DANG_CHAY` (BR-97); cờ `TRE` và `ket_thuc_dang_chay` theo độ trễ ở kho tới gần nhất (BR-73). Đơn thất bại của chuyến đã kết thúc vẫn nằm trong `don`. Các trường này không có trong kết quả ghép / gỡ / chốt. D4: `canh_bao_gio` của tài xế khi chuyến `LAP` / `DA_CHOT` (rỗng ở trạng thái khác). **D4 PR B:** `gio_lai_that` `{du_kien, tinh, sua}` (phút, chuyến đã xong), `tu_choi` `{ten_tai_xe, ly_do, qua_dien_thoai, luc}` (lần chờ xác nhận), `don_cho_chieu_ve` (khi `LAP`/`DA_CHOT`: số đơn chờ ghép ở kho cuối giao trên tuyến về, BR-101; có cả trong kết quả chốt). D5: thêm `phu_xe_id`, `ten_phu_xe`, `phu_xe_roi_luc`, `luong_phu_xe` (đã trừ trong `lai_du_kien`, BR-106), `nhac_phu_xe` (chuyến chưa chạy không phụ xe: BR-103 nhắc / sẽ chặn, BR-108 gợi ý). Chốt: chuyến có đơn, giờ lái kho đầu → kho cuối quá CFG-15 giờ mà không phụ xe → 422 `BR-103`; tới mốc chốt được, lịch sử ghi "Chốt chuyến gần không có phụ xe"; phụ xe đang gán kiểm lại như lúc gán |
| GET | `/api/chuyen/{id}/goi-y-them` | DP | D3 | BR-79…82: `{kho, dang_o_kho, giao_cho, khong_nen_ghe, cho_toi, don, don_them}`. `kho` null khi xe giữa hai kho / chuyến không chạy (`don` rỗng). `don` chỉ gồm đơn thêm được (BR-79: kho lấy là kho đang đứng hoặc phía trước, kho nhận đã có điểm dừng phía sau, còn chỗ mọi đoạn, `CHO_GHEP`), mỗi đơn `{don_id, ma_don, kho_lay, kho_nhan, kg, m3, han_giao, cuoc_them, them_diem_dung, tre_them_phut, canh_bao[], chi_xem}`, sắp sát hạn → không thêm điểm dừng → cước cao; `chi_xem` (BR-80) khi lấy ở kho đang đứng còn đơn giao chưa xử lý; `khong_nen_ghe` khi trống dưới `CFG-26`; `cho_toi` = giờ tài xế được tự rời (BR-80); `don_them` = đơn đã thêm khi đang chạy (gỡ được khi `DA_GHEP`) |
| POST | `/api/chuyen/{id}/them-don` | DP | D3 | JSON `{don_id, ly_do?}`. Khóa chuyến, kiểm lại lúc bấm: xe giữa hai kho → 422 `BR-99`; sai điều kiện / hết chỗ (cả khi Điều phối khác vừa thêm) → 422 `BR-79`; chỉ xem trước → 422 `BR-80`; có `canh_bao` trễ hạn mà không `ly_do` → 422 `BR-82` (`chi_tiet` liệt kê). Được: ghép, đơn `DA_GHEP` (lịch sử "Thêm khi xe đang chạy[: lý do]"), kho lấy chưa có thì thêm điểm dừng (BR-81), giờ dự kiến kho chưa tới và kết thúc dự kiến tính lại. Trả như `GET /api/chuyen/{id}`. Chuyến không `DANG_CHAY` → 409 |
| POST | `/api/chuyen/{id}/go-don-them` | DP | D3 | JSON `{don_id}`. BR-99: chỉ đơn thêm khi đang chạy, còn `DA_GHEP`; đơn ghép từ lúc lập hoặc đã lấy → 422 `BR-99`. Đơn về `CHO_GHEP`, kho hết việc thì bỏ điểm dừng |
| GET | `/api/chuyen/xe-cho` | DP | D4 | BR-101: xe đang đứng ở kho, không có chuyến `LAP`/`DA_CHOT`/`DANG_CHAY`: `[{xe_id, bien_so, kho, cho_tu, phut_cho, don_cho_tai_kho, kho_gan: [{tuyen, kho, don_cho, chi_phi_chay_rong}]}]`. Kho gần = kho cuối của tuyến hoạt động bắt đầu ở kho xe đứng; chi phí chạy rỗng = định mức dầu + cầu đường của tuyến (chuyến 0 đơn). Không có mốc giờ |
| POST | `/api/chuyen/tai-xe/{tai_xe_id}/san-sang` | DP | D4 | BR-85: bấm "Sẵn sàng nhận chuyến" hộ tài xế, lịch sử ghi "qua điện thoại" → 204 |
| PUT | `/api/chuyen/{id}/gio-lai-that` | DP | D4 | BR-83: `{phut, ly_do}` (lý do bắt buộc, trống → 400); chuyến chưa xong → 422 `BR-83`; ghi lịch sử số cũ → mới. BR-18, đợt làm việc dùng số đã sửa |
| POST | `/api/chuyen/{id}/tu-choi` | DP | D4 | BR-87: ghi hộ từ chối `{ly_do}` (qua điện thoại); chuyến không `LAP`/`DA_CHOT` → 422 `BR-87`; đã có lần chờ → 409 |
| POST | `/api/chuyen/{id}/tu-choi/xac-nhan`, `/tu-choi/bac` | DP | D4 | Xác nhận `{tai_xe_id}` = người thay, qua bộ lọc tài xế như đổi tài xế (BR-14…18, 75, 84, 87) cả khi `DA_CHOT`, không đạt → 422 kèm `chi_tiet`; bác: tài xế giữ chuyến. Không có lần chờ → 409 |
| GET | `/api/chuyen/{id}/phu-xe-kha-dung` | DP | D5 | BR-105: phụ xe đang làm kèm `vi_tri`, `kha_dung`, `ly_do` (BR-75 kho đầu, BR-17 trùng lịch / chưa đủ CFG-05, BR-84 đợt, BR-105 đang nghỉ; không xét giờ lái), `goi_y` (người cũ vừa xong ở đúng kho đầu); khả dụng, gợi ý đứng trước |
| PUT | `/api/chuyen/{id}/phu-xe` | DP | D5 | `{phu_xe_id}` (null = bỏ). Chỉ `LAP`/`DA_CHOT`, không thì 422 `BR-107`; không đạt lọc → 422 kèm `chi_tiet`; bỏ phụ xe của chuyến đã chốt quá mốc → 422 `BR-103`; chuyến đã chốt: `luong_phu_xe_chot` theo tuyến |
| POST | `/api/chuyen/{id}/phu-xe/roi` | DP | D5 | BR-107: `{nut_id, ly_do}` khi `DANG_CHAY`; phụ xe sang nghỉ, vị trí = kho rời (chỉnh tay), xe chạy tiếp không phụ xe; không còn phụ xe → 422 |
| POST | `/api/chuyen/{id}/khong-them` | DP | D3 | BR-80: ghi `khong_them_luc` ở kho đang đứng, tài xế rời được ngay; xe chưa ở kho → 422 `BR-80` |
| GET | `/api/chuyen/{id}/xe-kha-dung`, `/tai-xe-kha-dung` | DP | UC-12 | Như trên, cho chuyến đã có: không trùng lịch với chính nó, xe phải chở đủ đơn đang ghép (BR-01, 02); tài xế mặc định xét hạng theo xe hiện tại, `?xe_id=` để xét theo xe sắp đổi |
| PUT | `/api/chuyen/{id}/phan-cong` | DP | UC-12 | `{xe_id, tai_xe_id}`; chỉ khi `LAP`; kiểm BR-11…18, 84 và BR-67; 0.6: BR-74, 75 (vị trí), BR-68 (hàng trên xe). Kết quả có `canh_bao_gio` như chi tiết chuyến |
| GET | `/api/chuyen/{id}/don-phu-hop` | DP | UC-13 | Đơn `CHO_GHEP` đã lọc BR-03, 04 (nút lấy = nơi giữ hàng nếu có, BR-69), hạn giao gần trước, tối đa 200 |
| POST | `/api/chuyen/{id}/ghep` | DP | UC-13 | **Chi tiết ở mục 3.1** |
| POST | `/api/chuyen/{id}/go` | DP | UC-13 | `{don_ids}`; kiểm lại cả chuyến (BR-67); ghép hết hiệu lực, đơn `→ CHO_GHEP`. Trả như 3.1. Gỡ làm đơn khác vi phạm → 422 `VI_PHAM_GO` (`chi_tiet` như 3.1); đơn không đang ghép trong chuyến → 422 `DON_KHONG_THUOC_CHUYEN`; chuyến không `LAP` → 409 `BR-09` |
| POST | `/api/chuyen/{id}/chot` | DP | UC-15 | Body tùy chọn `{xac_nhan_chay_rong, xac_nhan_lai_am, kho_cuoi_id}` (mặc định false / trống). 0.6: kho cuối mặc định kho giao xa nhất, chọn được kho xa hơn (gần hơn → 422 `KHO_CUOI_SAI`), chuyến 0 đơn phải chọn (422 `BR-23`); định mức theo đoạn chạy; đứt chuỗi → 422 `VI_PHAM_CHOT` có `BR-74`/`BR-75`. Kiểm lại nhóm A, B (BR-23): vi phạm → 422 `VI_PHAM_CHOT` (`chi_tiet` như 3.1); 0 đơn thiếu `xac_nhan_chay_rong` → 422 `BR-23`; lãi dự kiến âm thiếu `xac_nhan_lai_am` → 422 `BR-52` (chuyến rỗng chỉ cần xác nhận chạy rỗng). Lưu định mức, lương, ETA kế hoạch (BR-71). Trả như 3.1 (thêm `chay_rong`); chuyến không `LAP` → 409 `BR-09` D4: kiểm BR-18 (24 giờ liên tiếp), BR-84 trong `chi_tiet` của `VI_PHAM_CHOT`. |
| POST | `/api/chuyen/{id}/mo-chot` | DP | UC-15 | BR-24: còn tạm ứng `HIEU_LUC` → 409 `BR-24`. Về `LAP`, xóa số đã chốt và ETA kế hoạch. Trả như 3.1; chuyến không `DA_CHOT` → 409 `BR-09` |
| POST | `/api/chuyen/{id}/huy` | DP | UC-16 | BR-25: body `{ly_do}` bắt buộc, 1–300 ký tự (thiếu, rỗng, trường lạ → 400). Chuyến không ở `LAP`/`DA_CHOT` hoặc còn tạm ứng `HIEU_LUC` → 409 `BR-25`. Ghép hết hiệu lực, đơn → `CHO_GHEP`, lý do lưu ở lịch sử trạng thái chuyến và đơn. Trả như 3.1 |
| POST | `/api/chuyen/{id}/cho-bat-dau` | DP | D1 | BR-26: `{ly_do}`; chuyến `DA_CHOT` được tài xế bắt đầu ngoài khung giờ; ghi lịch sử. Chi tiết chuyến (`GET /api/chuyen/{id}`) trả `cho_bat_dau_ngoai_khung` (true khi đã cho; `mo-chot` đặt lại false); màn chi tiết chuyến có nút "Cho bắt đầu ngoài giờ" + ô lý do |
| POST | `/api/chuyen/{id}/ket-thuc-su-co` | DP | UC-32 | Chỉ khi `DANG_CHAY` (không thì 409 `BR-68`); `{ly_do, km_ket_thuc?, nut_dung_id}` (BR-68; 0.6 nơi dừng bắt buộc, vị trí xe và người theo kho này, đơn đã lấy có `xe_giu_id`), lý do 1–300 ký tự; km phải > km bắt đầu (422 `BR-70`), có thì cập nhật km xe; đơn `DA_GHEP`, `DA_LAY` → `THAT_BAI` lý do "Sự cố xe: …", ghép hết hiệu lực (BR-36); chuyến `HOAN_THANH`, `ket_thuc_bat_thuong`, kết thúc dự kiến = giờ kết thúc thực tế. Trả chi tiết như `GET /api/chuyen/{id}` |
| POST | `/api/su-co/{id}/dong` | DP | UC-32 | `{cach_xu_ly}` 1–500 ký tự; sự cố `MO → DONG`; đã đóng → 409 `SU_CO_DA_DONG`. Router `router_su_co` trong module chuyến |
| GET | `/api/vi-tri?doi_tuong=XE\|TAI_XE&doi_tuong_id=&luc=` | DP | D1 | Vị trí suy từ chuyến và lần chỉnh tay: `{loai: KHO\|BAI\|TREN_DUONG, nut_id, noi, luc}` (BR-74, 75) |
| POST | `/api/vi-tri/chinh` | DP | D1 | BR-77: `{doi_tuong, doi_tuong_id, nut_id? (trống = bãi), ly_do}` → 201, lưu lịch sử; đang có chuyến `DANG_CHAY` → 422 `BR-77` |
| POST | `/api/vi-tri/do-hang` | DP | D1 | BR-68, 69: `{xe_id, nut_id}` dỡ hàng còn trên xe sự cố, nơi giữ = kho; xe không ở kho đó → 422 `BR-69`; trả `{so_don}` |
| GET | `/api/chuyen/{id}/du-doan-tre` | DP | UC-30 | `{co_du_doan, xac_suat, muc, yeu_to: [{ma, ten, huong, gia_tri}], nguon}`; lỗi, chưa có mô hình hoặc chuyến hủy → `{ "co_du_doan": false }` |
| GET | `/api/du-doan-tre?ngay=YYYY-MM-DD` | DP | UC-30 | `ngay` bắt buộc (thiếu hoặc sai dạng → 400). Trả `{du_lieu: [{chuyen_id, ma_chuyen, muc, xac_suat}]}` cho chuyến khởi hành dự kiến trong ngày (giờ VN) ở `LAP`, `DA_CHOT`, `DANG_CHAY`, sắp theo giờ khởi hành; mô hình thiếu/hỏng → `{du_lieu: []}` (KT-08) |

### 2.5 Tài xế: chuyến, quét mã, sự cố

| Phương thức | Đường dẫn | Vai trò | UC | BR / ghi chú |
|---|---|---|---|---|
| GET | `/api/toi/chuyen` | TX | UC-17 | Chỉ chuyến của mình (BR-58). `?nhom=can_lam` (mặc định: `DA_CHOT`, `DANG_CHAY`, đang chạy lên đầu) \| `da_xong` (`HOAN_THANH`, `DA_QUYET_TOAN`, mới nhất trước); không bao giờ có `LAP`, `HUY`; mỗi dòng có `so_don`, không có tiền |
| GET | `/api/toi/chuyen/{id}` | TX | UC-17 | Lịch trình theo BR-63 (D2: từng việc kèm `eta` = giờ tới kho, `roi`, `phut_dung`; việc cùng kho liền nhau), đơn ở từng việc (người liên hệ, SĐT, hàng, hạn, trạng thái đơn; bỏ địa chỉ, khung giờ lấy ở 0.6, `da_lay` = đã quét lấy trong chính chuyến này); giờ là ETA kế hoạch lưu lúc chốt (BR-71), chưa lưu thì tính lại; có `luong_tai_xe_chot`, không có cước/lãi/định mức. Chuyến người khác, `LAP`, `HUY`, id không có → cùng 404. **D3:** thêm `diem_dung` (`[{nut_id, nut, thu_tu, gio_du_kien, gio_toi_moi, toi_luc, roi_luc, tre_phut, tre}]`, kho sau lùi theo độ trễ ở kho tới gần nhất), `tai_hien_tai` khi `DANG_CHAY` (BR-97: `tren_xe_kg/m3`, `giu_cho_kg/m3`, `con_nhan_kg/m3`, `cap_nhat_luc`) D5: `ten_phu_xe`, `sdt_phu_xe` (phụ xe đi cùng; rời giữa đường thì trống). **D6:** mỗi việc có `tra_hang` (lần ghép chở đơn trả về kho gửi: nhận ở kho giữ gọi người nhận cũ, giao ở kho gửi gọi người gửi, không hạn); đơn đã thành đơn trả xem trên chuyến đi cũ thì `han_giao` = null |
| POST | `/api/toi/chuyen/{id}/bat-dau` | TX | UC-18 | multipart: `km_bat_dau`, `anh_dong_ho`; BR-26 (0.6: trong [dự kiến − `CFG-33`, dự kiến + `CFG-34`], đi từ bãi tính theo giờ rời bãi, ngoài khung cần `cho-bat-dau`; vị trí BR-74, 75 và khoảng cách sau chuyến trước theo giờ thật BR-76; 0.5: đúng ngày khởi hành theo giờ VN, gồm BR-11…15 – vi phạm liệt kê trong `chi_tiet`), BR-70 (km ≥ km sàn của xe). Trả chi tiết chuyến như `GET /api/toi/chuyen/{id}`. Không phải chuyến của mình → 404; không ở `DA_CHOT` → 409. **D3:** tạo bảng `diem_dung` (mỗi kho có việc một dòng, giờ tới dự kiến theo lịch trình) D4: BR-84 tính đợt làm việc với giờ bấm bắt đầu (chuyến trước xong thật trễ làm đợt quá CFG-31 giờ → 422 `BR-84`, đổi người). |
| POST | `/api/toi/chuyen/{id}/ket-thuc` | TX | UC-18 | multipart: `km_ket_thuc`, `anh_dong_ho`; BR-28 (còn đơn → 422, `chi_tiet` có `ma_don`), BR-70 (km > km bắt đầu, cập nhật `km_dong_ho` xe), rồi xử lý BR-36. Không ở `DANG_CHAY` → 409. **Ảnh** (mọi API có ảnh): JPEG/PNG theo nội dung file, sai → 400; > 500 KB → 413 |
| POST | `/api/toi/chuyen/{id}/toi-kho` | TX | D3 | BR-98: JSON `{nut_id, lat?, lng?}`; giờ máy chủ (gửi giờ, trường lạ, nửa tọa độ → 400). `nut_id` phải là kho kế tiếp trong lộ trình và đã rời kho trước, sai → 409 `BR-98`; ghi `tre_phut` = giờ tới − giờ tới dự kiến (BR-73). Chuyến người khác → 404, không `DANG_CHAY` → 409. Trả chi tiết như `GET /api/toi/chuyen/{id}` **PR B (BR-99):** `nut_id` là kho sau mà các kho bỏ qua chỉ còn việc nhận đơn thêm khi đang chạy → đơn đó về `CHO_GHEP` (lý do `BR-99: xe không ghé kho …`, Điều phối có thông báo `DON_BO_KHO`), bỏ điểm dừng; còn việc khác → 409 `BR-98`. `diem_dung[].bo_qua_duoc` cho biết kho nào bỏ được |
| GET | `/api/toi/nhan-chuyen` | TX | D4 | BR-85: `{trang_thai, hoi: {chuyen_id, ma_chuyen, han} \| null, nghi_den}`; hỏi "chạy tiếp hay nghỉ" trong `CFG-20` phút sau chuyến vừa xong (hết giờ lái BR-18 thì không hỏi, nghỉ) |
| POST | `/api/toi/chuyen/{id}/tiep-tuc` | TX | D4 | `{chay_tiep}`; chỉ chuyến xong gần nhất của mình (khác → 404); đã trả lời → 409; quá hạn hoặc hết giờ lái → 422 `BR-85` |
| POST | `/api/toi/san-sang` | TX | D4 | Hết nghỉ (BR-85); tự hết sau `CFG-32` giờ kể từ lúc xong |
| POST | `/api/toi/chuyen/{id}/tu-choi` | TX | D4 | BR-87: `{ly_do}` → 204, chờ Điều phối; chỉ chuyến `DA_CHOT` của mình (chuyến `LAP` tài xế chưa thấy → 404, Điều phối ghi hộ); đang chạy → 422; đã gửi → 409. Chi tiết chuyến của tài xế thêm `tu_choi_cho` |
| POST | `/api/toi/chuyen/{id}/roi-kho` | TX | D3 | BR-98: JSON `{lat?, lng?}`; chưa tới kho nào → 409; còn đơn của kho đang đứng chưa quét (giao: `DA_LAY`; nhận: `DA_GHEP`) → 422 `BR-98`, `chi_tiet` có `ma_don` – quét hoặc báo không lấy / giao được kèm lý do rồi mới rời. **PR B (BR-80):** kho có đơn giao, giao xong, còn đơn thêm được, Điều phối chưa bấm "Không thêm" và chưa thêm đơn lấy ở kho này → 422 `BR-80` tới khi đủ `CFG-12` phút từ lúc xử lý xong đơn giao cuối |
| POST | `/api/toi/quet` | TX | UC-19, UC-20 | **Chi tiết ở mục 3.2** |
| GET | `/api/toi/chuyen/{id}/chi-phi` | TX | UC-21 | Khoản chi của chuyến mình (cũ trước, kèm `so_anh`), `tong_da_khai` (trừ khoản `TU_CHOI`), `tam_ung_da_nhan` (Σ tạm ứng `HIEU_LUC`). Chuyến người khác / `LAP` / `HUY` → 404 |
| POST | `/api/toi/chuyen/{id}/chi-phi` | TX | UC-21 | multipart: `loai` (`DAU`/`CAU_DUONG`/`BOC_XEP`/`PHAT_SINH`), `so_tien` (1…10¹²), `so_lit` (> 0, 2 chữ số thập phân; **bắt buộc với dầu, cấm với loại khác**), `ghi_chu` (≤ 500), `anh` 1–5 (BR-54). Trường lạ, sai kiểu, dầu thiếu lít → 400; > 5 ảnh → 400 `QUA_NHIEU_ANH`; thiếu ghi chú / ảnh → 422 `BR-54`; chuyến người khác / `LAP` / `HUY` → 404; `DA_CHOT` → 409 `BR-54`, `DA_QUYET_TOAN` → 409 `BR-29`. Ghi được khi `DANG_CHAY`, `HOAN_THANH`; lưu `CHO_DUYET` + `NHAT_KY_TIEN` `TAO`. 201 trả khoản |
| PATCH, DELETE | `/api/toi/chi-phi/{id}` | TX | UC-21 | Chỉ khoản của mình khi `CHO_DUYET`, chuyến chưa quyết toán (khác → 409 `BR-54` / `BR-29`; khoản người khác → 404). PATCH JSON `{loai?, so_tien?, so_lit?, ghi_chu?}` kiểm lại BR-54, không đổi ảnh, không gì thay đổi → 400 `KHONG_CO_THAY_DOI`, nhật ký `SUA`. DELETE xóa khoản + tệp, nhật ký `XOA` giữ giá trị cũ, 204 |
| GET | `/api/toi/chuyen/{id}/su-co` | TX | UC-33 | Sự cố của chuyến mình, cũ trước: `[{id, chuyen_id, loai, ghi_chu, trang_thai (MO/DONG), cach_xu_ly, so_anh, luc}]`; chuyến người khác, `LAP`, `HUY`, không có → 404 |
| POST | `/api/toi/chuyen/{id}/su-co` | TX | UC-33 | multipart: `loai` (`HONG_XE`/`TAI_NAN`/`KET_XE`/`THOI_TIET`/`KHAC`), `ghi_chu` 1–500 ký tự (NFC, bỏ khoảng trắng hai đầu; thiếu → 422 `THIEU_GHI_CHU`, dài → 400), `anh` 0–5 JPG/PNG ≤ 500 KB (sai loại, quá 5 → 400, quá lớn → 413); trường lạ, loại khác → 400. Chuyến người khác, `LAP`, `HUY` → 404; không `DANG_CHAY` → 409 `CHUYEN_KHONG_DANG_CHAY`. 201: sự cố `MO` như dòng GET; không đổi trạng thái chuyến, đơn. Điều phối đóng ở `/api/su-co/{id}/dong` (UC-32) |

### 2.6 Tiền: tạm ứng, chi phí, quyết toán, công nợ, báo cáo

| Phương thức | Đường dẫn | Vai trò | UC | BR / ghi chú |
|---|---|---|---|---|
| GET | `/api/chuyen/{id}/tam-ung` | KT, QL | UC-23 | Màn hình cấp: `{chuyen_id, ma_chuyen, trang_thai_chuyen, dinh_muc, tong_hieu_luc, con_duoc_cap, khoan: [...]}`; định mức = dầu + cầu đường + bốc xếp đã chốt; `con_duoc_cap` = định mức − tổng `HIEU_LUC` (không âm) là số gợi ý |
| POST | `/api/chuyen/{id}/tam-ung` | KT | UC-23 | `{so_tien, hinh_thuc}` (`so_tien` số nguyên 1…10¹², `TIEN_MAT`/`CHUYEN_KHOAN`; sai, trường lạ → 400). Khóa dòng chuyến; chuyến không `DA_CHOT`/`DANG_CHAY` → 409 `BR-53`; tổng `HIEU_LUC` vượt định mức đã chốt → 422 `BR-53` (`chi_tiet` có `con_duoc_cap`). 201 trả khoản `{id, chuyen_id, ma_chuyen, tai_xe_id, ten_tai_xe, so_tien, hinh_thuc, trang_thai, tao_luc}`; tài xế là tài xế của chuyến |
| PATCH | `/api/tam-ung/{id}` | KT | UC-23 | `{so_tien, hinh_thuc?, ly_do}` (`ly_do` 1–300 ký tự). Kiểm lại BR-53 (các khoản khác + số mới) → 422; khoản `DA_THU_HOI` hoặc chuyến không `DA_CHOT`/`DANG_CHAY`/`HOAN_THANH` → 409 `BR-53`, chuyến `DA_QUYET_TOAN` → 409 `BR-29`; số và hình thức giữ nguyên → 400 `KHONG_CO_THAY_DOI` |
| POST | `/api/tam-ung/{id}/thu-hoi` | KT | UC-23 | `{ly_do?}` (bỏ trống: nhật ký ghi "Tài xế đã nộp lại tạm ứng"). `HIEU_LUC → DA_THU_HOI`; dùng trước khi mở chốt hoặc hủy chuyến (BR-24, 25). Trạng thái như PATCH; đã thu hồi → 409 |
| GET | `/api/tam-ung` | KT, QL | UC-23 | Lọc `trang_thai`, `chuyen_id`, `tai_xe_id`; phân trang, mới nhất trước |
| POST | `/api/chi-phi/{id}/duyet` | KT | UC-24 | `{so_tien_duyet, ly_do?}`: số nguyên 1 … số khai (lớn hơn → 422 `BR-55`); khác số khai mà thiếu lý do → 422 `BR-55`. Chỉ khi chuyến `HOAN_THANH` (khác → 409 `BR-55`, `DA_QUYET_TOAN` → 409 `BR-29`). Đổi quyết định được tới khi quyết toán; giống hệt lần trước → 400 `KHONG_CO_THAY_DOI`. Nhật ký `DUYET`. Trả khoản `{id, loai, so_tien_khai, so_tien_duyet, so_lit, ghi_chu, trang_thai, anh: [tep_id], tao_luc}` |
| POST | `/api/chi-phi/{id}/tu-choi` | KT | UC-24 | `{ly_do}` bắt buộc; `so_tien_duyet` → null; điều kiện chuyến như duyệt; nhật ký `TU_CHOI` |
| GET | `/api/chuyen/{id}/quyet-toan` | KT, QL | UC-24 | Chuyến `HOAN_THANH` (tạm tính) hoặc `DA_QUYET_TOAN` (kèm cách xử lý đã lưu); khác → 409 `BR-55`. Đơn giao / thất bại / trả (`don_tra`, D6: 0 đồng), doanh thu, `chi_theo_loai` (định mức – thực tế đã duyệt – chênh lệch), km, dầu tham khảo / thực tế (lít), khoản chi kèm id ảnh, `so_cho_duyet`, lương chốt / lương dùng, tạm ứng `HIEU_LUC`, chênh lệch, `xu_ly_goi_y`, lãi, lãi dự kiến, `ly_do_lech` (cộng lại = lãi − lãi dự kiến). **D6 (BR-113):** `doanh_thu_ghi_sau` `[{don_hang_id, ma_don, so_tien, ngay_giao, nguoi}]` (đơn kho nhận lại sau khi khóa sổ; không tính vào `doanh_thu`, `lai` đã khóa), `lai_hien_thi` = `lai` + Σ ghi sau |
| POST | `/api/chuyen/{id}/quyet-toan` | KT | UC-24 | **Chi tiết ở mục 3.3** |
| POST | `/api/chuyen/{id}/chi-phi-ho` | KT | D7 | BR-100: nhập chi phí hộ tài xế. Multipart như `POST /api/toi/chuyen/{id}/chi-phi` (`loai`, `so_tien`, `so_lit`, `ghi_chu`, `anh` 1–5) thêm `ly_do` (1–300). Thiếu lý do → 422 `BR-100`; thiếu ảnh / ghi chú → 422 `BR-54`; chuyến đã quyết toán → 409 `BR-29`; chưa chạy → 409 `BR-54`. Khoản `CHO_DUYET`, `nguoi_tao` = người nhập; nhật ký tiền ghi lý do. Người nhập duyệt / từ chối khoản đó → 403 `BR-100` (bảng quyết toán trả `nguoi_tao` để ẩn nút) |
| POST | `/api/chuyen/{id}/xac-nhan-ho` | DP | D7 | BR-100: tài xế không quét được, DP / QL xác nhận hộ. Multipart `ma_don`, `loai` (`LAY` / `GIAO`), `ly_do`, `anh` (1–5), `ten_nguoi_nhan` (giao), `chu_ky` (tùy chọn). Thiếu lý do / ảnh → 422 `BR-100`; giao thiếu tên người nhận → 422 `BR-41`; đơn không thuộc chuyến → 404. Như quét của tài xế nhưng không GPS, không kiểm xe ở kho (BR-112), không đếm kiện; lượt quét ghi `xac_nhan_ho`, `nguoi_xac_nhan`, `ly_do_xac_nhan_ho`; dòng thời gian hiện "· xác nhận hộ: …" kèm người. QL / DP gọi `/api/toi/quet` vẫn 403 |
| GET | `/api/phai-thu` | KT, QL | UC-25 | Lọc `trang_thai_tt`, `khach_hang_id`; phân trang, đơn giao mới trước. `{du_lieu, tong, tong_tien}`; mỗi dòng `{id, don_hang_id, ma_don, khach_hang_id, ten_khach, ngay_giao, so_tien, trang_thai_tt, phieu_thu_id, ngay_thu}` |
| GET | `/api/phai-thu/theo-khach` | KT, QL | UC-25 | Nợ theo khách (chỉ `CHUA_THU`): `[{khach_hang_id, ten_khach, so_khoan, tong_no}]`, nợ nhiều trước |
| POST | `/api/phai-thu/da-thu` | KT | UC-25 | `{phai_thu_ids, ngay}`: 1–100 id không trùng, `ngay` dạng `YYYY-MM-DD` không sau hôm nay (sai → 400); id không có → 404; có khoản đã thu → 409 `BR-56` (cả lô không đổi); khoản của nhiều khách → 422 `BR-56`. Lập một `PHIEU_THU` cho khách, các khoản `DA_THU` + `phieu_thu_id`, mỗi khoản 1 dòng `NHAT_KY_TIEN` `DA_THU`; đơn giữ `DA_GIAO` (BR-56). Trả `{phieu_thu_id, khach_hang_id, tong_tien, ngay, so_khoan}` |
| GET | `/api/bao-cao/lai-lo` | QL, KT, DP | UC-26 | `?theo=chuyen\|xe\|thang` (mặc định `thang`) `&tu=YYYY-MM&den=YYYY-MM` (mặc định tháng hiện tại; `tu > den`, quá 12 tháng, sai dạng, tham số lạ → 400). Chỉ chuyến `DA_QUYET_TOAN`, số đọc từ `QUYET_TOAN`; tháng theo khởi hành thực tế giờ VN. Trả `{theo, tu, den, du_lieu, tong, so_chuyen_cho_quyet_toan, thieu_chi_phi_co_dinh: [{xe_id, bien_so, thang}]}`. Dòng `chuyen`: `{chuyen_id, ma_chuyen, ngay, xe_id, bien_so, ten_tuyen, doanh_thu, tong_chi, luong_tai_xe, luong_phu_xe, lai}`; dòng `xe`: `{xe_id, bien_so, so_chuyen, doanh_thu, tong_chi, luong_tai_xe, luong_phu_xe, lai_chuyen, chi_phi_co_dinh, lai}` (`lai = lai_chuyen − chi_phi_co_dinh`, xe chỉ có chi phí cố định vẫn có dòng); dòng `thang`: như `xe` nhưng `thang` thay `xe_id, bien_so`, đủ mọi tháng kể cả tháng trống. `tong` có cả 8 cột số; `lai_chuyen = doanh_thu − tong_chi − luong_tai_xe − luong_phu_xe` (D5 BR-106). **D6 (BR-113):** dòng `xe`, `thang` và `tong` thêm `doanh_thu_ghi_sau`; ghi sau cộng vào `doanh_thu`, `lai_chuyen` của **tháng giao được** (giờ VN) và của xe chở, tháng của chuyến không đổi; dòng `chuyen` giữ số đã khóa |
| GET | `/api/bao-cao/hieu-suat-xe` | QL, KT | UC-34 | `?thang=YYYY-MM` (mặc định tháng hiện tại; sai dạng, tham số lạ → 400). Chuyến `HOAN_THANH`, `DA_QUYET_TOAN` khởi hành thực tế trong tháng (giờ VN). Trả `{thang, du_lieu, tong}`; mỗi xe `{xe_id, bien_so, so_chuyen, so_chuyen_rong, lap_day_tb, km, dau_thuc_te_lit, dau_tham_khao_lit, chenh_lech_lit, so_chuyen_chua_quyet_toan}`: `lap_day_tb` 0–1 (chạy rỗng tính 0; không có chuyến → null), dầu thực tế = Σ lít khoản dầu `DA_DUYET`, tham khảo = km × định mức / 100 (xe chưa có định mức → null). Có cả xe `HOAT_DONG` không chạy (dòng 0); theo biển số. `tong` cùng cột, `lap_day_tb` trung bình trên mọi chuyến. Số thập phân trả dạng số |

Mọi endpoint ghi tiền đều ghi `NHAT_KY_TIEN` (BR-62).

### 2.7 File, tra cứu

| Phương thức | Đường dẫn | Vai trò | UC | BR / ghi chú |
|---|---|---|---|---|
| GET | `/api/danh-muc/ly-do` | DP, TX | UC-19, 20, 22 | `?ap_dung=LAY\|GIAO\|LAY_KHO` (bỏ trống: tất cả); trả `[{id, ten, ap_dung, phia}]`, `phia` (`KHACH`/`SU_CO_XE`) cho BR-37, 42. Danh mục nạp bằng migration `2a4c8d5f38e7` (12 lý do, `app/domain/ly_do.py`); D3 thêm 3 lý do `LAY_KHO` (BR-112, migration `c3a9e5d71f20`) |
| GET | `/api/tep/{id}/link` | DP, KT, TX (của chuyến mình) | — | Link có hạn 5 phút (NFR-SEC-04). **UC-24 đã làm phần ảnh chi phí cho KT, QL** (tệp khác → 403): `{url, het_han}`, link ký HMAC |
| GET | `/api/tep/{id}/anh?het=&ky=` | (link) | UC-24 | Mở ảnh từ link trên, không cần cookie; hết hạn / sai chữ ký → 403; `nosniff` |
| POST | `/api/tra-cuu` | CK | UC-28 | **Chi tiết ở mục 3.4** |
| GET | `/api/thong-bao` | Mọi vai trò | UC-37 | Không tham số (lạ → 400). Trả `{so_luong, thong_bao: [{loai, muc_do, tieu_de, noi_dung, doi_tuong: {loai, id}, luc}]}`, mới trước theo `luc`; tính lại mỗi lần, không lưu. `muc_do`: `KHAN` / `CAN_LAM` / `THONG_TIN`; `doi_tuong.loai`: `CHUYEN` / `DON` / `XE` / `TAI_XE`. `luc` là lúc sự việc xảy ra (giấy tờ: đầu ngày hôm nay), giao diện so với mốc lần mở chuông lưu trên trình duyệt để biết chưa đọc. DP, QL: `GIAY_TO`, `CHUYEN_TRE`, `SU_CO_MO`, `DON_SAP_QUA_HAN`, `THIEU_GPS` (từ UC-27), `DON_THAT_BAI` (đơn sẵn sàng xử lý, UC-22). KT: `CHO_QUYET_TOAN`, `CHI_PHI_CHO_DUYET` (gộp theo chuyến), `TAM_UNG_TREO` – đều của chuyến `HOAN_THANH`. TX (của mình): `CHUYEN_DUOC_GIAO` (`DA_CHOT`, khởi hành hôm nay / ngày mai), `SU_CO_DA_DONG`, `CHI_PHI_DA_XU_LY` (từ chối / duyệt khác số khai, trong 3 ngày, lần xử lý mới nhất) |
| GET | `/api/tim?q=` | Mọi vai trò | UC-36 | Tìm chung, `q` 2–100 ký tự sau khi bỏ khoảng trắng (chuẩn NFC), thiếu / quá ngắn / tham số lạ → 400. Trả `{q, chuyen, don, xe, tai_xe, khach_hang}`, mỗi nhóm `{tong, ds}` với `ds` tối đa 5 dòng, `tong` là số khớp thật; luôn đủ 5 khóa, nhóm không được xem trả `{tong: 0, ds: []}`. Quyền: DP, QL cả 5 nhóm; KT chuyến, đơn, khách; TX chỉ chuyến của mình (không `LAP`, `HUY`). `chuyen`: `{id, ma_chuyen, trang_thai, bien_so, ten_tai_xe, khoi_hanh_du_kien}` (khớp mã chuyến, biển số, tên tài xế); `don`: `{id, ma_don, trang_thai, ten_khach, tinh_lay, tinh_giao}`; `xe`: `{id, bien_so, trang_thai}`; `tai_xe`: `{id, ho_ten, trang_thai}`; `khach_hang`: `{id, ten, sdt}` |
| GET | `/api/tong-quan?ngay=` | QL, DP, KT | UC-38 | `ngay` YYYY-MM-DD (bỏ trống: hôm nay giờ VN; sai dạng / tham số lạ → 400); Tài xế 403. Chuyến của ngày = khởi hành dự kiến trong ngày (giờ VN). Trả `{ngay, chuyen: {tong, theo_trang_thai: {LAP, DA_CHOT, DANG_CHAY, HOAN_THANH, DA_QUYET_TOAN, HUY}}, don: {tong, da_giao, that_bai, con_lai, kg_da_cho}, dung_gio: {nguong_tre_phut, da_quet, dung_gio, ty_le}, doanh_thu_du_kien}`. Đơn theo kết quả trên chính chuyến (như UC-32), không tính chuyến hủy; `dung_gio` = điểm đã quét có trễ ≤ CFG-09 (sớm hoặc đúng ngưỡng vẫn đúng giờ), `ty_le` 0–1 hoặc `null` khi chưa quét điểm nào; `doanh_thu_du_kien` = tổng cước đơn của chuyến không hủy (gồm đơn thất bại; số thực ở quyết toán UC-24) |

---

## 3. Chi tiết các endpoint lõi

### 3.1 `POST /api/chuyen/{id}/ghep` (UC-13, sơ đồ 8)

Request:
```json
{ "don_ids": [12, 15, 18] }
```

200: chi tiết chuyến sau khi ghép (cùng dạng `GET /api/chuyen/{id}`: tổng quan + các trường dưới, `don` là các đơn đang ghép). Số thập phân trả dạng chuỗi:
```json
{
  "id": 7,
  "ma_chuyen": "CH-261020-01",
  "tai_trong": { "da_dung_kg": "3800.00", "toi_da_kg": 5000 },
  "the_tich": { "da_dung_m3": 11.0, "toi_da_m3": 20.0 },
  "ty_le_lap_day": 0.76,
  "ket_thuc_du_kien": "2026-10-20T13:30:00+07:00",
  "lich_trinh": [
    { "thu_tu": 1, "nut": "TP.HCM", "viec": "LAY", "don_id": 12, "ma_don": "DH-0012", "eta": "2026-10-20T06:00:00+07:00" }
  ],
  "lai_du_kien": 3637000,
  "canh_bao_lai_am": false,
  "don": [ ]
}
```

422, không ghép đơn nào trong lô. Vi phạm có thể nằm ở đơn đã ghép trước đó do ETA dịch (BR-67); vi phạm của cả chuyến (BR-01, 02 tải; BR-12, 13, 15 giấy tờ theo ngày kết thúc mới; BR-16, 17 trùng lịch theo khoảng chiếm mới) có `don_id: null`. Lãi dự kiến âm không chặn, chỉ `canh_bao_lai_am: true` (xác nhận ở lúc chốt, UC-15):
```json
{
  "ma": "VI_PHAM_GHEP",
  "thong_diep": "Có đơn vi phạm quy tắc ghép, chưa ghép đơn nào",
  "chi_tiet": [
    { "don_id": 15, "ma": "BR-06", "thong_diep": "ETA giao 20/10 11:10 sau hạn giao 20/10 10:00" },
    { "don_id": 9, "ma": "BR-06", "thong_diep": "Đơn đã ghép: ETA giao dịch thành 20/10 12:30, sau hạn 12:00" }
  ]
}
```

409: chuyến không ở `LAP` hoặc đơn không ở `CHO_GHEP` (BR-09), hoặc đơn vừa bị ghép vào chuyến khác (BR-07) → giao diện tải lại danh sách. 404: chuyến hoặc đơn không tồn tại. 400: `don_ids` rỗng hoặc có trường lạ (BR-08).

### 3.2 `POST /api/toi/quet` (UC-19, UC-20, sơ đồ 9)

`multipart/form-data`:

| Trường | Bắt buộc | Ghi chú |
|---|---|---|
| `ma_don` | Có | Đọc từ QR hoặc nhập tay |
| `loai` | Có | `LAY`, `KHONG_LAY`, `GIAO`, `GIAO_THAT_BAI` (hai loại sau đưa đơn về `THAT_BAI`) |
| `lat`, `lng`, `do_chinh_xac_m` | Không | Thiếu thì gắn cờ `thieu_gps` (BR-43); `do_chinh_xac_m` 0 ≤ … < 1.000.000 (cột `Numeric(8, 1)`) |
| `anh` (1–5) | Có | Bắt buộc với mọi loại (BR-39 từ D3 cho `LAY`; BR-41, 42); ≤ 500 KB mỗi ảnh; quá 5 ảnh → 400 `QUA_NHIEU_ANH` (review PR #15) |
| `so_kien` | Với `LAY` | D3 (BR-39): phải bằng số kiện của đơn, sai hoặc thiếu → 422 `BR-39` (báo `KHONG_LAY` kèm lý do, ảnh) |
| `chu_ky` | Với `GIAO` | PNG |
| `ten_nguoi_nhan` | Với `GIAO` | |
| `tinh_trang_hang`, `ten_nguoi_ky_giu`, `chu_ky` | Với `GIAO_THAT_BAI` (D6) | BR-88: dỡ hàng tại kho, người của kho ký giữ; thiếu → 422 `BR-88`; chữ ký PNG |
| `ly_do_id` | Với `KHONG_LAY`, `GIAO_THAT_BAI`; `LAY` khi kho chưa ghi nhận hàng | Mã trong danh mục lý do; `LAY` của đơn chưa có `kho_nhan_hang_luc` cần lý do nhóm `LAY_KHO`, thiếu / sai nhóm → 422 `BR-112` (đơn đã ghi thì bỏ qua) |

**Không có trường thời gian**: giờ quét lấy từ server. Gửi trường thời gian hoặc trường lạ bất kỳ → 400 (TC-BR43-02). Gửi một nửa tọa độ (chỉ `lat` hoặc chỉ `lng`) → 400. Lỗi: đơn không thuộc chuyến của mình, chưa ghép hoặc mã không có → 403 `BR-38` (cùng một câu); chuyến không `DANG_CHAY` → 409 `BR-38`; **D3:** xe chưa bấm "Đã tới kho" hoặc đang đứng ở kho khác kho của việc (nhận: kho đang giữ hàng, BR-69; giao: kho nhận) → 422 `BR-38`; quét `LAY` khi kho đang đứng còn đơn giao chưa xử lý → 422 `BR-98` (giao trước, nhận sau); thất bại thiếu lý do / ảnh → 422 `BR-42`; ảnh sai loại 400, quá 500 KB 413. `GIAO`: thiếu ảnh, chữ ký hoặc tên người nhận (1–100 ký tự sau khi bỏ khoảng trắng) → 422 `BR-41`; chữ ký không phải PNG → 400. Giao thành công: ghép `ket_qua = DA_GIAO`, quá hạn giao (giờ máy chủ sau `han_giao`) → `giao_tre`, `canh_bao` `GIAO_TRE`; sinh `PHAI_THU` = cước, `CHUA_THU` + `NHAT_KY_TIEN` `TAO` (BR-56, 62). `GIAO_THAT_BAI` cần lý do áp dụng `GIAO` + ảnh, không sinh phải thu. **D6:** `GIAO_THAT_BAI` thêm tình trạng hàng, tên + chữ ký người của kho ký giữ (BR-88); hàng dỡ tại kho: `nut_giu_id` = kho nhận, ghép hết hiệu lực ngay (trừ tải, Điều phối xử lý ngay); lý do có phía `VAN_CHUYEN` (BR-42). Đơn trả (`chieu_tra`) quét `GIAO` → `TRA_HANG`, ghép `ket_qua = TRA_HANG`, không phải thu (BR-40); quét `GIAO_THAT_BAI` → 422 `BR-90` (kho gửi nhận lại). Code ở `modules/quet/` (UC-19, UC-20).

200:
```json
{ "ma_don": "DH-0012", "trang_thai": "DA_GIAO", "canh_bao": ["GIAO_TRE"], "lap_lai": false }
```
`canh_bao` có thể gồm `THIEU_GPS` (BR-43), `GIAO_TRE` (BR-72). `lap_lai: true` khi quét lặp **cùng ý** với kết quả đã có (BR-45), ví dụ quét lấy đơn đã lấy; khi đó không tạo bản ghi mới, không lưu ảnh. Quét **trái kết quả** → 409, `chi_tiet[0].trang_thai` là trạng thái hiện tại (TC-BR39-02). Đơn còn `DA_GHEP` mà quét giao → 409 `BR-40` "chưa được quét lấy" (TC-BR40-02). Bảng đầy đủ (UC-20 quyết định 3):

| Đơn đang | `LAY` | `KHONG_LAY` | `GIAO` | `GIAO_THAT_BAI` |
|---|---|---|---|---|
| `DA_GHEP` | → `DA_LAY` | → `THAT_BAI` | 409 `BR-40` | 409 `BR-40` |
| `DA_LAY` | lặp (200) | 409 `BR-39` | → `DA_GIAO` | → `THAT_BAI` |
| `DA_GIAO` | lặp (200) | 409 `BR-39` | lặp (200) | 409 `BR-40` |
| `THAT_BAI` | 409 `BR-39` | lặp (200) | 409 `BR-40` | lặp (200) |
| `TRA_HANG` (D6) | lặp (200) | 409 `BR-39` | lặp (200) | 409 `BR-40` |

D6: giao không được làm ghép hết hiệu lực, quét lặp vẫn tìm ra lần ghép đó (ưu tiên ghép còn hiệu lực).

Lỗi: 403 đơn không thuộc chuyến của tài xế đang đăng nhập (BR-38, chống IDOR); 409 chuyến của mình nhưng không ở `DANG_CHAY` (BR-38), hoặc sai trạng thái đơn (ví dụ giao khi chưa lấy, BR-40); 422 thiếu ảnh, chữ ký, lý do (BR-41, 42); 413 file quá lớn.

### 3.3 `POST /api/chuyen/{id}/quyet-toan` (UC-24, sơ đồ 10)

Request (số liệu tiền do server tính; Kế toán chỉ gửi phần phải ghi tay):
```json
{
  "xu_ly_chenh_lech": "CONG_TY_DA_TRA",
  "hinh_thuc": "TIEN_MAT",
  "luc_xu_ly": "2026-10-21T09:00:00+07:00",
  "luong_tay": null,
  "ly_do_luong_tay": null
}
```
- `xu_ly_chenh_lech`: `TAI_XE_DA_NOP` | `CONG_TY_DA_TRA` | `KHONG_CHENH` (BR-55). Phải khớp dấu chênh lệch server tính.
- `luong_tay`, `ly_do_luong_tay`: bắt buộc khi chuyến `ket_thuc_bat_thuong` (BR-68); ngược lại bỏ qua, dùng lương đã chốt (BR-71).
- D5: `luong_phu_xe_tay`, `ly_do_luong_phu_xe_tay` bắt buộc khi phụ xe rời giữa đường (`phu_xe_roi_luc`, BR-107), thiếu → 422 `BR-107`; ngược lại bỏ qua, dùng `luong_phu_xe_chot`. Lãi = doanh thu − chi − lương tài xế − lương phụ xe; kết quả thêm `luong_phu_xe`.

200:
```json
{
  "chuyen_id": 7,
  "doanh_thu": 2240000,
  "tong_chi": 1050000,
  "luong_tai_xe": 600000,
  "lai": 590000,
  "tong_tam_ung_hieu_luc": 1000000,
  "chenh_lech_tam_ung": -50000,
  "xu_ly_chenh_lech": "CONG_TY_DA_TRA"
}
```

409: chuyến không ở `HOAN_THANH` (`BR-55`; đã quyết toán `BR-29`); còn chi phí `CHO_DUYET` (`BR-55`, `chi_tiet` có `chi_phi_ids`). 422: thiếu hoặc sai dấu `xu_ly_chenh_lech`; chênh lệch ≠ 0 mà thiếu `hinh_thuc` / `luc_xu_ly` hoặc `luc_xu_ly` ở tương lai (`BR-55`); thiếu lương tay hoặc lý do khi kết thúc do sự cố (`BR-68`). `luc_xu_ly` phải có múi giờ (thiếu → 400). Chênh lệch 0 thì `hinh_thuc`, `luc_xu_ly` bỏ qua. Nhật ký `QUYET_TOAN`, thêm `LUONG_TAY` nếu nhập tay. Sau khi thành công, mọi endpoint ghi tiền của chuyến trả 409 (BR-29).

### 3.4 `POST /api/tra-cuu` (UC-28)

Dùng POST để số điện thoại không nằm trong URL và log truy cập.

Request: `{ "ma_don": "DH-0012", "sdt_4_so_cuoi": "6789" }`

200:
```json
{
  "ma_don": "DH-0012",
  "trang_thai": "DA_LAY",
  "moc": [
    { "trang_thai": "CHO_GHEP", "luc": "2026-10-19T08:10:00+07:00" },
    { "trang_thai": "DA_LAY", "luc": "2026-10-20T06:05:00+07:00" }
  ],
  "kho_nhan_hang": "TP.HCM",
  "kho_nhan_hang_luc": "2026-10-19T17:40:00+07:00"
}
```

D2 (BR-112): `kho_nhan_hang`, `kho_nhan_hang_luc` = kho gửi đã nhận hàng lúc nào (chưa ghi thì null); không trả tên người nhận tại kho.

Không trả GPS, số điện thoại tài xế, cước (BR-59). Sai mã hoặc sai số → 404 với thông báo chung "Không tìm thấy đơn". Quá tần suất → 429.

**UC-28 (đã làm 11/11):** không cần đăng nhập. `ma_don` 1–20 ký tự, bỏ khoảng trắng đầu cuối, không phân biệt hoa thường; `sdt_4_so_cuoi` đúng 4 chữ số, khớp 4 số cuối `sdt_lay` hoặc `sdt_nhan` của đơn; sai dạng / thừa trường → 400. `moc` đầu tiên là `CHO_GHEP` lúc tạo đơn (`tao_luc`), sau đó mỗi lần đổi trạng thái trong lịch sử; **không** trả lý do, người thao tác. Giới hạn: 10 lần **sai** (404) trong 60 giây từ một IP → lần sau 429 `QUA_TAN_SUAT` (kể cả đúng); tra đúng không tính. IP: máy dev (`SO_PROXY=0`) lấy từ kết nối. **Sau proxy (Render, `SO_PROXY=1`)** lấy phần tử cuối của `X-Forwarded-For` (proxy nối vào), không lấy phần tử đầu vì khách tự gửi được (TR-09); không thì mọi khách chung IP proxy, một người sai 10 lần là khóa tra cứu của tất cả (góp ý Kiệt review #42). Uvicorn chạy `--no-proxy-headers` (Dockerfile). Bộ đếm trong bộ nhớ tiến trình (shortcut: một tiến trình uvicorn).
