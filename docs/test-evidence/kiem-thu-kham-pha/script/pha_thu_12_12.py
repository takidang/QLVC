"""Kiểm thử khám phá 12/12 (sau #157 triển khai, #161): upload ảnh, link ảnh ký HMAC, IP sau proxy.

Chỉ chạy trên máy mình, CSDL thử qlvc_thu_*, backend chạy với SO_PROXY=1 và --no-proxy-headers:
    py -3.12 -I -X utf8 pha_thu_12_12.py http://127.0.0.1:8011
Script chỉ gọi đúng địa chỉ truyền vào; không chạy lên bản public.
"""

import json
import re
import sys
import time
import urllib.error
import urllib.request
import uuid
from urllib.parse import urlparse

GOC = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8011"
assert urlparse(GOC).hostname in ("127.0.0.1", "localhost"), "Chỉ chạy trên máy mình"
MK = "demo12345"  # mật khẩu dev của seed, CSDL thử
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
                return r.status, dict(r.headers), r.read()
        except urllib.error.HTTPError as e:
            return e.code, dict(e.headers), e.read()


def form(truong: dict, anh: list[tuple[str, bytes]]):
    ranh = uuid.uuid4().hex
    p = []
    for k, v in truong.items():
        p.append(f'--{ranh}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
    for ten, b in anh:
        p.append(
            f'--{ranh}\r\nContent-Disposition: form-data; name="anh"; filename="{ten}"\r\n'
            f"Content-Type: image/jpeg\r\n\r\n".encode() + b + b"\r\n"
        )
    p.append(f"--{ranh}--\r\n".encode())
    return b"".join(p), f"multipart/form-data; boundary={ranh}"


def ghi(ma, ten, mong, thay, dat):
    KQ.append((ma, ten, f"mong {mong}, thấy {thay}", "ĐẠT" if dat else "LỖI"))


def dang_nhap(ten):
    p = Phien()
    st, _, _ = p.goi("POST", "/api/auth/dang-nhap", {"ten_dang_nhap": ten, "mat_khau": MK})
    assert st == 200, (ten, st)
    return p


JPG = b"\xff\xd8\xff\xe0" + b"\x00" * 2000 + b"\xff\xd9"
EXE = b"MZ\x90\x00" + b"\x00" * 2000

tx = dang_nhap("taixe")
st, _, b = tx.goi("GET", "/api/toi/chuyen")
ds = json.loads(b)
ds = ds["du_lieu"]
dang_chay = [c for c in ds if c.get("trang_thai") == "DANG_CHAY"]
assert dang_chay, "seed không có chuyến đang chạy cho taixe"
cid = dang_chay[0]["id"]
dd = f"/api/toi/chuyen/{cid}/chi-phi"
co_ban = {"loai": "CAU_DUONG", "so_tien": "35000", "ghi_chu": "Trạm BOT thử"}

st, _, b = tx.goi("POST", dd, du_lieu=form(co_ban, [("hoa-don.jpg", EXE)]))
ghi("U1", "File .exe đổi đuôi .jpg", "400 ANH_SAI_LOAI", f"{st} {b[:60]!r}", st == 400 and b"ANH_SAI_LOAI" in b)
st, _, b = tx.goi("POST", dd, du_lieu=form(co_ban, [("to.jpg", b"\xff\xd8\xff\xe0" + b"\x00" * 520_000)]))
ghi("U2", "Ảnh 508 KB (quá 500 KB)", "413 ANH_QUA_LON", f"{st}", st == 413 and b"ANH_QUA_LON" in b)
st, _, b = tx.goi("POST", dd, du_lieu=form(co_ban, [(f"{i}.jpg", JPG) for i in range(6)]))
ghi("U3", "6 ảnh một khoản (tối đa 5)", "400 QUA_NHIEU_ANH", f"{st}", st == 400 and b"QUA_NHIEU_ANH" in b)
st, _, b = tx.goi("POST", dd, du_lieu=form(co_ban, [("../../.env", JPG)]))
cp = json.loads(b) if st == 201 else {}
ghi("U4", "Tên file ../../.env (ảnh thật)", "201, tên do máy chủ sinh", f"{st}", st == 201)
st, _, b = tx.goi("POST", dd, du_lieu=form({**co_ban, "trang_thai": "DA_DUYET"}, [("a.jpg", JPG)]))
ghi("U5", "Gửi kèm trường lạ trang_thai", "400", f"{st}", st == 400)

kt = dang_nhap("ketoan")
# Chuyến đang chạy chưa có bảng quyết toán (BR-55), nên lấy ảnh chứng từ của một chuyến seed đã xong:
# bảng quyết toán liệt kê mỗi khoản chi kèm "anh": [id tệp] (quyet_toan/schemas.py)
tid = None
for ch in range(1, 40):
    st, _, b = kt.goi("GET", f"/api/chuyen/{ch}/quyet-toan")
    m = re.search(rb'"anh":\s*\[(\d+)', b) if st == 200 else None
    if m:
        tid = int(m.group(1))
        break
assert tid, "seed không có chuyến xong nào có ảnh chứng từ"
st, _, b = kt.goi("GET", f"/api/tep/{tid}/link")
link = json.loads(b)["url"] if st == 200 else ""
ghi("L1", "Kế toán lấy link ảnh", "200 + link /api/tep/…", f"{st} {link[:40]}", st == 200 and link.startswith("/api/tep/"))
an = Phien()
st, h, b = an.goi("GET", link)
ghi(
    "L2",
    "Mở link không cần đăng nhập",
    "200 ảnh, nosniff, không lộ supabase",
    f"{st} {h.get('content-type')} {h.get('x-content-type-options')}",
    st == 200 and b.startswith(b"\xff\xd8") and h.get("x-content-type-options") == "nosniff"
    and b"supabase" not in b.lower(),
)
q = dict(x.split("=") for x in urlparse(link).query.split("&"))
sai_ky = link.replace(q["ky"], q["ky"][:-2] + ("aa" if not q["ky"].endswith("aa") else "bb"))
st, _, _ = an.goi("GET", sai_ky)
ghi("L3", "Sửa 2 ký tự chữ ký", "403/404", f"{st}", st in (403, 404))
st, _, _ = an.goi("GET", link.replace(f"het={q['het']}", f"het={int(q['het']) + 86400}"))
ghi("L4", "Kéo dài hạn thêm 1 ngày, giữ chữ ký", "403/404", f"{st}", st in (403, 404))
st, _, _ = an.goi("GET", link.replace(f"/api/tep/{tid}/", f"/api/tep/{tid - 1}/"))
ghi("L5", "Đổi id tệp, giữ chữ ký", "403/404", f"{st}", st in (403, 404))
st, _, _ = an.goi("GET", f"/api/tep/{tid}/anh?het={int(time.time()) - 10}&ky={q['ky']}")
ghi("L6", "Link đã hết hạn", "403/404", f"{st}", st in (403, 404))
for vt in ("taixe", "dieuphoi"):
    st, _, _ = dang_nhap(vt).goi("GET", f"/api/tep/{tid}/link")
    ghi("L7", f"{vt} xin link ảnh chứng từ", "403", f"{st}", st == 403)

# IP sau proxy (SO_PROXY=1): proxy thêm IP thật vào cuối X-Forwarded-For
def tra(ip_that, gia=""):
    xff = f"{gia}, {ip_that}" if gia else ip_that
    return Phien().goi(
        "POST", "/api/tra-cuu", {"ma_don": "DH-ZZZZZZ", "sdt_4_so_cuoi": "0000"}, tieu_de={"X-Forwarded-For": xff}
    )[0]

ket = [tra("203.0.113.7", gia=f"10.0.0.{i}") for i in range(12)]
ghi("I1", "Đổi IP giả bên trái XFF mỗi lần, IP thật giữ nguyên", "bị 429 sau vài lần", f"{ket}", 429 in ket)
st = tra("198.51.100.9")
ghi("I2", "Khách khác (IP thật khác) tra ngay sau đó", "404, không bị chặn chung", f"{st}", st == 404)
st = Phien().goi("POST", "/api/tra-cuu", {"ma_don": "DH-ZZZZZZ", "sdt_4_so_cuoi": "0000"})[0]
ghi("I3", "Không có header XFF", "không 500", f"{st}", st in (404, 429))

for k in KQ:
    print(" | ".join(k))
print(f"\n{sum(k[3] == 'ĐẠT' for k in KQ)}/{len(KQ)} đạt")
