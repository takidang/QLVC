# ruff: noqa: F811 – kb là fixture pytest dùng lại từ UC-13
"""Story D1 (nghiệp vụ 0.6): kho, tuyến về, vị trí xe và người, chuyến điều xe, đứt chuỗi, sự cố, khung giờ bắt đầu.

Dùng lại kịch bản UC-13: T01 TP.HCM → Cần Thơ (km = phút), T01-V ngược lại, X1, X4, X5, An, Dũng; mọi xe, tài xế
có kho gốc TP.HCM. Ngày chạy 22/10/2030."""

from datetime import timedelta

import pytest
from sqlalchemy import select

from app.loi import LoiNghiepVu
from app.models import Bai, Chuyen, DonHang, NguoiDung, Nut, TaiXe, Xe
from app.modules.chuyen import service
from app.modules.toi import service as toi_service
from app.modules.toi.service import khung_bat_dau
from app.thoi_gian import bay_gio
from tests.api.test_uc13_ghep_don import ghep, iso, kb, lap, luc  # noqa: F401 (kb là fixture)
from tests.api.test_uc15_chot_chuyen import chot


def nut(db, ten: str) -> int:
    return db.scalar(select(Nut.id).where(Nut.ten == ten))


def dat_goc(db, bang, id_, ten):
    db.get(bang, id_).kho_goc_id = nut(db, ten)
    db.commit()


def lap_r(client, kb, gio=6, xe="x1", tai_xe="an", tuyen="t01", phut=0):
    return client.post(
        "/api/chuyen",
        json={"tuyen_id": kb[tuyen], "khoi_hanh_du_kien": iso(gio, phut), "xe_id": kb[xe], "tai_xe_id": kb[tai_xe]},
    )


def ma_loi(r) -> list[str]:
    return [v["ma"] for v in r.json().get("chi_tiet", [])]


# AC2 – kho
def test_d1_ac2_kho_dia_chi_va_moi_khu_vuc_mot_kho(client, dang_nhap_voi):
    dang_nhap_voi("DIEU_PHOI")
    r = client.post("/api/nut", json={"ten": "Kho Bến Lức", "tinh": "Tây Ninh", "loai": "KHO", "dia_chi": "QL1A"})
    assert r.status_code == 201
    assert (r.json()["dia_chi"], r.json()["trang_thai"]) == ("QL1A", "HOAT_DONG")
    r2 = client.post("/api/nut", json={"ten": "Kho Tân An", "tinh": "tây ninh", "loai": "KHO"})
    assert (r2.status_code, r2.json()["ma"]) == (409, "KHO_TRUNG_KHU_VUC")
    assert client.patch(f"/api/nut/{r.json()['id']}", json={"trang_thai": "NGUNG"}).status_code == 200
    assert client.post("/api/nut", json={"ten": "Kho Tân An", "tinh": "Tây Ninh", "loai": "KHO"}).status_code == 201
    r3 = client.patch(f"/api/nut/{r.json()['id']}", json={"trang_thai": "HOAT_DONG"})  # mở lại: trùng khu vực
    assert (r3.status_code, r3.json()["ma"]) == (409, "KHO_TRUNG_KHU_VUC")


def test_d1_ac2_ngung_kho_tuyen_con_viec_bi_chan(client, dang_nhap_voi, db, kb):
    dang_nhap_voi("DIEU_PHOI")
    tg = nut(db, "Tiền Giang")
    r = client.patch(f"/api/nut/{tg}", json={"trang_thai": "NGUNG"})  # còn đơn Đ4 giao Tiền Giang
    assert (r.status_code, r.json()["ma"]) == (422, "BR-60")
    ben_tre = nut(db, "Bến Tre")
    for d in db.scalars(select(DonHang).where(DonHang.nut_giao_id == ben_tre)):
        d.trang_thai = "HUY"
    db.commit()
    assert client.patch(f"/api/nut/{ben_tre}", json={"trang_thai": "NGUNG"}).status_code == 200  # không còn gì
    lap(client, kb)
    r = client.patch(f"/api/tuyen/{kb['t01']}", json={"trang_thai": "NGUNG"})
    assert (r.status_code, r.json()["ma"]) == (422, "BR-60")


