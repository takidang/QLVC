import re
from datetime import date, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import func, select

from app.models import BangGia, DonHang, KhachHang, LichSuTrangThai, Nut, Tuyen, TuyenNut
from app.modules.don.service import KY_TU_MA
from app.thoi_gian import bay_gio


@pytest.fixture
def kich_ban(db):
    """Dữ liệu kịch bản K1 (0.6): kho, tuyến T01 và Cần Thơ → Cà Mau, bảng giá theo cặp kho, khách."""
    ten_kho = ("TP.HCM", "Long An", "Vĩnh Long", "Cần Thơ", "Cà Mau", "Đồng Nai")
    nut = {ten: Nut(ten=ten, tinh=ten, loai="KHO") for ten in ten_kho}
    db.add_all(nut.values())
    db.flush()
    tuyen(db, "T01", [nut[t].id for t in ("TP.HCM", "Long An", "Vĩnh Long", "Cần Thơ")])
    tuyen(db, "T09", [nut["Cần Thơ"].id, nut["Cà Mau"].id])  # có tuyến nhưng chưa có giá (Đ7)
    hom_qua = date.today() - timedelta(days=30)
    for lay, giao, gia in [("TP.HCM", "Cần Thơ", 1500), ("Long An", "Cần Thơ", 1200), ("TP.HCM", "Vĩnh Long", 1300)]:
        db.add(
            BangGia(
                kho_lay_id=nut[lay].id,
                kho_giao_id=nut[giao].id,
                don_gia_kg=gia,
                cuoc_toi_thieu=50000,
                hieu_luc_tu=hom_qua,
            )
        )
    kh = KhachHang(ten="Cty A", sdt="0901116789")
    ngung = KhachHang(ten="Cty Ngừng", sdt="0902220000", trang_thai="NGUNG")
    db.add_all([kh, ngung])
    db.commit()
    return {"nut": {k: v.id for k, v in nut.items()}, "kh": kh.id, "kh_ngung": ngung.id}


def tuyen(db, ma: str, kho: list[int]) -> Tuyen:
    t = Tuyen(ma=ma, ten=ma, dm_dau=1, dm_cau_duong=1, dm_boc_xep=1, dm_luong_tai_xe=1)
    db.add(t)
    db.flush()
    for i, k in enumerate(kho, 1):
        db.add(TuyenNut(tuyen_id=t.id, thu_tu=i, nut_id=k, phut_tu_diem_dau=60 * (i - 1), km_tu_diem_dau=50 * (i - 1)))
    return t


def han(gio=24):
    return (bay_gio() + timedelta(hours=gio)).isoformat()


def don_d1(kb, **doi):
    """Đ1: HCM → Cần Thơ, 1.800 kg, 6 m³."""
    return {
        "khach_hang_id": kb["kh"],
        "mo_ta": "Hàng gia dụng",
        "kg": "1800",
        "m3": "6",
        "so_kien": 12,
        "nut_lay_id": kb["nut"]["TP.HCM"],
        "sdt_lay": "0901116789",
        "nut_giao_id": kb["nut"]["Cần Thơ"],
        "nguoi_nhan": "Chị Lan",
        "sdt_nhan": "0907778888",
        "han_giao": han(),
    } | doi


def tao(client, vao):
    return client.post("/api/don", json=vao)


# AC2 – tính thử, không lưu
def test_uc08_ac2_tinh_cuoc_khong_luu(client, dang_nhap_voi, db, kich_ban):
    dang_nhap_voi("DIEU_PHOI")
    vao = {
        "nut_lay_id": kich_ban["nut"]["TP.HCM"],
        "nut_giao_id": kich_ban["nut"]["Vĩnh Long"],
        "kg": "1500",
        "m3": "5",
    }
    r = client.post("/api/don/tinh-cuoc", json=vao)
    assert r.status_code == 200
    bg = r.json()
    assert (Decimal(bg["kl_quy_doi"]), Decimal(bg["kl_tinh_cuoc"])) == (1665, 1665)
    assert (bg["don_gia_kg"], bg["cuoc_toi_thieu"], bg["cuoc"]) == (1300, 50000, 2_165_000)
    assert db.scalar(select(func.count()).select_from(DonHang)) == 0


