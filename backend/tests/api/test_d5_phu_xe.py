# ruff: noqa: F811  (kb là fixture nhập từ test UC-13, dùng làm tham số)
"""Story D5 qua API: danh mục phụ xe (AC1), lương phụ xe (AC2), lọc / gán (AC3, AC4), đổi / rời chuyến (AC5), chốt
BR-103, 108 (AC6, AC7). Quy tắc thuần ở tests/unit/test_d5_phu_xe.py; quyết toán ở test_d5_quyet_toan.py.

Hai bộ dữ liệu: `kb` (UC-13, C01 có đơn Đ1, Đ2, Đ4, lãi dự kiến 3.637.000) cho lương, chốt; `d4` (story D4: T01, T01-V
270′ không đơn, chèn chuyến thẳng vào CSDL) cho lọc theo vị trí, lịch, đợt làm việc."""

from datetime import date

import pytest
from sqlalchemy import select

from app.models import Chuyen, LichSuTrangThai, Nut, PhuXe, Tuyen
from tests.api.test_d4_gio_lai_bo_loc import dung_kb, ngay
from tests.api.test_uc13_ghep_don import ghep, kb, lap  # noqa: F401 (kb là fixture)
from tests.api.test_uc15_chot_chuyen import chot, chuyen, gan_phu_xe, lap_c01, sua


def ma(ds: list[dict]) -> list[str]:
    return [v["ma"] for v in ds]


@pytest.fixture
def d4(db):
    ds = dung_kb(db)
    nut = {n.ten: n.id for n in db.scalars(select(Nut))}

    def phu_xe(so, ten, kho):
        p = PhuXe(
            ma=f"PX0{so}", ho_ten=ten, sdt=f"091100000{so}", cccd=f"07909000000{so}", ngay_vao_lam=date(2026, 1, 5)
        )
        p.kho_goc_id = nut[kho]
        db.add(p)
        db.flush()
        return p

    ds |= {"dung": phu_xe(1, "Dũng", "TP.HCM"), "loc": phu_xe(2, "Lộc", "Cần Thơ"), "nut": nut}
    db.commit()
    return ds


def ds_phu_xe(client, chuyen_id) -> dict[str, dict]:
    r = client.get(f"/api/chuyen/{chuyen_id}/phu-xe-kha-dung")
    assert r.status_code == 200, r.text
    return {p["ho_ten"]: p for p in r.json()}


def co_phu_xe(db, c: Chuyen, px: PhuXe) -> Chuyen:
    c.phu_xe_id = px.id
    db.commit()
    return c


# ---------- AC1 – danh mục (UC-43, BR-104) ----------

MOI = {
    "ma": "px09",
    "ho_ten": "Trần Văn Tư",
    "sdt": "0911 000 009",
    "cccd": "079090000009",
    "ngay_vao_lam": "2026-03-01",
}


@pytest.mark.parametrize("vai_tro", ["QUAN_LY", "DIEU_PHOI"])
def test_d5_ac1_them_sua_ngung(client, dang_nhap_voi, d4, vai_tro):
    dang_nhap_voi(vai_tro)
    r = client.post("/api/phu-xe", json=MOI | {"kho_goc_id": d4["nut"]["Cần Thơ"]})
    assert r.status_code == 201, r.text
    p = r.json()
    assert (p["ma"], p["sdt"], p["trang_thai"], p["kho_goc_id"]) == (
        "PX09",
        "0911000009",
        "HOAT_DONG",
        d4["nut"]["Cần Thơ"],
    )
    assert client.patch(f"/api/phu-xe/{p['id']}", json={"ho_ten": "Trần Văn Tứ"}).json()["ho_ten"] == "Trần Văn Tứ"
    assert client.patch(f"/api/phu-xe/{p['id']}", json={"trang_thai": "NGUNG"}).json()["trang_thai"] == "NGUNG"
    assert client.delete(f"/api/phu-xe/{p['id']}").status_code == 405  # không xóa, chỉ ngừng
    tim = client.get("/api/phu-xe", params={"tim": "0911 000"}).json()
    assert tim["tong"] == 3


