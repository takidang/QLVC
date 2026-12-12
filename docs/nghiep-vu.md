# Nghiệp vụ – Hệ thống quản lý vận tải (chuyến là trung tâm)

> Phiên bản: **0.6** (Kiệt viết 03/12/2026, Tài góp ý, đã sửa qua 6 bản) · Nhóm 8 (Tài, Kiệt). Gộp bản 0.5 và phần mới bàn sau góp ý của thầy ngày 30/11/2026.
> Nguyên tắc giữ nguyên: **Chuyến xe là trung tâm, đơn hàng là thứ được ghép vào chuyến.**
> **Code hiện tại vẫn theo bản 0.5**, chưa có dòng code nào của 0.6. Bản 0.5 nằm trong lịch sử git: `git show bf4c841:docs/nghiep-vu.md`. Chú thích trong code và test ghi "nghiep-vu.md mục 11" là kịch bản của bản 0.5; kịch bản 0.6 ở mục 12.
> Nguồn sự thật về nghiệp vụ. Mọi use case, story, test trỏ về mã `BR-xx`, `CFG-xx` trong file này. Sửa ở đây trước, rồi tải lại lên knowledge của Project trên claude.ai.
> Đề tài (thầy giao): "Hệ thống quản lý vận tải cho một doanh nghiệp vận tải hàng hóa nhỏ: CHUYẾN XE LÀ TRUNG TÂM, ĐƠN HÀNG LÀ THỨ ĐƯỢC GHÉP VÀO CHUYẾN."
> Đánh số: quy tắc bị bỏ thì ghi "Bỏ ở 0.6 – lý do", không xóa và không dùng lại số. Quy tắc mới từ BR-74, use case mới từ UC-40, tham số mới từ CFG-11.

**Cách đọc dấu**

| Dấu | Nghĩa |
|---|---|
| (không dấu) | Giữ nguyên từ 0.5 |
| ✅ | Mới hoặc sửa ở 0.6, đã chốt (Kiệt chốt, hoặc Tài góp ý và Kiệt đồng ý) |
| 🟡 | **Chưa chốt** (gom ở mục 13) |
| ⏳ | Giữ trong tài liệu nhưng **làm sau cùng**, khi kịp (đợt 3) |

Mọi số trong ví dụ là số minh họa, không phải số thật.

---

## 0. Đọc nhanh

### 0.1 Góp ý của thầy và chỗ trả lời

| # | Góp ý (nguyên văn) | Trả lời ngắn | Mục |
|---|---|---|---|
| 1 | Lấy đơn từ khách thì lấy như thế nào, xác định lấy hàng như thế nào | Khách gửi hàng ở kho, đơn ghi kho nhận lúc nào, ai nhận. Đã lấy = tài xế quét mã tại kho, có giờ máy chủ, GPS (nếu có), ảnh, số kiện. Khách tra cứu thấy "Kho X đã nhận hàng lúc …" | 4-D, 4-E |
| 2 | Vận chuyển từ đâu tới đâu | Từ kho tới kho theo tuyến cố định hai chiều | 4-A |
| 3 | Tài xế bộ lọc tuyến đường, chạy trong thời gian nào | Xe chạy 24/24. Tài xế lọc theo vị trí, bằng lái, giờ lái, lịch, tuyến quen, kèm lý do ai bị loại; lái tối đa 10 giờ trong 24 giờ; mỗi đợt ≤ 14 giờ, giữa hai đợt nghỉ 12 giờ; xong chuyến người nghỉ 2 giờ mới chạy tiếp; nhận/nghỉ, hoặc Điều phối xếp | 4-B, 4-J |
| 4 | Từ tuyến nào về tuyến nào, thời gian còn lại trong ngày có thể ghép được chuyến như thế nào | Chuyến sau bắt đầu đúng nơi xe đang đứng. Xe đang ở kho, còn chỗ thì Điều phối thêm đơn | 4-I, 4-J |
| 5 | Quản lý thêm phụ xe | Danh mục phụ xe, gán vào chuyến, lương theo chuyến; tuyến gần không bắt buộc | 4-L |
| 6 | Tập trung tối ưu vận chuyển, k có phi logic | Không quay đầu, kho không có việc thì không ghé, tải tính theo từng đoạn, xe không "nhảy" vị trí, hệ thống gợi ý và Điều phối quyết | 0.3, 4 |
| 7 | Thêm các bưu cục lấy hàng đến giao cho bưu cục | Hàng lẻ đi kho → kho. Kho là điểm giao nhận, không quản lý bên trong kho | 4-A |

### 0.2 Thay đổi lớn so với 0.5

| Hạng mục | 0.5 | 0.6 |
|---|---|---|
| Điểm lấy, giao của hàng lẻ | Địa chỉ bất kỳ thuộc nút của tuyến, có khung giờ lấy | ✅ Kho → kho, không lấy/giao tận nơi, bỏ khung giờ |
| Kho | Một loại nút | ✅ Mọi nút của tuyến là kho; chỉ là điểm giao nhận |
| Hướng tuyến | Dữ liệu mẫu chỉ có chiều đi | ✅ Có tuyến về; xe chỉ tiến, không quay lại trong chuyến |
| Vị trí xe, người | Không xét | ✅ Chuyến sau bắt đầu đúng nơi đang đứng |
| Tải | Tổng mọi đơn | ✅ Theo từng đoạn đường |
| Điểm dừng | Mỗi đơn 2 điểm, mỗi điểm 20 phút | ✅ Mỗi kho có việc là một điểm, giao trước nhận sau |
| Thêm đơn khi đang chạy | Không được | ✅ Được khi xe **đang ở kho**, chỉ Điều phối, có điều kiện |
| Nhịp chạy | Không nói | ✅ Xe chạy liên tục; xong chuyến **xe cách 30 phút, người cách 2 giờ** |
| Giờ lái | 10 giờ/ngày, 48 giờ/tuần theo Điều 64 | ✅ 10 giờ lái trong 24 giờ, đợt ≤ 14 giờ, nghỉ 12 giờ giữa đợt là quy định nội bộ; giờ **làm việc** quá mức thì cảnh báo (mục 13.2) |
| Người trên chuyến | Một tài xế | ✅ 1 tài, hoặc 1 tài + 1 phụ xe |
| Phân công | Điều phối chọn | ✅ Tài xế cũ nhận/nghỉ → Điều phối xếp từ danh sách đã lọc (tự đăng ký: ⏳) |
| Trả hàng | Ngoài hệ thống | ✅ Đi bằng chuyến về trong hệ thống |
| Không có tuyến nối thẳng | Không ghép được | ✅ Không nhận đơn; cần phục vụ thì lập **tuyến xuyên** (một xe đi qua cả hai kho). Trung chuyển: hướng phát triển |
| Hàng nguyên xe | Không có | ⏳ Chuyến riêng cho công ty |
| Quản lý | Kế thừa quyền Điều phối (code hiện tại) | ✅ Toàn hệ thống, có ngoại lệ (mục 6) |
| Lãi | Theo chuyến | ✅ Giữ theo từng chuyến, trừ thêm lương phụ xe; chỉ đơn giao thành công mới có doanh thu, giao được sau quyết toán thì ghi thêm một dòng |

### 0.3 Chỗ phi logic của 0.5 và cách sửa

| # | Phi logic ở 0.5 | Sửa |
|---|---|---|
| P1 | Xe xong ở Cần Thơ vẫn xếp được chuyến xuất phát TP.HCM ngay sau đó | BR-74, 75 |
| P2 | Không có chuyến về, chi phí chạy về không thấy | Tuyến về; chạy rỗng cũng là một chuyến (BR-77) |
| P3 | 10 đơn cùng chỗ tính 10 điểm dừng, 200 phút | BR-63 sửa |
| P4 | Xe giao bớt hàng rồi lấy thêm vẫn bị chặn vì tính tổng | BR-01, 02 sửa |
| P5 | Cùng nút lấy trước giao sau: thùng xe phải chứa cả hàng chưa dỡ | Giao trước nhận sau (BR-63 sửa) |
| P6 | Tài xế lái 14:00–24:00 rồi 00:00–10:00 vẫn hợp lệ vì tính theo ngày lịch | BR-18 sửa |
| P7 | Đơn "trả hàng" kết thúc nhưng không biết hàng ở đâu, xe nào chở về | BR-69, 36 sửa |
| P8 | Hết chuyến mà hàng thất bại còn trên xe, chuyến sau không biết | Giao không được thì dỡ và kho ký giữ ngay tại kho đó (BR-88) |
| P9 | Giới hạn giờ chỉ dùng giờ dự kiến, kẹt đường không ai biết | BR-83, 84, 111 |

### 0.4 Vòng chạy tóm tắt

```
Bãi (chỉ lần đầu) → Kho đầu → [kho có việc...] → Kho cuối chuyến
                                                      │ xe cách 30 phút, người cách 2 giờ
       ┌──────────────────────────────────────────────┘
       ├─ có hàng chiều về        → lập chuyến tuyến về
       ├─ có chuyến riêng gần đó  → lập chuyến riêng
       └─ không có hàng           → Điều phối: chờ / chạy rỗng sang kho khác / về công ty

Tại mỗi kho: Đã tới kho → giao → hệ thống hiện chỗ trống → Điều phối thêm đơn (nếu còn chỗ)
             → nhận → Rời kho
```

---

## 0b. Tham khảo sản phẩm tương tự (đã tra cứu)

| Sản phẩm | Điểm học được | Áp dụng vào đồ án |
|---|---|---|
| Rose Rocket (TMS, Bắc Mỹ) | Đơn có thể chia chặng để điều phối; hỗ trợ chuyến nhiều điểm dừng; app tài xế xem chuyến, điểm dừng, lấy chữ ký điện tử, chụp ảnh chứng từ; chữ ký xác nhận cả lúc lấy và lúc giao (POD) | Lấy: chuyến nhiều điểm dừng, chữ ký/ảnh POD. Bỏ: chia chặng đơn (vi phạm "không tách đơn"), tích hợp ELD/GPS liên tục |
| Smartlog STM SME (Việt Nam) | App tài xế ghi chi phí phát sinh, ảnh chứng từ POD, xem lương theo chuyến; quản lý theo dõi trạng thái đơn và chuyến | Lấy: tài xế tự ghi chi phí phát sinh kèm ảnh, lương theo chuyến. Bỏ: theo dõi vị trí trực tiếp |
| MISA AMIS Kế toán – mảng vận tải | Giá thành và lãi lỗ theo chuyến, theo phương tiện; công nợ tạm ứng theo từng lái xe | Lấy: lãi lỗ theo chuyến/xe/tháng, tạm ứng – quyết toán theo chuyến. Bỏ: sổ sách kế toán đầy đủ |
| Smart Cargo TMS – ĐPV (Việt Nam) | Phân công rõ người điều phối đơn/chuyến, báo cáo KPI nhân viên | Lấy: ghi người phụ trách chuyến. Bỏ: KPI (hướng phát triển) |

Nhận xét: các TMS lớn đều có định tuyến tối ưu + theo dõi GPS liên tục. Đồ án **không** làm GPS liên tục (chỉ GPS lúc quét), tuyến cố định và lịch trình suy ra theo quy tắc → đúng phạm vi 2 người/10 tuần.

Bổ sung 0.6 (mới đọc phần tóm tắt kết quả tìm kiếm, cần đọc lại bản gốc trước khi trích vào báo cáo):

| Nguồn | Điểm học được | Áp dụng |
|---|---|---|
| Phương Trang / FUTA Express | Khách gửi và nhận hàng ở văn phòng, có mã vận đơn; chạy tuyến cố định, dày chuyến; tuyển tài xế theo tuyến ở từng tỉnh. Không công bố cách chia ca, số chuyến mỗi tài xế | Kho → kho, mã đơn; tài xế có ở nhiều kho |
| Nhà xe, chành xe nói chung | Gom hàng lẻ dọc tuyến; hàng chiều về quyết định lời lỗ | Chuyến về, thêm đơn dọc đường |
| FreightWaves (bài về chạy rỗng) | So cả chuỗi chuyến, tính giờ chờ và đoạn rỗng | Hiện rõ lãi âm của chuyến rỗng |

---

## 1. Bài toán và giả định phạm vi

Doanh nghiệp vận tải nhỏ, khoảng 10 xe tải, chạy tuyến liên tỉnh cố định hai chiều quanh TP.HCM và miền Tây. **Chuyến xe là trung tâm; đơn là thứ được ghép vào chuyến.** Mỗi chuyến phải: **chạy đầy** (không quá tải, biết trước lời/lỗ), **đúng luật** (giấy tờ còn hạn, bằng lái đúng hạng, không lái quá giờ), **có bằng chứng** (mỗi lần nhận, giao có giờ, vị trí, ảnh, chữ ký), **rõ tiền** (tạm ứng, chi phí, doanh thu, lãi của chuyến). Năm vai trò đăng nhập và tra cứu: Quản lý, Điều phối, Tài xế, Kế toán, Khách. Phụ xe là người trong danh mục, ✅ không có tài khoản.

| Mã | Câu hỏi | Quyết định | Nếu sau này yêu cầu khác |
|---|---|---|---|
| A1 | Lấy tận nơi hay khách mang tới kho? | ✅ **Hàng lẻ: khách mang tới kho, nhận tại kho.** Chỉ chuyến riêng (⏳) mới lấy, giao tại địa chỉ | Xe gom, giao nội tỉnh → hướng phát triển |
| A2 | Có xe thuê ngoài? | Không | Hướng phát triển |
| A3 | Nội thành, liên tỉnh? | Liên tỉnh theo tuyến cố định | Chỉ đổi dữ liệu tuyến |
| A4 | Khách tự tạo đơn? | Không – Điều phối tạo. Khách chỉ tra cứu | Thêm "yêu cầu gửi hàng" |
| A5 | Thanh toán, COD? | Người gửi trả, ghi công nợ, không COD | Hướng phát triển |
| A6 | Trả hàng, giao lại có tính phí? | ✅ Miễn phí khi **kho nhận từ chối** (hàng hư, thiếu). Khách đổi ý lúc hàng trên xe: vẫn giao tới kho, muốn gửi về thì tạo đơn mới có cước | Thêm phí trả |
| A7 | Mỗi chuyến mấy người? | ✅ Một tài xế; tuyến dài hơn mốc công ty thì thêm một phụ xe (4-L). Tuyến ≤ 10 giờ lái (BR-66) | Hai tài xế → hướng phát triển |
| A8 | Giữ góc nhìn chủ xe? | Có, ở mức vài trường và báo cáo | — |
| A9 | Xe có nghỉ đêm, về bãi mỗi ngày? | ✅ Không. Xe chạy liên tục 24/24, đang ở kho nào thì chạy tiếp từ kho đó | — |
| A10 | Kho là của ai, quản lý gì? | ✅ Kho (bưu cục) **là của công ty**. Không quản lý bên trong: không tồn kho, không giờ mở cửa, không theo dõi người nhận cuối tới lấy. Hệ thống chỉ ghi trên **đơn**: kho nhận hàng của khách lúc nào, ai nhận (BR-112), và hàng thất bại đang nằm ở kho nào (BR-88) | Kho đối tác, module kho → hướng phát triển |
| A11 | Bãi xe? | ✅ Một bãi, gắn với kho TP.HCM; chỉ dùng lần đầu hoặc khi về bảo dưỡng | Nhiều bãi |
| A12 | Giá, lương, chính sách chuyến riêng? | ✅ Công ty quy định trong bảng giá và cấu hình | — |

