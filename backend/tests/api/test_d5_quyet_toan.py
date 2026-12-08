# ruff: noqa: F811  (kb, qt là fixture nhập từ test UC-17, UC-24)
"""Story D5-AC8: quyết toán, báo cáo trừ lương phụ xe (BR-51, 106); phụ xe rời giữa đường thì Kế toán nhập tay lương
phụ xe có lý do (BR-107). Dữ liệu C01 của UC-24: lãi khi không phụ xe 590.000."""

from datetime import date

from sqlalchemy import select

from app.models import Chuyen, NhatKyTien, PhuXe, QuyetToan
from app.thoi_gian import GIO_VN, bay_gio
from tests.api.test_uc17_xem_chuyen import kb  # noqa: F401
from tests.api.test_uc24_quyet_toan import CONG_TY_TRA, duyet_het, gio, qt, quyet_toan  # noqa: F401


def co_phu_xe(db, qt, roi: bool = False) -> PhuXe:
    p = PhuXe(ma="PX01", ho_ten="Dũng", sdt="0911000001", cccd="079090000001", ngay_vao_lam=date(2026, 1, 5))
    db.add(p)
    db.flush()
    c = db.get(Chuyen, qt["id"])
    c.phu_xe_id, c.luong_phu_xe_chot = p.id, 300000
    c.phu_xe_roi_luc = bay_gio() if roi else None
    c.khoi_hanh_thuc_te = c.khoi_hanh_thuc_te or c.khoi_hanh_du_kien  # báo cáo xếp tháng theo giờ chạy thật
    db.commit()
    return p


def test_d5_ac8_quyet_toan_tru_luong_phu_xe(client, db, qt):
    co_phu_xe(db, qt)
    duyet_het(client, qt)
    bang = client.get(f"/api/chuyen/{qt['id']}/quyet-toan").json()
    assert (bang["ten_phu_xe"], bang["luong_phu_xe"], bang["can_luong_phu_xe_tay"], bang["lai"]) == (
        "Dũng",
        300000,
        False,
        290000,
    )
    # Lương phụ xe tay gửi khi phụ xe không rời giữa đường: bỏ qua, dùng số đã chốt
    r = quyet_toan(client, qt["id"], **CONG_TY_TRA, luc_xu_ly=gio(-60), luong_phu_xe_tay=1, ly_do_luong_phu_xe_tay="x")
    assert r.status_code == 200, r.text
    assert (r.json()["luong_phu_xe"], r.json()["lai"]) == (300000, 290000)
    q = db.scalar(select(QuyetToan).where(QuyetToan.chuyen_id == qt["id"]))
    assert (q.luong_phu_xe, q.lai, q.ly_do_luong_phu_xe_tay) == (300000, 290000, None)

    # Báo cáo lãi lỗ theo tháng lấy số đã khóa: cột lương phụ xe riêng, lãi đã trừ
    qt["dang_nhap_voi"]("QUAN_LY")
    thang = db.get(Chuyen, qt["id"]).khoi_hanh_thuc_te.astimezone(GIO_VN).strftime("%Y-%m")
    bc = client.get("/api/bao-cao/lai-lo", params={"theo": "thang", "tu": thang, "den": thang})
    assert bc.status_code == 200, bc.text
    assert (bc.json()["du_lieu"][0]["luong_phu_xe"], bc.json()["du_lieu"][0]["lai_chuyen"]) == (300000, 290000)


def test_d5_ac8_phu_xe_roi_giua_duong_nhap_tay(client, db, qt):
    co_phu_xe(db, qt, roi=True)
    duyet_het(client, qt)
    assert client.get(f"/api/chuyen/{qt['id']}/quyet-toan").json()["can_luong_phu_xe_tay"] is True
    for them in ({}, {"luong_phu_xe_tay": 150000}, {"luong_phu_xe_tay": 150000, "ly_do_luong_phu_xe_tay": " "}):
        r = quyet_toan(client, qt["id"], **CONG_TY_TRA, luc_xu_ly=gio(-60), **them)
        assert r.status_code in (400, 422), r.text
        if r.status_code == 422:
            assert r.json()["ma"] == "BR-107"
    r = quyet_toan(
        client,
        qt["id"],
        **CONG_TY_TRA,
        luc_xu_ly=gio(-60),
        luong_phu_xe_tay=150000,
        ly_do_luong_phu_xe_tay="Phụ xe rời ở Long An, trả nửa lương",
    )
    assert r.status_code == 200, r.text
    assert (r.json()["luong_phu_xe"], r.json()["lai"]) == (150000, 440000)
    bang = client.get(f"/api/chuyen/{qt['id']}/quyet-toan").json()
    assert bang["ly_do_luong_phu_xe_tay"] == "Phụ xe rời ở Long An, trả nửa lương"
    assert {"mo_ta": "Lương phụ xe nhập tay khác đã chốt", "so_tien": 150000} in bang["ly_do_lech"]
    nk = db.scalar(select(NhatKyTien).where(NhatKyTien.hanh_dong == "LUONG_PHU_XE_TAY"))
    assert (nk.gia_tri_cu, nk.gia_tri_moi) == ("300000", "150000")
