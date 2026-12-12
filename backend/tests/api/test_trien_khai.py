# ruff: noqa: F811  (kb, ch là fixture nhập từ test khác, dùng làm tham số)
"""Chuẩn bị bản public trên Render (kien-truc.md KT-02, KT-07; góp ý Kiệt trước khi triển khai).

- Ảnh lưu ở bucket private Supabase Storage; trình duyệt chỉ thấy link của backend.
- IP khách sau proxy: lấy phần tử proxy thêm vào (bên phải) của X-Forwarded-For, không tin phần khách tự gửi (TR-09).
- FastAPI phục vụ bản build React; Swagger tắt ở bản public.
"""

import json
import os
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app import luu_tru, main
from app.config import Settings, get_settings
from app.loi import LoiNghiepVu
from app.main import app
from app.models import ChiPhi, Chuyen, Tep
from app.modules.tra_cuu import service as tra_cuu_service
from tests.api.test_uc17_xem_chuyen import kb  # noqa: F401
from tests.api.test_uc21_chi_phi import JPG, ch, ghi  # noqa: F401

KHOA = "khoa-service-gia"  # khóa service_role kiểu cũ (JWT)
KHOA_MOI = "sb_secret_khoa-gia"  # khóa bí mật kiểu mới: không phải JWT, chỉ gửi ở apikey


class _Kho(BaseHTTPRequestHandler):
    """Giả Storage REST của Supabase: chỉ nhận khóa service đúng, bucket "anh"."""

    tep: dict[str, bytes] = {}
    goi: list[tuple[str, str]] = []

    def _tra(self, ma: int, than: bytes = b"{}", loai: str = "application/json") -> None:
        self.send_response(ma)
        self.send_header("Content-Type", loai)
        self.send_header("Content-Length", str(len(than)))
        self.end_headers()
        self.wfile.write(than)

    def _ten(self, tien_to: str) -> str | None:
        khoa = self.headers.get("apikey")
        if khoa not in (KHOA, KHOA_MOI) or self.headers.get("Authorization") != (
            None if khoa == KHOA_MOI else f"Bearer {KHOA}"
        ):
            return None
        goc = f"/storage/v1/object{tien_to}/anh/"
        return self.path[len(goc) :] if self.path.startswith(goc) else None

    def do_POST(self):
        self.goi.append(("POST", self.path))
        ten = self._ten("")
        if ten is None:
            return self._tra(403)
        self.tep[ten] = self.rfile.read(int(self.headers["Content-Length"]))
        self._tra(200, json.dumps({"Key": f"anh/{ten}"}).encode())

    def do_GET(self):
        self.goi.append(("GET", self.path))
        ten = self._ten("/authenticated")
        if ten is None:  # Storage thật trả sai khóa ở đây bằng 400, statusCode 403
            return self._tra(400, b'{"statusCode":"403","error":"Unauthorized","message":"Invalid Compact JWS"}')
        if ten not in self.tep:
            return self._tra(400, b'{"statusCode":"404","error":"not_found"}')  # Storage báo thiếu bằng 400
        self._tra(200, self.tep[ten], "image/jpeg")

    def do_DELETE(self):
        self.goi.append(("DELETE", self.path))
        ten = self._ten("")
        if ten is None or self.tep.pop(ten, None) is None:
            return self._tra(400, b'{"statusCode":"404","error":"not_found"}')
        self._tra(200)

    def log_message(self, *a):
        pass


@pytest.fixture
def supabase(monkeypatch):
    _Kho.tep, _Kho.goi = {}, []
    may = ThreadingHTTPServer(("127.0.0.1", 0), _Kho)
    threading.Thread(target=may.serve_forever, daemon=True).start()
    cfg = get_settings()
    for k, v in {
        "luu_tru": "supabase",
        "supabase_url": f"http://127.0.0.1:{may.server_port}/",
        "supabase_service_role_key": KHOA,
        "supabase_bucket": "anh",
    }.items():
        monkeypatch.setattr(cfg, k, v)
    yield _Kho
    may.shutdown()
    may.server_close()