Giả định khác:
- Xe tới thì kho luôn sẵn sàng giao nhận; hàng thiếu hoặc sai thì tài xế báo "không lấy được".
- Trách nhiệm với hàng: từ lúc kho ghi nhận (BR-112) tới lúc xe quét nhận, **kho gửi** giữ; từ lúc quét nhận tới lúc quét giao, **chuyến** giữ; sau khi quét giao, **kho nhận** giữ. Hàng mất trước khi xe tới: tài xế báo "không lấy được", tra theo người kho đã nhận.
- Khách tra cứu thấy "Đã giao tới kho X".
- Tải là tổng kg, m³ khai trên đơn, không phải cân thật.
- Không GPS liên tục; tiến độ lấy từ các lần bấm và quét. Tài xế cần có mạng, không offline.
- Một đơn nhiều kiện: nhiều tem cùng một mã, quét một lần. Không giao một phần, không tách đơn (chuyến riêng ⏳ tách lô theo BR-95).
- Tài xế trả mọi chi phí chuyến bằng tiền tạm ứng. Lương khoán theo chuyến; lương cứng, BHXH ngoài hệ thống.

---

## 2. Thuật ngữ và thực thể

| Thuật ngữ | Định nghĩa |
|---|---|
| **Kho** | ✅ Nút của tuyến: tên, khu vực, địa chỉ, tọa độ, dùng/ngừng. Điểm xe giao và nhận hàng. Mỗi khu vực một kho |
| **Bãi** | ✅ Nơi xe đậu khi chưa chạy hoặc bảo dưỡng; có phút, km tới kho TP.HCM. Không có đơn, không thuộc tuyến |
| **Tuyến** | Danh sách **kho** có thứ tự, mỗi kho có `phut_tu_diem_dau`, `km_tu_diem_dau`, cờ `la_diem_nghi`. Có định mức chi phí (dầu, cầu đường, bốc xếp) và lương khoán |
| **Tuyến về** | ✅ Tuyến các kho theo thứ tự ngược, vd T01 → T01-V. Phút, km tính lại từ kho cuối cũ; định mức nhập riêng |
| **Tuyến nối thẳng** | ✅ Một tuyến đi qua cả kho gửi và kho nhận, đúng chiều; hàng không đổi xe |
| **Chuyến** | Giờ khởi hành + xe + người + các đơn. Ba loại: `TUYEN` (chạy tuyến, có thể 0 đơn), `RIENG` (chuyến riêng), `DIEU_XE` (chạy rỗng về kho/bãi, không theo tuyến). `RIENG` thuộc ⏳ |
| **Giờ khởi hành** | ✅ Lúc xe có mặt ở kho đầu. Đi từ bãi thì giờ rời bãi = giờ khởi hành − phút bãi → kho, xe bị chiếm từ giờ rời bãi |
| **Lộ trình dừng** | ✅ Các kho xe sẽ dừng: kho có đơn phải nhận hoặc phải giao. Kho không có việc không nằm trong lộ trình |
| **Kho cuối chuyến** | ✅ Mặc định là kho giao xa nhất; lúc chốt Điều phối chọn được kho xa hơn trên tuyến. Chuyến 0 đơn: Điều phối chọn |
| **Tải theo đoạn** | ✅ Kg, m³ trên xe lúc rời từng kho |
| **Trên xe / đã giữ chỗ / còn nhận được** | ✅ Hàng đã quét nhận chưa giao / đơn đã thêm chưa quét nhận / phần thật sự thêm được trên mọi đoạn đơn đi qua |
| **Đơn hàng** | Khách + hàng (kg, m³, số kiện, mô tả) + kho gửi + kho nhận + hạn giao + cước (chốt lúc tạo). Một đơn một mã QR. Hạn giao = hạn xe phải **tới kho nhận** |
| **Nơi giữ hàng** | ✅ Nơi hàng đã lấy mà chưa giao được đang nằm: **kho** đã ký giữ, hoặc **trên xe X (sự cố)** khi xe hỏng giữa đường |
| **Đơn trả** | ✅ Đơn giao thất bại được chở ngược về kho gửi (cờ `chieu_tra`) |
| **Ghép** | Bản ghi liên kết Đơn–Chuyến, có cờ `hieu_luc`; lịch sử ghép được giữ |
| **Chuyến riêng, lô** | ⏳ Dịch vụ thuê nguyên xe cho công ty. Đơn lớn chia thành lô, mỗi lô một xe một chuyến |
| **Quen tuyến** | ✅ Hệ thống tự tính: tài xế đã hoàn thành ≥ 1 chuyến trên tuyến đó hoặc tuyến về của nó trong `CFG-30` **ngày lịch** (giờ Việt Nam) gần nhất |
| **Giờ lái / giờ làm việc** | ✅ Giờ lái: thời gian xe chạy. Giờ làm việc: từ bắt đầu tới kết thúc chuyến, gồm dừng và bốc dỡ |
| **Phụ xe** | ✅ Người đi cùng: bốc xếp, đếm kiện, phụ giao nhận. Không lái |
| **Sự cố** | Tài xế báo trong chuyến; không đổi trạng thái chuyến. Không chạy tiếp được thì kết thúc do sự cố (BR-68) |
| **Tải trọng cho phép chở** | Khối lượng hàng tối đa (khác khối lượng toàn bộ theo thiết kế, dùng xét bằng lái) |

### 2.1 Công thức

Thời gian tính theo phút, giờ Việt Nam; tiền là số nguyên đồng; kg, m³ là số thập phân (không dùng float). Mỗi dòng là một hàm trong `domain/`, test theo đúng công thức.

| Đại lượng | Công thức | Đơn vị | BR |
|---|---|---|---|
| KL quy đổi | m³ × `CFG-01` | kg | 46 |
| KL tính cước | max(kg thực, KL quy đổi) | kg | 47 |
| Cước đơn kho → kho | max(cước tối thiểu, đơn giá/kg của cặp kho × KL tính cước), làm tròn **lên** bội `CFG-06`, dùng bản sao giá lúc tạo đơn | đồng | 32, 48 |
| Cước chuyến riêng | ✅ Theo bảng giá công ty (loại xe, km, mức tối thiểu), chốt lúc tạo đơn | đồng | 94 |
| Phút dừng tại kho | ✅ `CFG-08` + (n − 1) × `CFG-11`, n = số việc (giao + nhận) ở kho đó | phút | 63 |
| Giờ tới kho | ✅ Giờ rời điểm dừng trước + (`phut_tu_diem_dau` kho này − kho trước) + nghỉ thêm nếu có (BR-20). Kho đầu: giờ khởi hành + `phut_tu_diem_dau` của nó | phút | 63 |
| Giờ rời kho | ✅ Giờ tới + phút dừng (dự kiến chưa cộng 10 phút chờ Điều phối; khi chạy dùng giờ thật) | phút | 63, 80 |
| Hoàn thành dự kiến | ✅ Giờ rời kho cuối. 0 đơn: giờ khởi hành + phút tới kho cuối đã chọn | phút | 64 |
| Được chạy tiếp từ | ✅ **Xe:** hoàn thành + `CFG-27` (30 phút). **Người:** hoàn thành + `CFG-05` (120 phút). Trước khi xong tính theo dự kiến, sau khi xong theo thật | phút | 64, 76 |
| Khoảng chiếm | [giờ rời bãi hoặc giờ khởi hành, được chạy tiếp từ), **nửa mở**; tính riêng cho xe và cho người | — | 16, 17 |
| Giờ lái dự kiến | ✅ Phút đường từ kho đầu tới kho cuối chuyến, cộng phút bãi → kho nếu có; không tính dừng, nghỉ, `CFG-05`. Đặt đúng vào từng đoạn đường của lịch trình để xét 24 giờ (BR-18) | phút | 18, 65 |
| Giờ lái thật | ✅ max(giờ lái dự kiến, (kết thúc − bắt đầu) − Σ phút dừng dự kiến ở các kho − Σ phút nghỉ BR-20 đã có trong lịch) (D4, Kiệt chốt 07/12: không trừ nghỉ BR-20 thì chuyến chạy đúng giờ ra lớn hơn dự kiến). Khi xét 24 giờ, chuyến đã xong: lấy **các đoạn lái của lịch trình, dời theo giờ bắt đầu thật**; chỉ **phần dư** (thật − dự kiến) rải đều từ bắt đầu tới kết thúc chuyến. Chuyến chạy đúng giờ thì giống hệt dự kiến, kết quả không đổi theo lúc xếp. Tính bằng số chính xác (Decimal), không làm tròn | phút | 83 |
| Giờ làm việc | ✅ Kết thúc − bắt đầu (gồm dừng, bốc dỡ); chuyến chưa chạy dùng dự kiến | phút | 111 |
| Tải khi rời kho k | ✅ Σ kg (m³) các đơn nhận ở kho ≤ k và giao ở kho > k | kg, m³ | 01, 02 |
| Còn nhận được của đơn mới | ✅ Nhỏ nhất, trên mọi đoạn đơn đi qua, của (tải trọng − trên xe − đã giữ chỗ); xét cả kg và m³ | kg, m³ | 79 |
| Tỷ lệ lấp đầy | ✅ Lớn nhất theo đoạn của max(kg/tải trọng, m³/thể tích). Báo cáo: Σ(kg trên xe × km đoạn) / (tải trọng × Σ km) | % | 99 |
| ETA kế hoạch | Giờ tới từng kho lúc chốt, lưu lại, không tính lại khi chạy. Thêm đơn dọc đường: giữ ETA cũ để đo trễ, lưu thêm ETA mới ✅ | phút | 71 |
| Độ trễ | Giờ "Đã tới kho" − ETA kế hoạch; âm là sớm | phút | 73 |
| Lãi dự kiến | Σ cước đơn hiệu lực − định mức − lương tài xế − lương phụ xe (nếu có) | đồng | 52 |
| Định mức của chuyến (lúc chốt) | ✅ Dầu, cầu đường = định mức tuyến × (km kho đầu → kho cuối + km bãi → kho nếu đi từ bãi) / km tuyến, **mỗi khoản làm tròn lên** bội `CFG-06`. Bốc xếp: giữ mức tuyến, 0 đơn thì bằng 0, không chia theo km. Lương: theo quy định công ty, có mức tối thiểu mỗi chuyến nếu công ty nhập. Chia cầu đường theo km là gần đúng (trạm thu phí không rải đều), chi thật theo chứng từ | đồng | 23, 52, 53, 71 |
| Định mức đối chiếu khi kết thúc do sự cố | ✅ Dầu, cầu đường đã chốt × km thật / km dự kiến **của chuyến**; chỉ để đối chiếu, không đổi tạm ứng đã cấp | đồng | 68 |
| Lãi chuyến | ✅ Σ doanh thu đơn giao thành công − Σ chi phí đã duyệt − lương tài xế − lương phụ xe (nếu có). Đã quyết toán: số đã khóa + Σ doanh thu ghi sau | đồng | 51, 113 |
| Chênh lệch tạm ứng | Σ tạm ứng `HIEU_LUC` − Σ chi phí đã duyệt; dương: tài xế nộp lại, âm: công ty trả thêm | đồng | 55 |
| Dầu tham khảo | (km kết thúc − km bắt đầu) × `dinh_muc_lit_100km` / 100; chỉ để xem | lít | 24, 34 |
| Lãi xe theo tháng | Giữ báo cáo cũ (theo tháng khởi hành): Σ lãi đã khóa − chi phí cố định tháng; ✅ cộng doanh thu ghi sau có ngày giao trong tháng | đồng | UC-26 |

---

## 3. Tham số cấu hình (Quản lý chỉnh được)

| Mã | Tham số | Mặc định | Ghi chú |
|---|---|---|---|
| CFG-01 | Hệ số quy đổi thể tích (kg/m³) | 333 | Cần kiểm tra với nhà xe |
| CFG-02 | Cảnh báo giấy tờ sắp hết hạn (ngày) | 30 | Đề xuất của nhóm |
| CFG-03 | ~~Bán kính cảnh báo vị trí quét~~ | — | Bỏ ở 0.5 |
| CFG-04 | Số lần giao không được (trừ sự cố xe) thì chỉ còn trả hàng | 3 | BR-37. ✅ 0.5 chỉ đếm lỗi phía khách |
| CFG-05 | Cách giữa hai chuyến **của người** (phút) | ✅ **120** (0.5: 60) | Tài xế và phụ xe. Cùng tài xế chạy tiếp thì xe cũng chờ theo |
| CFG-06 | Làm tròn cước | 1.000 đ | Đề xuất |
| CFG-07 | Giờ lái tối đa trong 24 giờ / liên tục | ✅ **10 / 4 giờ** (0.5: 10/48/4) | 10 giờ: quy định nội bộ. 4 giờ: Điều 64. Phần 48 giờ chuyển sang CFG-29 |
| CFG-08 | Phút dừng cho việc đầu tiên ở một kho | 20 | Đề xuất |
| CFG-09 | Ngưỡng trễ để gắn cờ (phút) | 15 | Đề xuất |
| CFG-10 | Cảnh báo đơn chờ ghép sắp tới hạn (giờ) | 24 | Đề xuất |
| CFG-11 | Phút dừng thêm cho mỗi việc khác ở cùng kho | ✅ 5 | **Số giả định**, có dữ liệu thật thì chỉnh |
| CFG-12 | Chờ Điều phối thêm đơn tối đa (phút) | ✅ 10 | BR-80 |
| CFG-13 | ~~Tham số thêm đơn khi xe giữa hai kho~~ | — | Bỏ ở bản 2 – chuyển hướng phát triển |
| CFG-14 | ~~Tham số thêm đơn khi xe giữa hai kho~~ | — | Bỏ ở bản 2 – chuyển hướng phát triển |
| CFG-15 | Tuyến gần: giờ lái tới (giờ) | ✅ 4 | **Quy định công ty** vì bốc xếp, không phải luật 4 giờ liên tục (BR-103) |
| CFG-16 | ~~Tham số chuyến 2 tài~~ | — | Bỏ ở bản 2 – chuyển hướng phát triển |
| CFG-17 | ~~Tham số chuyến 2 tài~~ | — | Bỏ ở bản 2 – chuyển hướng phát triển |
| CFG-18 | Dừng từ bao nhiêu phút thì ngắt lái liên tục | ✅ 15 | Nguồn báo và Tài tra (phụ lục Thông tư 05/2024), chưa đọc văn bản gốc. `CFG-08` = 20 ≥ 15 nên mỗi lần dừng ở kho là đã ngắt |
| CFG-19 | Nghỉ liền tối thiểu giữa hai đợt làm việc (giờ) | ✅ 12 | Quy định công ty, theo Điều 110 Bộ luật Lao động 2019 (Tài đọc) |
| CFG-20 | Hạn tài xế trả lời nhận/nghỉ (phút sau khi xong chuyến) | ✅ 30 | Không trả lời coi là nghỉ |
| CFG-21 | Hết hạn đăng ký (phút trước giờ chạy) | ⏳ 45 | BR-86 |
| CFG-22 | ~~Tham số trung chuyển~~ | — | Bỏ ở bản 2 – chuyển hướng phát triển |
| CFG-23 | ~~Tham số trung chuyển~~ | — | Bỏ ở bản 2 – chuyển hướng phát triển |
| CFG-24 | Hàng trả chờ quá (ngày) thì cảnh báo | ✅ 7 | BR-90 |
| CFG-25 | Chuyến riêng: hàng tối thiểu (kg) | ⏳ trống | Công ty quy định; trống thì không áp |
| CFG-26 | Xe trống dưới (%) thì gợi ý không ghé thêm | 5 | Chỉ gợi ý, BR-82 |
| CFG-27 | Cách giữa hai chuyến **của xe** (phút) | ✅ 30 | Kiểm xe, đổ dầu |
| CFG-28 | Cảnh báo giờ làm việc trong 24 giờ quá (giờ) | ✅ 12 | Cảnh báo, không chặn (Điều 107, Tài đọc; chế độ riêng theo Điều 116 chưa tra) |
| CFG-29 | Cảnh báo giờ làm việc trong tuần quá (giờ) | ✅ 48 | Cảnh báo, không chặn (Điều 105, Tài đọc) |
| CFG-30 | Số ngày xét quen tuyến | ✅ 90 | BR-110 |
| CFG-31 | Một đợt làm việc dài tối đa (giờ) | ✅ 14 | Số nhóm đặt, quy định công ty (BR-84) |
| CFG-32 | Cảnh báo chưa có số giờ nghỉ liền này trong tuần | ✅ 24 | Cảnh báo, theo Điều 111 (Tài đọc) |
| CFG-33 | Được bắt đầu sớm tối đa (phút) | ✅ 30 | BR-26 |
| CFG-34 | Được bắt đầu trễ tối đa (phút) trước khi cần Điều phối xác nhận | ✅ 120 | BR-26, số nhóm đặt |