# AC4 – tạo tuyến về
def test_d1_ac4_tao_tuyen_ve(client, dang_nhap_voi, db, kb):
    dang_nhap_voi("DIEU_PHOI")
    r = client.post(f"/api/tuyen/{kb['t01']}/tuyen-ve", json={"ma": "T01-R", "ten": "Cần Thơ – TP.HCM", "dm_dau": 9})
    assert r.status_code == 201, r.text
    ve = r.json()
    assert [n["phut_tu_diem_dau"] for n in ve["nut"]] == [0, 60, 150, 210, 270]
    assert [n["ten"] for n in ve["nut"]][0] == "Cần Thơ"
    assert (ve["dm_dau"], ve["dm_cau_duong"], ve["tuyen_ve_id"]) == (9, 200000, kb["t01"])  # bỏ trống: chép
    assert client.get(f"/api/tuyen/{kb['t01']}").json()["tuyen_ve_id"] == ve["id"]
    r = client.post(f"/api/tuyen/{kb['t01']}/tuyen-ve", json={"ma": "T01-R2", "ten": "x"})
    assert (r.status_code, r.json()["ma"]) == (409, "DA_CO_TUYEN_VE")
    r = client.post(f"/api/tuyen/{kb['t01v']}/tuyen-ve", json={"ma": "T01", "ten": "x"})
    assert (r.status_code, r.json()["ma"]) == (409, "MA_TUYEN_TRUNG")


@pytest.mark.parametrize("vai_tro", ["KE_TOAN", "TAI_XE"])
def test_d1_ac4_phan_quyen(client, dang_nhap_voi, kb, vai_tro):
    dang_nhap_voi(vai_tro)
    assert client.post(f"/api/tuyen/{kb['t01']}/tuyen-ve", json={"ma": "Z", "ten": "Z"}).status_code == 403


# AC6 – lập chuyến phải bắt đầu đúng nơi xe, tài xế đang đứng
def test_d1_ac6_xe_khong_o_kho_dau_bi_chan(client, dang_nhap_voi, db, kb):
    dang_nhap_voi("DIEU_PHOI")
    r = lap_r(client, kb, tuyen="t01v")  # X1, An ở TP.HCM, T01-V đi từ Cần Thơ
    assert (r.status_code, r.json()["ma"]) == (422, "BR-74")
    assert "đang ở kho TP.HCM" in r.json()["chi_tiet"][-1]["thong_diep"]
    dat_goc(db, Xe, kb["x4"], "Cần Thơ")
    r = lap_r(client, kb, xe="x4", tuyen="t01v")  # xe đúng chỗ, An vẫn ở TP.HCM
    assert ma_loi(r) == ["BR-75"]
    dat_goc(db, TaiXe, kb["dung"], "Cần Thơ")
    assert lap_r(client, kb, xe="x4", tai_xe="dung", tuyen="t01v").status_code == 201


def test_d1_ac6_kiem_ca_chuyen_ke_tiep(client, dang_nhap_voi, db, kb):
    dang_nhap_voi("DIEU_PHOI")
    assert lap_r(client, kb, gio=12).status_code == 201  # X1 TP.HCM → Cần Thơ lúc 12:00
    r = lap_r(client, kb, gio=1, tai_xe="dung")  # chèn trước: kết thúc Cần Thơ, chuyến 12:00 lại đi từ TP.HCM
    assert r.status_code == 422
    assert "BR-74" in ma_loi(r)