# ---------- Lưu ảnh ở Supabase ----------


def test_supabase_luu_doc_xoa(supabase):
    ten = luu_tru.luu(JPG, ".jpg")
    assert supabase.tep == {ten: JPG}
    assert supabase.goi[-1] == ("POST", f"/storage/v1/object/anh/{ten}")
    assert luu_tru.doc(ten) == JPG
    assert supabase.goi[-1] == ("GET", f"/storage/v1/object/authenticated/anh/{ten}")  # bucket private
    luu_tru.xoa(ten)
    assert supabase.tep == {}
    with pytest.raises(FileNotFoundError):
        luu_tru.doc(ten)
    luu_tru.xoa(ten)  # xóa lần hai không lỗi, như missing_ok ở local


def test_supabase_khoa_kieu_moi(supabase, monkeypatch):
    monkeypatch.setattr(get_settings(), "supabase_service_role_key", KHOA_MOI)
    ten = luu_tru.luu(JPG, ".jpg")
    assert luu_tru.doc(ten) == JPG


def test_supabase_ten_sai_khong_goi_ra_ngoai(supabase):
    for ten in ("../bi-mat.jpg", "a/b.jpg", "x.svg", f"{'a' * 32}.jpg?x=1"):
        with pytest.raises(ValueError):
            luu_tru.doc(ten)
        with pytest.raises(ValueError):
            luu_tru.xoa(ten)
    assert supabase.goi == []


def test_supabase_sai_khoa_hoac_mat_ket_noi_tra_503(supabase, monkeypatch):
    monkeypatch.setattr(get_settings(), "supabase_service_role_key", "khoa-sai")
    with pytest.raises(LoiNghiepVu) as e:
        luu_tru.luu(JPG, ".jpg")
    assert (e.value.status_code, e.value.ma) == (503, "LUU_TRU_LOI")
    assert KHOA not in e.value.thong_diep and "supabase" not in e.value.thong_diep.lower()
    with pytest.raises(LoiNghiepVu) as e:  # sai khóa lúc đọc (400, statusCode 403): 503, không báo nhầm thiếu tệp
        luu_tru.doc(f"{'a' * 32}.jpg")
    assert e.value.status_code == 503
    monkeypatch.setattr(get_settings(), "supabase_url", "http://127.0.0.1:9")  # cổng không ai nghe
    with pytest.raises(LoiNghiepVu) as e:
        luu_tru.doc(f"{'a' * 32}.jpg")
    assert e.value.status_code == 503


def test_supabase_thieu_bien_khong_khoi_dong():
    with pytest.raises(ValidationError, match="SUPABASE_SERVICE_ROLE_KEY"):
        Settings(luu_tru="supabase", supabase_url="https://x.supabase.co", supabase_bucket="anh")
    assert Settings(luu_tru="local").luu_tru == "local"


def test_supabase_chung_tu_chi_phi_xem_qua_backend(client, db, ch, supabase, tao_nguoi_dung):
    """Tài xế gửi ảnh hóa đơn → ảnh nằm ở bucket, không ở ổ đĩa; Kế toán xem qua link ký của backend."""
    r = ghi(client, ch["id"])
    assert r.status_code == 201, r.text
    assert list(ch["thu_muc"].iterdir()) == []  # không ghi ổ đĩa (Render không giữ file)
    tep = db.query(Tep).join(ChiPhi).filter(ChiPhi.chuyen_id == ch["id"]).one()
    assert supabase.tep == {tep.duong_dan: JPG}
    tao_nguoi_dung("kt1", "KE_TOAN")
    client.post("/api/auth/dang-nhap", json={"ten_dang_nhap": "kt1", "mat_khau": "matkhau123"})
    link = client.get(f"/api/tep/{tep.id}/link").json()["url"]
    assert link.startswith(f"/api/tep/{tep.id}/anh?") and "127.0.0.1" not in link
    anh = client.get(link)
    assert (anh.status_code, anh.content, anh.headers["content-type"]) == (200, JPG, "image/jpeg")
    assert anh.headers["x-content-type-options"] == "nosniff"
    supabase.tep.clear()  # ảnh mất ở bucket → 404, không 500
    assert client.get(link).status_code == 404


