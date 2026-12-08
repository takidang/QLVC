# ruff: noqa: F811  (kb, ch, gh, qt, cn là fixture nhập từ test UC-17, 19, 20, 24, 25)
"""Story D7 (BR-100): Quản lý kế thừa quyền Kế toán; nhập chi phí hộ, cấm tự duyệt; xác nhận hộ khi tài xế không
quét được; Quản lý vẫn không quét thay, không sửa chuyến đã quyết toán, không xóa lịch sử. Tạm ứng của Quản lý ở
`test_d7_tam_ung.py` (fixture UC-23); quy tắc an toàn: `test_uc13_ac8_*`, `test_d4_ac8_lap_vuot_gio_lai_va_dot`
chạy với cả Điều phối và Quản lý."""

import pytest
from sqlalchemy import func, select

from app.main import app
from app.models import ChiPhi, LuotQuet, NhatKyTien, PhaiThu
from tests.api.test_d3_toi_roi_kho import dat, dc, dung_o  # noqa: F401
from tests.api.test_uc17_xem_chuyen import kb  # noqa: F401
from tests.api.test_uc19_quet_lay import JPG, ch, quet, trang_thai  # noqa: F401
from tests.api.test_uc20_quet_giao import gh, giao  # noqa: F401
from tests.api.test_uc24_quyet_toan import CONG_TY_TRA, duyet, duyet_het, gio, qt, quyet_toan, tu_choi  # noqa: F401
from tests.api.test_uc25_cong_no import cn, da_thu  # noqa: F401


def nhap_ho(client, chuyen_id, ly_do="Tài xế mất điện thoại, nộp hóa đơn giấy", anh=(JPG,), **them):
    data = {"loai": "CAU_DUONG", "so_tien": "45000", "ghi_chu": "Phí trạm Trung Lương", **them}
    if ly_do is not None:
        data["ly_do"] = ly_do
    files = [("anh", (f"a{i}.jpg", b, "image/jpeg")) for i, b in enumerate(anh)]
    return client.post(f"/api/chuyen/{chuyen_id}/chi-phi-ho", data=data, files=files or None)


def xac_nhan_ho(client, chuyen_id, ma="DH-0002", loai="LAY", ly_do="Điện thoại tài xế hỏng", anh=(JPG,), **them):
    data = {"ma_don": ma, "loai": loai, **them}
    if ly_do is not None:
        data["ly_do"] = ly_do
    files = [("anh", (f"a{i}.jpg", b, "image/jpeg")) for i, b in enumerate(anh)]
    return client.post(f"/api/chuyen/{chuyen_id}/xac-nhan-ho", data=data, files=files or None)


# ---------- AC1: Quản lý làm việc của Kế toán (TC6-BR100-01) ----------


def test_d7_ac1_quan_ly_quyet_toan(client, db, qt):
    qt["dang_nhap_voi"]("QUAN_LY")
    duyet_het(client, qt)  # khoản do tài xế khai: Quản lý duyệt được
    r = quyet_toan(client, qt["id"], **CONG_TY_TRA, luc_xu_ly=gio(-60))
    assert r.status_code == 200, r.text
    assert r.json()["lai"] == 590000


def test_d7_ac1_quan_ly_ghi_cong_no(client, db, cn, dang_nhap_voi):
    dang_nhap_voi("QUAN_LY")
    r = da_thu(client, [cn["pt"]["d4"]])
    assert r.status_code == 200, r.text
    assert db.scalar(select(PhaiThu.trang_thai_tt).where(PhaiThu.id == cn["pt"]["d4"])) == "DA_THU"


# ---------- AC2: nhập hộ, cấm tự duyệt (TC6-BR100-02) ----------


