# ruff: noqa: F811  (kb, tb là fixture nhập từ test UC-13, UC-22)
"""Story D6: xử lý đơn thất bại đã dỡ tại kho (dữ liệu UC-22: Đ1 bị kho Cần Thơ từ chối 1 lần "vắng", phía KHACH;
Đ4 không lấy được). Đếm lần giao không được (BR-37), kho nhận lại / vẫn từ chối (BR-89), hàng trên xe sự cố (BR-69),
trả hàng cần tuyến về (BR-90)."""

from datetime import timedelta

import pytest
from sqlalchemy import func, select

from app.models import (
    CauHinh,
    Chuyen,
    DoanhThuGhiSau,
    DonHang,
    Ghep,
    LichSuTrangThai,
    LuotQuet,
    LyDo,
    NguoiDung,
    Nut,
    PhaiThu,
    TaiXe,
    Tuyen,
    Xe,
)
from app.modules.don import that_bai
from app.modules.toi import service as toi
from tests.api.test_d6_hang_that_bai import kho_nhan_lai, van_tu_choi
from tests.api.test_uc13_ghep_don import ghep, kb, lap, o_can_tho, trang_thai  # noqa: F401
from tests.api.test_uc19_quet_lay import JPG  # noqa: F401
from tests.api.test_uc22_xu_ly_don_that_bai import ghep_lai, tb, tra_hang  # noqa: F401


def don(db, id_) -> DonHang:
    db.expire_all()
    return db.get(DonHang, id_)


def nut(db, ten) -> int:
    return db.scalar(select(Nut.id).where(Nut.ten == ten))


# ---------- AC4: đếm lần giao không được (BR-37) ----------


def ly_do_van_chuyen(db) -> str:
    ld = LyDo(ten="Thiếu kiện (test)", ap_dung="GIAO", phia="VAN_CHUYEN")
    db.add(ld)
    db.flush()
    return ld


def them_lan(db, tb, kb, *phia):
    """Đ1 thêm các lần giao không được ở C01 (đã có 1 lần "vắng" phía KHACH trong fixture tb)."""
    vc = ly_do_van_chuyen(db)
    g = db.scalar(select(Ghep).where(Ghep.don_hang_id == kb["d1"]))
    for p in phia:
        ly_do_id = {"KHACH": tb["ly_do"]["vang"], "SU_CO_XE": tb["ly_do"]["hong_xe"], "VAN_CHUYEN": vc.id}[p]
        db.add(LuotQuet(ghep_id=g.id, tai_xe_id=kb["an"], loai="GIAO_THAT_BAI", ly_do_id=ly_do_id))
    db.commit()


def test_d6_ac4_ba_lan_chi_con_tra(client, db, kb, tb):
    them_lan(db, tb, kb, "VAN_CHUYEN", "KHACH")  # KHACH (fixture), VAN_CHUYEN, KHACH = 3 lần (CFG-04 = 3)
    assert that_bai.so_lan_giao_tb_khach(db, kb["d1"]) == 3
    for r in (ghep_lai(client, kb["d1"]), kho_nhan_lai(client, kb["d1"]), van_tu_choi(client, kb["d1"])):
        assert (r.status_code, r.json()["ma"]) == (422, "BR-37")  # TC6-BR37-01
    assert trang_thai(db, kb["d1"]) == "THAT_BAI"
    assert tra_hang(client, kb["d1"]).status_code == 200  # Điều phối vẫn trả được


def test_d6_ac4_su_co_xe_khong_dem(client, db, kb, tb):
    them_lan(db, tb, kb, "SU_CO_XE", "VAN_CHUYEN")  # TC6-BR37-02
    assert that_bai.so_lan_giao_tb_khach(db, kb["d1"]) == 2


def test_d6_ac4_hai_lan_de_nghi_lan_ba_duoc(client, db, kb, tb):
    them_lan(db, tb, kb, "VAN_CHUYEN")  # 2 lần
    r = kho_nhan_lai(client, kb["d1"])  # TC6-BR37-03: đề nghị kho nhận lại lần 3
    assert r.status_code == 200, r.text
    assert r.json()["trang_thai"] == "DA_GIAO"


def test_d6_ac4_kho_van_tu_choi_dem_mot_lan(client, db, kb, tb):
    them_lan(db, tb, kb, "VAN_CHUYEN")  # 2 lần
    r = van_tu_choi(client, kb["d1"])
    assert r.status_code == 200, r.text
    assert (r.json()["trang_thai"], r.json()["so_lan_kho_tu_choi"]) == ("THAT_BAI", 1)
    assert that_bai.so_lan_giao_tb_khach(db, kb["d1"]) == 3
    ls = db.scalar(select(LichSuTrangThai.ly_do).order_by(LichSuTrangThai.id.desc()).limit(1))
    assert ls == "Kho vẫn từ chối: Kho vẫn thấy thùng móp"
    assert (ghep_lai(client, kb["d1"]).json()["ma"]) == "BR-37"  # đủ ngưỡng: chỉ còn trả
    assert van_tu_choi(client, kb["d1"], ly_do="").status_code == 400