def test_d1_ac6_xe_o_bai_di_tu_bai(client, dang_nhap_voi, db, kb):
    dang_nhap_voi("DIEU_PHOI")
    db.add(Bai(ten="Bãi xe", nut_id=nut(db, "TP.HCM"), phut_den_kho=30, km_den_kho=10))
    db.get(Xe, kb["x5"]).kho_goc_id = None  # trống = ở bãi
    db.commit()
    r = lap_r(client, kb, xe="x5", tai_xe="dung")
    assert r.status_code == 201, r.text
    c = db.get(Chuyen, r.json()["id"])
    assert (c.tu_bai, c.nut_dau_id) == (True, nut(db, "TP.HCM"))
    # Xe bị chiếm từ giờ rời bãi 05:30: chuyến khác của X5 lúc 05:00–05:40 trùng (BR-16)
    xe = client.get("/api/chuyen/xe-kha-dung", params={"tuyen_id": kb["t01"], "khoi_hanh": iso(6)}).json()
    x5 = next(x for x in xe if x["id"] == kb["x5"])
    assert not x5["kha_dung"]


# AC7 – xe cách 30 phút, người cách 2 giờ (K6, chạy rỗng: hoàn thành 10:30 ở Cần Thơ)
def test_d1_ac7_nguoi_cach_2_gio_xe_cach_30_phut(client, dang_nhap_voi, db, kb):
    dang_nhap_voi("DIEU_PHOI")
    assert lap_r(client, kb).status_code == 201
    r = lap_r(client, kb, gio=12, phut=29, tuyen="t01v")  # An rảnh từ 12:30
    assert ma_loi(r) == ["BR-17"]
    assert lap_r(client, kb, gio=12, phut=30, tuyen="t01v").status_code == 201  # biên nửa mở


def test_d1_ac7_ket_thuc_do_su_co_van_cach_2_gio(client, dang_nhap_voi, db, kb):
    # Review #128: chuyến kết thúc do sự cố 10:30 ở Cần Thơ, lập chuyến kế của An vẫn phải cách 2 giờ (BR-76)
    dang_nhap_voi("DIEU_PHOI")
    c = db.get(Chuyen, lap(client, kb))
    c.trang_thai, c.khoi_hanh_thuc_te, c.ket_thuc_thuc_te = "HOAN_THANH", luc(6), luc(10, 30)
    c.ket_thuc_bat_thuong, c.nut_dung_id = True, nut(db, "Cần Thơ")
    db.commit()
    assert ma_loi(lap_r(client, kb, gio=12, phut=29, tuyen="t01v")) == ["BR-17"]
    assert lap_r(client, kb, gio=12, phut=30, tuyen="t01v").status_code == 201


def test_d1_ac7_doi_nguoi_thi_xe_chi_cho_30_phut(client, dang_nhap_voi, db, kb):
    dang_nhap_voi("DIEU_PHOI")
    dat_goc(db, TaiXe, kb["dung"], "Cần Thơ")
    assert lap_r(client, kb).status_code == 201
    r = lap_r(client, kb, gio=10, phut=59, tai_xe="dung", tuyen="t01v")  # X1 rảnh từ 11:00
    assert "BR-16" in ma_loi(r)
    assert lap_r(client, kb, gio=11, tai_xe="dung", tuyen="t01v").status_code == 201


@pytest.mark.parametrize("su_co", [False, True])
def test_d1_ac7_luc_bat_dau_dung_gio_hoan_thanh_that(db, kb, su_co):
    # C01 xong thật 12:30 (trễ): T01-V của An bắt đầu 14:29 bị chặn, 14:30 được (BR-76 theo giờ thật).
    # Review #128: kết thúc do sự cố cũng phải cách đủ (BR-76 không có ngoại lệ)
    an, x1 = db.get(TaiXe, kb["an"]), db.get(Xe, kb["x1"])
    tham = dict(xe_id=x1.id, tai_xe_id=an.id, dieu_phoi_id=1)
    c01 = Chuyen(
        ma_chuyen="CH-A",
        tuyen_id=kb["t01"],
        khoi_hanh_du_kien=luc(6),
        ket_thuc_du_kien=luc(12, 30),
        hoan_thanh_du_kien=luc(10, 30),
        nut_dau_id=nut(db, "TP.HCM"),
        nut_cuoi_id=nut(db, "Cần Thơ"),
        khoi_hanh_thuc_te=luc(6),
        ket_thuc_thuc_te=luc(12, 30),
        trang_thai="HOAN_THANH",
        ket_thuc_bat_thuong=su_co,
        nut_dung_id=nut(db, "Cần Thơ") if su_co else None,
        **tham,
    )
    c02 = Chuyen(
        ma_chuyen="CH-B",
        tuyen_id=kb["t01v"],
        khoi_hanh_du_kien=luc(13),
        ket_thuc_du_kien=luc(19, 30),
        hoan_thanh_du_kien=luc(17, 30),
        nut_dau_id=nut(db, "Cần Thơ"),
        nut_cuoi_id=nut(db, "TP.HCM"),
        trang_thai="DA_CHOT",
        **tham,
    )
    db.add_all([c01, c02])
    db.commit()
    vp = service.xet_bat_dau(db, c02, x1, an, "An", luc(14, 29))
    assert [v["ma"] for v in vp] == ["BR-17"]
    assert service.xet_bat_dau(db, c02, x1, an, "An", luc(14, 30)) == []