def test_d5_ac1_trung_sdt_cccd_ma(client, dang_nhap_voi, d4):
    """TC6-BR104-01 (vế 1): phụ xe mới trùng SĐT Dũng → 409."""
    dang_nhap_voi("DIEU_PHOI")
    r = client.post("/api/phu-xe", json=MOI | {"sdt": "0911000001"})
    assert (r.status_code, r.json()["ma"]) == (409, "SDT_TRUNG")
    assert client.post("/api/phu-xe", json=MOI | {"cccd": "079090000001"}).json()["ma"] == "CCCD_TRUNG"
    assert client.post("/api/phu-xe", json=MOI | {"ma": "PX01"}).json()["ma"] == "MA_TRUNG"
    assert client.post("/api/phu-xe", json=MOI | {"cccd": "12345"}).status_code == 400
    assert client.post("/api/phu-xe", json=MOI | {"so_gplx": "79A123456"}).status_code == 400  # không có bằng lái


def test_d5_ac1_ngung_khi_con_chuyen(client, dang_nhap_voi, db, d4):
    """TC6-BR104-01 (vế 2): ngừng Dũng khi còn chuyến chưa xong → 422; chuyến xong rồi thì ngừng được."""
    c = co_phu_xe(db, d4["chuyen"](d4["binh"], d4["t01"], ngay(6), x=d4["x1"], trang_thai="DA_CHOT"), d4["dung"])
    dang_nhap_voi("QUAN_LY")
    r = client.patch(f"/api/phu-xe/{d4['dung'].id}", json={"trang_thai": "NGUNG"})
    assert (r.status_code, r.json()["ma"]) == (422, "BR-104")
    sua(db, Chuyen, c.id, trang_thai="HOAN_THANH")
    assert client.patch(f"/api/phu-xe/{d4['dung'].id}", json={"trang_thai": "NGUNG"}).status_code == 200


@pytest.mark.parametrize("vai_tro", ["TAI_XE", "KE_TOAN"])
def test_d5_ac1_phan_quyen(client, dang_nhap_voi, d4, vai_tro):
    dang_nhap_voi(vai_tro)
    assert client.get("/api/phu-xe").status_code == 403
    assert client.post("/api/phu-xe", json=MOI).status_code == 403
    assert client.post(f"/api/phu-xe/{d4['dung'].id}/nghi").status_code == 403


# ---------- AC2 – lương phụ xe (BR-52, 106) ----------


def test_d5_ac2_chi_quan_ly_nhap_luong(client, dang_nhap_voi, kb):
    dang_nhap_voi("DIEU_PHOI")
    r = client.patch(f"/api/tuyen/{kb['t01']}", json={"dm_luong_phu_xe": 300000})
    assert (r.status_code, r.json()["ma"]) == (403, "KHONG_DU_QUYEN")
    assert client.patch(f"/api/tuyen/{kb['t01']}", json={"ten": "TP.HCM – Cần Thơ (sửa)"}).status_code == 200
    dang_nhap_voi("QUAN_LY")
    r = client.patch(f"/api/tuyen/{kb['t01']}", json={"dm_luong_phu_xe": 300000})
    assert (r.status_code, r.json()["dm_luong_phu_xe"]) == (200, 300000)