@pytest.mark.parametrize("nguoi_nhap", ["QUAN_LY", "KE_TOAN"])
def test_d7_ac2_nhap_ho_khong_tu_duyet(client, db, qt, nguoi_nhap):
    nd = qt["dang_nhap_voi"](nguoi_nhap)
    r = nhap_ho(client, qt["id"])
    assert r.status_code == 201, r.text
    cp_id = r.json()["id"]
    cp = db.get(ChiPhi, cp_id)
    assert (cp.nguoi_tao, cp.trang_thai, cp.so_tien_khai) == (nd.id, "CHO_DUYET", 45000)
    nk = db.scalar(select(NhatKyTien).where(NhatKyTien.bang == "chi_phi", NhatKyTien.ban_ghi_id == cp_id))
    assert (nk.hanh_dong, nk.nguoi) == ("TAO", nd.id) and "Tài xế mất điện thoại" in nk.ly_do

    for r in (duyet(client, cp_id, 45000), tu_choi(client, cp_id)):
        assert (r.status_code, r.json()["ma"]) == (403, "BR-100")
    db.expire_all()
    assert db.get(ChiPhi, cp_id).trang_thai == "CHO_DUYET"

    khac = "KE_TOAN" if nguoi_nhap == "QUAN_LY" else "QUAN_LY"
    qt["dang_nhap_voi"](khac)  # người khác duyệt được
    assert duyet(client, cp_id, 45000).status_code == 200
    bang = client.get(f"/api/chuyen/{qt['id']}/quyet-toan").json()
    k = next(k for k in bang["khoan"] if k["id"] == cp_id)
    # Review #139: người duyệt thấy khoản này là nhập hộ, ai nhập, lý do; khoản tài xế tự khai thì không
    assert (k["nguoi_tao"], k["nhap_ho_boi"], k["ly_do_nhap_ho"]) == (
        nd.id,
        nd.ho_ten,
        "Tài xế mất điện thoại, nộp hóa đơn giấy",
    )
    assert all(x["nhap_ho_boi"] is None for x in bang["khoan"] if x["id"] != cp_id)


@pytest.mark.parametrize(
    ("them", "ma"),
    [({"ly_do": None}, "BR-100"), ({"ly_do": "  "}, "BR-100"), ({"anh": ()}, "BR-54")],
    ids=["thieu-ly-do", "ly-do-trang", "thieu-anh"],
)
def test_d7_ac2_nhap_ho_thieu(client, db, qt, them, ma):
    qt["dang_nhap_voi"]("QUAN_LY")
    r = nhap_ho(client, qt["id"], **them)
    assert (r.status_code, r.json()["ma"]) == (422, ma)
    assert db.scalar(select(func.count()).select_from(ChiPhi)) == 3  # chỉ 3 khoản của fixture


@pytest.mark.parametrize("vai_tro", ["DIEU_PHOI", "TAI_XE"])
def test_d7_ac2_nhap_ho_phan_quyen(client, db, qt, vai_tro):
    qt["dang_nhap_voi"](vai_tro)
    assert nhap_ho(client, qt["id"]).status_code == 403


# ---------- AC4: không quét thay, xác nhận hộ ----------


def test_d7_ac4_quan_ly_khong_quet_thay(client, db, gh, dang_nhap_voi):
    dang_nhap_voi("QUAN_LY")
    assert quet(client, "DH-0002", anh=[JPG]).status_code == 403
    assert giao(client).status_code == 403
    assert trang_thai(db, gh["d2"]) == "DA_GHEP"


@pytest.mark.parametrize(
    ("them", "ma"), [({"ly_do": None}, "BR-100"), ({"ly_do": " "}, "BR-100"), ({"anh": ()}, "BR-100")]
)
def test_d7_ac4_xac_nhan_ho_thieu(client, db, gh, dang_nhap_voi, them, ma):
    dang_nhap_voi("QUAN_LY")
    r = xac_nhan_ho(client, gh["c01"].id, **them)
    assert (r.status_code, r.json()["ma"]) == (422, ma)
    assert trang_thai(db, gh["d2"]) == "DA_GHEP"
    assert db.scalar(select(func.count()).select_from(LuotQuet)) == 0


@pytest.mark.parametrize("vai_tro", ["QUAN_LY", "DIEU_PHOI"])
def test_d7_ac4_xac_nhan_ho_lay_va_giao(client, db, gh, dang_nhap_voi, vai_tro):
    nd = dang_nhap_voi(vai_tro)
    r = xac_nhan_ho(client, gh["c01"].id)  # Đ2 đang chờ lấy
    assert r.status_code == 200, r.text
    assert (r.json()["trang_thai"], r.json()["canh_bao"]) == ("DA_LAY", [])
    lq = db.scalar(select(LuotQuet).where(LuotQuet.loai == "LAY"))
    assert (lq.xac_nhan_ho, lq.nguoi_xac_nhan, lq.ly_do_xac_nhan_ho) == (True, nd.id, "Điện thoại tài xế hỏng")
    assert (lq.lat, lq.thieu_gps, lq.tai_xe_id) == (None, False, gh["c01"].tai_xe_id)

    # Giao hộ: cần tên người nhận, chữ ký không bắt buộc; vẫn sinh phải thu (BR-56)
    r = xac_nhan_ho(client, gh["c01"].id, ma="DH-0001", loai="GIAO")
    assert (r.status_code, r.json()["ma"]) == (422, "BR-41")
    r = xac_nhan_ho(client, gh["c01"].id, ma="DH-0001", loai="GIAO", ten_nguoi_nhan="Thủ kho Cần Thơ")
    assert r.status_code == 200, r.text
    assert r.json()["trang_thai"] == "DA_GIAO"
    assert db.scalar(select(func.count()).select_from(PhaiThu).where(PhaiThu.don_hang_id == gh["d1"].id)) == 1

    ct = client.get(f"/api/chuyen/{gh['c01'].id}").json()
    ho = [s for s in ct["dong_thoi_gian"] if s["loai"] == "QUET"]
    assert len(ho) == 2 and all("xác nhận hộ: Điện thoại tài xế hỏng" in s["noi_dung"] for s in ho)
    assert all(s["nguoi"] == nd.ho_ten for s in ho)