# ---------- IP khách sau proxy (TR-09) ----------


@pytest.fixture(autouse=True)
def _xoa_dem():
    tra_cuu_service._sai.clear()
    yield
    tra_cuu_service._sai.clear()


def _sai(c: TestClient, xff: str | None = None) -> int:
    """Một lần tra sai (mã không có); trả mã HTTP. 10 lần sai/phút/IP thì lần sau 429."""
    tieu_de = {"X-Forwarded-For": xff} if xff else {}
    return c.post("/api/tra-cuu", json={"ma_don": "DH-KHONG-CO", "sdt_4_so_cuoi": "0000"}, headers=tieu_de).status_code


def _may(ip: str) -> TestClient:
    return TestClient(app, base_url="https://testserver", client=(ip, 5000))


def test_ip_may_dev_bo_qua_x_forwarded_for(db):
    """SO_PROXY=0 (mặc định): đổi header không né được giới hạn."""
    with _may("10.0.0.9") as c:
        assert [_sai(c) for _ in range(10)] == [404] * 10
        assert _sai(c, "1.2.3.4") == 429
    assert set(tra_cuu_service._sai) == {"10.0.0.9"}


@pytest.mark.parametrize(
    "gia",
    [
        "9.9.9.9, 203.0.113.7",  # khách tự gửi XFF: proxy nối IP thật vào cuối
        "1.1.1.1, 2.2.2.2, 203.0.113.7",
    ],
)
def test_ip_sau_proxy_khach_gia_header_van_bi_chan(db, monkeypatch, gia):
    """Render (SO_PROXY=1): kết nối luôn từ IP proxy; IP khách là phần tử cuối do proxy thêm."""
    monkeypatch.setattr(get_settings(), "so_proxy", 1)
    with _may("10.10.0.1") as c:
        assert [_sai(c, "203.0.113.7") for _ in range(10)] == [404] * 10
        assert _sai(c, gia) == 429  # giả phần đầu header không né được
        # Khách khác cùng đi qua proxy đó không bị khóa lây (trước đây mọi khách chung IP proxy)
        assert _sai(c, "198.51.100.4") == 404
    assert "10.10.0.1" not in tra_cuu_service._sai and not {"9.9.9.9", "1.1.1.1"} & set(tra_cuu_service._sai)


def test_ip_sau_proxy_hai_dong_header_va_thieu_header(monkeypatch):
    from starlette.requests import Request

    from app.modules.tra_cuu.router import ip_khach

    def yeu_cau(*xff: str) -> Request:
        tieu_de = [(b"x-forwarded-for", x.encode()) for x in xff]
        return Request({"type": "http", "headers": tieu_de, "client": ("10.10.0.1", 1)})

    monkeypatch.setattr(get_settings(), "so_proxy", 1)
    assert ip_khach(yeu_cau("9.9.9.9", "203.0.113.7")) == "203.0.113.7"  # nhiều dòng: nối theo thứ tự
    assert ip_khach(yeu_cau()) == "10.10.0.1"  # proxy không gửi header: dùng IP kết nối
    monkeypatch.setattr(get_settings(), "so_proxy", 2)
    assert ip_khach(yeu_cau("9.9.9.9, 198.51.100.4, 10.0.0.5")) == "198.51.100.4"
    assert ip_khach(yeu_cau("10.0.0.5")) == "10.10.0.1"  # ít hơn số proxy: không tin


# ---------- Phục vụ bản build React (KT-02) ----------