Ngoài ra Quản lý nhập: bảng giá cặp kho, lương tài xế, phụ xe, lương tối thiểu mỗi chuyến, tải mỗi xe; ⏳ bảng giá chuyến riêng.

---

## 4. Quy tắc nghiệp vụ

Mức: **Chặn** = từ chối; **Cảnh báo** = cho làm, có hiện và ghi log; **Gợi ý** = chỉ hiện để Điều phối quyết.
Kiểm khi: G = ghép/gỡ đơn trước khi chạy, C = chốt, X = lập chuyến hoặc đổi xe/người, B = bắt đầu, D = thêm đơn khi đang chạy.

### Nhóm A – Kho, tuyến, ghép đơn

| Mã | Quy tắc | Mức | Kiểm |
|---|---|---|---|
| BR-01 | ✅ *Sửa.* Kg trên xe **khi rời từng kho** ≤ tải trọng cho phép chở (0.5: tổng mọi đơn) | Chặn | G, C, X, D |
| BR-02 | ✅ *Sửa.* m³ trên xe khi rời từng kho ≤ thể tích thùng | Chặn | G, C, X, D |
| BR-03 | ✅ *Sửa.* Kho gửi (hoặc kho đang giữ hàng) và kho nhận đều thuộc tuyến | Chặn | G, D |
| BR-04 | ✅ *Sửa.* Kho gửi đứng **trước** kho nhận trên tuyến; xe chỉ tiến, không quay lại | Chặn | G, D |
| BR-05 | ~~Khung giờ lấy~~ | | Bỏ ở 0.6 – không lấy tận nơi |
| BR-06 | Giờ tới kho nhận ≤ hạn giao. ✅ Trước khi chạy: **chặn**. Thêm khi xe đang chạy chuyến: **cảnh báo**, Điều phối quyết, ghi lý do | Chặn / Cảnh báo | G, C / D |
| BR-07 | Một đơn có tối đa một bản ghi ghép hiệu lực | Chặn | G, D |
| BR-08 | Không tách đơn. Chuyến riêng tách lô theo BR-95 | Chặn | Mô hình |
| BR-09 | ✅ *Sửa.* Ghép đơn `CHO_GHEP` vào chuyến `LAP`, hoặc vào chuyến `DANG_CHAY` theo nhóm I | Chặn | G, D |
| BR-10 | Điểm dừng không lưu bảng, suy ra theo BR-63 | — | — |

### Nhóm B – Xe và tài xế

| Mã | Quy tắc | Mức | Kiểm |
|---|---|---|---|
| BR-11 | Xe `HOAT_DONG` | Chặn | X, C, B |
| BR-12 | Hạn đăng kiểm ≥ ngày hoàn thành dự kiến | Chặn | X, C, B, G |
| BR-13 | Hạn bảo hiểm TNDS ≥ ngày hoàn thành dự kiến | Chặn | X, C, B, G |
| BR-14 | Hạng GPLX hợp khối lượng toàn bộ theo thiết kế: ≤ 3.500 kg → B; > 3.500–7.500 → C1; > 7.500 → C. C ⊇ C1 ⊇ B. | Chặn | X, C, B |
| BR-15 | GPLX còn hạn tới ngày hoàn thành dự kiến | Chặn | X, C, B, G |
| BR-16 | Xe không có hai chuyến (khác `HUY`) có khoảng chiếm giao nhau. ✅ Khoảng chiếm của xe gồm 30 phút (`CFG-27`) | Chặn | X, C, G |
| BR-17 | Tài xế, phụ xe không có hai chuyến có khoảng chiếm giao nhau. ✅ Khoảng chiếm của người gồm 2 giờ (`CFG-05`) | Chặn | X, C, G |
| BR-18 | ✅ *Sửa.* Trong **bất kỳ 24 giờ liên tiếp nào**, tài xế lái tối đa **10 giờ** (quy định nội bộ; 0.5: theo ngày 00:00–24:00). Chuyến đã xong dùng giờ lái thật (BR-83), chưa chạy dùng dự kiến. Code `phut_lai_theo_ngay` và test BR-18 phải viết lại | Chặn | X, C |
| BR-19 | ✅ *Sửa.* 0.5 chặn 48 giờ lái/tuần. Nay **cảnh báo, không chặn** theo giờ **làm việc** (BR-111) | Cảnh báo | X, C |
| BR-20 | Giữa hai điểm nghỉ của tuyến cách nhau > 4 giờ chạy → cảnh báo khi lưu tuyến. ✅ *Thêm:* dừng ≥ `CFG-18` phút (kể cả dừng ở kho) thì ngắt lái liên tục; đoạn giữa hai điểm dừng > 4 giờ lái thì lịch trình tự cộng `CFG-18` phút nghỉ cho mỗi 4 giờ. Khi đang chạy vượt 4 giờ (kẹt đường, bất khả kháng): cảnh báo, ghi lý do, không chặn | Cảnh báo; tự tính | Lưu tuyến; tính lịch trình |
| BR-21 | Giấy tờ hết hạn trong `CFG-02` ngày (tính cả ngày thứ `CFG-02`) → bảng cảnh báo | Cảnh báo | Hằng ngày |
| BR-110 | ✅ **Bộ lọc tài xế.** Danh sách xếp tài xế hiện người đạt BR-14, 15, 17, 18, 75, 76, 84; người không đạt vẫn hiện **kèm lý do**. Sắp: quen tuyến (mục 2, tự tính) → còn nhiều giờ lái → tên. Chưa quen tuyến: cảnh báo, Điều phối xác nhận được | Chặn; cảnh báo | X |

### Nhóm C – Vòng đời chuyến

| Mã | Quy tắc | Mức |
|---|---|---|
| BR-22 | Lập chuyến bắt buộc có tuyến (chuyến `TUYEN`), giờ khởi hành, xe, tài xế thỏa nhóm B và BR-74, 75, 76 ngay khi tạo; sinh ra ở `LAP` | Chặn |
| BR-23 | Chốt: kiểm lại nhóm A, B, J, L; chuyến 0 đơn phải xác nhận "chạy rỗng" và chọn kho cuối; chốt định mức **của chuyến** (theo đoạn xe chạy, mục 2.1), lương, kho cuối (BR-71) | Chặn |
| BR-24 | Mở chốt chỉ khi không còn tạm ứng `HIEU_LUC` | Chặn |
| BR-25 | Hủy chuyến chỉ khi `LAP`, `DA_CHOT`, bắt buộc lý do; đơn về `CHO_GHEP`; tạm ứng phải thu hồi trước. ✅ Thêm: chuyến sau bị lệch vị trí thì gắn cờ (BR-78) | Chặn |
| BR-26 | ✅ *Sửa.* Bắt đầu chỉ do tài xế của chuyến, trong khung [giờ dự kiến − `CFG-33`, giờ dự kiến + `CFG-34`]; giờ dự kiến đã lùi theo BR-73. **Đi từ bãi: giờ dự kiến là giờ rời bãi**, vì tài xế bấm bắt đầu ở bãi. Ngoài khung: Điều phối xác nhận, ghi lý do; mở chốt thì xác nhận này mất, chốt lại phải xác nhận lại. (0.5: trong ngày khởi hành.) Kiểm lại BR-11…15, vị trí (74, 75), khoảng cách theo giờ **thật** (76), đợt làm việc (84); nhập km (70); xe, người không có chuyến khác đang chạy | Chặn |
| BR-27 | ~~Xuất phát~~ | Bỏ ở 0.5 |
| BR-28 | Tài xế kết thúc chỉ khi mọi đơn hiệu lực đã `DA_GIAO`, `TRA_HANG` hoặc `THAT_BAI`; nhập km cuối. ✅ Phải ở kho cuối chuyến; không còn đơn `DA_LAY` nên xe luôn trống (BR-88) | Chặn |
| BR-29 | Sau `DA_QUYET_TOAN`, chuyến và chi phí chỉ đọc, kể cả Quản lý | Chặn |
| BR-30 | Mọi chuyển trạng thái ghi lịch sử. ✅ Thêm: mọi lần thêm/gỡ đơn khi đang chạy ghi tải, giờ trước và sau, người quyết, cảnh báo lúc đó | — |

### Nhóm D – Đơn hàng

| Mã | Quy tắc | Mức |
|---|---|---|
| BR-31 | ✅ *Sửa.* Đơn kho → kho: có khách, kg > 0, m³ > 0, số kiện ≥ 1, kho gửi ≠ kho nhận, hạn giao > lúc tạo; có **tuyến nối thẳng**; không có thì không tạo được đơn, báo rõ, muốn phục vụ thì lập tuyến xuyên | Chặn |
| BR-32 | Tạo đơn chốt cước ngay, lưu bản sao giá; đổi bảng giá sau không ảnh hưởng | — |
| BR-33 | Sửa kg/m³/kho/hạn chỉ khi hàng chưa lấy; đơn đang ghép thì kiểm cả chuyến (BR-67); cước tính lại từ bản sao | Chặn |
| BR-34 | Hủy đơn khi `CHO_GHEP`, `DA_GHEP`, hoặc `THAT_BAI` chưa lấy. ✅ Đơn đã lấy hàng rồi giao lại (về `CHO_GHEP`, `DA_GHEP`) cũng không hủy được: hàng đang ở kho công ty, chỉ giao hoặc trả. Kho không còn việc thì tự bỏ khỏi lộ trình; kho còn hàng phải giao thì vẫn ghé | Chặn |
| BR-35 | Không giao một phần | Chặn |
| BR-36 | ✅ *Sửa.* Đơn `THAT_BAI` đã lấy: **giao lại** hoặc **trả hàng** (nhóm L2), xử lý ngay vì hàng đã ở kho; bản ghi ghép hết hiệu lực khi dỡ. Chưa lấy: ghép lại hoặc hủy khi chuyến xong (như 0.5) | Chặn |
| BR-37 | ✅ *Sửa.* Đếm **mọi lần giao không được** của đơn, trừ lý do sự cố xe; không lấy được thì không đếm. Một lần = xe chở tới mà kho từ chối, hoặc Điều phối đề nghị kho nhận lại mà kho vẫn từ chối (có lý do, Điều phối ghi). Đủ `CFG-04` lần → không giao lại được, chỉ còn trả hàng. Điều phối được chọn trả sớm hơn | Chặn |
| BR-112 | ✅ **Kho đã nhận hàng của khách:** đơn có "kho nhận lúc" và "người nhận" (Điều phối ghi lúc tạo đơn, hoặc sau khi khách mang hàng tới). Khách tra cứu thấy "Kho X đã nhận hàng lúc …", ✅ không hiện tên người nhận. Chưa ghi: cảnh báo khi chốt chuyến; tới lúc tài xế **quét lấy** mà vẫn chưa ghi thì **bắt chọn một lý do**. Đây là trường của đơn, không phải quản lý kho | Cảnh báo; quét lấy: Chặn nếu không chọn lý do |

### Nhóm E – Quét mã tại kho

| Mã | Quy tắc | Mức |
|---|---|---|
| BR-38 | Tài xế chỉ quét đơn có ghép hiệu lực thuộc chuyến của mình đang chạy. ✅ Chỉ quét được đơn **của kho đang đứng** | Chặn |
| BR-39 | Quét lấy: `DA_GHEP` → `DA_LAY`. ✅ Bắt buộc ≥ 1 ảnh và xác nhận số kiện = số kiện đơn; sai thì báo "không lấy được" (lý do, ảnh) → `THAT_BAI` | Chặn |
| BR-40 | Quét giao: `DA_LAY` → `DA_GIAO` (hàng giao tại kho nhận; đơn trả: → `TRA_HANG`), hoặc giao không được → `THAT_BAI` kèm dỡ tại kho (BR-88) | Chặn |
| BR-41 | Giao thành công bắt buộc ≥ 1 ảnh, chữ ký, tên người nhận (người của kho) | Chặn |
| BR-42 | Thất bại bắt buộc lý do từ danh mục + ≥ 1 ảnh. ✅ Lý do thuộc phía `KHACH`, `SU_CO_XE` hoặc **`VAN_CHUYEN`** (hàng hư, thiếu do chở, lỗi công ty; mới) để báo cáo phân biệt. BR-37 đếm `KHACH` và `VAN_CHUYEN`, không đếm `SU_CO_XE` | Chặn |
| BR-43 | Mỗi lượt quét lưu giờ máy chủ, GPS nếu có; không có thì gắn cờ `thieu_gps` | Cảnh báo |
| BR-44 | ~~Cảnh báo sai vị trí~~ | Bỏ ở 0.5 |
| BR-45 | Quét lại đơn đã chuyển trạng thái → trả trạng thái hiện tại, không tạo bản ghi | — |
| BR-97 | ✅ **Trừ tải ngay.** Quét giao thành công thì đơn rời xe, hệ thống tính lại tải và hiện cho Điều phối ba số: trên xe, đã giữ chỗ, còn nhận được (kg, m³), kèm "cập nhật lúc". Giao không được cũng trừ tải, vì hàng dỡ ngay tại kho (BR-88) | — |
| BR-98 | ✅ **Đã tới kho / Rời kho.** Tài xế bấm khi tới (giờ máy chủ, GPS nếu có) và khi rời. Tại kho: **giao trước, nhận sau**. Không rời được khi còn đơn của kho này chưa quét và chưa báo lý do | Chặn |

### Nhóm F – Tiền

