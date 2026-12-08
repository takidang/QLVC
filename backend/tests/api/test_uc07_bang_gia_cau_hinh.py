from datetime import date

import pytest
from sqlalchemy import select

from app.models import BangGia, CauHinh, Nut
from app.modules.danh_muc.bang_gia.service import tra_gia
from app.thoi_gian import hom_nay_vn

# 0.6 (story D2, BR-48): giá theo cặp kho gửi – kho nhận


@pytest.fixture
def kho(db) -> dict[str, int]:
    ds = {t: Nut(ten=t, tinh=t, loai="KHO") for t in ("TP.HCM", "Long An", "Cần Thơ", "Cà Mau")}
    db.add_all(ds.values())
    db.commit()
    return {t: n.id for t, n in ds.items()}


def them(client, kho, **doi):
    vao = {
        "kho_lay_id": kho["TP.HCM"],
        "kho_giao_id": kho["Cần Thơ"],
        "don_gia_kg": 1500,
        "cuoc_toi_thieu": 50000,
        "hieu_luc_tu": "2026-10-01",
    }
    return client.post("/api/bang-gia", json=vao | doi)


def gia(db, kho_lay, kho_giao, don_gia, ngay) -> BangGia:
    bg = BangGia(kho_lay_id=kho_lay, kho_giao_id=kho_giao, don_gia_kg=don_gia, cuoc_toi_thieu=0, hieu_luc_tu=ngay)
    db.add(bg)
    db.commit()
    return bg


# AC1 – thêm mức giá, ca biên
@pytest.mark.parametrize(
    ("doi", "mong_doi"),
    [
        ({}, 201),
        ({"don_gia_kg": 0}, 400),
        ({"don_gia_kg": 1}, 201),
        ({"cuoc_toi_thieu": -1}, 400),
        ({"cuoc_toi_thieu": 0}, 201),
        ({"hieu_luc_tu": None}, 400),
        ({"kho_giao_id": None}, 400),
        ({"tinh_lay": "TP.HCM"}, 400),  # 0.6 bỏ giá theo cặp tỉnh
    ],
)
def test_uc07_ac1_them_muc_gia(client, dang_nhap_voi, kho, doi, mong_doi):
    dang_nhap_voi("QUAN_LY")
    r = them(client, kho, **doi)
    assert r.status_code == mong_doi
    if mong_doi == 201:
        assert (r.json()["ten_kho_lay"], r.json()["ten_kho_giao"]) == ("TP.HCM", "Cần Thơ")


def test_d2_ac4_kho_sai(client, dang_nhap_voi, kho):
    dang_nhap_voi("QUAN_LY")
    r = them(client, kho, kho_giao_id=9999)
    assert (r.status_code, r.json()["ma"]) == (404, "KHONG_TIM_THAY")  # kho không tồn tại
    r = them(client, kho, kho_giao_id=kho["TP.HCM"])
    assert (r.status_code, r.json()["ma"]) == (422, "BR-48")  # kho lấy = kho giao


# AC2 – trùng cặp kho + ngày, khác ngày được, unique ở CSDL
def test_uc07_ac2_trung_cap_kho_va_ngay(client, dang_nhap_voi, db, kho):
    dang_nhap_voi("QUAN_LY")
    assert them(client, kho).status_code == 201
    r = them(client, kho, don_gia_kg=9999)
    assert r.status_code == 409
    assert r.json()["ma"] == "BANG_GIA_TRUNG"
    assert "TP.HCM" in r.json()["thong_diep"] and "Cần Thơ" in r.json()["thong_diep"]
    assert them(client, kho, hieu_luc_tu="2026-11-01").status_code == 201
    assert them(client, kho, kho_lay_id=kho["Long An"]).status_code == 201  # cặp kho khác, cùng ngày
    assert db.scalars(select(BangGia.don_gia_kg).order_by(BangGia.id)).all() == [1500, 1500, 1500]


