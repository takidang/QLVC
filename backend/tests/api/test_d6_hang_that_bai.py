# ruff: noqa: F811  (kb, ch, gh, qt là fixture nhập từ test UC-17, 19, 20, 24)
"""Story D6: hàng thất bại dỡ tại kho (BR-88), lý do phía VAN_CHUYEN (BR-42), đếm lần giao không được (BR-37),
kho nhận lại (BR-89), giao lại (BR-36, 69), trả hàng bằng chuyến đúng chiều (BR-40, 90), xe trống khi kết thúc (BR-28),
doanh thu chỉ đơn giao được và doanh thu ghi sau (BR-50, 55, 113). Ca xử lý sau chuyến (BR-37, 89, 69, 90) dùng
fixture UC-22 ở `test_d6_xu_ly_that_bai.py`.

Số liệu: C01 của UC-24 (Đ2 1.440.000 + Đ4 800.000 giao, Đ1 2.997.000 bị từ chối; lãi khóa 590.000) thay cho K13
(doanh thu 3.140.000, lãi 1.190.000): cùng quy tắc, khác dữ liệu đơn."""

from datetime import timedelta

import pytest
from sqlalchemy import func, select

from app.models import (
    Chuyen,
    DoanhThuGhiSau,
    DonHang,
    Ghep,
    LuotQuet,
    LyDo,
    Nut,
    PhaiThu,
    QuyetToan,
    Tep,
    Tuyen,
    TuyenNut,
)
from app.modules.don import that_bai
from app.modules.tien.quyet_toan.service import _tinh
from app.thoi_gian import GIO_VN
from tests.api.test_uc17_xem_chuyen import kb  # noqa: F401
from tests.api.test_uc19_quet_lay import JPG, LY_DO_GIAO, PNG, ch, dang_nhap, trang_thai  # noqa: F401
from tests.api.test_uc20_quet_giao import bao_giao_khong_duoc, gh, giao  # noqa: F401
from tests.api.test_uc22_xu_ly_don_that_bai import ghep_lai, huy, tra_hang
from tests.api.test_uc24_quyet_toan import CONG_TY_TRA, duyet_het, gio, qt, quyet_toan  # noqa: F401

HANG_HU = 11  # "Hàng hư hỏng", phía VAN_CHUYEN từ D6 (id theo migration)
THIEU_KIEN = 16  # "Thiếu kiện so với phiếu", VAN_CHUYEN (migration d6)
XE_HONG = 12  # "Xe hỏng / sự cố trên đường", GIAO, SU_CO_XE


def don(db, id_) -> DonHang:
    db.expire_all()
    return db.get(DonHang, id_)


def nut(db, ten) -> int:
    return db.scalar(select(Nut.id).where(Nut.ten == ten))


def kho_nhan_lai(client, don_id, anh=(JPG,), ky=PNG, ten="Thủ kho Cần Thơ"):
    files = [("anh", (f"a{i}.jpg", b, "image/jpeg")) for i, b in enumerate(anh)]
    if ky is not None:
        files.append(("chu_ky", ("k.png", ky, "image/png")))
    data = {} if ten is None else {"ten_nguoi_nhan": ten}
    return client.post(f"/api/don/{don_id}/kho-nhan-lai", data=data, files=files or None)


def van_tu_choi(client, don_id, ly_do="Kho vẫn thấy thùng móp"):
    return client.post(f"/api/don/{don_id}/kho-van-tu-choi", json={"ly_do": ly_do})


# ---------- AC1, AC2: báo giao không được, dỡ tại kho (BR-42, 88) ----------


@pytest.mark.parametrize("ly_do_id", [HANG_HU, THIEU_KIEN])
def test_d6_ac1_ly_do_phia_van_chuyen(client, db, gh, ly_do_id):
    r = bao_giao_khong_duoc(client, ly_do_id=ly_do_id)  # TC6-BR42-01
    assert r.status_code == 200, r.text
    assert r.json()["trang_thai"] == "THAT_BAI"
    lq = db.scalar(select(LuotQuet).where(LuotQuet.loai == "GIAO_THAT_BAI"))
    assert db.get(LyDo, lq.ly_do_id).phia == "VAN_CHUYEN"


