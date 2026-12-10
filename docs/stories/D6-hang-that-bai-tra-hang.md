# D6: Hàng thất bại dỡ tại kho, giao lại, trả hàng bằng chuyến về, doanh thu (việc chung đợt 2, nghiệp vụ 0.6)

- **Trạng thái:** Hoàn thành – 08/12/2026, 10/10 AC đạt; 10/12 thêm AC11 (sửa lỗi kiểm thử 08/12), 11/11 đạt. PR #138 gộp `dev` 08/12; Tài review ba lần, thử giao diện 13 ca, chạy 1384 passed. Duyệt 07/12, Kiệt: "mình làm hết đi rồi để tài review lại test lại bằng tay và logic", chọn "Duyệt cả ba"
- **Tác nhân:** Tài xế (báo giao không được, quét giao đơn trả), Điều phối (kho nhận lại, giao lại, trả hàng), Kế toán (quyết toán, doanh thu ghi sau)
- **Đặc tả:** `docs/nghiep-vu.md` 0.6: nhóm D, E, L2 (BR-28, 36, 37, 40, 42, 50, 55, 69, 88, 89, 90, 113), kịch bản K13; UC-20, UC-22, UC-24
- **Ca test:** `docs/ca-test-br-0.6.md`, cột Story = D6: TC6-BR28-01, BR36-01, BR37-01…03, BR40-01, BR42-01, BR50-01, BR55-01, BR69-01, BR88-01, BR89-01, 02, BR90-01…03, BR113-01…03; viết lại test cũ `test_uc20_*`, `test_uc22_*`, `test_uc10_*` (mục 3)
- **Quy tắc nghiệp vụ liên quan:** BR-28, 36, 37, 40, 42, 50, 55, 69, 88, 89, 90, 113
- **Người làm:** Kiệt (việc chung 13.4, Kiệt nhận; Tài review, thử giao diện)

## Mô tả ngắn
Kho nhận từ chối hàng (hư, thiếu, sai) thì tài xế báo giao không được và **dỡ ngay tại kho đó**, người của kho ký giữ. Điều phối xử lý ngay: kho nhận lại tại chỗ, giao lại bằng chuyến khác, hoặc trả hàng về kho gửi bằng chuyến đúng chiều (chính đơn gốc đổi chiều). Chỉ đơn giao thành công có doanh thu; giao được sau khi chuyến đã quyết toán thì ghi thêm một dòng doanh thu, không sửa số đã khóa.

## Quyết định (Kiệt duyệt 07/12/2026)
1. Báo giao không được (UC-20) thêm: tình trạng hàng (chữ, bắt buộc), tên + chữ ký người của kho ký giữ (bắt buộc). Đơn `THAT_BAI`, `nut_giu_id` = kho đó, ghép hết hiệu lực ngay (hàng rời xe, trừ tải), không chờ chuyến kết thúc.
2. Lý do giao không được thêm phía `VAN_CHUYEN` (migration dữ liệu danh mục lý do). BR-37 đếm `KHACH` + `VAN_CHUYEN`, không đếm `SU_CO_XE`; "kho vẫn từ chối" khi Điều phối đề nghị nhận lại cũng đếm một lần.
3. **Đổi chiều chính đơn gốc** (Kiệt chọn 07/12): đơn gốc bật `chieu_tra`, về `CHO_GHEP`, lấy ở kho giữ, giao ở kho gửi ban đầu, không thu thêm cước; quét giao ở kho gửi → `TRA_HANG`. Giữ kho nhận ban đầu để báo cáo.
4. Doanh thu ghi sau (BR-113) là bảng chỉ-thêm `doanh_thu_ghi_sau` (đơn, chuyến, số tiền, ngày giao, người ghi).

## Tiêu chí chấp nhận