# AC3 – tra giá theo ngày hiệu lực (BR-48)
def test_uc07_ac3_tra_gia_theo_ngay_hieu_luc(db, kho):
    hcm, ct = kho["TP.HCM"], kho["Cần Thơ"]
    gia(db, hcm, ct, 1500, date(2026, 10, 1))
    gia(db, hcm, ct, 1600, date(2026, 11, 1))
    gia(db, hcm, ct, 9999, date(2027, 1, 1))  # mức tương lai

    assert tra_gia(db, hcm, ct, date(2026, 10, 15)).don_gia_kg == 1500
    assert tra_gia(db, hcm, ct, date(2026, 11, 1)).don_gia_kg == 1600  # biên: đúng ngày hiệu lực
    assert tra_gia(db, hcm, ct, date(2026, 12, 31)).don_gia_kg == 1600  # chưa tới mức tương lai
    assert tra_gia(db, ct, hcm, date(2026, 10, 15)) is None  # chiều ngược
    assert tra_gia(db, hcm, ct, date(2026, 9, 30)) is None  # trước mọi mức
    assert tra_gia(db, ct, kho["Cà Mau"], date(2026, 10, 15)) is None  # Đ7 kịch bản K1


# AC4 – danh sách, cờ đang áp dụng
def test_uc07_ac4_danh_sach_va_dang_ap_dung(client, dang_nhap_voi, db, kho):
    hom_nay = hom_nay_vn()
    hcm, ct = kho["TP.HCM"], kho["Cần Thơ"]
    cu = gia(db, hcm, ct, 1500, date(2026, 1, 1))
    moi = gia(db, hcm, ct, 1600, hom_nay)
    tuong_lai = gia(db, hcm, ct, 1700, date(hom_nay.year + 1, 1, 1))
    khac = gia(db, kho["Long An"], ct, 1200, date(2026, 1, 1))
    dang_nhap_voi("QUAN_LY")

    ds = client.get("/api/bang-gia").json()
    ap_dung = {bg["id"] for bg in ds["du_lieu"] if bg["dang_ap_dung"]}
    assert ap_dung == {moi.id, khac.id}  # mỗi cặp đúng một mức, mức hiệu lực hôm nay thắng mức cũ
    assert cu.id not in ap_dung and tuong_lai.id not in ap_dung
    assert ds["tong"] == 4

    assert client.get("/api/bang-gia", params={"tim": "long"}).json()["tong"] == 1  # tìm theo tên kho
    assert len(client.get("/api/bang-gia", params={"trang": 2, "so_dong": 3}).json()["du_lieu"]) == 1


# AC5 – sửa mức giá
def test_uc07_ac5_sua_muc_gia(client, dang_nhap_voi, db, kho):
    a = gia(db, kho["TP.HCM"], kho["Cần Thơ"], 1500, date(2026, 10, 1))
    gia(db, kho["TP.HCM"], kho["Cần Thơ"], 1600, date(2026, 11, 1))
    dang_nhap_voi("QUAN_LY")
    r = client.patch(f"/api/bang-gia/{a.id}", json={"don_gia_kg": 1550})
    assert r.status_code == 200
    assert r.json()["don_gia_kg"] == 1550
    assert client.patch(f"/api/bang-gia/{a.id}", json={"hieu_luc_tu": "2026-11-01"}).status_code == 409
    assert client.patch(f"/api/bang-gia/{a.id}", json={"don_gia_kg": None}).status_code == 400
    assert client.patch(f"/api/bang-gia/{a.id}", json={"kho_giao_id": 9999}).status_code == 404
    assert client.patch("/api/bang-gia/999", json={"don_gia_kg": 1}).status_code == 404
    db.expire_all()
    a = db.get(BangGia, a.id)
    assert (a.don_gia_kg, a.hieu_luc_tu, a.kho_giao_id) == (1550, date(2026, 10, 1), kho["Cần Thơ"])
    r = client.patch(f"/api/bang-gia/{a.id}", json={"kho_lay_id": kho["Long An"]})
    assert (r.status_code, r.json()["ten_kho_lay"]) == (200, "Long An")