@pytest.mark.parametrize(("anh", "ly_do_id"), [((), HANG_HU), ((JPG,), None)], ids=["thieu-anh", "thieu-ly-do"])
def test_d6_ac1_thieu_ly_do_hoac_anh(client, db, gh, anh, ly_do_id):
    r = bao_giao_khong_duoc(client, anh=anh, ly_do_id=ly_do_id)
    assert (r.status_code, r.json()["ma"]) == (422, "BR-42")
    assert trang_thai(db, gh["d1"]) == "DA_LAY"


@pytest.mark.parametrize(
    "thieu",
    [{"tinh_trang_hang": None}, {"tinh_trang_hang": "  "}, {"ky": None}, {"ten_nguoi_ky_giu": None}],
    ids=["thieu-tinh-trang", "tinh-trang-trang", "thieu-chu-ky", "thieu-ten-nguoi-ky"],
)
def test_d6_ac2_thieu_ky_giu(client, db, gh, thieu):
    r = bao_giao_khong_duoc(client, **thieu)  # TC6-BR88-01 (✖)
    assert (r.status_code, r.json()["ma"]) == (422, "BR-88")
    assert trang_thai(db, gh["d1"]) == "DA_LAY"
    assert db.scalar(select(func.count()).select_from(LuotQuet)) == 0


def test_d6_ac2_chu_ky_kho_phai_png(client, db, gh):
    r = bao_giao_khong_duoc(client, ky=JPG)
    assert (r.status_code, r.json()["ma"]) == (400, "ANH_SAI_LOAI")


def test_d6_ac2_do_tai_kho_tru_tai(client, db, gh):
    r = bao_giao_khong_duoc(client, ly_do_id=HANG_HU)  # TC6-BR88-01 (✔)
    assert r.status_code == 200, r.text
    d = don(db, gh["d1"].id)
    assert (d.trang_thai, d.nut_giu_id, d.xe_giu_id) == ("THAT_BAI", nut(db, "Cần Thơ"), None)
    g = db.scalar(select(Ghep).where(Ghep.don_hang_id == d.id))
    assert (g.ket_qua, g.hieu_luc) == ("THAT_BAI", False)  # hàng rời xe ngay: trừ tải, chuyến sau không còn đơn
    lq = db.scalar(select(LuotQuet).where(LuotQuet.loai == "GIAO_THAT_BAI"))
    assert db.scalars(select(Tep.loai).where(Tep.luot_quet_id == lq.id).order_by(Tep.id)).all() == ["ANH", "CHU_KY"]
    # Đơn còn trên xe của C01 chỉ còn Đ2, Đ4
    con = db.scalars(select(Ghep.don_hang_id).where(Ghep.chuyen_id == gh["c01"].id, Ghep.hieu_luc)).all()
    assert d.id not in con and len(con) == 2
    # Quét lặp sau khi đã dỡ: trả kết quả cũ, không ghi gì (BR-45)
    lai = bao_giao_khong_duoc(client, ly_do_id=HANG_HU)
    assert (lai.status_code, lai.json()["lap_lai"]) == (200, True)


# ---------- AC3: xe phải trống khi kết thúc (BR-28) ----------


def test_d6_ac3_ket_thuc_con_don_da_lay(client, db, gh):
    r = client.post(
        f"/api/toi/chuyen/{gh['c01'].id}/ket-thuc",
        data={"km_ket_thuc": 50100},
        files={"anh_dong_ho": ("km.jpg", JPG, "image/jpeg")},
    )  # TC6-BR28-01: Đ1, Đ4 còn DA_LAY
    assert (r.status_code, r.json()["ma"]) == (422, "BR-28")
    assert "DH-0001" in r.json()["thong_diep"]
    assert db.get(Chuyen, gh["c01"].id).trang_thai == "DANG_CHAY"


# ---------- AC6: giao lại (BR-36, 69) ----------


def test_d6_ac6_giao_lai_ngay_khi_chuyen_con_chay(client, db, gh, dang_nhap_voi):
    assert bao_giao_khong_duoc(client).status_code == 200
    dang_nhap_voi("DIEU_PHOI")
    assert gh["c01"].trang_thai == "DANG_CHAY"
    r = ghep_lai(client, gh["d1"].id)  # TC6-BR36-01: không chờ chuyến kết thúc
    assert r.status_code == 200, r.text
    d = don(db, gh["d1"].id)
    assert (d.trang_thai, d.nut_giu_id, d.cuoc_tinh) == ("CHO_GHEP", nut(db, "Cần Thơ"), gh["d1"].cuoc_tinh)