def test_uc08_ac2_tinh_cuoc_chua_co_gia(client, dang_nhap_voi, kich_ban):
    dang_nhap_voi("DIEU_PHOI")
    vao = {"nut_lay_id": kich_ban["nut"]["Cần Thơ"], "nut_giao_id": kich_ban["nut"]["Cà Mau"], "kg": "1", "m3": "1"}
    r = client.post("/api/don/tinh-cuoc", json=vao)
    assert r.status_code == 422
    assert r.json()["ma"] == "BR-48"


# AC3 – tạo đơn, chốt cước, mã đơn, lịch sử
def test_uc08_ac3_tao_don_chot_cuoc(client, dang_nhap_voi, db, kich_ban):
    dp = dang_nhap_voi("DIEU_PHOI")
    r = tao(client, don_d1(kich_ban))
    assert r.status_code == 201
    d = r.json()
    assert d["trang_thai"] == "CHO_GHEP"
    assert d["cuoc_tinh"] == 2_997_000
    assert d["kl_tinh_cuoc"] == "1998.00"
    assert (d["ten_khach"], d["ten_kho_lay"], d["ten_kho_giao"]) == ("Cty A", "TP.HCM", "Cần Thơ")
    assert re.fullmatch(rf"DH-[{KY_TU_MA}]{{6}}", d["ma_don"])

    don = db.get(DonHang, d["id"])
    assert (don.don_gia_chot, don.cuoc_toi_thieu_chot, don.he_so_quy_doi_chot, don.lam_tron_chot) == (
        1500,
        50000,
        333,
        1000,
    )
    ls = db.scalars(select(LichSuTrangThai)).all()
    assert [(x.doi_tuong, x.doi_tuong_id, x.tu, x.sang, x.nguoi) for x in ls] == [
        ("DON", don.id, None, "CHO_GHEP", dp.id)
    ]


def test_uc08_ac3_ma_don_khac_nhau(client, dang_nhap_voi, kich_ban):
    dang_nhap_voi("DIEU_PHOI")
    ma = {tao(client, don_d1(kich_ban)).json()["ma_don"] for _ in range(5)}
    assert len(ma) == 5


# AC4 – BR-31
@pytest.mark.parametrize(
    ("doi", "mong_doi"),
    [
        ({"kg": "0"}, 400),
        ({"kg": "0.01"}, 201),
        ({"m3": "0"}, 400),
        ({"m3": "0.01"}, 201),
        ({"so_kien": 0}, 400),
        ({"so_kien": 1}, 201),
        ({"han_giao": han(-1)}, 422),
        ({"dia_chi_lay": "12 Nguyễn Huệ"}, 400),  # 0.6: đơn kho → kho, trường địa chỉ, khung giờ cũ bị từ chối
        ({"dia_chi_giao": "5 Hòa Bình"}, 400),
        ({"lay_tu": han(1), "lay_den": han(3)}, 400),
        ({"lat_lay": "10.03", "lng_lay": "105.78"}, 400),
    ],
)
def test_uc08_ac4_br31(client, dang_nhap_voi, db, kich_ban, doi, mong_doi):
    dang_nhap_voi("DIEU_PHOI")
    r = tao(client, don_d1(kich_ban, **doi))
    assert r.status_code == mong_doi
    if mong_doi == 422:
        assert r.json()["ma"] == "BR-31"
    assert db.scalar(select(func.count()).select_from(DonHang)) == (1 if mong_doi == 201 else 0)


def test_d2_ac3_don_kho_kho(client, dang_nhap_voi, db, kich_ban):
    # TC6-BR31-01: chỉ khách, hàng, kho gửi, kho nhận, người gửi, người nhận, hạn giao
    dang_nhap_voi("DIEU_PHOI")
    vao = {k: v for k, v in don_d1(kich_ban).items() if k != "mo_ta"}
    r = tao(client, vao)
    assert r.status_code == 201
    assert not {"dia_chi_lay", "dia_chi_giao", "lay_tu", "lay_den", "lat_lay"} & r.json().keys()
    assert (r.json()["kho_nhan_hang_luc"], r.json()["nguoi_nhan_tai_kho"]) == (None, None)
    # TC6-BR31-02: kho gửi = kho nhận
    r = tao(client, don_d1(kich_ban, nut_giao_id=kich_ban["nut"]["TP.HCM"]))
    assert (r.status_code, r.json()["ma"]) == (422, "BR-31")
    assert "trùng" in r.json()["chi_tiet"][0]["thong_diep"]