# AC6 – cấu hình mặc định
def test_uc07_ac6_cau_hinh_mac_dinh(client, dang_nhap_voi):
    dang_nhap_voi("QUAN_LY")
    ds = {ts["ma"]: ts for ts in client.get("/api/cau-hinh").json()}
    # 0.6 (story D1): thêm CFG-27 (xe cách 30′), CFG-33, 34 (khung giờ bắt đầu); CFG-05 thành 120′ (người cách 2 giờ)
    # D2: CFG-11 (5′ mỗi việc thêm ở kho), CFG-18 (15′ nghỉ, ngắt lái liên tục)
    cu = ["CFG-01", "CFG-02", "CFG-04", "CFG-05", "CFG-06", "CFG-07", "CFG-08", "CFG-09", "CFG-10"]
    # D3 PR B: CFG-12 (chờ Điều phối 10′, BR-80), CFG-26 (trống dưới 5% thì không nên ghé, BR-82)
    # D4: CFG-19 (nghỉ 12 giờ giữa hai đợt, BR-84), CFG-28…32 (giờ làm việc, quen tuyến, đợt 14 giờ)
    d4 = ["CFG-28", "CFG-29", "CFG-30", "CFG-31", "CFG-32"]
    assert list(ds) == [
        *cu,
        "CFG-11",
        "CFG-12",
        "CFG-15",  # D5: mốc tuyến gần 4 giờ (BR-103)
        "CFG-18",
        "CFG-19",
        "CFG-20",
        "CFG-26",
        "CFG-27",
        *d4,
        "CFG-33",
        "CFG-34",
    ]
    assert [ds[m]["gia_tri"] for m in ("CFG-19", *d4)] == ["12", "12", "48", "90", "14", "24"]
    assert (ds["CFG-12"]["gia_tri"], ds["CFG-26"]["gia_tri"]) == ("10", "5")
    assert ds["CFG-15"]["gia_tri"] == "4"
    assert (ds["CFG-11"]["gia_tri"], ds["CFG-18"]["gia_tri"]) == ("5", "15")
    assert (ds["CFG-05"]["gia_tri"], ds["CFG-27"]["gia_tri"], ds["CFG-33"]["gia_tri"]) == ("120", "30", "30")
    assert (ds["CFG-01"]["gia_tri"], ds["CFG-01"]["don_vi"]) == ("333", "kg/m³")
    assert ds["CFG-07"]["gia_tri"] == "10/4"  # D4: 10 giờ trong 24 giờ / 4 giờ liên tục (48 giờ sang CFG-29)
    assert ds["CFG-08"]["gia_tri"] == "20"
    assert ds["CFG-10"]["gia_tri"] == "24"
    assert ds["CFG-01"]["nguoi_sua"] is None


# AC7 – sửa cấu hình, kiểm theo từng tham số
@pytest.mark.parametrize(
    ("ma", "gia_tri", "mong_doi"),
    [
        ("CFG-01", "300", 200),
        ("CFG-01", "0", 400),
        ("CFG-01", "abc", 400),
        ("CFG-06", "500", 200),
        ("CFG-06", "0", 400),
        ("CFG-04", "1", 200),
        ("CFG-04", "0", 400),
        ("CFG-02", "0", 200),
        ("CFG-08", "-5", 400),
        ("CFG-11", "0", 200),  # D2: mỗi việc thêm không cộng phút
        ("CFG-11", "-1", 400),
        ("CFG-18", "1", 200),  # biên: dừng/nghỉ tối thiểu 1 phút
        ("CFG-18", "0", 400),
        ("CFG-07", "9/4", 200),  # D4-AC1: dạng 24 giờ/liên tục
        ("CFG-07", "10/48/4", 400),  # dạng 0.5 không nhận nữa
        ("CFG-07", "0/4", 400),
        ("CFG-07", "10/0", 400),
        ("CFG-31", "0", 400),
        ("CFG-30", "0", 200),  # biên: 0 ngày = chỉ chuyến hoàn thành cùng ngày lịch
        ("CFG-03", "2", 404),  # bỏ ở 0.5
        ("CFG-99", "1", 404),
    ],
)
def test_uc07_ac7_sua_cau_hinh(client, dang_nhap_voi, ma, gia_tri, mong_doi):
    dang_nhap_voi("QUAN_LY")
    r = client.put(f"/api/cau-hinh/{ma}", json={"gia_tri": gia_tri})
    assert r.status_code == mong_doi
    if mong_doi == 400:
        assert r.json()["ma"] == "CAU_HINH_SAI"
        assert ma in r.json()["thong_diep"]