def test_d6_lich_trinh_chuyen_cu_giu_nguyen(client, db, gh, dang_nhap_voi):
    """Review #138: giao không được (đơn có kho giữ) rồi trả hàng (đơn đổi chiều) không viết lại lịch trình C01."""
    tuyen_ve(db)
    url = f"/api/chuyen/{gh['c01'].id}"

    def viec_d1():
        return sorted((p["viec"], p["nut"]) for p in client.get(url).json()["lich_trinh"] if p["ma_don"] == "DH-0001")

    dang_nhap_voi("DIEU_PHOI")
    truoc = viec_d1()
    assert truoc == [("GIAO", "Cần Thơ"), ("LAY", "TP.HCM")]
    lai_truoc = client.get(url).json()["lai_du_kien"]
    dang_nhap(client)
    assert bao_giao_khong_duoc(client).status_code == 200
    dang_nhap_voi("DIEU_PHOI")
    assert viec_d1() == truoc  # không thêm "Nhận ở Cần Thơ"
    lq = db.scalar(select(LuotQuet).where(LuotQuet.loai == "GIAO_THAT_BAI"))
    db.add(LuotQuet(ghep_id=lq.ghep_id, tai_xe_id=lq.tai_xe_id, loai="LAY"))  # gh đặt DA_LAY thẳng, không quét lấy
    db.commit()
    assert tra_hang(client, gh["d1"].id).status_code == 200
    assert viec_d1() == truoc  # không thành "Giao ở TP.HCM"
    ct = client.get(url).json()
    assert ct["lai_du_kien"] == lai_truoc  # chuyến đi vẫn tính cước Đ1 (chỉ lần chở về mới 0)
    d1 = next(d for d in ct["don"] if d["ma_don"] == "DH-0001")
    assert (d1["ten_kho_lay"], d1["ten_kho_giao"], d1["trang_thai"], d1["chieu_tra"]) == (
        "TP.HCM",
        "Cần Thơ",
        "THAT_BAI",
        False,
    )  # khối "Đơn trên xe": giao không được ở chuyến này, không phải "Trả hàng"
    dang_nhap(client)  # màn tài xế: điểm của Đ1 theo kết quả ở chuyến này
    lt = client.get(f"/api/toi/chuyen/{gh['c01'].id}").json()["lich_trinh"]
    assert {p["trang_thai_don"] for p in lt if p["ma_don"] == "DH-0001"} == {"THAT_BAI"}
    # Kiểm thử 08/12 mục 8: hạn hiện tại của Đ1 là hạn đơn trả (1 năm), không phải hạn của chuyến đi này: không hiện
    assert {p["han_giao"] for p in lt if p["ma_don"] == "DH-0001"} == {None}


# ---------- AC7: trả hàng đổi chiều (BR-40, 90) ----------


def test_d6_ac7_hang_con_tren_xe(client, db, gh, dang_nhap_voi):
    dang_nhap_voi("DIEU_PHOI")
    r = tra_hang(client, gh["d1"].id)  # TC6-BR90-03: Đ1 DA_LAY, khách đòi trả
    assert (r.status_code, r.json()["ma"]) == (422, "BR-90")
    assert trang_thai(db, gh["d1"]) == "DA_LAY"


def tuyen_ve(db):
    """T01-V Cần Thơ → TP.HCM (kb của UC-17 chỉ có chiều đi)."""
    t = Tuyen(ma="T01-V", ten="Cần Thơ – TP.HCM", dm_dau=1, dm_cau_duong=1, dm_boc_xep=1, dm_luong_tai_xe=600000)
    db.add(t)
    db.flush()
    for i, (ten, phut) in enumerate((("Cần Thơ", 0), ("TP.HCM", 270)), 1):
        db.add(TuyenNut(tuyen_id=t.id, thu_tu=i, nut_id=nut(db, ten), phut_tu_diem_dau=phut, km_tu_diem_dau=phut))
    db.commit()