def test_d5_ac2_lai_du_kien_tru_luong_phu_xe(client, dang_nhap_voi, db, kb):
    """TC6-BR52-01: C01 có phụ xe 300.000 → 3.337.000; chốt chép lương vào chuyến, đổi tuyến sau không ảnh hưởng.
    TC6-BR106-01: không phụ xe → 3.637.000."""
    sua(db, Tuyen, kb["t01"], dm_luong_phu_xe=300000)
    dang_nhap_voi("DIEU_PHOI")
    c01 = lap_c01(client, kb, "d1", "d2", "d4")
    ct = client.get(f"/api/chuyen/{c01}").json()
    assert (ct["lai_du_kien"], ct["luong_phu_xe"], ct["ten_phu_xe"]) == (3337000, 300000, "Dũng")
    assert gan_phu_xe(client, c01, None).json()["lai_du_kien"] == 3637000  # chuyến đang lập: bỏ được
    assert gan_phu_xe(client, c01, kb["px_dung"]).status_code == 200
    r = chot(client, c01)
    assert (r.status_code, r.json()["lai_du_kien"]) == (200, 3337000), r.text
    assert chuyen(db, c01).luong_phu_xe_chot == 300000
    sua(db, Tuyen, kb["t01"], dm_luong_phu_xe=500000)
    assert client.get(f"/api/chuyen/{c01}").json()["lai_du_kien"] == 3337000


# ---------- AC3 – lọc phụ xe (BR-17, 75, 84, 105) ----------


def test_d5_ac3_khong_o_kho_dau(client, dang_nhap_voi, d4):
    """TC6-BR105-01 (vế 1): Dũng ở TP.HCM, chuyến T01-V từ Cần Thơ → BR-75; Lộc ở Cần Thơ được chọn."""
    c = d4["chuyen"](d4["an"], d4["t01v"], ngay(8))
    dang_nhap_voi("DIEU_PHOI")
    ds = ds_phu_xe(client, c.id)
    assert (ds["Dũng"]["kha_dung"], ma(ds["Dũng"]["ly_do"]), ds["Dũng"]["vi_tri"]) == (False, ["BR-75"], "kho TP.HCM")
    assert (ds["Lộc"]["kha_dung"], ds["Lộc"]["ly_do"]) == (True, [])
    assert list(ds) == ["Lộc", "Dũng"]  # khả dụng đứng trước
    r = gan_phu_xe(client, c.id, d4["dung"].id)
    assert (r.status_code, r.json()["ma"], ma(r.json()["chi_tiet"])) == (422, "BR-75", ["BR-75"])
    assert gan_phu_xe(client, c.id, d4["loc"].id).json()["ten_phu_xe"] == "Lộc"


@pytest.mark.parametrize(("gio", "phut", "duoc"), [(12, 29, False), (12, 30, True)])
def test_d5_ac3_chua_du_2_gio_va_goi_y(client, dang_nhap_voi, db, d4, gio, phut, duoc):
    """TC6-BR105-01 (vế 2): Dũng xong C01 ở Cần Thơ 10:30, người chạy tiếp từ 12:30 (CFG-05 120′). T01-V 12:29 →
    BR-17; 12:30 được và là người cũ được gợi ý (BR-105)."""
    co_phu_xe(db, d4["chuyen"](d4["binh"], d4["t01"], ngay(6), x=d4["x1"], trang_thai="DA_CHOT"), d4["dung"])
    c = d4["chuyen"](d4["an"], d4["t01v"], ngay(gio, phut))
    dang_nhap_voi("DIEU_PHOI")
    dung = ds_phu_xe(client, c.id)["Dũng"]
    assert (dung["kha_dung"], dung["goi_y"]) == (duoc, duoc)
    if not duoc:
        assert ma(dung["ly_do"]) == ["BR-17"]
    else:
        assert list(ds_phu_xe(client, c.id)) == ["Dũng", "Lộc"]  # ★ người cũ trước


def test_d5_ac3_dot_qua_14_gio(client, dang_nhap_voi, db, d4):
    """BR-84 áp cho phụ xe như tài xế: C01 06:00, T01-V 12:30 rồi T01 04:59 hôm sau → đợt quá 14 giờ."""
    for t, kh, x in ((d4["t01"], ngay(6), d4["x1"]), (d4["t01v"], ngay(12, 30), d4["x2"])):
        co_phu_xe(db, d4["chuyen"](d4["binh"], t, kh, x=x, trang_thai="DA_CHOT"), d4["dung"])
    c = d4["chuyen"](d4["phuc"], d4["t01"], ngay(4, 59, 1), x=d4["x4"])
    dang_nhap_voi("DIEU_PHOI")
    assert "BR-84" in ma(ds_phu_xe(client, c.id)["Dũng"]["ly_do"])


