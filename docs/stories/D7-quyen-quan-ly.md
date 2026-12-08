# D7: Quyền Quản lý toàn quyền trừ bốn việc (việc chung đợt 2, nghiệp vụ 0.6)

- **Trạng thái:** Hoàn thành – 08/12/2026, 6/6 AC đạt. PR #139 gộp `dev` 08/12; Tài review hai lần, thử giao diện 13 ca, chạy 1403 passed. Duyệt 07/12, Kiệt: "mình làm hết đi rồi để tài review lại test lại bằng tay và logic", chọn "Duyệt cả ba"
- **Tác nhân:** Quản lý; đối chiếu Kế toán, Điều phối, Tài xế
- **Đặc tả:** `docs/nghiep-vu.md` 0.6 mục 6.1, 6.2, BR-100 (kèm BR-29, 62)
- **Ca test:** `docs/ca-test-br-0.6.md`, cột Story = D7: TC6-BR100-01…03; viết lại test cũ dùng quyền Kế toán (`test_uc23…25`, mục 3)
- **Quy tắc nghiệp vụ liên quan:** BR-100, 29, 62
- **Người làm:** Kiệt (việc chung 13.4, Kiệt nhận; Tài review, thử giao diện)

## Mô tả ngắn
Quản lý đã kế thừa quyền Điều phối; 0.6 cho Quản lý thêm quyền Kế toán (tạm ứng, quyết toán, công nợ). Bốn việc Quản lý vẫn không được: vượt quy tắc an toàn, quét thay tài xế, tự tạo rồi tự duyệt cùng một khoản tiền, sửa chuyến đã quyết toán / xóa lịch sử.

## Quyết định (Kiệt duyệt 07/12/2026)
1. `can_vai_tro("KE_TOAN")` cho Quản lý kế thừa như với Điều phối (một chỗ ở `auth/phu_thuoc.py`), trừ các API chỉ để xem của Kế toán vốn đã mở.
2. "Tự tạo rồi tự duyệt" (Kiệt chọn "cho nhập hộ, cấm tự duyệt" 07/12): thêm API Quản lý / Kế toán **nhập chi phí hộ** chuyến (tài xế không nhập được; ảnh, lý do bắt buộc); người nhập không duyệt được khoản đó (403), người khác duyệt. Tạm ứng, phiếu thu không có bước duyệt riêng nên không áp.
3. "Quét thay": Quản lý, Điều phối không gọi API quét (giữ 403). "Xác nhận hộ" khi tài xế không quét được: lý do + ảnh bắt buộc, lượt quét ghi `xac_nhan_ho` và người xác nhận, không có GPS, hiện rõ trên dòng thời gian. (Phần kho nhận lại của Điều phối nằm ở D6.)

## Tiêu chí chấp nhận

| Mã | Tiêu chí (kiểm được) | Loại | Quy tắc |
|---|---|---|---|
| D7-AC1 | Quản lý tạo tạm ứng, quyết toán chuyến, ghi phiếu thu công nợ như Kế toán: 201 / 200 (TC6-BR100-01); Điều phối, Tài xế vẫn 403 | API | BR-100 |
| D7-AC2 | Khoản chi phí Quản lý nhập hộ: chính Quản lý duyệt → 403 (TC6-BR100-02); Kế toán duyệt → được; Kế toán nhập hộ thì Kế toán đó cũng không tự duyệt | API | BR-100 |
| D7-AC3 | Quản lý vẫn bị chặn quy tắc an toàn: ghép quá tải (`BR-01`), xếp tài xế quá giờ lái (`BR-18`), xe hết đăng kiểm (`BR-12`) → 422 như Điều phối (TC6-BR100-03) | API | BR-100 |
| D7-AC4 | Quản lý gọi API quét lấy / giao → 403; xác nhận hộ thiếu lý do hoặc ảnh → 422, đủ → lượt quét `xac_nhan_ho` ghi người xác nhận, dòng thời gian hiện "xác nhận hộ" | API | BR-100 |
| D7-AC5 | Quản lý sửa chi phí / tạm ứng của chuyến đã quyết toán → 409 (BR-29); không có API xóa lịch sử trạng thái / nhật ký tiền (BR-62); khóa Quản lý cuối cùng → 409 `QUAN_LY_CUOI` | API | BR-29, 62, 100 |
| D7-AC6 | Giao diện: Quản lý có menu Tạm ứng, Quyết toán, Công nợ làm được (không còn chỉ xem); nút Duyệt ẩn với khoản do chính mình nhập; nút "Xác nhận hộ" ở chi tiết chuyến | UI | BR-100 |

