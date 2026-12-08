"""Phá thử phần D1–D7 (kho–kho, điểm dừng, giao không được, trả hàng, phụ xe, quyền Quản lý). Chỉ gọi 127.0.0.1."""
import sys, json, threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
# Chạy trên CSDL thử nạp `python -m seed.demo` rồi làm vòng 0.6 (bao-cao-2026-12-08.md); đơn A, C lấy từ vòng đó
sys.path.insert(0, str(Path(__file__).parent))
from ho_tro import dang_nhap, tom_tat, MIN_JPG, MIN_PNG

KQ = []
def ghi(ma, ten, dat, thay, mong):
    KQ.append({"ma": ma, "ten": ten, "dat": bool(dat), "thay": thay, "mong": mong})
    print(f"  [{'DAT' if dat else 'LOI'}] {ma}: {ten} -> {thay[:200]}")
def song_song(n, fn):
    b = threading.Barrier(n)
    def w(i): b.wait(); return fn(i)
    with ThreadPoolExecutor(n) as ex: return [f.result() for f in [ex.submit(w, i) for i in range(n)]]
ANH = [("anh", "a.jpg", MIN_JPG, "image/jpeg")]
KY = [("chu_ky", "k.png", MIN_PNG, "image/png")]
khong5 = lambda s: s < 500

dp, kt, ql = dang_nhap("dieuphoi"), dang_nhap("ketoan"), dang_nhap("quanly")
tx, tx2, tx4 = dang_nhap("taixe"), dang_nhap("taixe02"), dang_nhap("taixe04")

# chuyến 17 (taixe) đang đứng ở Long An
st, c17, _ = dp.raw("GET", "/api/chuyen/17")
dl = next(p for p in c17["lich_trinh"] if p["viec"] == "LAY" and p["nut"] == "Long An")["ma_don"]
giao_xa = next(p for p in c17["lich_trinh"] if p["viec"] == "GIAO" and p["nut"] == "Cần Thơ")["ma_don"]
print("chuyến 17, đơn lấy ở Long An:", dl, "| đơn giao Cần Thơ:", giao_xa)

print("\n== IDOR tài xế ==")
st, d, _ = tx2.raw("GET", "/api/toi/chuyen/17"); ghi("D-01", "taixe02 xem chuyến của taixe", st == 404, tom_tat(st, d), "404")
st, d, _ = tx2.raw("POST", "/api/toi/chuyen/17/toi-kho", {"nut_id": 4}); ghi("D-02", "taixe02 bấm Đã tới kho trên chuyến người khác", st in (403, 404), tom_tat(st, d), "403/404")
st, d, _ = tx2.raw("POST", "/api/toi/chuyen/17/roi-kho", {}); ghi("D-03", "taixe02 bấm Rời kho trên chuyến người khác", st in (403, 404), tom_tat(st, d), "403/404")
st, d, _ = tx2.multipart("POST", "/api/toi/quet", {"ma_don": dl, "loai": "LAY", "so_kien": 1}, ANH); ghi("D-04", "taixe02 quét lấy đơn trên chuyến người khác", 400 <= st < 500, tom_tat(st, d), "4xx, không đổi đơn")
st, d, _ = tx4.multipart("POST", "/api/toi/quet", {"ma_don": giao_xa, "loai": "GIAO", "ten_nguoi_nhan": "x"}, ANH + KY); ghi("D-05", "taixe04 (đang chạy chuyến khác) quét giao đơn của chuyến 17", 400 <= st < 500, tom_tat(st, d), "4xx")
st, d, _ = tx2.raw("POST", "/api/toi/chuyen/17/tu-choi", {"ly_do": "x"}); ghi("D-06", "taixe02 từ chối chuyến người khác", st in (403, 404, 422), tom_tat(st, d), "403/404")