# AC8 – chuyến điều xe
def test_d1_ac8_chuyen_dieu_xe(client, dang_nhap_voi, db, kb):
    dang_nhap_voi("DIEU_PHOI")
    vao = {
        "xe_id": kb["x1"],
        "tai_xe_id": kb["an"],
        "khoi_hanh_du_kien": iso(6),
        "den_nut_id": nut(db, "Cần Thơ"),
        "phut_du_kien": 270,
        "km_du_kien": 170,
        "ly_do": "Đưa xe về Cần Thơ nhận hàng",
    }
    r = client.post("/api/chuyen/dieu-xe", json=vao)
    assert r.status_code == 201, r.text
    assert (r.json()["ma_tuyen"], r.json()["trang_thai"], r.json()["tuyen_id"]) == ("ĐIỀU XE", "DA_CHOT", None)
    c = db.get(Chuyen, r.json()["id"])
    assert (c.loai, c.chay_rong, c.dm_dau_chot) == ("DIEU_XE", True, 0)
    r2 = ghep(client, c.id, kb["d1"])  # không có đơn
    assert (r2.status_code, r2.json()["ma"]) == (409, "BR-09")
    # Sau chuyến: X1 ở Cần Thơ, T01-V của X1 với Dũng (ở Cần Thơ) lập được
    dat_goc(db, TaiXe, kb["dung"], "Cần Thơ")
    assert lap_r(client, kb, gio=12, tai_xe="dung", tuyen="t01v").status_code == 201
    assert (
        client.get("/api/chuyen", params={"ngay": "2030-10-22"}).status_code == 200
    )  # danh sách chịu chuyến không tuyến
    assert client.get(f"/api/chuyen/{c.id}").status_code == 200


@pytest.mark.parametrize(
    "doi, ma",
    [({"phut_du_kien": 0}, 400), ({"km_du_kien": -1}, 400), ({"den_nut_id": "TP.HCM"}, 422)],
)
def test_d1_ac8_du_lieu_sai(client, dang_nhap_voi, db, kb, doi, ma):
    dang_nhap_voi("DIEU_PHOI")
    vao = {
        "xe_id": kb["x1"],
        "tai_xe_id": kb["an"],
        "khoi_hanh_du_kien": iso(6),
        "den_nut_id": nut(db, "Cần Thơ"),
        "phut_du_kien": 270,
        "km_du_kien": 170,
        "ly_do": "x",
    }
    if doi.get("den_nut_id") == "TP.HCM":
        doi = {"den_nut_id": nut(db, "TP.HCM")}  # trùng nơi đang đứng
    assert client.post("/api/chuyen/dieu-xe", json=vao | doi).status_code == ma