## Ghi chú triển khai
- Migration `b3e7c1d9f482` (sau D6 `a8d2f5c7e913`): `luot_quet.xac_nhan_ho`, `nguoi_xac_nhan`, `ly_do_xac_nhan_ho`.
- `can_vai_tro`: có `DIEU_PHOI` hoặc `KE_TOAN` thì thêm `QUAN_LY`. Năm test cũ khẳng định Quản lý 403 (UC-01, 03, 23, 24, 25) bỏ `QUAN_LY` khỏi danh sách cấm.
- Nhập hộ: `POST /api/chuyen/{id}/chi-phi-ho` dùng chung phần ghi của UC-21 (`chi_phi.service._tao`), thêm lý do; cấm tự duyệt kiểm ở `quyet_toan.service.duyet / tu_choi` (`nguoi_tao == người duyệt` → 403 `BR-100`). Khoản tài xế khai thì `nguoi_tao` là tài xế, không ảnh hưởng.
- Xác nhận hộ: `POST /api/chuyen/{id}/xac-nhan-ho` gọi lại `quet.service.quet(..., ho=(chuyến, lý do))`: bỏ GPS, bỏ lý do kho chưa nhận hàng (BR-112) và đếm kiện; giao hộ chữ ký không bắt buộc (người nhận có thể đã đi), tên người nhận vẫn bắt buộc.
- Sửa theo review #139 (Tài):
  - Xác nhận hộ **vẫn kiểm xe đang đứng ở kho của việc** (BR-38, 98: điểm dừng của chuyến, không phải chỗ người bấm). Đơn ở kho khác → 422 BR-38, không đổi trạng thái, không sinh công nợ. Ô chọn đơn chỉ liệt kê đơn ở kho xe đang đứng, ghi tên kho; xe chưa "Đã tới kho" thì nút Xác nhận hộ khóa kèm ghi chú.
  - **Giới hạn:** chưa có "tới kho hộ / rời kho hộ". Điện thoại tài xế hỏng giữa đường (chưa bấm được "Đã tới kho" ở kho tiếp theo) thì Điều phối chưa xác nhận hộ được ở kho đó; tài xế đăng nhập máy khác để bấm tới / rời kho.
  - Chi phí nhập hộ lưu `chi_phi.ly_do_nhap_ho` (migration `d8f1b3a5c726`, chép lý do từ nhật ký tiền cho khoản cũ). Bảng quyết toán trả `nhap_ho_boi`, `ly_do_nhap_ho`; màn duyệt hiện "Nhập hộ bởi … : lý do" dưới ghi chú.
  - Migration D7 `b3e7c1d9f482` nối sau `c4e9a2b6d815` (sửa review #138).
- Khóa Quản lý cuối đã có từ UC-02 (`QUAN_LY_CUOI`), không làm thêm.

## Truy vết và kết quả

| AC | Loại | Test / Bằng chứng | Kết quả | Ngày |
|---|---|---|---|---|
| D7-AC1 | API | `test_d7_quyen_quan_ly.py::test_d7_ac1_*`, `test_d7_tam_ung.py::test_d7_ac1_quan_ly_tam_ung`; 403 của DP, TX: `test_uc23_ac11`, `test_uc24_ac12`, `test_uc25_ac9`, `test_uc03_ac9` | ĐẠT | 07/12/2026 |
| D7-AC2 | API | `test_d7_ac2_nhap_ho_khong_tu_duyet[QUAN_LY, KE_TOAN]`, `test_d7_ac2_nhap_ho_thieu[*]`, `test_d7_ac2_nhap_ho_phan_quyen[*]` | ĐẠT | 07/12/2026 |
| D7-AC3 | API | `test_uc13_ac8_lo_co_don_sai_khong_ghep_gi[QUAN_LY]` (BR-01), `test_uc13_ac8_ket_thuc_sang_ngay_sau_het_dang_kiem[QUAN_LY]` (BR-12), `test_d4_ac8_lap_vuot_gio_lai_va_dot[QUAN_LY]` (BR-18) | ĐẠT | 07/12/2026 |
| D7-AC4 | API | `test_d7_ac4_quan_ly_khong_quet_thay`, `test_d7_ac4_xac_nhan_ho_thieu[*]`, `test_d7_ac4_xac_nhan_ho_lay_va_giao[QUAN_LY, DIEU_PHOI]`, `test_d7_ac4_xac_nhan_ho_sai_chuyen_va_quyen` | ĐẠT | 07/12/2026 |
| D7-AC5 | API | `test_d7_ac5_quan_ly_khong_sua_chuyen_da_quyet_toan`, `test_d7_ac5_khong_co_api_xoa_lich_su`; Quản lý cuối: `test_uc02_nguoi_dung.py` (QUAN_LY_CUOI, có từ UC-02) | ĐẠT | 07/12/2026 |
| D7-AC6 | UI | `docs/test-evidence/D7/du-lieu.md` ca a–m (Tài thử tay, ảnh 01–13) | ĐẠT: 12/13 ca đúng luồng lần đầu, ca m sửa lại mô tả (`QUAN_LY_CUOI` chỉ có ở test UC-02); bản sửa review #139 (xác nhận hộ theo kho xe đứng, "Nhập hộ bởi …" kèm lý do) thử lại ảnh `kiem-lai-01…06` | 08/12/2026 |