@pytest.mark.parametrize(
    ("them", "ma"),
    [({"anh": (), "ky": None}, "BR-89"), ({"ten": None}, "BR-89"), ({"ten": "  "}, "BR-89")],
    ids=["thieu-anh-va-chu-ky", "thieu-ten", "ten-trang"],
)
def test_d6_ac5_kho_nhan_lai_thieu(client, db, kb, tb, them, ma):
    r = kho_nhan_lai(client, kb["d1"], **them)  # TC6-BR89-01 (422)
    assert (r.status_code, r.json()["ma"]) == (422, ma)
    assert trang_thai(db, kb["d1"]) == "THAT_BAI"
    assert db.scalar(select(func.count()).select_from(PhaiThu)) == 0


@pytest.mark.parametrize("them", [{"ky": None}, {"anh": ()}], ids=["chi-anh-bien-nhan", "chi-chu-ky"])
def test_d6_ac5_kho_nhan_lai_du(client, db, kb, tb, them):
    r = kho_nhan_lai(client, kb["d1"], **them)  # TC6-BR89-01 (✔)
    assert r.status_code == 200, r.text
    assert r.json()["trang_thai"] == "DA_GIAO"
    g = db.scalar(select(Ghep).where(Ghep.don_hang_id == kb["d1"]))
    assert (g.chuyen_id, g.ket_qua) == (tb["c01"], "DA_GIAO")  # doanh thu cho chuyến đã chở tới (BR-50)
    pt = db.scalar(select(PhaiThu).where(PhaiThu.don_hang_id == kb["d1"]))
    assert pt.so_tien == don(db, kb["d1"]).cuoc_tinh  # BR-56: kể cả kho nhận lại
    lq = db.scalar(select(LuotQuet).where(LuotQuet.loai == "GIAO"))
    assert lq.ten_nguoi_nhan == "Thủ kho Cần Thơ"
    assert db.scalar(select(LichSuTrangThai.nguoi).order_by(LichSuTrangThai.id.desc()).limit(1)) == tb["dp"].id
    assert db.scalar(select(func.count()).select_from(DoanhThuGhiSau)) == 0  # C01 chưa quyết toán


@pytest.mark.parametrize("vai_tro", ["TAI_XE", "KE_TOAN"])
def test_d6_ac5_phan_quyen(client, db, kb, tb, dang_nhap_voi, vai_tro):
    dang_nhap_voi(vai_tro)
    assert kho_nhan_lai(client, kb["d1"]).status_code == 403  # TC6-BR89-02
    assert van_tu_choi(client, kb["d1"]).status_code == 403
    assert trang_thai(db, kb["d1"]) == "THAT_BAI"


def test_d6_ac5_hang_khong_o_kho_nhan(client, db, kb, tb):
    db.get(DonHang, kb["d1"]).nut_giu_id = nut(db, "Vĩnh Long")  # sau sự cố, kéo xe về kho khác
    db.commit()
    for r in (kho_nhan_lai(client, kb["d1"]), van_tu_choi(client, kb["d1"])):
        assert (r.status_code, r.json()["ma"]) == (422, "BR-89")
    r = kho_nhan_lai(client, kb["d4"])  # Đ4 không lấy được: không có hàng ở kho nhận
    assert (r.status_code, r.json()["ma"]) == (422, "BR-89")


def test_d6_ac6_tren_xe_su_co(client, db, kb, tb):
    d = db.get(DonHang, kb["d1"])
    d.nut_giu_id, d.xe_giu_id = None, kb["x1"]  # BR-68: hàng còn trên xe X1 (sự cố)
    db.commit()
    for r in (ghep_lai(client, kb["d1"]), tra_hang(client, kb["d1"])):  # TC6-BR69-01
        assert (r.status_code, r.json()["ma"]) == (422, "BR-69")
    assert trang_thai(db, kb["d1"]) == "THAT_BAI"