print("\n== Gọi chéo vai trò ==")
for ma, ten, c, m, u, body, mp in [
    ("D-07", "Kế toán xác nhận hộ", kt, "POST", "/api/chuyen/17/xac-nhan-ho", {"ma_don": dl, "loai": "LAY", "ly_do": "x"}, True),
    ("D-08", "Tài xế xác nhận hộ", tx, "POST", "/api/chuyen/17/xac-nhan-ho", {"ma_don": dl, "loai": "LAY", "ly_do": "x"}, True),
    ("D-09", "Điều phối nhập chi phí hộ", dp, "POST", "/api/chuyen/17/chi-phi-ho", {"loai": "CAU_DUONG", "so_tien": 1000, "ghi_chu": "x", "ly_do": "x"}, False),
    ("D-10", "Tài xế nhập chi phí hộ", tx, "POST", "/api/chuyen/17/chi-phi-ho", {"loai": "CAU_DUONG", "so_tien": 1000, "ghi_chu": "x", "ly_do": "x"}, False),
    ("D-11", "Kế toán kho nhận lại", kt, "POST", "/api/don/37/kho-nhan-lai", {"ten_nguoi_nhan": "x"}, True),
    ("D-12", "Kế toán trả hàng", kt, "POST", "/api/don/38/tra-hang", {}, False),
    ("D-13", "Tài xế giao lại", tx, "POST", "/api/don/37/ghep-lai", {}, False),
    ("D-14", "Kế toán gán phụ xe", kt, "PUT", "/api/chuyen/19/phu-xe", {"phu_xe_id": 1}, False),
    ("D-15", "Tài xế xem danh sách phụ xe", tx, "GET", "/api/phu-xe", None, False),
    ("D-16", "Kế toán ghi kho nhận hàng", kt, "POST", "/api/don/37/kho-nhan-hang", {"nguoi_nhan_tai_kho": "x"}, False),
]:
    st, d, _ = c.multipart(m, u, body, ANH) if mp else c.raw(m, u, body)
    ghi(ma, ten, st == 403, tom_tat(st, d), "403")