def test_d6_ac7_tra_hang_doi_chieu_giao_ve_kho_gui(client, db, gh, dang_nhap_voi):
    tuyen_ve(db)
    assert bao_giao_khong_duoc(client).status_code == 200  # kho Cần Thơ từ chối, dỡ tại kho
    lq = db.scalar(select(LuotQuet).where(LuotQuet.loai == "GIAO_THAT_BAI"))
    db.add(LuotQuet(ghep_id=lq.ghep_id, tai_xe_id=lq.tai_xe_id, loai="LAY"))  # gh đặt DA_LAY thẳng, không quét lấy
    db.commit()
    dang_nhap_voi("DIEU_PHOI")
    r = tra_hang(client, gh["d1"].id)  # TC6-BR90-01
    assert r.status_code == 200, r.text
    j = r.json()
    assert (j["trang_thai"], j["chieu_tra"], j["cuoc_tinh"]) == ("CHO_GHEP", True, gh["d1"].cuoc_tinh)
    assert (j["nut_giu_id"], j["nut_giao_id"], j["nut_giao_goc_id"]) == (
        nut(db, "Cần Thơ"),
        nut(db, "TP.HCM"),
        nut(db, "Cần Thơ"),
    )
    assert huy(client, gh["d1"].id).json()["ma"] == "BR-90"  # đơn trả không hủy được

    # Chuyến về lấy hàng ở kho Cần Thơ rồi quét giao ở kho TP.HCM (TC6-BR40-01); dùng lại C01 đang chạy cho gọn
    db.expire_all()  # session còn giữ DA_LAY cũ của fixture: gán lại sẽ không ghi
    db.add(Ghep(chuyen_id=gh["c01"].id, don_hang_id=gh["d1"].id))
    db.get(DonHang, gh["d1"].id).trang_thai = "DA_LAY"
    db.commit()
    dang_nhap(client)
    r = bao_giao_khong_duoc(client)  # review #142: đơn trả về tới kho gửi, ghi thất bại thì không còn lối ra
    assert (r.status_code, r.json()["ma"]) == (422, "BR-90"), r.text
    r = giao(client, "DH-0001")
    assert r.status_code == 200, r.text
    assert r.json()["trang_thai"] == "TRA_HANG"
    assert db.scalar(select(func.count()).select_from(PhaiThu)) == 0  # không cước, không phải thu
    g = db.scalar(select(Ghep).where(Ghep.don_hang_id == gh["d1"].id, Ghep.hieu_luc))
    assert g.ket_qua == "TRA_HANG"
    assert giao(client, "DH-0001").json()["lap_lai"] is True
    # Kiểm thử 08/12 mục 7: quyết toán liệt kê đơn trả (0 đồng), không ghi "Chuyến chạy rỗng"
    bang = _tinh(db, db.get(Chuyen, gh["c01"].id))
    assert [d["ma_don"] for d in bang["don_tra"]] == ["DH-0001"]


# ---------- AC8, AC9: doanh thu (BR-50, 55, 113) ----------


def tu_choi_d1(db, qt):
    """Đ1 của C01 (UC-24) bị kho Cần Thơ từ chối, dỡ tại kho (BR-88)."""
    d = db.get(DonHang, qt["d1"].id)
    g = db.scalar(select(Ghep).where(Ghep.chuyen_id == qt["id"], Ghep.don_hang_id == d.id))
    g.hieu_luc = False
    db.add(LuotQuet(ghep_id=g.id, tai_xe_id=qt["an"].id, loai="GIAO_THAT_BAI", ly_do_id=LY_DO_GIAO))
    d.trang_thai, d.nut_giu_id = "THAT_BAI", d.nut_giao_id
    c = db.get(Chuyen, qt["id"])
    c.khoi_hanh_thuc_te = c.khoi_hanh_thuc_te or c.khoi_hanh_du_kien
    db.commit()
    return d


def test_d6_ac8_quyet_toan_khong_cho_don_that_bai(client, db, qt):
    tu_choi_d1(db, qt)
    duyet_het(client, qt)
    r = quyet_toan(client, qt["id"], **CONG_TY_TRA, luc_xu_ly=gio(-60))  # TC6-BR55-01
    assert r.status_code == 200, r.text
    assert (r.json()["doanh_thu"], r.json()["lai"]) == (2240000, 590000)  # TC6-BR50-01: chỉ Đ2, Đ4