def test_d5_ac3_ngung_khong_hien_va_khong_gan(client, dang_nhap_voi, db, d4):
    sua(db, PhuXe, d4["loc"].id, trang_thai="NGUNG")
    c = d4["chuyen"](d4["an"], d4["t01v"], ngay(8))
    dang_nhap_voi("DIEU_PHOI")
    assert "Lộc" not in ds_phu_xe(client, c.id)
    r = gan_phu_xe(client, c.id, d4["loc"].id)
    assert (r.status_code, r.json()["ma"]) == (422, "BR-104")


# ---------- AC4 – nghỉ / sẵn sàng hộ (BR-105) ----------


def test_d5_ac4_nghi_san_sang_ho(client, dang_nhap_voi, db, d4, monkeypatch):
    import app.modules.danh_muc.phu_xe.service as sv

    monkeypatch.setattr(sv, "bay_gio", lambda: ngay(7))
    c = d4["chuyen"](d4["an"], d4["t01v"], ngay(8))
    dp = dang_nhap_voi("DIEU_PHOI")
    r = client.post(f"/api/phu-xe/{d4['loc'].id}/nghi")
    assert (r.status_code, r.json()["nghi_tu"] is not None) == (200, True)
    loc = ds_phu_xe(client, c.id)["Lộc"]
    assert (loc["kha_dung"], ma(loc["ly_do"])) == (False, ["BR-105"])
    assert "BR-105" in gan_phu_xe(client, c.id, d4["loc"].id).json()["ma"]
    assert client.post(f"/api/phu-xe/{d4['loc'].id}/san-sang").status_code == 200
    assert ds_phu_xe(client, c.id)["Lộc"]["kha_dung"] is True
    ls = db.scalars(select(LichSuTrangThai).where(LichSuTrangThai.doi_tuong == "PHU_XE")).all()
    assert [(x.sang, x.nguoi) for x in ls] == [("NGHI", dp.id), ("SAN_SANG", dp.id)]


# ---------- AC5 – đổi / bỏ / rời chuyến (BR-107) ----------


def test_d5_ac5_khong_gan_khi_dang_chay(client, dang_nhap_voi, db, d4):
    """TC6-BR107-01: C01 đang chạy, gán thêm Lộc → 422."""
    c = co_phu_xe(db, d4["chuyen"](d4["binh"], d4["t01"], ngay(6), x=d4["x1"], trang_thai="DANG_CHAY"), d4["dung"])
    dang_nhap_voi("DIEU_PHOI")
    for px in (d4["loc"].id, None):
        r = gan_phu_xe(client, c.id, px)
        assert (r.status_code, r.json()["ma"]) == (422, "BR-107")