def test_d1_ac8_dieu_xe_tu_bai_tai_xe_o_kho_gan_bai(client, dang_nhap_voi, db, kb):
    dang_nhap_voi("DIEU_PHOI")
    db.add(Bai(ten="Bãi xe", nut_id=nut(db, "TP.HCM"), phut_den_kho=30, km_den_kho=10))
    db.commit()
    xe_ve_bai = {"doi_tuong": "XE", "doi_tuong_id": kb["x1"], "nut_id": None, "ly_do": "Đậu bãi"}
    assert client.post("/api/vi-tri/chinh", json=xe_ve_bai).status_code == 201
    vao = {
        "xe_id": kb["x1"],
        "tai_xe_id": kb["an"],  # An ở kho TP.HCM, kho gắn bãi: nhận xe ở bãi được như lập chuyến thường
        "khoi_hanh_du_kien": iso(6),
        "den_nut_id": nut(db, "Cần Thơ"),
        "phut_du_kien": 300,
        "km_du_kien": 180,
        "ly_do": "Đưa xe xuống Cần Thơ",
    }
    r = client.post("/api/chuyen/dieu-xe", json=vao)
    assert r.status_code == 201, r.text
    c = db.get(Chuyen, r.json()["id"])
    assert (c.tu_bai, c.nut_dau_id) == (True, None)
    assert c.hoan_thanh_du_kien == luc(11)  # phút nhập tay đã tính từ bãi, không cộng thêm đường bãi
    assert "DUT_CHUOI" not in (client.get(f"/api/chuyen/{c.id}").json()["co"] or [])
    # Xe bị đưa đi chỗ khác trước giờ chạy: chuyến điều xe từ bãi phải bị gắn cờ đứt chuỗi (BR-78)
    xe_o_ct = xe_ve_bai | {"nut_id": nut(db, "Cần Thơ"), "ly_do": "Kéo xuống Cần Thơ"}
    assert client.post("/api/vi-tri/chinh", json=xe_o_ct).status_code == 201
    assert "DUT_CHUOI" in client.get(f"/api/chuyen/{c.id}").json()["co"]


# AC9 – chỉnh vị trí tay
def test_d1_ac9_chinh_vi_tri(client, dang_nhap_voi, db, kb):
    dang_nhap_voi("DIEU_PHOI")
    vao = {"doi_tuong": "TAI_XE", "doi_tuong_id": kb["an"], "nut_id": nut(db, "Cần Thơ"), "ly_do": "Đi xe khách về"}
    r = client.post("/api/vi-tri/chinh", json=vao)
    assert r.status_code == 201, r.text
    assert (r.json()["loai"], r.json()["noi"]) == ("KHO", "kho Cần Thơ")
    assert client.post("/api/vi-tri/chinh", json=vao | {"ly_do": " "}).status_code == 400
    c = db.get(Chuyen, lap(client, kb, xe="x4", tai_xe="dung"))
    c.trang_thai = "DANG_CHAY"
    db.commit()
    r = client.post("/api/vi-tri/chinh", json=vao | {"doi_tuong_id": kb["dung"]})
    assert (r.status_code, r.json()["ma"]) == (422, "BR-77")


@pytest.mark.parametrize("vai_tro", ["KE_TOAN", "TAI_XE"])
def test_d1_ac9_phan_quyen(client, dang_nhap_voi, kb, vai_tro):
    dang_nhap_voi(vai_tro)
    vao = {"doi_tuong": "XE", "doi_tuong_id": kb["x1"], "nut_id": None, "ly_do": "x"}
    assert client.post("/api/vi-tri/chinh", json=vao).status_code == 403
    assert client.get("/api/vi-tri", params={"doi_tuong": "XE", "doi_tuong_id": kb["x1"]}).status_code == 403


# AC10 – đứt chuỗi
def test_d1_ac10_huy_chuyen_truoc_thi_chuyen_sau_dut_chuoi(client, dang_nhap_voi, db, kb):
    dang_nhap_voi("DIEU_PHOI")
    dat_goc(db, TaiXe, kb["dung"], "Cần Thơ")
    dat_goc(db, Xe, kb["x4"], "Cần Thơ")
    c01 = lap(client, kb)
    c02 = lap(client, kb, gio=13, tai_xe="dung", tuyen="t01v")  # X1 về từ Cần Thơ sau C01
    assert "DUT_CHUOI" not in (client.get(f"/api/chuyen/{c02}").json()["co"] or [])
    assert client.post(f"/api/chuyen/{c01}/huy", json={"ly_do": "Khách hoãn"}).status_code == 200  # không bị chặn
    assert "DUT_CHUOI" in client.get(f"/api/chuyen/{c02}").json()["co"]
    r = chot(client, c02, xac_nhan_chay_rong=True, kho_cuoi_id=nut(db, "TP.HCM"))
    assert r.status_code == 422 and "BR-74" in ma_loi(r)
    doi = {"xe_id": kb["x4"], "tai_xe_id": kb["dung"]}
    assert client.put(f"/api/chuyen/{c02}/phan-cong", json=doi).status_code == 200
    assert "DUT_CHUOI" not in client.get(f"/api/chuyen/{c02}").json()["co"]