| Mã | Quy tắc | Mức |
|---|---|---|
| BR-46 | KL quy đổi = m³ × `CFG-01` | — |
| BR-47 | KL tính cước = max(kg thực, KL quy đổi) | — |
| BR-48 | ✅ *Sửa.* Cước theo **cặp kho** gửi–nhận (0.5: cặp tỉnh). Không có giá → không tạo được đơn | Chặn |
| BR-49 | Kiểm tải dùng kg thực | — |
| BR-50 | ✅ *Sửa.* **Chỉ đơn giao thành công mới có doanh thu**, chưa giao thì 0. Ghi cho chuyến chở đơn tới kho nhận mà được giao thành công. Kho nhận lại tại chỗ (BR-89): tính cho **chuyến đã chở tới**. Giao lại bằng chuyến khác: tính cho **chuyến đó**. Đơn thêm dọc đường tính vào chuyến đang chạy. Đơn trả không doanh thu | — |
| BR-51 | ✅ *Sửa.* Lãi tính **từng chuyến** (mục 2.1), trừ thêm lương phụ xe. Chuyến rỗng là chuyến riêng có lãi âm. Không làm lãi theo vòng | — |
| BR-52 | Lãi dự kiến hiện khi ghép, chốt, thêm đơn; âm thì cảnh báo, yêu cầu xác nhận | Cảnh báo |
| BR-53 | Tạm ứng từ `DA_CHOT` tới trước `HOAN_THANH`, tổng `HIEU_LUC` ≤ định mức đã chốt **của chuyến**. ✅ Cấp cho tài xế. Thêm đơn dọc đường không đổi tạm ứng đã cấp | Chặn |
| BR-54 | Chi phí: > 0, ghi chú, ≥ 1 ảnh; khoản dầu ghi số lít | Chặn |
| BR-55 | Quyết toán chỉ khi `HOAN_THANH`, không còn khoản `CHO_DUYET`, ✅ **không chờ** đơn thất bại (quyết toán là tạm ứng trừ chi phí, không liên quan cước đơn); ghi cách xử lý chênh lệch | Chặn |
| BR-56 | Công nợ: đơn `DA_GIAO` sinh khoản phải thu bằng cước, tại lúc `DA_GIAO` (kể cả kho nhận lại); thanh toán là trường riêng | — |
| BR-61 | ~~Điều chỉnh cước tay~~ | Bỏ ở 0.5 |
| BR-62 | Nhật ký tiền: chỉ thêm, không sửa/xóa | Chặn |
| BR-113 | ✅ **Doanh thu ghi sau.** Đơn thành `DA_GIAO` sau khi chuyến hưởng doanh thu (BR-50) đã quyết toán: số đã khóa **giữ nguyên** (BR-29), thêm một dòng chỉ-thêm gồm đơn, chuyến, số tiền, ngày giao, người ghi. Lãi chuyến hiển thị = lãi đã khóa + Σ ghi sau. Báo cáo tháng: ghi sau tính vào **tháng giao được**, tháng cũ không đổi. Giao trước khi quyết toán thì tính thẳng vào chuyến (báo cáo theo tháng khởi hành), không có dòng ghi sau; cùng một ngày giao có thể vào tháng khác nhau tùy chuyến đã quyết toán hay chưa, nhóm chấp nhận. Tạm ứng, chênh lệch không đổi | Chặn |
| BR-94 | ⏳ Giá và chính sách chuyến riêng do công ty quy định; giá chốt lúc tạo đơn; mỗi lần sửa giá ghi ai, lúc nào. Công nợ theo **từng lô giao xong** | — |

### Nhóm G – Phân quyền, tra cứu, dữ liệu

| Mã | Quy tắc | Mức |
|---|---|---|
| BR-57 | Phân quyền kiểm tại máy chủ cho mọi API | Chặn |
| BR-58 | Tài xế chỉ xem, thao tác chuyến của mình. ⏳ Thêm khi làm đăng ký: thấy chuyến mở đăng ký mà mình đủ điều kiện, chỉ các thông tin cần | Chặn |
| BR-59 | Khách tra cứu bằng mã đơn + 4 số cuối SĐT; ✅ hiện thêm kho đã nhận hàng lúc nào (BR-112); không hiện GPS, SĐT tài xế, cước | Chặn |
| BR-60 | Đã có tham chiếu thì không xóa, chỉ `NGUNG`. ✅ Kho, tuyến: còn đơn chưa xong hoặc chuyến chưa chạy thì không cho ngừng | Chặn |
| BR-100 | ✅ Quản lý có toàn quyền, trừ bốn việc ở mục 6.2 | Chặn |

### Nhóm H – Thời gian, sự kiện chuyến

| Mã | Quy tắc | Mức | Kiểm |
|---|---|---|---|
| BR-63 | ✅ *Sửa.* Lịch trình theo kho: mỗi kho trong lộ trình dừng là **một** điểm dừng; tại kho giao trước, nhận sau; trong mỗi nhóm hạn giao sớm trước rồi tới mã đơn. Kho không có việc thì đi qua. Giờ tới, phút dừng theo mục 2.1 | — | Tính lịch trình |
| BR-64 | ✅ *Sửa.* Khoảng chiếm kết thúc ở "được chạy tiếp từ": xe +30 phút, người +2 giờ | — | Tính lịch trình |
| BR-65 | Giờ lái dự kiến theo mục 2.1 | — | X, C |
| BR-66 | Tuyến ≤ 10 giờ lái (giữ như 0.5) | Chặn | Lưu tuyến |
| BR-67 | Mỗi lần ghép, gỡ, đổi xe, đổi người: kiểm lại cả chuyến (01, 02, 06, 12, 13, 15, 16, 17, 74, 75, 76 và giờ lái). Vi phạm → không thực hiện, nêu đơn bị ảnh hưởng. Thêm khi chuyến đang chạy: theo nhóm I | Chặn | G, X |
| BR-68 | Kết thúc do sự cố (lý do bắt buộc, cờ `ket_thuc_bat_thuong`): đơn chưa xong thành `THAT_BAI` lý do "sự cố xe". ✅ Đơn đã lấy có nơi giữ **"trên xe X (sự cố)"**; Điều phối chọn vị trí xe (kho gần nơi dừng). Xe về kho thì dỡ, kho ký giữ, nơi giữ đổi sang kho đó. **Xe chưa dỡ xong thì không lập chuyến mới** cho xe, trừ chuyến `DIEU_XE` đưa xe về kho. Chuyển hàng sang xe khác giữa đường: hướng phát triển. Kế toán nhập lương tay, có lý do | Chặn |
| BR-69 | ✅ *Sửa.* Đơn đã lấy mà `THAT_BAI` luôn có nơi giữ hàng (kho, hoặc trên xe sự cố). Giao lại hoặc trả thì **kho giữ** là điểm lấy mới; còn "trên xe (sự cố)" thì phải dỡ ở kho trước. Cước giữ nguyên; đổi hạn theo thỏa thuận | Chặn |
| BR-70 | Bắt đầu và kết thúc chuyến nhập km + ảnh; km không giảm; cập nhật `km_dong_ho` | Chặn | B, kết thúc |
| BR-71 | Lúc chốt lưu định mức của chuyến (theo đoạn xe chạy, mục 2.1), lương, ETA kế hoạch, ✅ kho cuối và **danh sách kho giao** (cố định, chỉ mở rộng theo BR-79) | — | C |
| BR-72 | Giao sau hạn vẫn cho giao, đánh dấu "giao trễ", không giảm cước | Cảnh báo | Quét giao |
| BR-73 | ✅ *Sửa.* Độ trễ tính từ "Đã tới kho"; trễ quá `CFG-09` gắn cờ; chuyến kế bị ảnh hưởng thì cảnh báo, giờ chạy kế lùi theo khoảng cách thật. Cảnh báo đơn chờ ghép còn dưới `CFG-10` giờ | Cảnh báo | Mỗi lượt |

### Nhóm I – Vị trí và thêm đơn khi xe đang ở kho (mới)

| Mã | Quy tắc | Mức | Kiểm |
|---|---|---|---|
| BR-74 | ✅ Kho đầu của chuyến = nơi **xe** đang đứng lúc khởi hành (kho cuối chuyến trước; chưa có chuyến thì bãi, kho gốc; kết thúc do sự cố thì nơi dừng). Xe ở bãi: kho đầu là kho gắn bãi và kịp tới. Kho đầu không bắt buộc là kho đầu tuyến | Chặn | X, C, B |
| BR-75 | ✅ Như BR-74 cho tài xế, phụ xe; xét **riêng** với xe, được đổi xe ở cùng kho | Chặn | X, C, B |
| BR-76 | ✅ Xong chuyến: **người** cách `CFG-05` (2 giờ), **xe** cách `CFG-27` (30 phút) mới chạy tiếp. Đổi tài xế thì xe chỉ chờ 30 phút; cùng tài xế thì chờ theo người. Lúc xếp dùng giờ dự kiến, lúc bắt đầu dùng giờ thật; trễ thì chuyến kế lùi theo. Áp cho cả chuyến gần | Chặn | X, C, B |
| BR-77 | ✅ Mọi lần xe đi tới kho/bãi khác đều là chuyến, kể cả chạy rỗng. Chuyến `DIEU_XE`: nhập nơi đến, km, phút, lý do. Xe hoặc người tự về bằng cách khác (kéo xe, đi nhờ): Điều phối chỉnh vị trí tay, ghi lý do, lưu lịch sử | Chặn | — |
| BR-78 | ✅ Hủy, sự cố, chỉnh vị trí làm chuyến sau không còn khớp → không chặn thao tác, chuyến sau gắn cờ `DUT_CHUOI`, không chốt và không bắt đầu được tới khi sửa | Cảnh báo, rồi Chặn ở C, B | — |
| BR-79 | ✅ **Điều kiện thêm đơn khi đang chạy:** (1) xe **còn chỗ** kg và m³ trên mọi đoạn đơn đi qua; (2) kho lấy là kho đang đứng hoặc ở phía trước; (3) kho nhận **đã có trong lộ trình dừng** và ở sau kho lấy, kể cả kho đang chỉ dừng để lấy; (4) đơn `CHO_GHEP`. Hết chỗ thì không hiện gợi ý, xe đi tiếp và vẫn dừng ở kho đã có việc | Chặn | D |
| BR-80 | ✅ **Kho đang có hàng phải giao:** chỉ thêm **sau khi mọi đơn giao ở kho đó đã xử lý**, theo tải thật, trước khi rời kho. Trong lúc chạy chỉ xem trước. Không có đơn phù hợp: đi luôn. Có đơn phù hợp: chờ Điều phối tối đa `CFG-12`; Điều phối bấm "Không thêm" hoặc quá giờ thì được rời. Đã thêm thì nhận xong mới rời | — | D |
| BR-81 | ✅ **Kho phía trước chưa trong lộ trình:** thêm được khi xe **còn ở kho trước đó** (chưa bấm "Rời kho"), theo chỗ trống hiện có, không tính chỗ sẽ trống sau này. Xe đã rời kho thì không thêm điểm dừng mới, đơn chờ chuyến khác (thêm khi xe giữa hai kho: hướng phát triển) | Chặn | D |
| BR-82 | ✅ **Gợi ý, Điều phối quyết:** cước thêm, phút trễ, đơn có thể trễ hạn, có đáng ghé không. Không bấm gì thì xe đi thẳng. Chọn ghé khi có cảnh báo trễ: ghi lý do. Trống dưới `CFG-26` thì gợi ý không ghé thêm; danh sách sắp: sát hạn → không thêm điểm dừng → cước cao | Gợi ý | D |
| BR-99 | ✅ Xe phải **đang ở một kho** (đã bấm tới, chưa bấm rời), hoặc ở kho đầu trước khi rời. Đơn thêm chỉ thành `DA_LAY` khi quét tại kho. Xe tới kho sau mà kho trước chưa xử lý: đơn về `CHO_GHEP`, bỏ điểm đó, báo Điều phối. Hai Điều phối cùng thêm: kiểm lại lúc bấm, người sau báo lỗi. Gỡ chỉ với đơn chưa lấy. Giao thất bại không chiếm chỗ vì hàng đã dỡ | Chặn | D |

### Nhóm J – Phân công tài xế (mới)

| Mã | Quy tắc | Mức |
|---|---|---|
| BR-83 | ✅ Giờ lái thật tính từ giờ bắt đầu và kết thúc chuyến (mục 2.1), không thêm nút. Nghỉ ăn dọc đường bị tính là lái, an toàn nhưng hơi dư; Điều phối sửa được, có lý do | — |
| BR-84 | ✅ **Đợt làm việc** của tài xế, phụ xe gồm các chuyến nối nhau mà khoảng nghỉ giữa hai chuyến **dưới** `CFG-19` (12 giờ). Một đợt (từ bắt đầu chuyến đầu tới kết thúc chuyến cuối) dài tối đa `CFG-31` (14 giờ). Nghỉ đủ 12 giờ thì bắt đầu đợt mới. Chặn được cả ca chạy nhiều chuyến gần nối nhau không ngủ. Kiểm lúc lập, chốt và **bắt đầu** (chuyến trước trễ có thể làm đợt quá dài, khi đó đổi người) | Chặn |
| BR-111 | ✅ Lưu **giờ làm việc** của từng người mỗi chuyến. Quá `CFG-28` trong 24 giờ, quá `CFG-29` trong tuần (Thứ Hai 00:00 → hết Chủ Nhật), hoặc trong tuần chưa có lần nghỉ liền `CFG-32` giờ: **cảnh báo** khi xếp, không chặn. Ghi là quy định công ty theo mức chung của Bộ luật Lao động; chế độ riêng cho lái xe (Điều 116) chưa tra | Cảnh báo |
| BR-85 | ✅ Xong chuyến, hệ thống hỏi tài xế cũ **"chạy tiếp hay nghỉ"**; không tạo chuyến nháp. Không trả lời trong `CFG-20` thì coi là nghỉ. Hết giờ lái thì không hỏi. Trạng thái tài xế: đang chạy, sẵn sàng, nghỉ | — |
| BR-86 | ✅ Điều phối lập chuyến. Tài xế cũ "chạy tiếp" và đạt điều kiện thì gợi ý sẵn, Điều phối xác nhận; nghỉ thì Điều phối chọn người khác từ danh sách đã lọc (BR-110). ⏳ **Tự đăng ký:** mở cho tài xế rảnh, đủ điều kiện, ở kho đó; Điều phối duyệt; hết hạn trước giờ chạy `CFG-21` phút; được duyệt thì các đăng ký trùng giờ tự hủy | Chặn |
| BR-87 | ✅ Không ai nhận thì Điều phối **xếp bắt buộc** người rảnh, đủ điều kiện (đúng nơi, không trùng, đủ 2 giờ, còn giờ lái, bằng lái, không nghỉ). Không vượt được bộ lọc. Từ chối được khi có lý do chính đáng (ốm, mệt), Điều phối xác nhận. Không ai đạt thì **xe chờ**. Tài xế không mở được điện thoại: Điều phối bấm hộ, ghi "qua điện thoại" | Chặn |
| BR-101 | ✅ Không có hàng về: không đặt mốc giờ, Điều phối tự quyết chờ, sang kho khác hay chạy rỗng. Hệ thống chỉ hiện xe chờ bao lâu, hàng ở kho gần, chi phí chạy rỗng, hàng chờ chiều về ngay lúc chốt chuyến đi | Gợi ý |

### Nhóm K – Chuyến riêng (mới, ⏳ làm sau cùng)