print("\n== Dữ liệu và trạng thái sai ==")
st, d, _ = tx.raw("POST", "/api/toi/chuyen/17/toi-kho", {"nut_id": 4, "luc": "2026-01-01T00:00:00Z"}); ghi("D-17", "Tới kho kèm giờ tự đặt (BR-98)", st == 400, tom_tat(st, d), "400 trường lạ")
st, d, _ = tx.raw("POST", "/api/toi/chuyen/17/toi-kho", {"nut_id": 5}); ghi("D-18", "Tới kho Cần Thơ khi chưa rời Long An, bỏ qua Vĩnh Long", st in (409, 422), tom_tat(st, d), "409/422")
st, d, _ = tx.raw("POST", "/api/toi/chuyen/17/toi-kho", {"nut_id": 999999}); ghi("D-19", "Tới kho không có", khong5(st) and st >= 400, tom_tat(st, d), "4xx")
st, d, _ = tx.raw("POST", "/api/toi/chuyen/17/toi-kho", {"nut_id": 4, "lat": 10.5}); ghi("D-20", "GPS chỉ có lat", st in (400, 422), tom_tat(st, d), "400/422")
st, d, _ = dp.multipart("POST", "/api/chuyen/17/xac-nhan-ho", {"ma_don": dl, "loai": "LAY", "ly_do": "dien thoai hong"}, []); ghi("D-21", "Xác nhận hộ không ảnh", st == 422, tom_tat(st, d), "422")
st, d, _ = dp.multipart("POST", "/api/chuyen/17/xac-nhan-ho", {"ma_don": dl, "loai": "LAY", "ly_do": "   "}, ANH); ghi("D-22", "Xác nhận hộ lý do toàn dấu cách", st == 422, tom_tat(st, d), "422")
st, d, _ = dp.multipart("POST", "/api/chuyen/17/xac-nhan-ho", {"ma_don": giao_xa, "loai": "GIAO", "ly_do": "dien thoai hong", "ten_nguoi_nhan": "x"}, ANH + KY); ghi("D-23", "Xác nhận giao hộ ở Cần Thơ khi xe còn ở Long An (sửa ở #139)", st in (409, 422), tom_tat(st, d), "409/422")
st, d, _ = dp.multipart("POST", "/api/chuyen/18/xac-nhan-ho", {"ma_don": dl, "loai": "LAY", "ly_do": "x"}, ANH); ghi("D-24", "Xác nhận hộ đơn của chuyến 17 qua chuyến 18", 400 <= st < 500, tom_tat(st, d), "4xx")
ma = {"A": (int(sys.argv[1]), ""), "C": (int(sys.argv[2]), "")}  # id đơn đã giao, id đơn đã trả hàng
st, d, _ = dp.multipart("POST", f"/api/don/{ma['A'][0]}/kho-nhan-lai", {"ten_nguoi_nhan": "x"}, ANH); ghi("D-25", "Kho nhận lại đơn đã giao", st == 409, tom_tat(st, d), "409")
st, d, _ = dp.raw("POST", f"/api/don/{ma['C'][0]}/tra-hang", {}); ghi("D-26", "Trả hàng đơn đã trả", st == 409, tom_tat(st, d), "409")
st, d, _ = dp.multipart("POST", "/api/don/37/kho-nhan-lai", {"ten_nguoi_nhan": "x"}, []); ghi("D-27", "Kho nhận lại không ảnh, không chữ ký", st == 422, tom_tat(st, d), "422")
st, d, _ = dp.multipart("POST", "/api/don/37/kho-nhan-lai", {"ten_nguoi_nhan": "x"}, [("anh", "a.jpg", b"<script>alert(1)</script>", "image/jpeg")]); ghi("D-28", "Kho nhận lại với ảnh giả", st in (400, 415, 422), tom_tat(st, d), "400/415/422")
st, d, _ = dp.raw("POST", "/api/don/37/tra-hang", {"ly_do": "x" * 301}); ghi("D-29", "Trả hàng lý do 301 ký tự", st == 400, tom_tat(st, d), "400")
st, d, _ = dp.raw("POST", "/api/don/37/kho-van-tu-choi", {"ly_do": ""}); ghi("D-30", "Kho vẫn từ chối lý do rỗng", st == 400, tom_tat(st, d), "400")

print("\n== Gửi song song ==")
st, cx, _ = dp.raw("GET", "/api/don/can-xu-ly")
ung = [x for x in cx if x["trang_thai"] == "THAT_BAI" and x["o_kho_nhan"] and not x["cho_chuyen_xong"] and x["id"] not in (37,)]
print("  đơn thất bại ở kho nhận:", [(x["id"], x["ma_don"], x["nut_giu_id"], x["nut_giao_id"]) for x in ung])
if len(ung) >= 2:
    a, b = ung[0], ung[1]
    r = song_song(5, lambda i: dp.clone().multipart("POST", f"/api/don/{a['id']}/kho-nhan-lai", {"ten_nguoi_nhan": f"kho {i}"}, ANH))
    s = [x[0] for x in r]; st, da, _ = dp.raw("GET", f"/api/don/{a['id']}")
    ghi("D-31", f"5 lần kho nhận lại {a['ma_don']} cùng lúc", s.count(200) == 1 and max(s) < 500, f"mã={s}, đơn={da['trang_thai']}", "đúng 1 lần 200, còn lại 409")
    r = song_song(5, lambda i: dp.clone().raw("POST", f"/api/don/{b['id']}/tra-hang", {}))
    s = [x[0] for x in r]; st, db_, _ = dp.raw("GET", f"/api/don/{b['id']}")
    ghi("D-32", f"5 lần trả hàng {b['ma_don']} cùng lúc", s.count(200) == 1 and max(s) < 500, f"mã={s}, đơn={db_['trang_thai']} chieu_tra={db_.get('chieu_tra')}", "đúng 1 lần 200")