def test_uc07_ac7_ghi_nguoi_sua_va_thoi_diem(client, dang_nhap_voi, db):
    ql = dang_nhap_voi("QUAN_LY")
    ds = client.put("/api/cau-hinh/CFG-08", json={"gia_tri": " 25 "}).json()
    cfg08 = next(ts for ts in ds if ts["ma"] == "CFG-08")
    assert cfg08["gia_tri"] == "25"
    assert cfg08["nguoi_sua"] == ql.ho_ten
    dong = db.get(CauHinh, "CFG-08")
    db.refresh(dong)
    assert dong.nguoi_sua == ql.id
    assert dong.luc is not None


# AC8 – chỉ Quản lý
@pytest.mark.parametrize("vai_tro", ["DIEU_PHOI", "KE_TOAN", "TAI_XE"])
def test_uc07_ac8_chi_quan_ly(client, dang_nhap_voi, db, kho, vai_tro):
    bg = gia(db, kho["TP.HCM"], kho["Cần Thơ"], 1500, date(2026, 10, 1))
    dang_nhap_voi(vai_tro)
    assert client.get("/api/bang-gia").status_code == 403
    assert them(client, kho).status_code == 403
    assert client.patch(f"/api/bang-gia/{bg.id}", json={"don_gia_kg": 1}).status_code == 403
    assert client.get("/api/cau-hinh").status_code == 403
    assert client.put("/api/cau-hinh/CFG-08", json={"gia_tri": "1"}).status_code == 403


def test_uc07_ac8_chua_dang_nhap(client):
    assert client.get("/api/bang-gia").status_code == 401
    assert client.get("/api/cau-hinh").status_code == 401


# CFG-02: mọi vai trò đã đăng nhập đều lấy được số ngày báo trước giấy tờ (UC-27, BR-21)
def test_cau_hinh_ngay_bao_truoc_chua_dang_nhap(client):
    assert client.get("/api/cau-hinh/ngay-bao-truoc").status_code == 401


@pytest.mark.parametrize("vai_tro", ["TAI_XE", "DIEU_PHOI"])
def test_cau_hinh_ngay_bao_truoc_mac_dinh(client, dang_nhap_voi, vai_tro):
    dang_nhap_voi(vai_tro)
    r = client.get("/api/cau-hinh/ngay-bao-truoc")
    assert r.status_code == 200
    assert r.json() == {"ngay_bao_truoc": 30}


def test_cau_hinh_ngay_bao_truoc_theo_cfg02(client, dang_nhap_voi):
    dang_nhap_voi("QUAN_LY")
    assert client.put("/api/cau-hinh/CFG-02", json={"gia_tri": "10"}).status_code == 200
    assert client.get("/api/cau-hinh/ngay-bao-truoc").json() == {"ngay_bao_truoc": 10}
    dang_nhap_voi("TAI_XE")
    r = client.get("/api/cau-hinh/ngay-bao-truoc")
    assert r.status_code == 200
    assert r.json() == {"ngay_bao_truoc": 10}