| Mã | Quy tắc | Mức |
|---|---|---|
| BR-93 | ⏳ Dành cho công ty hàng nhiều (1 xe, hoặc 2–3 xe). Lấy ở địa chỉ công ty hoặc kho/bãi, đi **thẳng** tới địa chỉ nhận. **Không ghép đơn lẻ, không ghé, không thêm đơn** từ lúc nhận tới lúc giao xong, kể cả khi còn chỗ | Chặn |
| BR-95 | ⏳ Đơn lớn tách thành **lô**, mỗi lô một xe một chuyến, không vượt tải và thể tích xe. Các xe không cần chạy cùng lúc. Đơn lớn hiện "đã giao x/y lô", đủ hết mới xong. Kiện nặng hơn tải mọi xe → không nhận | Chặn |
| BR-96 | ⏳ Giao xong, không có hàng: chạy rỗng (`DIEU_XE`) về **kho gần** hoặc về công ty, Điều phối chọn theo quy định công ty. Từ địa chỉ khách về kho đi ngay; 30 phút của xe và 2 giờ của người tính từ lúc tới kho. Hoặc nhận chuyến riêng khác gần đó, qua đủ bộ lọc. Đoạn rỗng không được lấy hàng | Chặn |
| BR-102 | ⏳ Bốc dỡ do hai đầu công ty lo; thời gian bốc dỡ, km, phút đường nhập riêng cho từng chuyến. Lấy, giao vẫn quét mã và có bằng chứng như nhóm E (theo lô). Hàng chưa sẵn: Điều phối cho chờ hoặc báo "không lấy được"; phí chờ ngoài phạm vi. Một xe hỏng chỉ ảnh hưởng lô đó. Lấy xe của tuyến cố định thì cảnh báo hụt chuyến | Cảnh báo |

### Nhóm L – Phụ xe (mới)

| Mã | Quy tắc | Mức | Kiểm |
|---|---|---|---|
| BR-103 | ✅ Tuyến gần (tới `CFG-15` giờ lái theo đoạn xe thật chạy) chỉ cần 1 tài xế, thiếu phụ xe **vẫn chốt được**, có nhắc và ghi ai chốt. Trên mốc: phải có phụ xe. Lý do là **bốc xếp, giao nhận nhiều kho** (quy định công ty). Phụ xe không lái nên **không** thay cho giới hạn 4 giờ lái liên tục; giới hạn đó xử lý bằng dừng ≥ 15 phút (BR-20). Chuyến hai tài: hướng phát triển | Chặn | C |
| BR-104 | ✅ **Danh mục phụ xe:** mã, họ tên, SĐT (không trùng), CCCD, ngày vào làm, kho gốc, đang làm/ngừng làm. Không cần bằng lái. Không xóa, chỉ ngừng; còn chuyến chưa xong thì đổi người trước | Chặn | — |
| BR-105 | ✅ Điều phối gán, tối đa **1** phụ xe/chuyến; chỉ chọn người ở kho đầu, không trùng, đủ 2 giờ, đạt BR-84, không nghỉ. Người cũ được gợi ý cho chuyến sau. Không có tài khoản: nhận/nghỉ qua Điều phối, tài xế là người quét. Không tính giờ lái | Chặn | X, C |
| BR-106 | ✅ Lương phụ xe công ty quy định, chốt lúc chốt chuyến, trừ vào lãi; không có thì không trừ | — | C |
| BR-107 | ✅ Phụ xe nghỉ **trước khi chạy**: đổi người (chuyến gần thì bỏ). Nghỉ **giữa đường**: xe chạy tiếp không phụ xe, tài xế báo sự cố, Điều phối chỉnh vị trí người đó và chuyển sang nghỉ, Kế toán nhập tay lương, có lý do; hàng nặng thì thuê bốc xếp, ghi chi phí. Không đổi phụ xe giữa chuyến (giữ đúng BR-105) | Chặn |
| BR-108 | ✅ Trên 10 đơn trong chuyến gần chỉ có tài xế: gợi ý thêm phụ xe | Gợi ý | C |

### Nhóm L2 – Kho từ chối và trả hàng (mới)

| Mã | Quy tắc | Mức |
|---|---|---|
| BR-88 | ✅ Kho nhận chỉ từ chối vì tình trạng hàng (hư, thiếu kiện, sai). Tài xế báo giao không được (lý do, ảnh, **tình trạng hàng**) và **dỡ ngay tại kho đó**; người của kho bắt buộc ký giữ, vì kho là của công ty. Đơn `THAT_BAI`, nơi giữ = kho đó, trừ tải. Xe không chở hàng thất bại đi tiếp; chuyến sau luôn bắt đầu với xe trống | Chặn |
| BR-89 | ✅ Điều phối chọn **giao lại** hoặc **trả hàng**. Hàng đang ở kho nhận (đường chính): kho nhận lại thì **Điều phối** ghi "kho nhận lại" – ảnh biên nhận hoặc chữ ký, tên người nhận – → `DA_GIAO`; kho vẫn từ chối thì ghi lý do, đếm một lần (BR-37); **không giao lại** (không chuyến nào chở tiếp tới chính kho đó). Hàng ở kho khác (chỉ có sau sự cố, kéo xe về) thì ghép chuyến chở tới kho nhận | Chặn |
| BR-90 | ✅ Trả hàng: lấy từ kho giữ, chở về kho gửi bằng **chuyến đúng chiều**, kho gửi ký nhận → `TRA_HANG`, kết thúc. **Lúc chọn "trả hàng" kiểm có tuyến ngược đi qua kho giữ rồi tới kho gửi; không có thì báo, kèm nút "Tạo tuyến về".** Tuân mọi quy tắc tải, điểm giao cố định. Không có hạn giao, đơn có hạn ưu tiên trước; **về tới kho gửi thì kho gửi nhận lại, không ghi "giao không được"**; chờ quá `CFG-24` thì cảnh báo. Không cước. Khách đòi trả lúc hàng trên xe: vẫn giao tới kho nhận, rồi tạo đơn mới. Hàng đã giao mà người nhận không lấy: tạo đơn mới | Chặn |

### Nhóm M – Trung chuyển

| Mã | Quy tắc | Mức |
|---|---|---|
| BR-91 | ~~Nhận trung chuyển khi hàng ít, từ chối khi hàng nhiều~~ | Bỏ ở bản 2 – hướng phát triển. Thầy không hỏi trung chuyển; nhu cầu Đồng Nai → Cần Thơ xử lý bằng tuyến xuyên |
| BR-92 | ~~Hai đơn nối nhau~~ | Bỏ ở bản 2 – hướng phát triển |

> **Tuyến xuyên:** một tuyến đi qua cả hai kho (vd Đồng Nai → TP.HCM → Long An → … → Cần Thơ, ≤ 10 giờ lái) là tuyến thường, một xe chở thẳng. Tại TP.HCM vẫn giao, nhận, thêm đơn như mọi kho khác.

### Nhóm N – Báo cáo (mới)

| Mã | Quy tắc | Mức |
|---|---|---|
| BR-109 | ✅ Mỗi chuyến hiện: lãi, % lấp đầy (theo km), km rỗng, đúng hẹn hay trễ, số đơn thêm dọc đường và cước thêm. Xem ngày, tháng thì lọc và cộng các chuyến, cộng doanh thu ghi sau (BR-113) | — |

---

## 5. Trạng thái

### 5.1 Chuyến

| Mã | Trạng thái | Ý nghĩa |
|---|---|---|
| `LAP` | Đang lập | Có giờ, xe, người hợp lệ; đang ghép/gỡ đơn |
| `DA_CHOT` | Đã chốt | Danh sách đơn và **kho giao** cố định, định mức, lương, kho cuối đã chốt; tài xế thấy chuyến |
| `DANG_CHAY` | Đang chạy | Tới kho, giao, nhận, rời kho; chi phí, sự cố; Điều phối thêm đơn khi xe đang ở kho (nhóm I) |
| `HOAN_THANH` | Hoàn thành | Mọi đơn có kết quả, chờ quyết toán; xe trống, đứng ở kho cuối |
| `DA_QUYET_TOAN` | Đã quyết toán | Khóa sổ |
| `HUY` | Hủy | |

Không thêm trạng thái chuyến. Cờ mới: `DUT_CHUOI`. Bảng chuyển trạng thái như 0.5 (LAP ⇄ DA_CHOT → DANG_CHAY → HOAN_THANH → DA_QUYET_TOAN; hủy ở LAP, DA_CHOT; kết thúc do sự cố), người thực hiện gồm Quản lý theo mục 6.

### 5.2 Đơn

| Mã | Trạng thái |
|---|---|
| `CHO_GHEP` | Chờ ghép (gồm đơn giao lại, đơn trả) |
| `DA_GHEP` | Đã ghép vào chuyến |
| `DA_LAY` | Tài xế đã quét nhận |
| `DA_GIAO` | Đã giao tới kho nhận (kết thúc) |
| `THAT_BAI` | Không lấy được, hoặc giao không được (hàng ở kho giữ, hoặc trên xe sự cố) |
| `TRA_HANG` | ✅ Đã trả về **kho gửi** (kết thúc, không doanh thu). 0.5: trả ngoài hệ thống |
| `HUY` | Hủy |

| Từ | Sang | Ai / sự kiện | Điều kiện |
|---|---|---|---|
| (mới) | CHO_GHEP | Điều phối tạo | BR-31, 32, 48 |
| CHO_GHEP | DA_GHEP | Ghép, hoặc thêm khi đang chạy | BR-01…10, 67, 79…82 |
| DA_GHEP | CHO_GHEP | Gỡ; chuyến hủy; xe không ghé kho đó | BR-99 |
| DA_GHEP | DA_LAY | Quét nhận | BR-38, 39 |
| DA_LAY | DA_GIAO | Quét giao, đơn **không có cờ `chieu_tra`** | BR-40, 41 |
| DA_LAY | TRA_HANG | ✅ Quét giao đơn **có cờ `chieu_tra`** tại kho gửi (không bao giờ ra `DA_GIAO`, không sinh doanh thu, phải thu) | BR-50, 56, 90 |
| DA_GHEP / DA_LAY | THAT_BAI | Tài xế báo, hoặc sự cố | BR-42, 68 |
| THAT_BAI | CHO_GHEP | Giao lại hoặc trả hàng | BR-36, 69, 89, 90 |
| THAT_BAI | DA_GIAO | ✅ **Điều phối** ghi "kho nhận lại" (ảnh biên nhận hoặc chữ ký, tên người nhận) | BR-89 |
| THAT_BAI | HUY | Chưa lấy | BR-34 |
| CHO_GHEP / DA_GHEP | HUY | Điều phối, chưa lấy | BR-34 |

Đơn trả mang cờ `chieu_tra`; đơn đã ở `CHO_GHEP` với cờ này không hủy được, chỉ trả (đã nằm trong tay công ty). Thanh toán là trường riêng.

---

## 6. Phân quyền

### 6.1 Bảng

| Chức năng | Quản lý | Điều phối | Tài xế | Kế toán | Khách |
|---|---|---|---|---|---|
| Người dùng, cấu hình, bảng giá, lương | ✔ | | | xem | |
| Kho, tuyến, xe, tài xế, phụ xe, khách | ✔ | ✔ (như 0.5) | | chi phí cố định xe | |
| Đơn, chuyến, ghép, chốt, thêm đơn, trả hàng, sự cố, chỉnh vị trí | ✔ | ✔ | | xem | |
| Xếp người, xếp bắt buộc (⏳ duyệt đăng ký) | ✔ | ✔ | | | |
| Nhận/nghỉ (⏳ đăng ký chuyến) | | bấm hộ | ✔ | | |
| Chuyến của mình: tới/rời kho, quét, chi phí, sự cố, km | | xem | ✔ | | |
| Tạm ứng, quyết toán, công nợ | ✔ ✅ | | | ✔ | |
| Xem ảnh, chữ ký giao nhận | ✔ | ✔ | chuyến mình | ✔ | |
| Báo cáo lãi lỗ | ✔ | xem (như 0.5) | | ✔ | |
| Báo cáo giờ lái, giờ làm việc | ✔ | ✔ | của mình | | |
| Tra cứu đơn | | | | | ✔ (không đăng nhập) |

Code hiện tại: Quản lý **đã kế thừa** quyền Điều phối (`backend/app/auth/phu_thuoc.py`), và (D7, 0.6) quyền Kế toán: tạm ứng, quyết toán, công nợ, chi phí cố định xe.

### 6.2 Quản lý toàn quyền, trừ bốn việc

| Không được | Vì sao |
|---|---|
| Vượt quy tắc an toàn (quá tải, quá giờ lái, sai vị trí, giấy tờ) | Quyền thao tác, không phải quyền bỏ quy tắc |
| Quét thay tài xế như có mặt ở kho | Mất giá trị bằng chứng. Tài xế không quét được thì xác nhận hộ, bắt buộc lý do và ảnh, ghi rõ là xác nhận hộ |
| Tự tạo rồi tự duyệt cùng một khoản tiền | Phải người khác duyệt |
| Sửa chuyến đã quyết toán, xóa lịch sử | BR-29, BR-62 |

Chỉ Quản lý tạo tài khoản, đổi vai trò; luôn còn ít nhất một Quản lý hoạt động. Mọi thao tác ghi lịch sử.

---

## 7. Module phụ trợ và dữ liệu cho AI (làm sau cùng)

- **UC-30 dự đoán nguy cơ trễ** của chuyến. Gợi ý ghép đơn bằng OR-Tools (UC-29) đã bỏ ở 0.5, chuyển sang hướng phát triển.
- **Ranh giới:** AI chỉ **gợi ý** cho Điều phối. Mọi quy tắc chặn (tải, tuyến, hạn giao, giấy tờ, giờ lái, tiền) dùng công thức cố định ở mục 2.1 để kết quả luôn như nhau, test được và giải thích được bằng mã BR. Kết quả AI không chặn thao tác, không đổi ETA kế hoạch.
- **Nguồn dữ liệu train:**
  1. Dataset công khai (Kaggle "Delivery Truck Trips Data", giấy phép CC BY-SA 3.0, kiểm 21/11/2026, ghi công và tệp dẫn xuất ở `ml/README.md`). Cột khác hệ thống nên cần bước **chuyển đổi** sang khái niệm của đồ án: quãng đường, giờ khởi hành, số điểm dừng, thời gian dự kiến, thời gian thực tế, có trễ hay không.
  2. Dữ liệu của chính hệ thống: train lại dần khi có lượt quét thật.
  - Không train trên dữ liệu tự sinh bằng công thức của hệ thống (mô hình chỉ học lại công thức, không có giá trị).
- **Dữ liệu hệ thống thu để học** (đã có trong ERD): ETA kế hoạch và giờ quét thực tế từng điểm (ra độ trễ), giờ khởi hành/kết thúc thực tế, tuyến, xe, tài xế, số điểm dừng, tải, cờ giao trễ, lý do thất bại kèm `phia`, km đầu/cuối, số lít dầu.
- **Thay số giả định bằng số thật:** `CFG-08`, `phut_tu_diem_dau`, định mức là dữ liệu do Quản lý/Điều phối chỉnh; có dữ liệu thật thì cập nhật số, không sửa công thức. Phút dừng thật xấp xỉ bằng chênh lệch giữa các lượt quét liên tiếp; nút "đã đến điểm" cho tài xế là hướng phát triển.
- **Số liệu kịch bản mục 11** là test case cố định, tính tay kiểm được (NFR-FUN-01), không thay bằng dataset.

> 0.6: kịch bản cố định cho test là mục 12 (bản 0.5: mục 11). Dòng ETA kế hoạch, giờ quét nay tính theo kho; dữ liệu học của UC-30 phải xem lại vì phút dừng và điểm dừng đổi.

## 8. Nền tảng và triển khai (đã chốt 10/10/2026)
- **Một web app duy nhất**, chia màn hình theo vai trò:
  - Quản lý, Điều phối, Kế toán: dùng trên máy tính.
  - Tài xế: mở **cùng web đó trên trình duyệt điện thoại** (giao diện responsive), đăng nhập tài khoản tài xế. Quét QR bằng camera, lấy GPS lúc quét, chụp ảnh, ký trên màn hình. Không cài app. Có thể "Thêm vào màn hình chính" cho tiện. Không làm GPS theo dõi liên tục, không làm chế độ offline.
  - Khách hàng: trang **tra cứu công khai** trên cùng web, không cần tài khoản: nhập mã đơn + 4 số cuối SĐT (BR-59). Mã đơn có trên phiếu gửi hàng in kèm QR; Điều phối gửi mã cho khách (nhắn tay, ngoài hệ thống).