# AC11 – kết thúc do sự cố
def test_d1_ac11_su_co_chon_noi_dung_hang_tren_xe(client, dang_nhap_voi, db, kb):
    dang_nhap_voi("DIEU_PHOI")
    c01 = lap(client, kb)
    assert ghep(client, c01, kb["d1"]).status_code == 200
    c = db.get(Chuyen, c01)
    c.trang_thai, c.khoi_hanh_thuc_te = "DANG_CHAY", luc(6)
    db.get(DonHang, kb["d1"]).trang_thai = "DA_LAY"
    db.commit()
    r = client.post(f"/api/chuyen/{c01}/ket-thuc-su-co", json={"ly_do": "Hỏng hộp số"})
    assert r.status_code == 400  # thiếu nơi dừng
    vl = nut(db, "Vĩnh Long")
    r = client.post(f"/api/chuyen/{c01}/ket-thuc-su-co", json={"ly_do": "Hỏng hộp số", "nut_dung_id": vl})
    assert r.status_code == 200, r.text
    db.expire_all()
    assert db.get(DonHang, kb["d1"]).xe_giu_id == kb["x1"]
    v = client.get("/api/vi-tri", params={"doi_tuong": "XE", "doi_tuong_id": kb["x1"], "luc": iso(20)}).json()
    assert (v["loai"], v["nut_id"]) == ("KHO", vl)
    r = lap_r(client, kb, gio=20)  # X1 còn hàng trên xe
    assert "BR-68" in ma_loi(r)
    # Kéo xe về Cần Thơ rồi dỡ hàng, kho ký giữ
    vao = {"doi_tuong": "XE", "doi_tuong_id": kb["x1"], "nut_id": nut(db, "Cần Thơ"), "ly_do": "Kéo về sửa"}
    assert client.post("/api/vi-tri/chinh", json=vao).status_code == 201
    r = client.post("/api/vi-tri/do-hang", json={"xe_id": kb["x1"], "nut_id": vl})  # xe không ở Vĩnh Long nữa
    assert (r.status_code, r.json()["ma"]) == (422, "BR-69")
    r = client.post("/api/vi-tri/do-hang", json={"xe_id": kb["x1"], "nut_id": nut(db, "Cần Thơ")})
    assert (r.status_code, r.json()["so_don"]) == (200, 1)
    db.expire_all()
    d1 = db.get(DonHang, kb["d1"])
    assert (d1.xe_giu_id, d1.nut_giu_id) == (None, nut(db, "Cần Thơ"))