def test_d2_ac3_tuyen_noi_thang(client, dang_nhap_voi, db, kich_ban):
    # TC6-BR31-03: Đồng Nai → Cần Thơ khi chưa có tuyến đi qua cả hai kho
    dang_nhap_voi("DIEU_PHOI")
    nut = kich_ban["nut"]
    db.add(
        BangGia(
            kho_lay_id=nut["Đồng Nai"],
            kho_giao_id=nut["Cần Thơ"],
            don_gia_kg=1,
            cuoc_toi_thieu=0,
            hieu_luc_tu=date(2026, 1, 1),
        )
    )
    db.commit()
    dn_ct = don_d1(kich_ban, nut_lay_id=nut["Đồng Nai"])
    r = tao(client, dn_ct)
    assert (r.status_code, r.json()["ma"]) == (422, "BR-31")
    assert "Chưa có tuyến từ kho Đồng Nai tới kho Cần Thơ" in r.json()["thong_diep"]
    # Ngược chiều tuyến (Cần Thơ → Long An trên T01) cũng không có tuyến nối thẳng
    r = tao(client, don_d1(kich_ban, nut_lay_id=nut["Cần Thơ"], nut_giao_id=nut["Long An"]))
    assert (r.status_code, r.json()["ma"]) == (422, "BR-31")
    # Lập tuyến xuyên Đồng Nai → TP.HCM → Cần Thơ thì tạo được
    t = tuyen(db, "T05", [nut["Đồng Nai"], nut["TP.HCM"], nut["Cần Thơ"]])
    db.commit()
    assert tao(client, dn_ct).status_code == 201
    # Tuyến ngừng hoạt động không tính
    t.trang_thai = "NGUNG"
    db.commit()
    assert tao(client, dn_ct).json()["ma"] == "BR-31"


def test_d2_ac3_kho_ngung(client, dang_nhap_voi, db, kich_ban):
    dang_nhap_voi("DIEU_PHOI")
    db.get(Nut, kich_ban["nut"]["Cần Thơ"]).trang_thai = "NGUNG"
    db.commit()
    r = tao(client, don_d1(kich_ban))
    assert (r.status_code, r.json()["ma"]) == (422, "BR-60")


def test_d2_ac10_ghi_kho_nhan_hang_luc_tao(client, dang_nhap_voi, kich_ban):
    # BR-112: ghi kèm lúc tạo đơn; phải đủ cả giờ và người; giờ không ở tương lai
    dang_nhap_voi("DIEU_PHOI")
    vao = don_d1(kich_ban, kho_nhan_hang_luc=han(-1), nguoi_nhan_tai_kho="Thủ kho Minh")
    r = tao(client, vao)
    assert r.status_code == 201 and r.json()["nguoi_nhan_tai_kho"] == "Thủ kho Minh"
    assert tao(client, don_d1(kich_ban, kho_nhan_hang_luc=han(-1))).status_code == 400  # thiếu người nhận
    r = tao(client, don_d1(kich_ban, kho_nhan_hang_luc=han(1), nguoi_nhan_tai_kho="Minh"))
    assert (r.status_code, r.json()["ma"]) == (422, "BR-112")


# AC5 – khách, nút
def test_uc08_ac5_khach_va_nut(client, dang_nhap_voi, kich_ban):
    dang_nhap_voi("DIEU_PHOI")
    assert tao(client, don_d1(kich_ban, khach_hang_id=999)).status_code == 404
    assert tao(client, don_d1(kich_ban, nut_lay_id=999)).status_code == 404
    r = tao(client, don_d1(kich_ban, khach_hang_id=kich_ban["kh_ngung"]))
    assert r.status_code == 422
    assert r.json()["ma"] == "KHACH_NGUNG"


# AC6 – chưa có giá (Đ7)
def test_uc08_ac6_chua_co_gia_khong_tao(client, dang_nhap_voi, db, kich_ban):
    dang_nhap_voi("DIEU_PHOI")
    vao = don_d1(kich_ban, nut_lay_id=kich_ban["nut"]["Cần Thơ"], nut_giao_id=kich_ban["nut"]["Cà Mau"])
    r = tao(client, vao)
    assert r.status_code == 422
    assert r.json()["ma"] == "BR-48"
    assert db.scalar(select(func.count()).select_from(DonHang)) == 0