- Công nghệ: **FastAPI (Python)** + **React với TypeScript** + **PostgreSQL**; bản đồ Leaflet + OpenStreetMap. Lý do chọn Python: module phụ (mô hình dự đoán trễ) cùng ngôn ngữ; nhóm dùng AI hỗ trợ viết code nên chọn ngôn ngữ dễ đọc để tự giải thích được khi bảo vệ.
- Camera và GPS trên trình duyệt chỉ chạy qua **HTTPS** (hoặc localhost), nên bản demo phải có HTTPS.
- Triển khai (chi tiết kỹ thuật ở `docs/kien-truc.md`):
  - Dev: chạy local, PostgreSQL bằng `docker compose`. Thử camera trên điện thoại qua Cloudflare Quick Tunnel.
  - Demo: **Render** chạy một web service (FastAPI phục vụ luôn bản build React), tên miền miễn phí `*.onrender.com`, không mua domain. **Supabase** chứa PostgreSQL và Storage (bucket private) cho ảnh, chữ ký. Không dùng Postgres miễn phí của Render vì hết hạn sau 30 ngày.
  - Ổ đĩa Render không giữ file, nên mọi file upload vào Supabase Storage; ảnh chỉ xem qua link có hạn (NFR-SEC-04).
  - Chuỗi kết nối DB và khóa Supabase chỉ đặt trong Environment của Render; khóa `service_role` chỉ backend dùng.
  - Gói miễn phí: Render ngủ sau 15 phút không có truy cập, mở lại mất khoảng 1 phút; Supabase tạm dừng project sau 1 tuần không hoạt động. Có thể trả $7/tháng cho Render trong tháng bảo vệ. **Kiểm tra lại hạn mức ở tuần 8–9.**
  - Dữ liệu 10.000 đơn để test hiệu năng chỉ chạy local; bản demo seed vài trăm đơn.
- Hướng phát triển: app tài xế riêng bằng Flutter (dùng lại API), thông báo trạng thái đơn cho khách qua SMS/Zalo.

---

## 9. Vận hành chuyến

### 9.1 Trước chuyến
1. Điều phối nhận đơn (khách gọi/nhắn), chọn kho gửi, kho nhận; hệ thống kiểm tuyến nối thẳng và giá. Không có tuyến: không nhận, hoặc lập tuyến xuyên. Ghi "kho đã nhận hàng" (BR-112). ⏳ Hàng nguyên xe: đơn chuyến riêng.
2. Lập chuyến từ kho xe đang đứng. Ghép đơn, xem tải **từng đoạn**, lịch trình, lãi dự kiến.
3. Phân công: tài xế cũ nhận/nghỉ → Điều phối chọn từ danh sách đã lọc → xếp bắt buộc. Gán phụ xe khi trên mốc tuyến gần.
4. Chốt. Nhìn hàng chờ chiều về để chuẩn bị chuyến kế. Kế toán cấp tạm ứng.

### 9.2 Tại mỗi kho
1. Bấm "Đã tới kho".
2. Giao: quét từng đơn, ảnh, tên, chữ ký. Kho từ chối vì hàng hư, thiếu: dỡ tại đó, kho ký giữ (BR-88). Tải trừ ngay cả hai trường hợp.
3. Xử lý hết đơn giao → hệ thống hiện còn nhận được bao nhiêu, gợi ý đơn phù hợp. Còn chỗ thì Điều phối thêm; tối đa 10 phút chờ; hết chỗ hoặc không có đơn thì đi tiếp.
4. Nhận: quét từng đơn, số kiện, ảnh. Sai thì "không lấy được".
5. Bấm "Rời kho". Kho kế không có việc thì đi qua.

### 9.3 Bảng quyết định: có đơn phát sinh thì xử lý sao

| Xe đang ở | Kho có đơn mới | Xử lý |
|---|---|---|
| Kho 1, chưa rời | Kho 1 hoặc kho phía trước | Thêm nếu đạt BR-79, 81 |
| Giữa kho 1 và 2 | Kho 2 chưa trong lộ trình | Không thêm, chờ chuyến khác (hướng phát triển) |
| Đã qua kho 2 | Kho 2 | Không quay lại, chờ xe khác |
| Đang tới hoặc ở kho 3 (có giao) | Kho 3 | Giao xong mới thêm (BR-80) |
| Bất kỳ | Đơn có kho nhận chưa trong lộ trình | Không thêm; chờ chuyến khác |
| Xe hết chỗ | Bất kỳ | Đi thẳng, không ghé thêm |

Đơn bị từ chối vì kho nhận chưa có trong lộ trình có thể chờ lâu; gần tới hạn thì cảnh báo để Điều phối lập chuyến mới (CFG-10). Sau mỗi lần thêm đơn, hệ thống xét lại các đơn đang chờ vì lộ trình dừng có thể vừa đổi.

### 9.4 Sau chuyến
Xe trống đứng ở kho cuối, hiện "được chạy tiếp từ" của xe và của người. Hệ thống hỏi tài xế nhận/nghỉ, hiện hàng chờ tại kho và kho gần. Điều phối lập chuyến về, chạy rỗng hoặc chờ (⏳ chuyến riêng). Kế toán duyệt chi, quyết toán.

### 9.5 Tình huống thường gặp

| Tình huống | Cách làm |
|---|---|
| Khách gửi thêm khi đã chốt, chưa chạy | Thu hồi tạm ứng nếu có → mở chốt → ghép → chốt lại |
| Xe hết chỗ dọc đường | Không ghé thêm; đơn chờ chuyến sau |
| Kho từ chối | Dỡ ngay tại kho, ghi tình trạng, kho ký giữ; Điều phối đề nghị kho nhận lại hoặc trả; 3 lần không được thì chỉ còn trả |
| Chuyến trước trễ | Chuyến kế lùi theo giờ thật (xe +30 phút, người +2 giờ), cảnh báo đơn có thể trễ |
| Hàng mất trước khi xe tới kho | Tài xế báo "không lấy được"; tra "kho nhận lúc, người nhận" trên đơn |
| Không ai đủ điều kiện lái | Xe chờ, không vượt giờ |
| Tài xế hết giờ ở đầu xa | Nghỉ đủ 12 giờ tại đó rồi chạy chuyến của xe bất kỳ ở kho đó, hoặc đi nhờ về (chỉnh vị trí tay) |
| Phụ xe nghỉ | Trước khi chạy: đổi người, chuyến gần thì bỏ. Giữa đường: chạy tiếp, báo sự cố (BR-107) |
| Xe hỏng | Kết thúc do sự cố; hàng ghi "trên xe (sự cố)"; kéo xe về kho rồi dỡ, kho ký giữ; dỡ xong mới lập chuyến mới |
| Sự cố nhẹ | Tài xế báo, chạy tiếp; tiền sửa ghi chi phí |
| Không có hàng về | Điều phối quyết (BR-101) |

### 9.6 Màn hình (mới hoặc đổi)
Bảng chuyến trong ngày (thêm nơi xe đứng, tải hiện tại, cờ `DUT_CHUOI`, "được chạy tiếp từ") · Chi tiết chuyến (tải theo đoạn, thẻ Lịch trình theo kho, gợi ý thêm đơn) · Màn tài xế (Đã tới kho, Rời kho, nhận/nghỉ) · Bảng tài xế (đã lái, giờ làm, còn lại, được chạy từ) · Danh mục kho, phụ xe · Báo cáo theo chuyến.

---

## 10. Use case mới và mở rộng

| UC | Tên | Tác nhân |
|---|---|---|
| UC-40 | Thêm đơn vào chuyến đang chạy | Điều phối |
| UC-41 | Tới kho, rời kho | Tài xế |
| UC-42 | Nhận/nghỉ, xếp người (⏳ đăng ký, duyệt) | Tài xế, Điều phối |
| UC-43 | Quản lý phụ xe | Quản lý, Điều phối |
| UC-44 | ⏳ Chuyến riêng (đơn lớn, lô, bảng giá) | Điều phối, Quản lý |
| UC-45 | ~~Trung chuyển~~ – hướng phát triển | |
| UC-46 | Kho từ chối, dỡ gửi lại, trả hàng | Tài xế, Điều phối |
| UC-47 | Chỉnh vị trí, điều xe rỗng | Điều phối |
| UC-48 | Xem bằng chứng giao nhận | Quản lý, Điều phối, Kế toán |

Mở rộng: tuyến (tuyến về, kho) · đơn (kho → kho) · lập chuyến, ghép, chốt · quét mã · theo dõi · quyết toán (lương phụ xe) · báo cáo · cấu hình · dữ liệu demo.

---

## 11. Hướng phát triển (ngoài phạm vi)

Quản lý kho thật (tồn kho, tiếp nhận, sức chứa) · lấy/giao tận nơi cho hàng lẻ, xe gom nội tỉnh · giờ xuất bến cố định · đổi tài xế, phụ xe giữa chuyến · trung chuyển qua kho chung (nhận khi hàng ít, từ chối khi hàng nhiều, hai đơn nối nhau) · chuyến hai tài xế, tuyến trên 10 giờ · thêm đơn khi xe đang giữa hai kho (gọi tài xế xác nhận) · GPS liên tục, kết nối thiết bị giám sát hành trình · phí chờ chuyến riêng, cảng, container, hợp đồng · mô phỏng xếp hàng trong thùng (đơn giao xa chắn đơn giao gần) · sàn ghép hàng ngoài · tối ưu toàn cục bằng OR-Tools (UC-29) · xe thuê ngoài (A2) · COD (A5) · khách tự tạo đơn (A4) · đền bù hàng hư, thiếu · điều chỉnh cước tay · duyệt tạm ứng vượt định mức · bảng lương tháng · lịch bảo dưỡng · xe lạnh, rơ moóc, giờ cấm tải · hóa đơn điện tử · offline · KPI nhân viên.

---

## 12. Kịch bản kiểm chứng (tính tay, dùng cho test và demo)

> Số minh họa do nhóm đặt. ✔/✖ là một ca test cho BR trong ngoặc. Thay cho kịch bản mục 11 của 0.5 vì lịch trình, tải, điểm dừng đã đổi.

**Dữ liệu.** `CFG-01` = 333, `CFG-05` = 120′ (người), `CFG-27` = 30′ (xe), `CFG-06` = 1.000 đ, `CFG-08` = 20′, `CFG-11` = 5′.
Tuyến T01: TP.HCM 0′/0 km · Long An 60′/50 · Tiền Giang 120′/75 · Vĩnh Long 210′/135 · Cần Thơ 270′/170. Định mức: dầu 550.000 + cầu đường 200.000 + bốc xếp 250.000 = 1.000.000 đ; lương tài xế 600.000; lương phụ xe 300.000.
T01-V: Cần Thơ 0′/0 · Vĩnh Long 60′/35 · Tiền Giang 150′/95 · Long An 210′/120 · TP.HCM 270′/170. T02 TP.HCM → Tiền Giang 120′.
X1: 5.000 kg, 20 m³, KL toàn bộ 9.500 kg (bằng C). X2: 1.500 kg, 8 m³, đăng kiểm hết 19/10. An, Bình (hạng C), Hòa (hạng C, ở Cần Thơ), Phúc (hạng B, ở TP.HCM). Phụ xe Dũng (ở TP.HCM), Lộc (ở Cần Thơ).
Giá cặp kho: HCM→CT 1.500 · LA→CT 1.200 · HCM→VL 1.300 · HCM→TG 1.000 · TG→CT 1.000 · VL→CT 800. Cước tối thiểu 50.000.

### K1. Cước và tạo đơn (BR-31, 46…48)

| Đơn | Kho → kho | Hàng | Hạn | Cước |
|---|---|---|---|---|
| Đ1 | HCM → CT | 1.800 kg, 6 m³ (quy đổi 1.998) | 20/10 14:00 | 1.998 × 1.500 = 2.997.000 |
| Đ2 | LA → CT | 1.200 kg, 3 m³ | 20/10 12:00 | 1.440.000 |
| Đ3 | HCM → VL | 1.500 kg, 5 m³ (1.665) | 20/10 10:00 | 2.164.500 → 2.165.000 |
| Đ4 | HCM → TG | 800 kg, 2 m³ | 20/10 18:00 | 800.000 |
| Đ6 | HCM → CT | 2.500 kg, 5 m³ | 20/10 18:00 | 3.750.000 |
| Đ8 | HCM → TG | 300 kg, 1 m³ (333) | 20/10 18:00 | 333.000 |
| Đ9 | TG → CT | 900 kg, 2 m³ (666) | 20/10 18:00 | 900.000 |
| Đ10 | VL → CT | 400 kg, 1 m³ (333) | 20/10 18:00 | 320.000 |
| Đ7 | CT → Cà Mau | | | ✖ không có giá (BR-48) |

### K2. Lập, ghép, chốt C01 (T01, X1, An, phụ xe Dũng, 20/10 06:00)

- X2 ✖ đăng kiểm hết 19/10 (BR-12). Phúc ✖ hạng B, xe 9.500 kg cần C (BR-14).
- Giờ lái 270′ = 4,5 giờ, trên mốc tuyến gần 4 giờ của công ty (nhiều kho phải bốc xếp) nên cần phụ xe: không có Dũng thì ✖ chốt (BR-103).
- Lái liên tục lâu nhất 150′ (Tiền Giang → Cần Thơ), vì dừng ở Long An và Tiền Giang đều 20′ ≥ 15′ nên đã ngắt; không phải cộng nghỉ (BR-20).
- Ghép Đ1, Đ4, Đ2:

| Kho | Tới | Việc | Dừng | Rời | Tải rời (kg) | m³ |
|---|---|---|---|---|---|---|
| TP.HCM | 06:00 | nhận Đ1, Đ4 | 25′ | 06:25 | 2.600 | 8 |
| Long An | 07:25 | nhận Đ2 | 20′ | 07:45 | 3.800 | 11 |
| Tiền Giang | 08:45 | giao Đ4 | 20′ | 09:05 | 3.000 | 9 |
| Vĩnh Long | – | không có việc, đi qua | – | – | 3.000 | 9 |
| Cần Thơ | 11:35 | giao Đ1, Đ2 | 25′ | 12:00 | 0 | 0 |

- Đ2 hạn 12:00, tới 11:35 ✔. Hoàn thành 12:00. Khoảng chiếm của xe [06:00, 12:30), của An và Dũng [06:00, 14:00).
- Lấp đầy = 3.800/5.000 = 76% (m³: 55%). Lãi dự kiến = 5.237.000 − 1.000.000 − 600.000 − 300.000 = **3.337.000**.
- Thử trên chuyến đang có Đ1, Đ4: Đ6 ✖ rời TP.HCM 5.100 kg (BR-01). Đ3 ✖ tới Vĩnh Long 06:30 + 120′ + 20′ + 90′ = 10:20 > 10:00 (BR-06). Đơn VL → LA ✖ ngược chiều (BR-04).
- Thử trên chuyến đủ ba đơn: Đ8 ✔: TP.HCM dừng 30′, Cần Thơ tới 11:45 ≤ 12:00, rời Long An 4.100 kg. Biến thể Đ2 hạn 11:40: ban đầu 11:35 ✔, thêm Đ8 thành 11:45 ✖ (BR-67, lỗi ở đơn cũ).