def test_d1_ac11_do_hang_o_kho_ngoai_tuyen_van_mo_duoc_chuyen(client, dang_nhap_voi, db, kb):
    # Review #128: xe sự cố được kéo về kho không thuộc tuyến (Bến Tre) rồi dỡ hàng. Mở lại chuyến không được 500
    dang_nhap_voi("DIEU_PHOI")
    c01 = lap(client, kb)
    assert ghep(client, c01, kb["d1"]).status_code == 200
    c = db.get(Chuyen, c01)
    c.trang_thai, c.khoi_hanh_thuc_te = "DANG_CHAY", luc(6)
    db.get(DonHang, kb["d1"]).trang_thai = "DA_LAY"
    db.commit()
    vao = {"ly_do": "Hỏng hộp số", "nut_dung_id": nut(db, "Vĩnh Long")}
    assert client.post(f"/api/chuyen/{c01}/ket-thuc-su-co", json=vao).status_code == 200
    bt = nut(db, "Bến Tre")
    vao = {"doi_tuong": "XE", "doi_tuong_id": kb["x1"], "nut_id": bt, "ly_do": "Kéo về sửa"}
    assert client.post("/api/vi-tri/chinh", json=vao).status_code == 201
    assert client.post("/api/vi-tri/do-hang", json={"xe_id": kb["x1"], "nut_id": bt}).status_code == 200
    r = client.get(f"/api/chuyen/{c01}")
    assert r.status_code == 200, r.text
    assert [d["ma_don"] for d in r.json()["don"]] == [db.get(DonHang, kb["d1"]).ma_don]  # đơn vẫn thuộc chuyến
    tai_xe = db.get(NguoiDung, db.get(TaiXe, kb["an"]).nguoi_dung_id)
    assert toi_service.chi_tiet(db, tai_xe, c01)["id"] == c01  # màn tài xế


# AC12 – khung giờ bắt đầu (BR-26)
def test_d1_ac12_khung_gio_bat_dau(client, dang_nhap_voi, db, kb):
    gio = bay_gio().replace(second=0, microsecond=0) + timedelta(days=1)
    c = Chuyen(
        ma_chuyen="CH-K",
        tuyen_id=kb["t01"],
        xe_id=kb["x1"],
        tai_xe_id=kb["an"],
        khoi_hanh_du_kien=gio,
        ket_thuc_du_kien=gio + timedelta(hours=6),
        trang_thai="DA_CHOT",
        dieu_phoi_id=1,
    )
    db.add(c)
    db.commit()
    for lech, duoc in ((-31, False), (-30, True), (120, True), (121, False)):
        if duoc:
            khung_bat_dau(db, c, gio + timedelta(minutes=lech))
        else:
            with pytest.raises(LoiNghiepVu, match="ngoài khung"):
                khung_bat_dau(db, c, gio + timedelta(minutes=lech))
    # Đi từ bãi 30′: khung tính theo giờ rời bãi
    db.add(Bai(ten="Bãi xe", nut_id=nut(db, "TP.HCM"), phut_den_kho=30, km_den_kho=10))
    c.tu_bai = True
    db.commit()
    khung_bat_dau(db, c, gio - timedelta(minutes=60))  # rời bãi dự kiến −30′, sớm 30′
    with pytest.raises(LoiNghiepVu):
        khung_bat_dau(db, c, gio + timedelta(minutes=91))
    # Điều phối xác nhận thì ngoài khung vẫn bắt đầu được
    dang_nhap_voi("DIEU_PHOI")
    assert client.get(f"/api/chuyen/{c.id}").json()["cho_bat_dau_ngoai_khung"] is False
    r = client.post(f"/api/chuyen/{c.id}/cho-bat-dau", json={"ly_do": "Kẹt phà"})
    assert r.status_code == 200
    assert r.json()["cho_bat_dau_ngoai_khung"] is True  # giao diện đổi nút thành "Đã cho bắt đầu"
    db.expire_all()
    khung_bat_dau(db, db.get(Chuyen, c.id), gio + timedelta(hours=5))


# AC13 – kho cuối lúc chốt
def test_d1_ac13_kho_cuoi_luc_chot(client, dang_nhap_voi, db, kb):
    dang_nhap_voi("DIEU_PHOI")
    c01 = lap(client, kb)
    assert ghep(client, c01, kb["d4"]).status_code == 200  # giao Tiền Giang
    r = chot(client, c01, xac_nhan_lai_am=True, kho_cuoi_id=nut(db, "Long An"))
    assert (r.status_code, r.json()["ma"]) == (422, "KHO_CUOI_SAI")  # gần hơn kho giao xa nhất
    r = chot(client, c01, xac_nhan_lai_am=True)
    assert r.status_code == 200, r.text
    c = db.get(Chuyen, c01)
    assert c.nut_cuoi_id == nut(db, "Tiền Giang")
    # Định mức theo đoạn 120/270 km (km = phút trong kịch bản này): dầu 245.000, cầu đường 89.000
    assert (c.dm_dau_chot, c.dm_cau_duong_chot, c.dm_boc_xep_chot) == (245000, 89000, 250000)