def test_d5_ac5_doi_bo_khi_da_chot(client, dang_nhap_voi, db, kb):
    """Chuyến đã chốt trên mốc: đổi người được (giữ lương đã chốt dù tuyến đổi lương), bỏ thì 422 BR-103.
    Chuyến gần bỏ được."""
    sua(db, Tuyen, kb["t01"], dm_luong_phu_xe=300000)
    dang_nhap_voi("DIEU_PHOI")
    c01 = lap_c01(client, kb, "d1", "d4")
    assert chot(client, c01).status_code == 200
    r = gan_phu_xe(client, c01, None)
    assert (r.status_code, r.json()["ma"]) == (422, "BR-103")
    px2 = PhuXe(ma="PX03", ho_ten="Tâm", sdt="0911000003", cccd="079090000003", ngay_vao_lam=date(2026, 1, 5))
    px2.kho_goc_id = db.scalar(select(Nut.id).where(Nut.ten == "TP.HCM"))
    db.add(px2)
    db.commit()
    sua(db, Tuyen, kb["t01"], dm_luong_phu_xe=350000)  # review #137: sửa lương tuyến sau chốt không đổi số đã chốt
    r = gan_phu_xe(client, c01, px2.id)
    assert (r.status_code, r.json()["ten_phu_xe"], chuyen(db, c01).luong_phu_xe_chot) == (200, "Tâm", 300000)

    c_gan = lap(client, kb, gio=7, xe="x4", tai_xe="dung")  # chuyến gần: chỉ Đ8 TP.HCM → Tiền Giang (120′)
    assert ghep(client, c_gan, kb["d8"]).status_code == 200
    assert gan_phu_xe(client, c_gan, kb["px_dung"]).status_code == 200  # Dũng rảnh sau khi C01 đổi sang Tâm
    assert chot(client, c_gan, xac_nhan_lai_am=True).status_code == 200
    r = gan_phu_xe(client, c_gan, None)  # chuyến gần đã chốt: bỏ phụ xe được (BR-107), lương phụ xe về 0
    assert (r.status_code, r.json()["luong_phu_xe"], chuyen(db, c_gan).luong_phu_xe_chot) == (200, 0, None)


def test_d5_ac5_phu_xe_roi_giua_duong(client, dang_nhap_voi, db, d4, monkeypatch):
    import app.modules.chuyen.phu_xe as mod

    monkeypatch.setattr(mod, "bay_gio", lambda: ngay(8))
    c = co_phu_xe(db, d4["chuyen"](d4["binh"], d4["t01"], ngay(6), x=d4["x1"], trang_thai="DANG_CHAY"), d4["dung"])
    dp = dang_nhap_voi("DIEU_PHOI")
    ct = d4["nut"]["Cần Thơ"]
    assert client.post(f"/api/chuyen/{c.id}/phu-xe/roi", json={"nut_id": ct, "ly_do": " "}).status_code == 400
    ngoai = Nut(ten="Bình Dương", tinh="Bình Dương", loai="TINH")  # review #137: kho ngoài lộ trình T01
    db.add(ngoai)
    db.commit()
    r = client.post(f"/api/chuyen/{c.id}/phu-xe/roi", json={"nut_id": ngoai.id, "ly_do": "Đau lưng"})
    assert (r.status_code, r.json()["ma"]) == (422, "BR-107")
    r = client.post(f"/api/chuyen/{c.id}/phu-xe/roi", json={"nut_id": ct, "ly_do": "Đau lưng, xin về"})
    assert r.status_code == 200, r.text
    assert (r.json()["ten_phu_xe"], r.json()["phu_xe_roi_luc"] is not None) == ("Dũng", True)
    db.expire_all()
    assert db.get(PhuXe, d4["dung"].id).nghi_tu == ngay(8)
    v = client.get(
        "/api/vi-tri", params={"doi_tuong": "PHU_XE", "doi_tuong_id": d4["dung"].id, "luc": ngay(9).isoformat()}
    )
    assert (v.json()["loai"], v.json()["nut_id"]) == ("KHO", ct)
    ls = db.scalar(select(LichSuTrangThai).where(LichSuTrangThai.doi_tuong == "PHU_XE"))
    assert (ls.sang, ls.nguoi, "Đau lưng" in ls.ly_do) == ("NGHI", dp.id, True)
    r = client.post(f"/api/chuyen/{c.id}/phu-xe/roi", json={"nut_id": ct, "ly_do": "lần hai"})
    assert (r.status_code, r.json()["ma"]) == (422, "BR-107")


# ---------- AC6, AC7 – chốt (BR-103, 108) ----------