# AC7 – đổi bảng giá, CFG sau khi tạo không ảnh hưởng đơn
def test_uc08_ac7_doi_gia_khong_anh_huong_don_cu(client, dang_nhap_voi, db, kich_ban):
    dang_nhap_voi("DIEU_PHOI")
    don_id = tao(client, don_d1(kich_ban)).json()["id"]
    nut = kich_ban["nut"]
    db.add(
        BangGia(
            kho_lay_id=nut["TP.HCM"],
            kho_giao_id=nut["Cần Thơ"],
            don_gia_kg=9999,
            cuoc_toi_thieu=0,
            hieu_luc_tu=date.today(),
        )
    )
    db.commit()
    dang_nhap_voi("QUAN_LY")
    client.put("/api/cau-hinh/CFG-01", json={"gia_tri": "500"})
    client.put("/api/cau-hinh/CFG-06", json={"gia_tri": "5000"})

    d = client.get(f"/api/don/{don_id}").json()
    assert d["cuoc_tinh"] == 2_997_000
    don = db.get(DonHang, don_id)
    db.refresh(don)
    assert (don.don_gia_chot, don.he_so_quy_doi_chot, don.lam_tron_chot) == (1500, 333, 1000)
    # đơn mới dùng giá và CFG mới
    moi = tao(client, don_d1(kich_ban)).json()
    assert moi["cuoc_tinh"] == 30_000_000  # 3.000 kg quy đổi × 9.999 = 29.997.000 → bội 5.000


# AC8 – SĐT, múi giờ
def test_uc08_ac8_sdt_va_mui_gio(client, dang_nhap_voi, kich_ban):
    dang_nhap_voi("DIEU_PHOI")
    d = tao(client, don_d1(kich_ban, sdt_nhan="0907 778.888")).json()
    assert d["sdt_nhan"] == "0907778888"
    assert tao(client, don_d1(kich_ban, sdt_lay="123")).status_code == 400
    assert tao(client, don_d1(kich_ban, han_giao="2030-01-01T10:00:00")).status_code == 400  # thiếu múi giờ


# AC9 – danh sách, chi tiết
def test_uc08_ac9_danh_sach_va_chi_tiet(client, dang_nhap_voi, db, kich_ban):
    dang_nhap_voi("DIEU_PHOI")
    a = tao(client, don_d1(kich_ban)).json()
    tao(client, don_d1(kich_ban, kg="10"))
    khac = KhachHang(ten="Cty B", sdt="0903330000")
    db.add(khac)
    db.commit()
    tao(client, don_d1(kich_ban, khach_hang_id=khac.id))

    assert client.get("/api/don").json()["tong"] == 3
    assert client.get("/api/don", params={"khach_hang_id": kich_ban["kh"]}).json()["tong"] == 2
    assert client.get("/api/don", params={"trang_thai": "CHO_GHEP"}).json()["tong"] == 3
    assert client.get("/api/don", params={"trang_thai": "DA_GIAO"}).json()["tong"] == 0
    tim = client.get("/api/don", params={"tim": a["ma_don"][3:].lower()}).json()
    assert [d["id"] for d in tim["du_lieu"]] == [a["id"]]
    assert len(client.get("/api/don", params={"so_dong": 2}).json()["du_lieu"]) == 2
    assert client.get("/api/don", params={"trang_thai": "MOI"}).status_code == 400  # MOI bỏ ở 0.5
    assert client.get(f"/api/don/{a['id']}").json()["kg"] == "1800.00"
    assert client.get("/api/don/999").status_code == 404


# AC10 – phân quyền
@pytest.mark.parametrize(
    ("vai_tro", "tao_ma", "xem_ma"),
    [("DIEU_PHOI", 201, 200), ("QUAN_LY", 201, 200), ("KE_TOAN", 403, 200), ("TAI_XE", 403, 403)],
)
def test_uc08_ac10_phan_quyen(client, dang_nhap_voi, kich_ban, vai_tro, tao_ma, xem_ma):
    dang_nhap_voi(vai_tro)
    assert tao(client, don_d1(kich_ban)).status_code == tao_ma
    assert client.get("/api/don").status_code == xem_ma
    vao = {"nut_lay_id": kich_ban["nut"]["TP.HCM"], "nut_giao_id": kich_ban["nut"]["Cần Thơ"], "kg": "1", "m3": "1"}
    assert client.post("/api/don/tinh-cuoc", json=vao).status_code == (200 if tao_ma == 201 else 403)


def test_uc08_ac10_chua_dang_nhap(client):
    assert client.get("/api/don").status_code == 401
    assert client.post("/api/don", json={}).status_code in (400, 401)