# TC6-BR53-01: trần tạm ứng là định mức theo đoạn đã chốt (584.000 ở kịch bản km = phút), không phải định mức cả tuyến
def test_d1_br53_tam_ung_theo_dinh_muc_doan(client, dang_nhap_voi, db, kb):
    dang_nhap_voi("DIEU_PHOI")
    c01 = lap(client, kb)
    assert ghep(client, c01, kb["d4"]).status_code == 200  # kết thúc ở Tiền Giang
    assert chot(client, c01, xac_nhan_lai_am=True).status_code == 200
    dang_nhap_voi("KE_TOAN")
    tam_ung = f"/api/chuyen/{c01}/tam-ung"
    r = client.post(tam_ung, json={"so_tien": 584_001, "hinh_thuc": "TIEN_MAT"})
    assert (r.status_code, r.json()["ma"]) == (422, "BR-53")
    assert client.post(tam_ung, json={"so_tien": 584_000, "hinh_thuc": "TIEN_MAT"}).status_code == 201


# Phân quyền các API mới khác (TC6-BR57-01): chỉ Điều phối (Quản lý kế thừa)
@pytest.mark.parametrize("vai_tro", ["KE_TOAN", "TAI_XE"])
def test_d1_phan_quyen_api_moi(client, dang_nhap_voi, db, kb, vai_tro):
    dang_nhap_voi(vai_tro)
    hcm = nut(db, "TP.HCM")
    assert client.post("/api/nut", json={"ten": "Kho Z", "tinh": "Long An", "loai": "KHO"}).status_code == 403
    assert client.patch(f"/api/nut/{hcm}", json={"trang_thai": "NGUNG"}).status_code == 403
    vao = {"xe_id": kb["x1"], "tai_xe_id": kb["an"], "den_nut_id": nut(db, "Cần Thơ"), "khoi_hanh_du_kien": iso(6)}
    assert client.post("/api/chuyen/dieu-xe", json=vao).status_code == 403
    assert client.post("/api/vi-tri/do-hang", json={"xe_id": kb["x1"], "nut_id": hcm}).status_code == 403
    assert client.post("/api/chuyen/1/cho-bat-dau", json={"ly_do": "x"}).status_code == 403


# AC14 (phần máy chủ) – ô chọn xe, tài xế khi lập chuyến hiện nơi đứng và lý do bị loại BR-74, 75
def test_d1_ac14_kha_dung_hien_vi_tri_va_ly_do(client, dang_nhap_voi, db, kb):
    dang_nhap_voi("DIEU_PHOI")
    dat_goc(db, Xe, kb["x4"], "Cần Thơ")
    q = {"tuyen_id": kb["t01v"], "khoi_hanh": iso(6)}  # T01-V đi từ Cần Thơ
    xe = {x["id"]: x for x in client.get("/api/chuyen/xe-kha-dung", params=q).json()}
    assert (xe[kb["x4"]]["vi_tri"], xe[kb["x4"]]["kha_dung"]) == ("kho Cần Thơ", True)
    assert xe[kb["x1"]]["vi_tri"] == "kho TP.HCM"
    assert [v["ma"] for v in xe[kb["x1"]]["ly_do"]] == ["BR-74"]
    tx = {t["id"]: t for t in client.get("/api/chuyen/tai-xe-kha-dung", params=q | {"xe_id": kb["x4"]}).json()}
    assert tx[kb["an"]]["vi_tri"] == "kho TP.HCM"
    assert "BR-75" in [v["ma"] for v in tx[kb["an"]]["ly_do"]]
    dat_goc(db, TaiXe, kb["an"], "Cần Thơ")
    tx = {t["id"]: t for t in client.get("/api/chuyen/tai-xe-kha-dung", params=q | {"xe_id": kb["x4"]}).json()}
    assert tx[kb["an"]]["kha_dung"] is True