| Mã | Tiêu chí (kiểm được) | Loại | Quy tắc |
|---|---|---|---|
| D6-AC1 | Báo giao không được thiếu lý do / thiếu ảnh → 422; lý do phía `VAN_CHUYEN` + ảnh → `THAT_BAI`, lưu phía `VAN_CHUYEN` (TC6-BR42-01) | API | BR-42 |
| D6-AC2 | Thiếu tình trạng hàng hoặc chữ ký / tên người kho ký giữ → 422; đủ → `THAT_BAI`, nơi giữ = kho đó, tải trên xe giảm, chuyến sau của xe không còn đơn đó (TC6-BR88-01) | API | BR-88 |
| D6-AC3 | Kết thúc chuyến khi còn đơn `DA_LAY` → 422 (xe phải trống) (TC6-BR28-01) | API | BR-28 |
| D6-AC4 | Đếm lần giao không được: 3 lần (`KHACH`, `VAN_CHUYEN`, `KHACH`) → giao lại / đề nghị nhận lại lần 4 → 422, chỉ còn trả (TC6-BR37-01); lần `SU_CO_XE` không đếm (TC6-BR37-02); 2 lần → đề nghị lần 3 được (TC6-BR37-03) | Logic + API | BR-37 |
| D6-AC5 | Kho nhận lại (đơn ở kho nhận): Điều phối ghi thiếu ảnh biên nhận và chữ ký → 422, thiếu tên → 422, đủ → `DA_GIAO`, doanh thu cho chuyến đã chở tới (TC6-BR89-01); tài xế gọi → 403 (TC6-BR89-02); kho vẫn từ chối → ghi lý do, đếm 1 lần | API | BR-89, 50 |
| D6-AC6 | Giao lại: đơn ở kho giữ → `CHO_GHEP`, điểm lấy mới = kho giữ, cước giữ 2.997.000 (TC6-BR36-01), xử lý ngay không chờ chuyến xong; nơi giữ "trên xe (sự cố)" → 422, phải dỡ ở kho trước (TC6-BR69-01); hàng ở kho nhận → 422 BR-89, nút Giao lại ẩn (sửa sau kiểm thử 08/12); đơn đã lấy rồi giao lại không hủy được (BR-34) | API | BR-34, 36, 69, 89 |
| D6-AC7 | Trả hàng: không có tuyến ngược qua kho giữ rồi tới kho gửi → 422 kèm gợi ý "Tạo tuyến về" (TC6-BR90-02); đơn `DA_LAY` còn trên xe → 422 (TC6-BR90-03); có tuyến → đơn đổi chiều (`chieu_tra`), chờ ghép, không thu thêm cước, ghép vào T01-V, quét giao ở kho gửi → `TRA_HANG`, không phải thu (TC6-BR90-01, TC6-BR40-01); đơn trả không hủy được | API | BR-40, 90 |
| D6-AC8 | Doanh thu chỉ đơn giao thành công: K13 (Đ2, Đ4, Đ9 giao, Đ1 từ chối) quyết toán C01 doanh thu 3.140.000, lãi 1.190.000 (TC6-BR50-01); quyết toán không chờ đơn thất bại (TC6-BR55-01); giao lại bằng chuyến khác tính cho chuyến đó; đơn trả 0 | API | BR-50, 55 |
| D6-AC9 | Doanh thu ghi sau: C01 đã quyết toán, kho nhận lại Đ1 23/10 → lãi hiện 4.187.000, số khóa 1.190.000 giữ nguyên (TC6-BR113-01); nhận lại 02/11 → báo cáo tháng 10 không đổi, tháng 11 +2.997.000 (TC6-BR113-02); C01 chưa quyết toán → tính thẳng, không có dòng ghi sau (TC6-BR113-03) | API | BR-113 |
| D6-AC10 | Giao diện: màn tài xế báo giao không được (tình trạng, người kho ký giữ, chữ ký); màn Điều phối xử lý đơn thất bại (kho nhận lại, giao lại, trả hàng, gợi ý tạo tuyến về, số lần còn lại); chi tiết chuyến / quyết toán / báo cáo hiện doanh thu ghi sau | UI | BR-36…113 |
| D6-AC11 | Chuyến về chở đơn trả (kiểm thử 08/12 mục 3, 7, 8; review #142): màn tài xế điểm nhận ở kho giữ gọi người nhận cũ, điểm giao ở kho gửi gọi người gửi, ghi "không hạn", không có nút giao không được; quét giao không được đơn trả → 422 BR-90; chuyến đi cũ không hiện hạn đơn trả; quyết toán liệt kê đơn trả "0 – trả hàng về kho gửi" thay cho "Chuyến chạy rỗng" | API + UI | BR-50, 90 |

## Ghi chú triển khai
- Migration `a8d2f5c7e913` (file dùng chung, Kiệt báo Tài): `luot_quet.tinh_trang_hang`, `ten_nguoi_ky_giu`; `don_hang.nut_giao_goc_id`, `so_lan_kho_tu_choi`; bảng `doanh_thu_ghi_sau` (unique đơn); lý do "Hàng hư hỏng" đổi sang `VAN_CHUYEN`, thêm "Thiếu kiện so với phiếu", "Giao sai hàng" (`app/domain/ly_do.py` `LY_DO_VAN_CHUYEN`).
- Quét (`modules/quet/`): `GIAO_THAT_BAI` bắt buộc tình trạng hàng, tên + chữ ký (PNG) người của kho; đơn `THAT_BAI`, `nut_giu_id` = kho nhận, ghép hết hiệu lực ngay. Quét lặp vẫn tìm ra lần ghép đó. Đơn `chieu_tra` quét giao → `TRA_HANG`, ghép `ket_qua = TRA_HANG`, không phải thu.
- Xử lý (`modules/don/that_bai.py`): BR-37 đếm `KHACH` + `VAN_CHUYEN` + `so_lan_kho_tu_choi`; giao lại dùng kho đã ký giữ (gửi kho khác → 422), trên xe sự cố → 422 BR-69; `kho_nhan_lai` (lượt quét `GIAO` gắn vào lần ghép đã chở tới, phải thu, ghi sau nếu chuyến đã quyết toán); `kho_van_tu_choi`; trả hàng đổi chiều (`nut_giao_id` = kho gửi, hạn +365 ngày để đơn có hạn ưu tiên), cần tuyến `HOAT_DONG` qua kho giữ rồi tới kho gửi. Đơn trả không hủy được (`sua_huy.huy`). Kết thúc chuyến nhận `TRA_HANG` là xong (BR-28).
- Quyết toán: đơn ghi sau không tính vào `doanh_thu` / `lai` (số khóa); thêm `doanh_thu_ghi_sau`, `lai_hien_thi`. Báo cáo lãi lỗ: ghi sau cộng vào tháng giao được và xe chở (`doanh_thu_ghi_sau` ở dòng tháng / xe / tổng).
- Giao diện: form "Giao không được" của tài xế (tình trạng, người ký giữ, ô ký – tách `KyTen` dùng chung); khối Đơn thất bại của Điều phối (Hàng ở đâu, số lần, Kho nhận lại, Kho vẫn từ chối, Giao lại với kho giữ khóa sẵn, Trả hàng + liên kết "Tạo tuyến về"); Quyết toán hiện dòng ghi sau, lãi hiển thị. Seed demo gửi đủ trường ký giữ.
- Test cũ viết lại theo 0.6: UC-20 AC6 (ghép hết hiệu lực, có chữ ký kho), UC-22 (fixture ghi kho giữ; trả hàng → `CHO_GHEP` đổi chiều; thêm ca kho giữ cố định), UC-19 AC10/AC12 (danh mục 17 lý do), helper D3 / e2e gửi trường ký giữ.
- AC8/AC9 dùng dữ liệu C01 của UC-24 (Đ2 1.440.000 + Đ4 800.000 giao, Đ1 2.997.000 bị từ chối; lãi khóa 590.000) thay số K13 (3.140.000 / 1.190.000 / 4.187.000): cùng quy tắc, số khác vì đơn khác. Lãi hiển thị = 590.000 + 2.997.000.
- Sửa theo review #138 (Tài):
  - Migration `c4e9a2b6d815` (file dùng chung): `ghep.nut_lay_id`, `nut_giao_id` chép lúc ghép (`service.ghep_moi`; sửa đơn UC-10 cập nhật ghép hiệu lực). Ghép đã đóng dựng lịch trình từ hai cột này (`chang_da_dong`), nên giao không được hay trả hàng không viết lại lịch trình chuyến đã chở. Dữ liệu cũ: ghép đầu của đơn lấy ở kho gửi, ghép sau ở kho giữ; ghép trước khi đổi chiều giao ở `nut_giao_goc_id`.
  - `cuoc_doanh_thu` (`domain/cuoc.py`): đơn trả tính 0 vào lãi dự kiến, kiểm lãi âm khi chốt (BR-52), cước thêm (D3), doanh thu theo dõi chuyến và doanh thu dự kiến ở Tổng quan. Chỉ tính 0 ở **lần ghép chở về** (`service.chieu_ve`: kho giao của ghép là kho gửi); chuyến đi đã chở đơn rồi giao không được vẫn giữ cước của đơn (review #138 lần 2).
  - Chi tiết chuyến và màn tài xế: ghép đã đóng hiện kho lấy, giao và kết quả của lần ghép đó (đơn đã trả hàng vẫn hiện "giao không được" ở chuyến đi).
  - Quyết toán: đơn ghi sau vẫn tính như thất bại trong "lãi dự kiến lúc chốt" và lý do chênh lệch (đúng như lúc khóa sổ).
  - `kho_nhan_lai` khóa dòng chuyến (FOR UPDATE) như quyết toán. Không có test tự động cho hai việc chạy cùng lúc.
  - Danh sách đơn: đơn trả hiện "kho giữ (kho giữ) → kho gửi · trả hàng", hạn "không hạn", không có Sửa / Hủy; API trả `ten_kho_lay` = kho giữ cho đơn trả. Lỗi không còn lặp mã BR; ô ký của form giao không được ghi "Người của kho ký tên"; Tổng quan ghi phần doanh thu ghi sau dưới Doanh thu; nút Kho nhận lại / Kho vẫn từ chối có chú thích BR-37 khi đủ ngưỡng.

## Truy vết và kết quả

| AC | Loại | Test / Bằng chứng | Kết quả | Ngày |
|---|---|---|---|---|
| D6-AC1 | API | `test_d6_ac1_ly_do_phia_van_chuyen`, `test_d6_ac1_thieu_ly_do_hoac_anh`, `test_uc20_ac7_*`, `test_uc19_ac12_*` | Đạt | 07/12/2026 |
| D6-AC2 | API | `test_d6_ac2_thieu_ky_giu` (4 ca), `test_d6_ac2_chu_ky_kho_phai_png`, `test_d6_ac2_do_tai_kho_tru_tai`, `test_uc20_ac6_giao_khong_duoc` | Đạt | 07/12/2026 |
| D6-AC3 | API | `test_d6_ac3_ket_thuc_con_don_da_lay` | Đạt | 07/12/2026 |
| D6-AC4 | Logic + API | `test_d6_ac4_ba_lan_chi_con_tra`, `_su_co_xe_khong_dem`, `_hai_lan_de_nghi_lan_ba_duoc`, `_kho_van_tu_choi_dem_mot_lan` | Đạt | 07/12/2026 |
| D6-AC5 | API | `test_d6_ac5_kho_nhan_lai_thieu` (3 ca), `_du` (2 ca), `_phan_quyen` (TX, KT → 403), `_hang_khong_o_kho_nhan` | Đạt | 07/12/2026 |
| D6-AC6 | API | `test_d6_ac6_giao_lai_ngay_khi_chuyen_con_chay`, `test_d6_ac6_tren_xe_su_co`, `test_d6_ghep_lai_dung_kho_da_ky_giu`, `test_uc22_ac1_*`; sửa 08/12: `test_d6_giao_lai_hang_o_kho_nhan`, `test_uc22_ac7_huy_sau_giao_lai` | Đạt | 08/12/2026 |
| D6-AC7 | API | `test_d6_ac7_khong_co_tuyen_ve`, `_hang_con_tren_xe`, `_tra_hang_doi_chieu`, `_tra_hang_doi_chieu_giao_ve_kho_gui` (quét → `TRA_HANG`, không phải thu, không hủy được) | Đạt | 07/12/2026 |
| D6-AC8 | API | `test_d6_ac8_quyet_toan_khong_cho_don_that_bai` (số UC-24, xem ghi chú) | Đạt | 07/12/2026 |
| D6-AC9 | API | `test_d6_ac9_ghi_sau_sau_quyet_toan`, `_ghi_sau_vao_thang_giao`, `_chua_quyet_toan_tinh_thang` | Đạt | 07/12/2026 |
| D6-AC10 | UI | `docs/test-evidence/D6/du-lieu.md` ca a–m, Tài thử (ảnh 00–16) | Đạt: 13 ca đúng luồng; bản sửa review #138 (lịch trình chuyến cũ giữ nguyên, danh sách đơn trả, tổng quan gồm ghi sau, chuyến đi đủ cước và hiện đơn theo ghép) thử lại ảnh `kiem-lai-01…08` | 08/12/2026 |
| D6-AC11 | API + UI | `test_d6_don_tra_man_tai_xe_dao_lien_he`, `test_d6_ac7_tra_hang_doi_chieu_giao_ve_kho_gui` (BR-90 chặn giao không được, quyết toán `don_tra`), `test_d6_lich_trinh_chuyen_cu_giu_nguyen` (chuyến đi không hạn); giao diện: `docs/test-evidence/kiem-thu-kham-pha/sua-2026-12-10.md` (ảnh 01–03) | Đạt | 10/12/2026 |