def test_d6_ac9_ghi_sau_sau_quyet_toan(client, db, qt, dang_nhap_voi):
    d = tu_choi_d1(db, qt)
    duyet_het(client, qt)
    assert quyet_toan(client, qt["id"], **CONG_TY_TRA, luc_xu_ly=gio(-60)).status_code == 200
    truoc = client.get(f"/api/chuyen/{qt['id']}/quyet-toan").json()
    dp = dang_nhap_voi("DIEU_PHOI")
    assert kho_nhan_lai(client, d.id).status_code == 200  # TC6-BR113-01
    gs = db.scalar(select(DoanhThuGhiSau))
    assert (gs.don_hang_id, gs.chuyen_id, gs.so_tien, gs.nguoi) == (d.id, qt["id"], 2997000, dp.id)
    q = db.scalar(select(QuyetToan).where(QuyetToan.chuyen_id == qt["id"]))
    assert (q.doanh_thu, q.lai) == (2240000, 590000)  # số khóa giữ nguyên (BR-29)
    dang_nhap_voi("KE_TOAN")
    bang = client.get(f"/api/chuyen/{qt['id']}/quyet-toan").json()
    assert (bang["doanh_thu"], bang["lai"], bang["lai_hien_thi"]) == (2240000, 590000, 590000 + 2997000)
    assert [(g["ma_don"], g["so_tien"]) for g in bang["doanh_thu_ghi_sau"]] == [(d.ma_don, 2997000)]
    # Review #138: lãi dự kiến lúc chốt và lý do chênh lệch (có dòng Đ1 giao thất bại) như lúc khóa sổ
    assert (bang["lai_du_kien"], bang["ly_do_lech"]) == (truoc["lai_du_kien"], truoc["ly_do_lech"])
    assert f"Đơn {d.ma_don} giao thất bại" in [x["mo_ta"] for x in bang["ly_do_lech"]]


def test_d6_ac9_ghi_sau_vao_thang_giao(client, db, qt, dang_nhap_voi, monkeypatch):
    d = tu_choi_d1(db, qt)
    duyet_het(client, qt)
    assert quyet_toan(client, qt["id"], **CONG_TY_TRA, luc_xu_ly=gio(-60)).status_code == 200
    khoi = db.get(Chuyen, qt["id"]).khoi_hanh_thuc_te.astimezone(GIO_VN)
    thang_chuyen = khoi.strftime("%Y-%m")
    sau = (khoi.replace(day=1) + timedelta(days=40)).replace(day=2)  # ngày 02 tháng sau (TC6-BR113-02)
    thang_sau = sau.strftime("%Y-%m")
    dang_nhap_voi("DIEU_PHOI")
    monkeypatch.setattr(that_bai, "bay_gio", lambda: sau)
    assert kho_nhan_lai(client, d.id).status_code == 200
    dang_nhap_voi("QUAN_LY")
    bc = client.get("/api/bao-cao/lai-lo", params={"theo": "thang", "tu": thang_chuyen, "den": thang_sau}).json()
    theo = {x["thang"]: x for x in bc["du_lieu"]}
    assert (theo[thang_chuyen]["doanh_thu"], theo[thang_chuyen]["lai_chuyen"]) == (2240000, 590000)
    assert (theo[thang_sau]["doanh_thu"], theo[thang_sau]["doanh_thu_ghi_sau"]) == (2997000, 2997000)
    assert theo[thang_sau]["lai_chuyen"] == 2997000
    xe = client.get("/api/bao-cao/lai-lo", params={"theo": "xe", "tu": thang_chuyen, "den": thang_sau}).json()
    assert xe["du_lieu"][0]["doanh_thu"] == 2240000 + 2997000


def test_d6_ac9_chua_quyet_toan_tinh_thang(client, db, qt, dang_nhap_voi):
    d = tu_choi_d1(db, qt)
    dang_nhap_voi("DIEU_PHOI")
    assert kho_nhan_lai(client, d.id).status_code == 200  # TC6-BR113-03
    dang_nhap_voi("KE_TOAN")
    duyet_het(client, qt)
    r = quyet_toan(client, qt["id"], **CONG_TY_TRA, luc_xu_ly=gio(-60))
    assert r.status_code == 200, r.text
    assert (r.json()["doanh_thu"], r.json()["lai"]) == (2240000 + 2997000, 590000 + 2997000)
    assert db.scalar(select(func.count()).select_from(DoanhThuGhiSau)) == 0
