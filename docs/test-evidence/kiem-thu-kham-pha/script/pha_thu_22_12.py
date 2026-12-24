"""Kiểm thử khám phá 22/12 (sau #167, #168, #171, #174, #177 và #180): bảng cảnh báo (BR-73), tra cứu sau 3 proxy
(SO_PROXY=3), upload ảnh, nhập chi phí hộ và tự duyệt (BR-100).

Chỉ chạy trên máy mình, CSDL thử qlvc_thu_*, backend chạy như Render: SO_PROXY=3 và --no-proxy-headers:
    py -3.12 -I -X utf8 pha_thu_22_12.py http://127.0.0.1:8011
Script chỉ gọi đúng địa chỉ truyền vào; không chạy lên bản public.
"""

import json
import random
import sys
import urllib.error
import urllib.request
import uuid
from datetime import datetime, timedelta, timezone
from urllib.parse import urlparse

GOC = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8011"
assert urlparse(GOC).hostname in ("127.0.0.1", "localhost"), "Chỉ chạy trên máy mình"
MK = "demo12345"  # mật khẩu dev của seed, CSDL thử
HOM_NAY = datetime.now(timezone(timedelta(hours=7))).date().isoformat()
KQ: list[tuple[str, str, str, str]] = []


class Phien:
    # Cookie đăng nhập có cờ Secure; chạy http trên máy mình nên tự giữ và gửi lại cookie
    def __init__(self):
        self.op = urllib.request.build_opener()
        self.cookie = ""

    def goi(self, pt, duong, json_body=None, du_lieu=None, tieu_de=None):
        h = dict(tieu_de or {})
        if self.cookie:
            h["Cookie"] = self.cookie
        body = None
        if json_body is not None:
            body = json.dumps(json_body).encode()
            h["Content-Type"] = "application/json"
        elif du_lieu is not None:
            body, h["Content-Type"] = du_lieu
        yc = urllib.request.Request(GOC + duong, data=body, method=pt, headers=h)
        try:
            with self.op.open(yc, timeout=30) as r:
                sc = r.headers.get("set-cookie")
                if sc:
                    self.cookie = sc.split(";")[0]
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            return e.code, e.read()

    def json(self, pt, duong, **k):
        st, b = self.goi(pt, duong, **k)
        return st, (json.loads(b) if b[:1] in (b"{", b"[") else {})