### K3. Tải theo đoạn (BR-01, 63)

Thêm vào chuyến chỉ có Đ1, Đ4: Long An → Cần Thơ 1.200 kg và Tiền Giang → Cần Thơ 2.000 kg. Rời kho: 2.600 → 3.800 → (giao 800, nhận 2.000) **5.000** ✔ biên. Đổi 2.000 thành 2.001 ✖. Cách kiểm 0.5 (tổng 5.800) sẽ chặn oan.

### K4. Đang chạy: thêm đơn (BR-79…82, 97)

C01 theo K2. Tại Tiền Giang: giao Đ4 xong, trên xe 3.000, trống 2.000.

| Ca | Kết quả |
|---|---|
| Trước khi giao Đ4, bấm thêm Đ9 | ✖ chỉ xem trước (BR-80) |
| Giao Đ4 xong, thêm Đ9 (900 kg) | ✔ tải rời 3.900; Tiền Giang dừng 25′, rời 09:10, tới Cần Thơ 11:40 |
| Kho nhận là Hà Tiên | ✖ không có trong lộ trình |
| Đơn lấy ở Long An | ✖ đã qua |
| Thêm tiếp Đ10 (VL → CT) | Gợi ý: tới Vĩnh Long 10:40, dừng 20′, tới Cần Thơ **12:00** ✔ biên hạn Đ2 (12:00). Trễ thêm 20′ |
| Như trên nhưng tới Cần Thơ 12:01 | ⚠ cảnh báo Đ2 có thể trễ; Điều phối quyết, ghi lý do |
| Đơn 1.101 kg từ Tiền Giang khi trên xe đã 3.900 | ✖ còn 1.100 (BR-79) |

Biến thể kho phía trước: xe 5.000 kg rời kho 1 với 4.500 kg, lộ trình 1→3→4. Đơn 2→4 500 kg ✔; 600 kg ✖ dù giao ở 3 sẽ trống 1.500 (BR-81). Ở kho 3 có hai đơn phải giao, 900 và 600 kg; kho từ chối đơn 900 vì hư: dỡ tại kho 3, xử lý xong cả hai thì trống 500 + 900 + 600 = 2.000 nếu **không** thêm đơn 2→4; đã thêm đơn 2→4 500 kg thì tới kho 3 xe chở 5.000, xử lý xong trống 1.500.

### K5. Chờ Điều phối (BR-80)

Giao xong lúc 09:05. Không có đơn phù hợp: đi luôn. Có đơn, Điều phối bấm "Không thêm" 09:08: đi 09:08. Không phản hồi: 09:14 ✖ còn chờ, 09:15 ✔ được rời.

### K6. Nối chuyến, 30 phút của xe và 2 giờ của người (BR-74…76, 84)

C01 hoàn thành 12:00 ở Cần Thơ. T01-V trên mốc tuyến gần nên cần phụ xe.

| Ca | Kết quả |
|---|---|
| T01-V: X1, **An**, Dũng, 13:59 | ✖ An, Dũng chưa đủ 2 giờ |
| T01-V: X1, An, Dũng, 14:00 | ✔ biên |
| T01-V: X1, **Hòa** (ở Cần Thơ, rảnh), Lộc, 12:29 | ✖ xe chưa đủ 30 phút |
| T01-V: X1, Hòa, Lộc, 12:30 | ✔ biên: đổi người thì xe không chờ 2 giờ |
| T01-V: X1, Hòa, **Dũng**, 12:30 | ✖ Dũng chưa đủ 2 giờ |
| T01-V của An dự kiến 14:20: bắt đầu 13:50 | ✖ chưa đủ 2 giờ, dù trong khung sớm 30′ |
| Chuyến dự kiến 08:00 (không vướng chuyến trước) | 07:29 cần Điều phối xác nhận; 07:30 ✔; 10:00 ✔; 10:01 cần xác nhận (BR-26) |
| Chuyến khởi hành 06:00, đi từ bãi (30′), giờ rời bãi 05:30 | Bắt đầu 04:59 cần xác nhận; 05:00 ✔; 07:30 ✔; 07:31 cần xác nhận |
| T02 (TP.HCM → TG) cho X1 lúc 14:00 | ✖ xe ở Cần Thơ (BR-74) |
| C01 thật ra xong 12:30, T01-V của An hẹn 14:00 | 14:00 ✖; từ 14:30 ✔ (xong 19:55, đợt 13 giờ 55); cảnh báo đơn có thể trễ |
| C01 thật ra xong 12:40 | An sớm nhất 14:40, xong 20:05, đợt 14 giờ 05 ✖ (BR-84) → đổi Hòa + Lộc, xe từ 13:10 ✔ |
| Hủy C01 khi `DA_CHOT` mà T01-V đã lập | Hủy được, T01-V gắn cờ `DUT_CHUOI`, không chốt được |

### K7. Giờ lái, giờ làm việc (BR-18, 20, 83, 84, 111)

C01 theo K2, An lái: 06:25–07:25, 07:45–08:45, 09:05–11:35 = 270′; liên tục lâu nhất 150′ ✔.
T01-V 14:00: nhận 1 đơn ở Cần Thơ (20′), chạy thẳng TP.HCM không dừng. Đường 270′ > 4 giờ nên lịch tự cộng 15′: lái 14:20–18:20, nghỉ 18:20–18:35, lái 18:35–19:05, giao 20′, xong **19:25** (BR-20).

- Tổng lái 540′ = 9 giờ ≤ 10 ✔. Chuyến T01 thứ ba (270′) ngay sau đó ✖ (13,5 giờ).
- Chỉ xét BR-18, 24 giờ gần nhất: chuyến thứ ba chạy đúng lịch K2 từ TP.HCM. Khởi hành 04:59 hôm sau ✖ (601′); **05:00** ✔ biên: lái xong 10:35, 24 giờ trước đó bỏ được 210′ của C01, còn 60 + 270 + 270 = 600′.
- Chuyến đã xong (BR-18, 83): C01, T01-V chạy đúng giờ thì xếp chuyến thứ ba trước hay sau khi hai chuyến xong đều cho biên **05:00** ✔, 04:59 ✖. C01 trễ, lái thật 295′: 270′ theo đoạn lịch, 25′ dư rải đều 06:00–12:25.
- Mốc 05:00 là ca test riêng của BR-18; khi áp đủ quy tắc thì BR-84 chặn tới 07:25.
- Đợt làm việc (BR-84): An 06:00–19:25 là **13 giờ 25** ≤ 14 ✔. Xong 19:25 nên đợt mới từ **07:25** hôm sau ✔ biên; 07:24 ✖ (nghỉ 11 giờ 59, vẫn chung đợt, quá 14 giờ). BR-84 chặt hơn BR-18 nên An chạy lại từ 07:25.
- Biên 14 giờ: T01-V (5 giờ 25) khởi hành 14:35 thì xong 20:00, đợt đúng 14 giờ ✔; 14:36 ✖.
- Giờ làm việc: C01 6 giờ + T01-V 5 giờ 25 = 11 giờ 25 ≤ 12 ✔ không cảnh báo. Hai chuyến cùng 6 giờ là đúng 12 ✔ biên; 12 giờ 1 phút → ⚠ cảnh báo, vẫn xếp được.
- Giờ lái thật (BR-83): C01 trễ 25′, bắt đầu 06:00, kết thúc 12:25 (385′). Dừng dự kiến 25 + 20 + 20 + 25 = 90′ → max(270, 385 − 90) = **295′**. Bắt đầu 06:00, kết thúc 11:50 (350′): 350 − 90 = 260 < 270 → lấy 270′.
- Chuyến gần: T02/T02-V mỗi chuyến 160′ (lái 120′, hai điểm 20′), cách 2 giờ. 3 chuyến dài đúng 12 giờ ✔; chuyến thứ 4 thành 16 giờ 40 ✖ BR-84, dù mới lái 8 giờ ≤ 10.
- Nghỉ trong tuần: cả tuần chưa có lần nghỉ liền 24 giờ → ⚠; có lần 24 giờ 00 ✔, 23 giờ 59 ⚠. Chỉ cảnh báo.
- Đang chạy kẹt đường, lái liên tục 4 giờ 10: cảnh báo, ghi lý do, không chặn.

### K8. Phân công (BR-85…87, 110)

X1 và An xong 12:00 ở Cần Thơ. An "chạy tiếp" → gợi ý sẵn An, sớm nhất 14:00. An nghỉ → danh sách lọc: Hòa (Cần Thơ) ✔, sớm nhất 12:30; Bình (TP.HCM) ✖ "không ở Cần Thơ"; Phúc ✖ "không ở Cần Thơ, hạng B". Không ai nhận → xếp bắt buộc Hòa ✔. Hòa có chuyến khác → không ai → **xe chờ**. Xếp người đã đủ 10 giờ lái ✖ dù là xếp bắt buộc. Hòa chưa chạy T01, T01-V trong 90 ngày: ⚠ "chưa quen tuyến", vẫn xếp được; tính theo **ngày lịch giờ Việt Nam** của ngày hoàn thành: đúng 90 ngày trước ✔ quen, 91 ngày ⚠.

### K9. Phụ xe (BR-103, 105, 107, 108)

| Chuyến | Giờ lái | Chỉ tài xế | Tài xế + phụ xe |
|---|---|---|---|
| T02 | 2 giờ | ✔ chốt được, nhắc | ✔ |
| T01 hết tới Cần Thơ | 4,5 giờ | ✖ | ✔ |
| T01 kết thúc ở Tiền Giang | 2 giờ | ✔ chốt được, nhắc | ✔ |

Biên: đúng 4 giờ ✔ chỉ tài xế; 4 giờ 1 phút ✖. Chuyến gần 11 đơn chỉ tài xế: gợi ý thêm phụ xe, vẫn chốt được; 10 đơn: không gợi ý.

Dũng ốm ở Tiền Giang khi C01 đang chạy: xe chạy tiếp tới Cần Thơ ✔; gán Lộc vào C01 đang chạy ✖ (BR-107). Sau khi Điều phối chỉnh, Dũng ở Tiền Giang, nghỉ; gán Dũng cho T01-V từ Cần Thơ ✖ (BR-75).

Định mức khi chạy một phần tuyến (mục 2.1, BR-53, 71): T01 kết thúc ở Tiền Giang (75/170 km), có đơn. Dầu 550.000 × 75/170 = 242.647 → **243.000**; cầu đường 200.000 × 75/170 = 88.235 → **89.000**; bốc xếp 250.000; cộng **582.000**. Tạm ứng 582.000 ✔ biên, 582.001 ✖. Chuyến 0 đơn cùng đoạn: 332.000. T01 chạy hết, đi từ bãi cách kho 10 km: dầu 550.000 × 180/170 = 582.352 → **583.000**, cầu đường 200.000 × 180/170 = 211.764 → **212.000**. Chạy hết không qua bãi: 1.000.000 như K2.

### K10. Kho từ chối, trả hàng, sự cố (BR-36, 55, 68, 69, 88…90)

- Kho Cần Thơ từ chối Đ1 (1.800 kg) vì hư: thiếu chữ ký người của kho ✖; đủ lý do, ảnh, tình trạng, chữ ký ✔ → `THAT_BAI`, nơi giữ kho Cần Thơ, trừ tải; C01 kết thúc được.
- Kho nhận lại (BR-89): Điều phối ghi, thiếu cả ảnh biên nhận lẫn chữ ký ✖, thiếu tên người nhận ✖, đủ ✔ → `DA_GIAO`; tài xế ghi ✖ 403. Doanh thu 2.997.000 cho C01, phải thu sinh lúc đó. Quyết toán C01 khi Đ1 chưa xử lý ✔ (BR-55).
- Ba lần (BR-37): kho từ chối khi xe tới 1/3; đề nghị nhận lại, vẫn từ chối 2/3; lần nữa 3/3. Đề nghị lần bốn ✖, chỉ còn trả hàng ✔. Được giao ở lần 2 hoặc 3 ✔. Lý do `SU_CO_XE` không đếm; `KHACH`, `VAN_CHUYEN` đều đếm (hàng hư do chở: `VAN_CHUYEN`). Chọn trả ngay sau lần 1 ✔.
- Không lấy được ở kho gửi: không đếm, không trả được, chỉ ghép lại hoặc hủy.
- Trả: Đ1 thành đơn trả, lấy Cần Thơ, giao TP.HCM, ghép T01-V (1.800 ≤ 5.000 ✔). Kho TP.HCM ký → `TRA_HANG`, cước 0; không ra `DA_GIAO`, không có doanh thu, không sinh phải thu.
- Đơn từ tuyến xuyên Đồng Nai → Cần Thơ, chưa có tuyến ngược: chọn trả ✖, báo, có nút "Tạo tuyến về"; tạo xong ✔.
- Khách đòi trả khi Đ1 còn trên xe ✖, xe vẫn giao tới kho nhận.
- Xe hỏng ở Vĩnh Long, Đ1 trên xe: nơi giữ "trên xe X1 (sự cố)". Lập chuyến `TUYEN` cho X1 ✖; chuyến `DIEU_XE` về kho Cần Thơ ✔. Dỡ, kho Cần Thơ ký giữ: nơi giữ = kho Cần Thơ, lập chuyến ✔.

### K11. ⏳ Chuyến riêng (BR-93…96)

Công ty gửi 12.000 kg, 30 m³ TP.HCM → Cần Thơ, xe 5.000 kg, 20 m³. Tách 5.000 + 5.000 + 2.000 ✔; một lô 5.001 ✖. Đơn lớn hiện "1/3 lô". Ghép một đơn kho → kho vào chuyến riêng còn trống ✖. Giao xong ở khu công nghiệp Cần Thơ lúc 13:00, về kho Cần Thơ 25 phút: tới 13:25; xe chạy tuyến từ 13:55 (13:54 ✖) nếu đổi tài, tài xế cũ từ 15:25 (15:24 ✖).

### K12. Không có tuyến nối thẳng và kho đã nhận hàng (BR-31, 112)

Đồng Nai → Cần Thơ khi chỉ có T01 và T03 (TP.HCM → Đồng Nai) ✖ không tạo được đơn. Lập tuyến xuyên Đồng Nai → TP.HCM → … → Cần Thơ, có giá cặp kho → ✔ tạo được, ghép vào **một** chuyến. Đơn chưa ghi "kho nhận lúc, người nhận": ⚠ cảnh báo khi chốt, vẫn chốt được; tới lúc tài xế quét lấy mà chưa ghi: không chọn lý do ✖, chọn lý do ✔. Đã ghi: không cảnh báo, khách tra cứu thấy "Kho Đồng Nai đã nhận hàng lúc …", không thấy tên người nhận.

### K13. Quyết toán C01

Giả sử chạy theo K4: thêm Đ9, không thêm Đ10; Đ2, Đ4, Đ9 giao xong, Đ1 bị kho từ chối, **chưa xử lý** (vẫn quyết toán được). Doanh thu 1.440.000 + 800.000 + 900.000 = **3.140.000**. Chi đã duyệt 1.050.000 (dầu 520.000, cầu đường 230.000, bốc xếp 300.000). Lãi = 3.140.000 − 1.050.000 − 600.000 − 300.000 = **1.190.000**. Lãi dự kiến lúc thêm Đ9: 5.237.000 + 900.000 − 1.000.000 − 900.000 = 4.237.000; lệch chủ yếu do Đ1. Chênh lệch tạm ứng = 1.000.000 − 1.050.000 = −50.000 → công ty trả thêm An. Sau quyết toán:

| Ca | Đ1 | Lãi C01 hiện | Chênh lệch |
|---|---|---|---|
| Kho Cần Thơ nhận lại 23/10 | dòng ghi sau +2.997.000, ngày 23/10 | 1.190.000 + 2.997.000 = **4.187.000** (số khóa vẫn 1.190.000) | −50.000, không đổi |
| Kho nhận lại 02/11 | ghi sau vào **tháng 11** | 4.187.000; báo cáo tháng 10 không đổi (C01 đã quyết toán) | −50.000 |
| Trả hàng | không doanh thu | 1.190.000 | −50.000 |
| Kho nhận lại 02/11, C01 **chưa** quyết toán | tính thẳng, vào **tháng 10** (tháng khởi hành) | 4.187.000 | −50.000 |
| Kho nhận lại **trước** quyết toán | tính thẳng | 4.187.000 khóa luôn, không có dòng ghi sau | −50.000 |


---

## 13. Kết quả góp ý của Tài và điều chưa chốt

### 13.1 Đã xử lý góp ý của Tài

Tài đã tính lại tay K1–K13 của bản 1. Tài tính lại bản 2 (K6–K9, K12): đúng, trừ ví dụ giờ lái thật, đã sửa. Bản 5: Tài tính lại K4, K6, K7, K9, K10, K12, K13, số đều đúng; bản 6 sửa cách rải giờ lái thật (BR-18) và ba ghi chú của Tài. Tài đồng ý đưa vào `docs/` sau bản 6.

| Góp ý | Kết quả |
|---|---|
| T1 24 giờ gần nhất | Theo Tài, BR-18; viết lại test |
| T2 nghỉ liền | Theo Tài: 12 giờ. Viết lại thành nghỉ **giữa hai đợt**, đợt ≤ 14 giờ (BR-84). Lý do: "trong 24 giờ phải nghỉ liền 12 giờ" sẽ cấm luôn T01 + T01-V của An (đợt 13 giờ 25, chỉ còn 10 giờ 35) |
| T3 lưu thêm giờ làm việc | Theo Tài, BR-111 |
| T4, T6 chuyến hai tài | Theo Tài: hướng phát triển; tuyến giữ ≤ 10 giờ lái |
| T5 dừng ≥ 15 phút ngắt lái liên tục | Theo Tài, BR-20, CFG-18 |
| T7, T10, T13 | Đồng ý |
| T8 nhận/nghỉ trước, đăng ký sau | Theo Tài, BR-86 ⏳ |
| T9 quen tuyến tự tính 90 ngày | Theo Tài, BR-110 |
| T11 ảnh hưởng 207 chỗ, 32 file (số Tài đếm) | Xem 13.3 |
| T12 trung chuyển | Theo Tài: hướng phát triển |
| A hàng thất bại còn trên xe; BR-88 bỏ nhánh "không ký" | Theo Tài: kho của công ty, dỡ và ký giữ ngay tại kho |
| BR-26 khung giờ bắt đầu | Theo Tài, CFG-33, 34 |
| BR-18 rải giờ lái thật | Theo Tài: dời đoạn lái dự kiến theo giờ bắt đầu thật, chỉ rải phần dư |
| K4 biến thể, K13 chưa quyết toán, lý do `VAN_CHUYEN` | Theo Tài |
| BR-113 ghi sau | Tài đồng ý |
| Định mức theo đoạn chạy; khung BR-26 theo giờ rời bãi; đơn trả không ra `DA_GIAO` | Theo Tài (review bản 6); thêm cách làm tròn và km bãi |
| Các dấu "đọc lại giúp" | Tài đồng ý bỏ |
| BR-50, 55, 89 doanh thu, quyết toán | Theo Tài: sửa BR-50, quyết toán không chờ, Điều phối ghi "kho nhận lại", thêm ca test. Kiệt: chỉ đơn giao thành công mới có doanh thu; 3 lần không được thì trả (BR-37 đếm mọi lần trừ sự cố). Khác Tài ở cách lưu: code **đang lưu cứng** lãi vào `quyet_toan` và báo cáo theo tháng khởi hành, nên giữ khóa và thêm dòng ghi sau (BR-113) thay vì tính lại lãi và đổi báo cáo theo ngày giao |
| BR-68, 69 hàng trên xe hỏng | Theo Tài |
| BR-90 cần tuyến ngược | Theo Tài, kiểm lúc chọn trả hàng |
| K7: 75′ dừng; 90 ngày; chuyến thứ ba lúc 05:00 | 90′ → 295′; ngày lịch giờ Việt Nam; chuyến 05:00 không còn vì BR-84 chặn tới 07:25 |
| B phụ xe không liên quan 4 giờ | Theo Tài, BR-103 |
| C K7 lái liền 4,5 giờ | Theo Tài, K7 viết lại theo lịch trình |
| D xe 30 phút, người 2 giờ | Theo Tài, BR-76, CFG-27 |
| E giờ tuần, 12 giờ/ngày | Theo giờ làm việc như Tài, nhưng **cảnh báo, chưa chặn** tới khi tra luật xong (BR-111) |
| F kho đã nhận hàng | Theo Tài, BR-112 |
| BR-107 phụ xe nghỉ giữa đường | Theo Tài: chạy tiếp, không đổi; bỏ câu "quá 3 chuyến liền" |
| BR-112 thêm hai ý | Theo Tài |
| Cảnh báo nghỉ 24 giờ/tuần (Điều 111) | Theo Tài, CFG-32, chỉ cảnh báo |
| Phạm vi | Theo Tài; riêng **chuyến riêng giữ trong tài liệu, làm sau cùng** (⏳) |

### 13.2 Luật

**Tài đã đọc toàn văn Bộ luật Lao động 2019 (caselaw.vn); Kiệt chưa đọc lại:**

| Điều | Nội dung | Dùng ở |
|---|---|---|
| 105 | Bình thường ≤ 8 giờ/ngày, ≤ 48 giờ/tuần; quy định theo tuần thì ≤ 10 giờ/ngày | CFG-29 |
| 107 | Làm thêm ≤ 50% giờ bình thường trong ngày; quy định theo tuần thì tổng ≤ 12 giờ/ngày; ≤ 40 giờ/tháng, ≤ 200 giờ/năm; danh sách 300 giờ/năm không có vận tải. Hệ thống chưa kiểm mức tháng, năm | CFG-28 |
| 110 | Nghỉ ít nhất 12 giờ trước khi chuyển sang ca khác | CFG-19 |
| 111 | Mỗi tuần nghỉ ít nhất 24 giờ liên tục | CFG-32 |
| 116 | Công việc đặc thù trong vận tải đường bộ: Bộ chuyên ngành quy định riêng, vẫn theo Điều 109 | Vì sao chỉ cảnh báo |

Câu ghi trong báo cáo: "Nhóm dùng mức chung của Bộ luật Lao động làm quy định công ty; chế độ riêng cho lái xe theo Điều 116 chưa tra."

**Chưa đọc văn bản gốc, chưa trích vào báo cáo:**

| Văn bản | Biết tới đâu |
|---|---|
| Luật 118/2025/QH15, hiệu lực 01/07/2026 | Báo nêu: giữ 4 giờ liên tục, có ngoại lệ bất khả kháng; bỏ 10 giờ/ngày, 48 giờ/tuần khỏi Điều 64. Các bài ghi lệch số khoản |
| NĐ 145/2020, Điều 60, 61, 68 | Chi tiết làm thêm giờ |
| Thông tư 05/2024 | Mốc dừng 15 phút (CFG-18); báo VOV cũng nêu 15 phút |

Hệ quả: CFG-07 bản 0.5 ghi nguồn Điều 64 cho 10/48 không còn đúng; 0.6 ghi 10 giờ là quy định nội bộ. Bỏ chặn giờ tuần trong hệ thống không có nghĩa là luật cho phép.

### 13.3 Ảnh hưởng khi đổi sang kho → kho (T11)
- Tài đếm `lay_tu`, `lay_den`, BR-05, `nut_lay`, `nut_giao` ở 207 chỗ trong 32 file: backend (`domain/lich_trinh.py`, `domain/cuoc.py`, `modules/don`, `modules/toi`, `seed/demo.py`, `models/van_hanh.py`), test (UC-08, 10, 13, 17, 18, 22, e2e, unit cước và lịch trình), frontend (`DonDanhSach.tsx`, `api/don.ts`, `PhieuDon.tsx`, màn tài xế).
- Xóa cột bằng **migration mới**, không sửa migration cũ. Làm CSDL demo mới, giữ `qlvc_demo3`.
- Mở lại tiêu chí chấp nhận UC-08, 13 (có thể 17, 18) theo `story-flow`; số AC trong `test-report` sẽ đổi.
- Bản đồ vẫn dùng được vì kho có tọa độ.

### 13.4 Phạm vi làm và chia việc

| Đợt | Việc | Trả lời ý |
|---|---|---|
| 1. Nền | Kho, tuyến về · đơn kho → kho, "kho đã nhận hàng" · vị trí xe và người · lịch trình, tải theo đoạn | 1, 2, 4, 6, 7 |
| 2. Vận hành | Tới/rời kho, tải hiện tại · thêm đơn khi xe đang ở kho · bộ lọc tài xế, giờ lái, xe 30 phút/người 2 giờ, nhận/nghỉ · phụ xe · hàng thất bại dỡ tại kho, trả bằng chuyến về · quyền Quản lý | 1, 3, 4, 5, 6 |
| 3. ⏳ Khi kịp | Tài xế tự đăng ký · chuyến riêng | — |
| Hướng phát triển | Trung chuyển · hai tài · thêm đơn khi xe giữa hai kho · dời giờ kho sau theo giờ rời kho thật (xe tới đúng giờ nhưng đứng lâu; BR-73 hiện chỉ tính trễ từ giờ tới, Tài góp ý review #131) | — |

**Chia việc (theo Tài đề xuất, Kiệt đồng ý):**

| | Kiệt | Tài |
|---|---|---|
| Đợt 1 | Kho, tuyến về, vị trí xe và người (BR-74–78); models và migration | Đơn kho → kho, "kho đã nhận hàng", lịch trình theo kho, tải theo đoạn (`domain/lich_trinh`, `cuoc`, `modules/don`) |
| Đợt 2 | Bộ lọc tài xế, giờ lái, giờ làm việc, nhận/nghỉ, phụ xe | Tới/rời kho, thêm đơn khi xe ở kho (BR-79–82, 97–99) |
| Chung | Hàng thất bại, trả hàng, quyền Quản lý: ai rảnh trước thì nhận, báo trước khi bắt đầu | |

Hai điều kèm theo (Kiệt thêm, Tài đồng ý):
1. Kiệt làm **một migration cho cả đợt 1**, thêm cột cho cả phần của Tài (alembic chỉ một head) (đơn: kho gửi, kho nhận, kho nhận lúc, người nhận). Tài xóa cột cũ bằng migration khác, sau khi migration của Kiệt đã lên `dev`.
2. Phần đơn của Tài cần kho nên **kho gộp lên `dev` trước**; trong lúc chờ, Tài làm phần tính lịch trình và tải (hàm thuần).

Mỗi đợt kèm test, dữ liệu demo, sửa tài liệu. Làm trên nhánh từ `dev`; đụng `models/`, migration thì báo nhau trước.

### 13.5 Còn chờ
- ✅ Giờ làm việc (BR-111): chốt theo code là **cảnh báo, vẫn xếp được**. Ba văn bản ở 13.2 và chế độ riêng theo Điều 116 chưa đọc: ghi vào phần hạn chế của báo cáo (Kiệt chốt 11/12).
- ✅ Hạn nộp: 21–27/12/2026 trên LMS (báo cáo, link bản public, mã nguồn).

---

## Nguồn

- Hạng GPLX C1, C theo khối lượng toàn bộ theo thiết kế – Điều 57 Luật Trật tự, an toàn giao thông đường bộ 2024 (hiệu lực 01/01/2025): https://thuvienphapluat.vn/hoi-dap-phap-luat/tu-ngay-01012025-bang-lai-xe-hang-c-lai-duoc-xe-gi-thoi-han-bao-lau-138031288.html ; https://lsvn.vn/bo-cong-an-thong-tin-ve-viec-doi-giay-phep-lai-xe-cap-truoc-01-01-2025-1724814246-a146630.html
- Giờ lái ≤ 10 giờ/ngày, ≤ 48 giờ/tuần, liên tục ≤ 4 giờ – Điều 64 cùng luật (**phần 10/48 đã bị sửa từ 01/07/2026, xem 13.2**): https://luatvietnam.vn/tin-van-ban-moi/de-tai-xe-lai-xe-lien-tuc-qua-4h-chu-phuong-tien-bi-phat-den-12-trieu-dong-186-100622-article.html
- Bảo hiểm TNDS bắt buộc của chủ xe cơ giới, thời hạn 1–3 năm – Nghị định 67/2023/NĐ-CP: https://lsvn.vn/o-to-duoc-mua-bao-hiem-xe-co-thoi-han-den-03-nam-1694558007-a135111.html
- Quy đổi thể tích đường bộ 1 m³ = 333 kg (cần kiểm tra): https://jobsgo.vn/blog/cbm-la-gi/ ; công thức của hãng chuyển phát: https://ghtk.vn/blog/cach-tinh-khoi-luong-van-chuyen-hang-hoa-chuan-toi-uu-chi-phi/
- Rose Rocket: https://marketplace.geotab.com/solutions/rose-rocket/ ; https://www.roserocket.com/solutions/mobile
- Smartlog STM SME: https://apps.apple.com/us/app/smartlog-tms-stm-sme/id6443633211
- MISA AMIS Kế toán – vận tải: https://helpact.misa.vn/ac/van-tai/
- Smart Cargo TMS: https://apps.apple.com/us/app/smart-cargo-tms-%C4%91pv/id1673436151
- Chưa kiểm tra: hạn đăng kiểm theo loại xe tải (chu kỳ kiểm định) – hệ thống chỉ lưu ngày hết hạn ghi trên giấy, không tự tính chu kỳ.
- Dừng từ 15 phút thì hết lái liên tục (báo, chưa kiểm văn bản gốc): https://vov.vn/o-to-xe-may/quy-dinh-tai-xe-lai-xe-lien-tuc-4-gio-phai-nghi-nhung-doi-tuong-nao-buoc-phai-ap-post1309525.vov
- Luật 118/2025/QH15 sửa Điều 64 (bài báo, chưa kiểm văn bản gốc): https://lsvn.vn/sua-doi-quy-dinh-gioi-han-thoi-gian-lai-xe-o-to-toi-da-trong-ngay-a167579.html ; https://daibieunhandan.vn/luat-sua-doi-bo-sung-mot-so-dieu-cua-10-luat-co-lien-quan-den-an-ninh-trat-tu-tiep-tuc-quy-dinh-thoi-gian-lai-xe-lien-tuc-khong-qua-4-gio-10399958.html
- Phương Trang / FUTA Express (tóm tắt kết quả tìm kiếm): https://www.momo.vn/blog/ve-xe-di-can-tho-c101dt1680 ; https://vn.joboko.com/viec-lam-lai-xe-tuyen-lai-xe-tuyen-can-tho-can-tho-ca-mau-xvi4215964 ; https://canthoplus.com/futa-express-ben-xe-mien-tay/ ; https://vieclam.futabus.vn/
- So sánh chạy rỗng và chờ hàng: https://www.freightwaves.com/news/deadhead-decisions-when-its-smarter-to-run-empty-than-chase-a-low-paying-load