def test_d6_ac7_khong_co_tuyen_ve(client, db, kb, tb):
    db.scalar(select(Tuyen).where(Tuyen.ma == "T01-V")).trang_thai = "NGUNG"
    db.commit()
    r = tra_hang(client, kb["d1"])  # TC6-BR90-02
    assert (r.status_code, r.json()["ma"]) == (422, "BR-90")
    assert "tạo tuyến về" in r.json()["thong_diep"]
    assert r.json()["chi_tiet"][0]["goi_y"] == "TAO_TUYEN_VE"
    assert trang_thai(db, kb["d1"]) == "THAT_BAI"


def test_d6_ac7_tra_hang_doi_chieu(client, db, kb, tb):
    cuoc = don(db, kb["d1"]).cuoc_tinh
    r = tra_hang(client, kb["d1"])  # TC6-BR90-01: T01-V đi qua Cần Thơ rồi tới TP.HCM
    assert r.status_code == 200, r.text
    j = r.json()
    assert (j["trang_thai"], j["chieu_tra"], j["cuoc_tinh"]) == ("CHO_GHEP", True, cuoc)
    assert (j["nut_giu_id"], j["nut_giao_id"], j["nut_giao_goc_id"]) == (
        nut(db, "Cần Thơ"),
        nut(db, "TP.HCM"),
        nut(db, "Cần Thơ"),
    )
    assert db.scalar(select(func.count()).select_from(PhaiThu)) == 0
    # Review #138: danh sách đơn hiện kho giữ → kho gửi, không "TP.HCM → TP.HCM"
    assert (j["ten_kho_lay"], j["ten_kho_giao"]) == ("Cần Thơ", "TP.HCM")


def test_d6_don_tra_khong_tinh_cuoc_vao_lai(client, db, kb, tb):
    """Review #138: chuyến về chỉ chở đơn trả: lãi dự kiến = −định mức − lương (đơn trả không sinh doanh thu)."""
    assert tra_hang(client, kb["d1"]).status_code == 200
    don(db, kb["d1"]).han_giao += timedelta(days=3650)  # hạn đơn trả tính từ hôm nay, kb đặt ngày chạy ở xa
    o_can_tho(db, (Xe, kb["x4"]))
    cv = lap(client, kb, gio=14, xe="x4", tuyen="t01v")
    r = ghep(client, cv, kb["d1"])
    assert r.status_code == 200, r.text
    r = client.get(f"/api/chuyen/{cv}")
    assert r.json()["lai_du_kien"] == -(1 + 1 + 1) - 600000  # T01-V: dầu, cầu đường, bốc xếp 1 đ; lương 600.000
    db.get(CauHinh, "CFG-15").gia_tri = "8"  # coi T01-V (4 giờ 30) là tuyến gần: không cần phụ xe (BR-103)
    db.commit()
    r = client.post(f"/api/chuyen/{cv}/chot", json={"xac_nhan_chay_rong": False, "xac_nhan_lai_am": False})
    assert (r.status_code, r.json()["ma"]) == (422, "BR-52"), r.text  # cước đơn trả không che lãi âm


def test_d6_don_tra_man_tai_xe_dao_lien_he(client, db, kb, tb):
    """Kiểm thử 08/12 mục 3: chuyến về nhận đơn trả ở kho Cần Thơ (người nhận cũ giao lại hàng) và giao ở TP.HCM cho
    người gửi; điểm giao không hạn, không có "giao không được" (BR-90)."""
    assert tra_hang(client, kb["d1"]).status_code == 200
    don(db, kb["d1"]).han_giao += timedelta(days=3650)  # như test trên: kb đặt ngày chạy ở xa
    o_can_tho(db, (Xe, kb["x4"]))
    cv = lap(client, kb, gio=14, xe="x4", tuyen="t01v")
    assert ghep(client, cv, kb["d1"]).status_code == 200
    db.get(Chuyen, cv).trang_thai = "DA_CHOT"  # tài xế chỉ thấy chuyến từ Đã chốt (BR-58)
    db.get(DonHang, kb["d1"]).nguoi_lien_he_lay = "Anh Gửi"  # kb chỉ có tên người nhận (Chị Lan)
    db.commit()
    nd = db.get(NguoiDung, db.get(TaiXe, kb["an"]).nguoi_dung_id)
    viec = {p["viec"]: p for p in toi.chi_tiet(db, nd, cv)["lich_trinh"]}
    d = don(db, kb["d1"])
    lay, giao = viec["LAY"], viec["GIAO"]
    assert (lay["nut"], lay["nguoi_lien_he"], lay["sdt"], lay["tra_hang"]) == ("Cần Thơ", "Chị Lan", d.sdt_nhan, True)
    assert (giao["nut"], giao["nguoi_lien_he"], giao["sdt"], giao["tra_hang"]) == ("TP.HCM", "Anh Gửi", d.sdt_lay, True)
    assert d.sdt_lay != d.sdt_nhan