def test_d5_ac6_chot_tren_moc_can_phu_xe(client, dang_nhap_voi, kb):
    """C01 (4 giờ 30) không phụ xe → 422 BR-103; chi tiết đã nhắc trước khi chốt."""
    dang_nhap_voi("DIEU_PHOI")
    c01 = lap(client, kb)
    assert ghep(client, c01, kb["d1"]).status_code == 200
    assert ma(client.get(f"/api/chuyen/{c01}").json()["nhac_phu_xe"]) == ["BR-103"]
    r = chot(client, c01)
    assert (r.status_code, ma(r.json()["chi_tiet"])) == (422, ["BR-103"])


def test_d5_ac6_chuyen_gan_chot_duoc_ghi_ai_chot(client, dang_nhap_voi, db, kb):
    """TC6-BR103-02: T01 kết thúc ở Tiền Giang (2 giờ), không phụ xe → chốt được, có nhắc, lịch sử ghi ai chốt.
    Một đơn: không gợi ý BR-108."""
    dp = dang_nhap_voi("DIEU_PHOI")
    c = lap(client, kb)
    assert ghep(client, c, kb["d4"]).status_code == 200
    r = chot(client, c, xac_nhan_lai_am=True)
    assert r.status_code == 200, r.text
    assert ma(r.json()["nhac_phu_xe"]) == ["BR-103"]
    ls = db.scalars(select(LichSuTrangThai).where(LichSuTrangThai.doi_tuong_id == c, LichSuTrangThai.sang == "DA_CHOT"))
    assert [(x.nguoi, x.ly_do) for x in ls] == [(dp.id, "Chốt chuyến gần không có phụ xe")]


def test_d5_ac6_chot_kiem_lai_phu_xe(client, dang_nhap_voi, db, kb, monkeypatch):
    """Phụ xe gán rồi bị bấm nghỉ trước khi chốt: chốt kiểm lại → 422 BR-105 (BR-23)."""
    import app.modules.danh_muc.phu_xe.service as sv
    from tests.api.test_uc13_ghep_don import luc

    monkeypatch.setattr(sv, "bay_gio", lambda: luc(5))
    dang_nhap_voi("DIEU_PHOI")
    c01 = lap_c01(client, kb, "d1")
    assert client.post(f"/api/phu-xe/{kb['px_dung']}/nghi").status_code == 200
    r = chot(client, c01)
    assert (r.status_code, ma(r.json()["chi_tiet"])) == (422, ["BR-105"])


def test_d5_ac9_tai_xe_thay_ten_phu_xe(client, dang_nhap_voi, db, d4):
    """Màn tài xế hiện phụ xe đi cùng; phụ xe rời giữa đường thì không hiện."""
    from tests.api.test_uc17_xem_chuyen import dang_nhap_tai_xe

    c = co_phu_xe(db, d4["chuyen"](d4["binh"], d4["t01"], ngay(6), x=d4["x1"], trang_thai="DA_CHOT"), d4["dung"])
    dang_nhap_tai_xe(client, "binh")
    r = client.get(f"/api/toi/chuyen/{c.id}")
    assert (r.status_code, r.json()["ten_phu_xe"], r.json()["sdt_phu_xe"]) == (200, "Dũng", "0911000001"), r.text
    sua(db, Chuyen, c.id, phu_xe_roi_luc=ngay(8))
    assert client.get(f"/api/toi/chuyen/{c.id}").json()["ten_phu_xe"] is None


def test_d5_ac6_ac7_phan_quyen(client, dang_nhap_voi, d4):
    c = d4["chuyen"](d4["an"], d4["t01v"], ngay(8))
    for vai_tro in ("TAI_XE", "KE_TOAN"):
        dang_nhap_voi(vai_tro)
        assert client.get(f"/api/chuyen/{c.id}/phu-xe-kha-dung").status_code == 403
        assert gan_phu_xe(client, c.id, d4["loc"].id).status_code == 403
        assert client.post(f"/api/chuyen/{c.id}/phu-xe/roi", json={"nut_id": 1, "ly_do": "x"}).status_code == 403