def test_d7_ac4_xac_nhan_ho_sai_chuyen_va_quyen(client, db, gh, dang_nhap_voi):
    dang_nhap_voi("QUAN_LY")
    r = xac_nhan_ho(client, gh["c01"].id + 999)
    assert (r.status_code, r.json()["ma"]) == (404, "KHONG_TIM_THAY")
    r = xac_nhan_ho(client, gh["c01"].id, loai="KHONG_LAY")  # chỉ xác nhận lấy / giao
    assert r.status_code == 400
    for vai_tro in ("KE_TOAN", "TAI_XE"):
        dang_nhap_voi(vai_tro)
        assert xac_nhan_ho(client, gh["c01"].id).status_code == 403
    assert trang_thai(db, gh["d2"]) == "DA_GHEP"


# ---------- AC5: chuyến đã quyết toán, lịch sử chỉ thêm ----------


def test_d7_ac5_quan_ly_khong_sua_chuyen_da_quyet_toan(client, db, qt):
    qt["dang_nhap_voi"]("QUAN_LY")
    duyet_het(client, qt)
    assert quyet_toan(client, qt["id"], **CONG_TY_TRA, luc_xu_ly=gio(-60)).status_code == 200
    r = nhap_ho(client, qt["id"])
    assert (r.status_code, r.json()["ma"]) == (409, "BR-29")
    r = duyet(client, qt["k"]["dau"], 500000, ly_do="giảm")
    assert (r.status_code, r.json()["ma"]) == (409, "BR-29")
    r = client.post(f"/api/chuyen/{qt['id']}/tam-ung", json={"so_tien": 1000, "hinh_thuc": "TIEN_MAT"})
    assert r.status_code == 409


def test_d7_ac5_khong_co_api_xoa_lich_su():
    """BR-62: lịch sử trạng thái, nhật ký tiền chỉ thêm. Chỉ có hai đường DELETE: ảnh đại diện và khoản chi chờ
    duyệt của tài xế (đã ghi nhật ký XOA)."""
    xoa = sorted(p for p, ham in app.openapi()["paths"].items() if "delete" in ham)
    assert xoa == ["/api/auth/anh-dai-dien", "/api/toi/chi-phi/{chi_phi_id}"]


def test_d7_ac4_xac_nhan_ho_chi_o_kho_xe_dang_dung(client, db, dc, dang_nhap_voi):
    """Review #139: xác nhận hộ vẫn kiểm điểm dừng của chuyến (BR-38): xe còn ở Long An thì không giao hộ được đơn
    giao ở Cần Thơ (không sinh công nợ); xe tới Cần Thơ thì được."""
    dat(db, dc["d1"], "DA_LAY")  # Đ1 giao ở Cần Thơ
    dung_o(db, dc["cid"], "Long An")
    dang_nhap_voi("QUAN_LY")
    r = xac_nhan_ho(client, dc["cid"], ma="DH-0001", loai="GIAO", ten_nguoi_nhan="Thủ kho Cần Thơ")
    assert (r.status_code, r.json()["ma"]) == (422, "BR-38"), r.text
    assert "Cần Thơ" in r.json()["thong_diep"] and "Long An" in r.json()["thong_diep"]
    assert trang_thai(db, dc["d1"]) == "DA_LAY"
    assert db.scalar(select(func.count()).select_from(PhaiThu)) == 0
    assert db.scalar(select(func.count()).select_from(LuotQuet)) == 0

    dung_o(db, dc["cid"], "Cần Thơ")
    r = xac_nhan_ho(client, dc["cid"], ma="DH-0001", loai="GIAO", ten_nguoi_nhan="Thủ kho Cần Thơ")
    assert (r.status_code, r.json()["trang_thai"]) == (200, "DA_GIAO"), r.text
