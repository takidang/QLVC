# ruff: noqa: F811  (kb là fixture nhập từ test UC-13, dùng làm tham số)
"""Story D2 AC10 (TC6-BR112-01, 03): Điều phối ghi "kho đã nhận hàng lúc …"; chi tiết chuyến cảnh báo đơn chưa ghi,
chốt vẫn được."""

from datetime import datetime, timedelta

import pytest

from app.models import DonHang
from app.thoi_gian import bay_gio
from tests.api.test_uc13_ghep_don import kb, trang_thai  # noqa: F401 (kb là fixture)
from tests.api.test_uc15_chot_chuyen import chot, lap_c01, sua


def ghi(client, don_id, luc: datetime, nguoi="Thủ kho Minh"):
    return client.post(
        f"/api/don/{don_id}/kho-nhan-hang", json={"kho_nhan_hang_luc": luc.isoformat(), "nguoi_nhan_tai_kho": nguoi}
    )


def test_d2_ac10_ghi_kho_nhan_hang(client, dang_nhap_voi, db, kb):
    dang_nhap_voi("DIEU_PHOI")
    truoc = bay_gio() - timedelta(minutes=10)
    r = ghi(client, kb["d4"], truoc)
    assert r.status_code == 200, r.text
    assert (datetime.fromisoformat(r.json()["kho_nhan_hang_luc"]), r.json()["nguoi_nhan_tai_kho"]) == (
        truoc,
        "Thủ kho Minh",
    )
    r = ghi(client, kb["d4"], bay_gio() + timedelta(minutes=5))  # tương lai
    assert (r.status_code, r.json()["ma"]) == (422, "BR-112")
    assert ghi(client, kb["d4"], truoc, nguoi="  ").status_code == 400  # thiếu người nhận
    assert ghi(client, 999999, truoc).status_code == 404


def test_d2_ac10_don_da_lay_khong_ghi(client, dang_nhap_voi, db, kb):
    dang_nhap_voi("DIEU_PHOI")
    sua(db, DonHang, kb["d8"], trang_thai="DA_LAY")
    r = ghi(client, kb["d8"], bay_gio() - timedelta(hours=1))
    assert (r.status_code, r.json()["ma"]) == (409, "BR-112")


@pytest.mark.parametrize(("vai_tro", "ma"), [("QUAN_LY", 200), ("KE_TOAN", 403), ("TAI_XE", 403)])
def test_d2_ac10_phan_quyen(client, dang_nhap_voi, db, kb, vai_tro, ma):
    dang_nhap_voi(vai_tro)
    assert ghi(client, kb["d4"], bay_gio() - timedelta(hours=1)).status_code == ma
    db.expire_all()
    assert (db.get(DonHang, kb["d4"]).nguoi_nhan_tai_kho is not None) is (ma == 200)


def test_d2_ac10_chot_van_duoc_khi_chua_ghi(client, dang_nhap_voi, db, kb):
    # TC6-BR112-01: chuyến có Đ1, Đ4 chưa ghi kho nhận hàng → cảnh báo ở chi tiết, chốt vẫn được
    dang_nhap_voi("DIEU_PHOI")
    c01 = lap_c01(client, kb, "d1", "d4")
    assert sorted(client.get(f"/api/chuyen/{c01}").json()["chua_ghi_kho_nhan"]) == ["DH-0001", "DH-0004"]
    assert ghi(client, kb["d1"], bay_gio() - timedelta(hours=1)).status_code == 200
    assert client.get(f"/api/chuyen/{c01}").json()["chua_ghi_kho_nhan"] == ["DH-0004"]
    r = chot(client, c01)
    assert r.status_code == 200, r.text
    assert r.json()["chua_ghi_kho_nhan"] == ["DH-0004"]
    assert trang_thai(db, kb["d4"]) == "DA_GHEP"