@pytest.fixture
def web(tmp_path, monkeypatch):
    (tmp_path / "assets").mkdir()
    (tmp_path / "index.html").write_text("<!doctype html><div id=root></div>", encoding="utf8")
    (tmp_path / "assets" / "index-abc123.js").write_text("console.log(1)", encoding="utf8")
    (tmp_path / "favicon.svg").write_text("<svg/>", encoding="utf8")
    (tmp_path.parent / "bi-mat.txt").write_text("không được lộ", encoding="utf8")
    monkeypatch.setattr(main, "THU_MUC_WEB", tmp_path)
    with TestClient(app, base_url="https://testserver") as c:
        yield c


def test_web_trang_va_duong_dan_react_tra_index(web):
    for duong in ("/", "/dang-nhap", "/dieu-phoi/chuyen/5", "/tra-cuu?ma=DH-1"):
        r = web.get(duong)
        assert (r.status_code, r.headers["cache-control"]) == (200, "no-cache"), duong
        assert "id=root" in r.text


def test_web_tep_tinh(web):
    r = web.get("/assets/index-abc123.js")
    assert r.status_code == 200 and r.text == "console.log(1)"
    assert "immutable" in r.headers["cache-control"]
    assert web.get("/favicon.svg").headers["cache-control"] == "public, max-age=3600"


def test_web_khong_ra_ngoai_thu_muc_build(web):
    for duong in ("/../bi-mat.txt", "/%2e%2e/bi-mat.txt", "/assets/..%2f..%2fbi-mat.txt"):
        assert "không được lộ" not in web.get(duong).text, duong


def test_web_khong_che_api(web, db):
    r = web.get("/api/khong-co")
    assert (r.status_code, r.headers["content-type"]) == (404, "application/json")
    assert web.get("/api").status_code == 404
    assert web.get("/api/health").json() == {"trang_thai": "ok"}
    assert web.post("/dang-nhap").status_code in (404, 405)  # chỉ GET/HEAD mới trả trang
    assert web.get("/api/tep/1/anh").status_code == 400  # API thiếu tham số vẫn là lỗi API


def test_web_may_dev_khong_co_ban_build(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "THU_MUC_WEB", tmp_path / "khong-co")
    with TestClient(app) as c:
        assert c.get("/dieu-phoi").status_code == 404  # như cũ: Vite chạy riêng


# ---------- Swagger ----------


def test_swagger_mo_o_dev():
    with TestClient(app) as c:
        assert c.get("/docs").status_code == 200
        assert c.get("/openapi.json").status_code == 200


def test_swagger_tat_o_ban_public():
    """APP_ENV=demo: không có /docs, /redoc, /openapi.json (đọc lúc nạp app, nên chạy tiến trình riêng)."""
    ma = (
        "from app.main import app;"
        "assert (app.docs_url, app.redoc_url, app.openapi_url) == (None, None, None);"
        "print('ok')"
    )
    env = os.environ | {"APP_ENV": "demo"}
    goc = Path(__file__).resolve().parents[2]
    r = subprocess.run([sys.executable, "-c", ma], cwd=goc, env=env, capture_output=True, text=True, timeout=60)
    assert r.returncode == 0 and r.stdout.strip() == "ok", r.stderr[-500:]


# ---------- BR-26: mở chốt xóa xác nhận "cho bắt đầu ngoài khung" (review #153) ----------


def test_mo_chot_xoa_cho_bat_dau_ngoai_khung(client, dang_nhap_voi, db, kb):
    dang_nhap_voi("DIEU_PHOI")
    c = kb["c01"]
    c.trang_thai = "DA_CHOT"
    db.commit()
    assert client.post(f"/api/chuyen/{c.id}/cho-bat-dau", json={"ly_do": "Kẹt phà"}).json()["cho_bat_dau_ngoai_khung"]
    r = client.post(f"/api/chuyen/{c.id}/mo-chot")
    assert r.status_code == 200, r.text
    assert r.json()["cho_bat_dau_ngoai_khung"] is False
    db.expire_all()
    assert db.get(Chuyen, c.id).cho_bat_dau_ngoai_khung is False