st, dd, _ = dp.raw("GET", "/api/don/37")
r = song_song(5, lambda i: dp.clone().raw("POST", "/api/don/37/ghep-lai", {"nut_giu_id": dd["nut_giu_id"]}))
s = [x[0] for x in r]; st, d37, _ = dp.raw("GET", "/api/don/37")
ghi("D-33", "5 lần giao lại đơn 37 cùng lúc", s.count(200) == 1 and max(s) < 500, f"mã={s}, đơn={d37['trang_thai']} giữ={d37.get('nut_giu_id')} nhận={d37.get('nut_giao_id')}", "đúng 1 lần 200")
ghi("D-34", "Giao lại khi kho giữ = kho nhận (đơn 37 Long An → Long An)", d37["nut_giu_id"] != d37["nut_giao_id"] or d37["trang_thai"] != "CHO_GHEP", f"đơn={d37['trang_thai']}, kho giữ={d37['nut_giu_id']}, kho nhận={d37['nut_giao_id']}", "chặn: dùng Kho nhận lại")
r = song_song(5, lambda i: dp.clone().multipart("POST", "/api/chuyen/17/xac-nhan-ho", {"ma_don": dl, "loai": "LAY", "ly_do": f"dien thoai hong {i}"}, ANH))
s = [x[0] for x in r]; st, c17b, _ = dp.raw("GET", "/api/chuyen/17")
dong = [e for e in c17b.get("dong_thoi_gian", []) if dl in json.dumps(e, ensure_ascii=False) and "hộ" in json.dumps(e, ensure_ascii=False)]
ghi("D-35", f"5 lần xác nhận lấy hộ {dl} cùng lúc", s.count(200) <= 1 and max(s) < 500 and len(dong) <= 1, f"mã={s}, dòng thời gian 'hộ'={len(dong)}", "≤1 lần 200, 1 dòng thời gian")
r = song_song(5, lambda i: tx.clone().raw("POST", "/api/toi/chuyen/17/roi-kho", {}))
s = [x[0] for x in r]; st, c17c, _ = dp.raw("GET", "/api/chuyen/17")
ghi("D-36", "Tài xế bấm Rời kho 5 lần cùng lúc", s.count(200) == 1 and max(s) < 500, f"mã={s}, điểm dừng={[(x['nut'], bool(x['toi_luc']), bool(x['roi_luc'])) for x in c17c['diem_dung']]}", "đúng 1 lần 200")
r = song_song(5, lambda i: tx.clone().raw("POST", "/api/toi/chuyen/17/toi-kho", {"nut_id": 4}))
s = [x[0] for x in r]; st, c17d, _ = dp.raw("GET", "/api/chuyen/17")
ghi("D-37", "Tài xế bấm Đã tới kho Vĩnh Long 5 lần cùng lúc", s.count(200) == 1 and max(s) < 500, f"mã={s}, điểm dừng={[(x['nut'], bool(x['toi_luc']), bool(x['roi_luc'])) for x in c17d['diem_dung']]}", "đúng 1 lần 200")
r = song_song(5, lambda i: kt.clone().multipart("POST", "/api/chuyen/17/chi-phi-ho", [("loai", "CAU_DUONG"), ("so_tien", 1000 + i), ("ghi_chu", f"thử {i}"), ("ly_do", "x")], ANH))
s = [x[0] for x in r]; ghi("D-38", "Kế toán nhập hộ 5 khoản cùng lúc", max(s) < 500, f"mã={s}", "không 500")

Path(__file__).with_name("ket_qua_08.json").write_text(json.dumps(KQ, ensure_ascii=False, indent=2), encoding="utf8")
print(f"\n==> D1–D7: {len(KQ)} ca | Đạt: {sum(k['dat'] for k in KQ)} | Lỗi: {sum(not k['dat'] for k in KQ)}")