def form(truong: dict, anh: list[tuple[str, bytes]]):
    ranh = uuid.uuid4().hex
    p = []
    for k, v in truong.items():
        p.append(f'--{ranh}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
    for ten, b in anh:
        p.append(
            f'--{ranh}\r\nContent-Disposition: form-data; name="anh"; filename="{ten}"\r\n'
            f"Content-Type: image/jpeg\r\n\r\n".encode()
            + b
            + b"\r\n"
        )
    p.append(f"--{ranh}--\r\n".encode())
    return b"".join(p), f"multipart/form-data; boundary={ranh}"


def ghi(ma, ten, mong, thay, dat):
    KQ.append((ma, ten, f"mong {mong}, thấy {thay}", "ĐẠT" if dat else "LỖI"))


def dang_nhap(ten):
    p = Phien()
    st, _ = p.goi("POST", "/api/auth/dang-nhap", {"ten_dang_nhap": ten, "mat_khau": MK})
    assert st == 200, (ten, st)
    return p


JPG = b"\xff\xd8\xff\xe0" + b"\x00" * 2000 + b"\xff\xd9"
EXE = b"MZ\x90\x00" + b"\x00" * 2000
dp, ql, kt, tx = (dang_nhap(t) for t in ("dieuphoi", "quanly", "ketoan", "taixe"))

# --- C: bảng cảnh báo (UC-27, #180: tre_phut của chuyến có cờ TRE phải là số của kho làm bật cờ) ---
for ten, p, mong in (("taixe", tx, 403), ("ketoan", kt, 403), ("dieuphoi", dp, 200), ("quanly", ql, 200)):
    st, _ = p.goi("GET", "/api/canh-bao")
    ghi("C1", f"{ten} mở bảng cảnh báo", mong, st, st == mong)
st, _ = dp.goi("GET", "/api/canh-bao?x=1")
ghi("C2", "Tham số lạ", 400, st, st == 400)
st, cb = dp.json("GET", "/api/canh-bao")
nguong = cb["cau_hinh"]["nguong_tre_phut"]
sai = []
for t in cb["chuyen_tre"]:
    _, ct = dp.json("GET", f"/api/chuyen/{t['chuyen_id']}")
    if "TRE" in ct["co"] and not (isinstance(t["tre_phut"], int) and t["tre_phut"] > nguong):
        sai.append((t["ma_chuyen"], t["tre_phut"]))
    if "TRE" not in ct["co"] and not t["chong"]:
        sai.append((t["ma_chuyen"], "không trễ, không chồng"))
ghi(
    "C3",
    f"Mỗi chuyến trễ ở bảng cảnh báo ({len(cb['chuyen_tre'])} chuyến): số phút > ngưỡng {nguong}′, khớp cờ chi tiết",
    "không sai",
    sai or "không sai",
    not sai and len(cb["chuyen_tre"]) > 0,
)


# --- I: tra cứu sau 3 proxy (SO_PROXY=3): mỗi proxy nối IP nó thấy vào cuối X-Forwarded-For ---
def tra(xff=None):
    h = {"X-Forwarded-For": xff} if xff is not None else {}
    return Phien().goi("POST", "/api/tra-cuu", {"ma_don": "DH-ZZZZZZ", "sdt_4_so_cuoi": "0000"}, tieu_de=h)[0]


PROXY = "10.9.0.1, 10.9.0.2"
THAT = f"203.0.113.{random.randint(1, 254)}"  # mỗi lần chạy một IP, lượt trước không làm lệch bộ đếm
ket = [tra(f"10.0.0.{i}, {THAT}, {PROXY}") for i in range(12)]
ghi(
    "I1",
    "Đổi IP giả bên trái XFF mỗi lần, IP thật giữ nguyên",
    "404 ×10 rồi 429",
    ket,
    ket[:10] == [404] * 10 and ket[10] == 429,
)
ket = [tra(f"1.1.1.{i}, 2.2.2.{i}, 3.3.3.{i}, {THAT}, {PROXY}") for i in range(2)]
ghi("I2", "Gửi thêm nhiều IP giả bên trái", "vẫn 429", ket, ket == [429, 429])
st = tra(f"198.51.100.9, {PROXY}")
ghi("I3", "Khách khác (IP thật khác) tra ngay sau đó", "404, không bị chặn chung", st, st == 404)
ket = [tra(), tra("khong-phai-ip"), tra(" , ,"), tra("x" * 6000), tra(f"[::1], {PROXY}")]
ghi("I4", "XFF thiếu, ít hơn 3 phần tử, rỗng, rất dài, IPv6", "không 500", ket, all(k in (404, 429) for k in ket))

# --- U: upload ảnh khoản chi (luu_tru.py đổi ở #167; máy mình LUU_TRU=local) ---
_, ds = tx.json("GET", "/api/toi/chuyen")
cid = next(c["id"] for c in ds["du_lieu"] if c["trang_thai"] == "DANG_CHAY")
dd = f"/api/toi/chuyen/{cid}/chi-phi"
co_ban = {"loai": "CAU_DUONG", "so_tien": "35000", "ghi_chu": "Trạm BOT thử 22/12"}
st, b = tx.goi("POST", dd, du_lieu=form(co_ban, [("hoa-don.jpg", EXE)]))
ghi("U1", "File .exe đổi đuôi .jpg", "400 ANH_SAI_LOAI", st, st == 400 and b"ANH_SAI_LOAI" in b)
st, b = tx.goi("POST", dd, du_lieu=form(co_ban, [("to.jpg", b"\xff\xd8\xff\xe0" + b"\x00" * 520_000)]))
ghi("U2", "Ảnh 508 KB (quá 500 KB)", "413 ANH_QUA_LON", st, st == 413 and b"ANH_QUA_LON" in b)
st, b = tx.goi("POST", dd, du_lieu=form(co_ban, [(f"{i}.jpg", JPG) for i in range(6)]))
ghi("U3", "6 ảnh một khoản (tối đa 5)", "400 QUA_NHIEU_ANH", st, st == 400 and b"QUA_NHIEU_ANH" in b)
st, b = tx.goi("POST", dd, du_lieu=form(co_ban, [("../../.env", JPG)]))
ghi("U4", "Tên file ../../.env (ảnh thật)", "201, tên do máy chủ sinh", st, st == 201)

# --- N: nhập chi phí hộ (D7, BR-100): người nhập không tự duyệt / từ chối được ---
_, ngay = dp.json("GET", f"/api/chuyen?ngay={HOM_NAY}&so_dong=100")
theo_tt = {c["trang_thai"]: c["id"] for c in ngay["du_lieu"]}
xong, da_qt = theo_tt["HOAN_THANH"], theo_tt["DA_QUYET_TOAN"]
XSS = '<img src=x onerror="document.title=1">'
ho = {"loai": "PHAT_SINH", "so_tien": "45000", "ghi_chu": f"Gửi xe {XSS}", "ly_do": f"Tài xế quên khai {XSS}"}
st, khoan = kt.json("POST", f"/api/chuyen/{xong}/chi-phi-ho", du_lieu=form(ho, [("a.jpg", JPG)]))
ghi("N1", "Kế toán nhập hộ, ghi chú và lý do có thẻ HTML", 201, st, st == 201)
kid = khoan.get("id")
st, b = kt.goi("POST", f"/api/chi-phi/{kid}/duyet", {"so_tien_duyet": 45000})
ghi("N2", "Người nhập tự duyệt khoản mình nhập", "403 BR-100", st, st == 403 and b"BR-100" in b)
st, b = kt.goi("POST", f"/api/chi-phi/{kid}/tu-choi", {"ly_do": "thử"})
ghi("N3", "Người nhập tự từ chối khoản mình nhập", "403 BR-100", st, st == 403 and b"BR-100" in b)
st, _ = ql.goi("POST", f"/api/chi-phi/{kid}/duyet", {"so_tien_duyet": 45000})
ghi("N4", "Quản lý duyệt khoản kế toán nhập hộ", 200, st, st == 200)
st, b = kt.goi("POST", f"/api/chuyen/{xong}/chi-phi-ho", du_lieu=form({**ho, "ly_do": ""}, [("a.jpg", JPG)]))
ghi("N5", "Nhập hộ thiếu lý do", "422 BR-100", st, st == 422 and b"BR-100" in b)
for ten, p in (("dieuphoi", dp), ("taixe", tx)):
    st, _ = p.goi("POST", f"/api/chuyen/{xong}/chi-phi-ho", du_lieu=form(ho, [("a.jpg", JPG)]))
    ghi("N6", f"{ten} nhập hộ", 403, st, st == 403)
st, b = kt.goi("POST", f"/api/chuyen/{da_qt}/chi-phi-ho", du_lieu=form(ho, [("a.jpg", JPG)]))
ghi("N7", "Nhập hộ vào chuyến đã quyết toán", "409 BR-29", st, st == 409 and b"BR-29" in b)

for k in KQ:
    print(" | ".join(str(x) for x in k))
print(f"\n{sum(k[3] == 'ĐẠT' for k in KQ)}/{len(KQ)} đạt; khoản nhập hộ có thẻ HTML: id {kid}, chuyến {xong}")
