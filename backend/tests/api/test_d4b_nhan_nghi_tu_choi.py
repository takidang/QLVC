"""Story D4 PR B qua API: sửa giờ lái thật (AC10, BR-83), nhận / nghỉ (AC11, BR-85), gợi ý tài xế cũ (AC12, BR-86, 87),
từ chối chuyến (AC13, BR-87), xe chờ và hàng chờ chiều về (AC14, BR-101). Dữ liệu dùng chung với PR A (fixture `kb`)."""

from decimal import Decimal

import pytest
from sqlalchemy import select

from app.models import Chuyen, DonHang, KhachHang, LichSuTrangThai, TuChoiChuyen
from app.modules.chuyen import nhan_nghi, service
from tests.api.test_d4_gio_lai_bo_loc import ds_tai_xe, dung_kb, lap, ngay


@pytest.fixture
def kb(db):
    return dung_kb(db)


@pytest.fixture
def gio(monkeypatch):
    """Đặt "bây giờ" cho mọi chỗ PR B đọc giờ."""

    def dat(t):
        monkeypatch.setattr(service, "bay_gio", lambda: t)
        monkeypatch.setattr(nhan_nghi, "bay_gio", lambda: t)

    return dat


def dn(client, ten):
    r = client.post("/api/auth/dang-nhap", json={"ten_dang_nhap": ten, "mat_khau": "matkhau123"})
    assert r.status_code == 200, r.text


def an_xong(kb, tiep_tuc=None, ket_thuc=None):
    """An chạy T01 TP.HCM → Cần Thơ, dự kiến 06:00, thật 07:30 → 12:00 (lái 270′, đã xong, xe X1)."""
    c = kb["chuyen"](kb["an"], kb["t01"], ngay(6), "HOAN_THANH", thuc=(ngay(7, 30), ket_thuc or ngay(12)))
    c.tiep_tuc = tiep_tuc
    return c


def ten_dang_ky(ds, ten):
    return next(x for x in ds if x["ho_ten"] == ten)


# ---------- AC10 – BR-83 ----------


def test_d4_ac10_sua_gio_lai_that(client, dang_nhap_voi, kb, db):
    c = an_xong(kb)
    db.commit()
    dang_nhap_voi("DIEU_PHOI")
    goc = client.get(f"/api/chuyen/{c.id}").json()["gio_lai_that"]
    assert goc["du_kien"] == 270 and goc["sua"] is None
    truoc = ten_dang_ky(ds_tai_xe(client, kb, kb["t01v"], ngay(14), kb["x2"]), "An")["phut_lai_con"]
    assert truoc == int(600 - 270 - goc["tinh"])  # BR-18 dùng giờ lái thật

    # Thiếu lý do → 400 (dữ liệu vào sai, quy ước api.md); có lý do → lưu, ghi lịch sử
    assert client.put(f"/api/chuyen/{c.id}/gio-lai-that", json={"phut": 200, "ly_do": "  "}).status_code == 400
    r = client.put(f"/api/chuyen/{c.id}/gio-lai-that", json={"phut": 200, "ly_do": "Kẹt xe, đứng yên 2 giờ"})
    assert r.status_code == 200, r.text
    assert r.json()["gio_lai_that"] == {"du_kien": 270, "tinh": 200.0, "sua": 200}
    ls = db.scalars(select(LichSuTrangThai).where(LichSuTrangThai.doi_tuong_id == c.id)).all()
    assert any("BR-83" in x.ly_do and "Kẹt xe" in x.ly_do for x in ls)
    # BR-18 dùng số đã sửa: 600 − (200 + 270)
    assert ten_dang_ky(ds_tai_xe(client, kb, kb["t01v"], ngay(14), kb["x2"]), "An")["phut_lai_con"] == 130


def test_d4_ac10_chua_xong_va_phan_quyen(client, dang_nhap_voi, kb):
    c = kb["chuyen"](kb["an"], kb["t01"], ngay(6))
    dang_nhap_voi("DIEU_PHOI")
    r = client.put(f"/api/chuyen/{c.id}/gio-lai-that", json={"phut": 200, "ly_do": "x"})
    assert r.status_code == 422 and r.json()["ma"] == "BR-83"
    for vai in ("KE_TOAN", "TAI_XE"):
        dang_nhap_voi(vai)
        assert client.put(f"/api/chuyen/{c.id}/gio-lai-that", json={"phut": 1, "ly_do": "x"}).status_code == 403


# ---------- AC11 – BR-85 ----------


def test_d4_ac11_hoi_va_tra_loi_chay_tiep(client, kb, db, gio):
    c = an_xong(kb)
    db.commit()
    gio(ngay(12, 29))
    dn(client, "an")
    r = client.get("/api/toi/nhan-chuyen").json()
    assert r["trang_thai"] == "CHO_TRA_LOI" and r["hoi"]["chuyen_id"] == c.id
    r = client.post(f"/api/toi/chuyen/{c.id}/tiep-tuc", json={"chay_tiep": True})
    assert r.status_code == 200 and r.json()["trang_thai"] == "SAN_SANG"
    assert client.post(f"/api/toi/chuyen/{c.id}/tiep-tuc", json={"chay_tiep": False}).status_code == 409


def test_d4_ac11_qua_30_phut_thi_nghi(client, kb, db, gio):
    c = an_xong(kb)
    db.commit()
    gio(ngay(12, 30))
    dn(client, "an")
    r = client.get("/api/toi/nhan-chuyen").json()
    assert r["trang_thai"] == "NGHI" and r["hoi"] is None and r["nghi_den"] is not None
    r = client.post(f"/api/toi/chuyen/{c.id}/tiep-tuc", json={"chay_tiep": True})
    assert r.status_code == 422 and r.json()["ma"] == "BR-85"


def test_d4_ac11_het_gio_lai_khong_hoi(client, dang_nhap_voi, kb, db, gio):
    """Giờ lái thật đã sửa thành 600′ (đủ CFG-07 10 giờ) → nghỉ, không hỏi."""
    c = an_xong(kb)
    c.phut_lai_sua = 600
    db.commit()
    gio(ngay(12, 5))
    dn(client, "an")
    assert client.get("/api/toi/nhan-chuyen").json()["trang_thai"] == "NGHI"
    assert client.post(f"/api/toi/chuyen/{c.id}/tiep-tuc", json={"chay_tiep": True}).status_code == 422


def test_d4_ac11_tai_xe_khac_tra_loi_thay_404(client, kb, db, gio):
    c = an_xong(kb)
    db.commit()
    gio(ngay(12, 5))
    dn(client, "hoa")
    assert client.post(f"/api/toi/chuyen/{c.id}/tiep-tuc", json={"chay_tiep": True}).status_code == 404


def test_d4_ac11_bam_san_sang_tai_xe_va_dieu_phoi_bam_ho(client, dang_nhap_voi, kb, db, gio):
    an_xong(kb, "NGHI")
    db.commit()
    gio(ngay(13))
    dn(client, "an")
    assert client.get("/api/toi/nhan-chuyen").json()["trang_thai"] == "NGHI"
    assert client.post("/api/toi/san-sang").json()["trang_thai"] == "SAN_SANG"

    # Hòa nghỉ; Điều phối bấm hộ qua điện thoại
    kb["chuyen"](kb["hoa"], kb["t01"], ngay(6), "HOAN_THANH", thuc=(ngay(6), ngay(12))).tiep_tuc = "NGHI"
    db.commit()
    dang_nhap_voi("TAI_XE")
    assert client.post(f"/api/chuyen/tai-xe/{kb['hoa'].id}/san-sang").status_code == 403
    dang_nhap_voi("DIEU_PHOI")
    assert client.post(f"/api/chuyen/tai-xe/{kb['hoa'].id}/san-sang").status_code == 204
    ls = db.scalars(select(LichSuTrangThai).where(LichSuTrangThai.doi_tuong == "TAI_XE")).all()
    assert any(x.doi_tuong_id == kb["hoa"].id and "qua điện thoại" in x.ly_do for x in ls)
    db.expire_all()
    assert service.trang_thai_nhan(db, kb["hoa"].id)[0] == "SAN_SANG"


# ---------- AC12 – BR-86, 87 ----------


def test_d4_ac12_goi_y_tai_xe_cu(client, dang_nhap_voi, kb, db, gio):
    """TC6-BR86-01: lập T01-V từ Cần Thơ; An "chạy tiếp" → gợi ý, sớm nhất 14:00."""
    an_xong(kb, "CHAY_TIEP")
    db.commit()
    gio(ngay(12, 10))
    dang_nhap_voi("DIEU_PHOI")
    ds = ds_tai_xe(client, kb, kb["t01v"], ngay(14), kb["x2"])
    an = ds[0]
    assert an["ho_ten"] == "An" and an["goi_y"] and an["kha_dung"]
    assert an["som_nhat"].startswith("2030-10-22T07:00")  # 14:00 giờ VN
    assert not ten_dang_ky(ds, "Hòa")["goi_y"]
    # Điều phối vẫn chọn người khác
    assert lap(client, kb, kb["t01v"], ngay(14), kb["x2"], kb["hoa"]).status_code == 201


def test_d4_ac12_an_nghi_khong_goi_y_va_hien_ly_do(client, dang_nhap_voi, kb, db, gio):
    an_xong(kb, "NGHI")
    db.commit()
    gio(ngay(12, 10))
    dang_nhap_voi("DIEU_PHOI")
    an = ten_dang_ky(ds_tai_xe(client, kb, kb["t01v"], ngay(14), kb["x2"]), "An")
    assert not an["goi_y"] and not an["kha_dung"] and an["trang_thai_nhan"] == "NGHI"
    assert any(v["ma"] == "BR-87" and "đang nghỉ" in v["thong_diep"] for v in an["ly_do"])
    assert not any("(BR-" in v["thong_diep"] for v in an["ly_do"])  # review #134: mã chỉ hiện một lần (từ `ma`)
    r = lap(client, kb, kb["t01v"], ngay(14), kb["x2"], kb["an"])
    assert r.status_code == 422 and "BR-87" in r.text  # người nghỉ không xếp được


# ---------- AC13 – BR-87 ----------


def test_d4_ac13_tai_xe_tu_choi_dieu_phoi_xac_nhan_kem_nguoi_thay(client, dang_nhap_voi, kb, db):
    lap_ = kb["chuyen"](kb["an"], kb["t01v"], ngay(14, them=1))
    c = kb["chuyen"](kb["an"], kb["t01v"], ngay(14), "DA_CHOT")
    dn(client, "an")
    # Chuyến Đang lập tài xế chưa thấy (BR-58) → 404, Điều phối ghi hộ
    assert client.post(f"/api/toi/chuyen/{lap_.id}/tu-choi", json={"ly_do": "Ốm"}).status_code == 404
    assert client.post(f"/api/toi/chuyen/{c.id}/tu-choi", json={"ly_do": " "}).status_code == 400
    assert client.post(f"/api/toi/chuyen/{c.id}/tu-choi", json={"ly_do": "Ốm sốt"}).status_code == 204
    assert client.get(f"/api/toi/chuyen/{c.id}").json()["tu_choi_cho"] is True
    assert client.post(f"/api/toi/chuyen/{c.id}/tu-choi", json={"ly_do": "Ốm"}).status_code == 409
    dn(client, "binh")
    assert client.post(f"/api/toi/chuyen/{c.id}/tu-choi", json={"ly_do": "Mệt"}).status_code == 404

    dang_nhap_voi("DIEU_PHOI")
    ct = client.get(f"/api/chuyen/{c.id}").json()
    assert ct["tu_choi"]["ten_tai_xe"] == "An" and not ct["tu_choi"]["qua_dien_thoai"]
    tb = client.get("/api/thong-bao").json()
    assert any(t["loai"] == "TU_CHOI_CHUYEN" and t["doi_tuong"]["id"] == c.id for t in tb["thong_bao"])
    # Người thay không đạt bộ lọc (Bình ở TP.HCM, BR-75) → 422; chọn lại chính An → 422
    r = client.post(f"/api/chuyen/{c.id}/tu-choi/xac-nhan", json={"tai_xe_id": kb["binh"].id})
    assert r.status_code == 422 and r.json()["chi_tiet"]
    r = client.post(f"/api/chuyen/{c.id}/tu-choi/xac-nhan", json={"tai_xe_id": kb["an"].id})
    assert r.status_code == 422
    r = client.post(f"/api/chuyen/{c.id}/tu-choi/xac-nhan", json={"tai_xe_id": kb["hoa"].id})
    assert r.status_code == 200, r.text
    assert r.json()["tu_choi"] is None
    db.refresh(c)
    assert c.tai_xe_id == kb["hoa"].id
    t = db.scalar(select(TuChoiChuyen).where(TuChoiChuyen.chuyen_id == c.id))
    assert t.ket_qua == "CHAP_NHAN" and t.tai_xe_thay_id == kb["hoa"].id and t.ly_do == "Ốm sốt"
    ls = db.scalars(select(LichSuTrangThai).where(LichSuTrangThai.doi_tuong_id == c.id)).all()
    assert any("BR-87" in x.ly_do for x in ls)


def test_d4_ac13_ghi_ho_da_chot_va_bac(client, dang_nhap_voi, kb, db):
    c = kb["chuyen"](kb["an"], kb["t01v"], ngay(14), "DA_CHOT")
    dang_nhap_voi("DIEU_PHOI")
    assert client.post(f"/api/chuyen/{c.id}/tu-choi/bac").status_code == 409  # chưa có từ chối
    r = client.post(f"/api/chuyen/{c.id}/tu-choi", json={"ly_do": "Báo qua điện thoại: mệt"})
    assert r.status_code == 200 and r.json()["tu_choi"]["qua_dien_thoai"] is True
    r = client.post(f"/api/chuyen/{c.id}/tu-choi/bac")
    assert r.status_code == 200 and r.json()["tu_choi"] is None
    db.refresh(c)
    assert c.tai_xe_id == kb["an"].id and c.trang_thai == "DA_CHOT"
    # Đã chốt vẫn đổi được người khi xác nhận (quyết định 14)
    client.post(f"/api/chuyen/{c.id}/tu-choi", json={"ly_do": "Ốm"})
    r = client.post(f"/api/chuyen/{c.id}/tu-choi/xac-nhan", json={"tai_xe_id": kb["hoa"].id})
    assert r.status_code == 200, r.text
    db.refresh(c)
    assert c.tai_xe_id == kb["hoa"].id and c.trang_thai == "DA_CHOT"


def test_d4_ac13_chuyen_dang_chay_va_phan_quyen(client, dang_nhap_voi, kb):
    c = kb["chuyen"](kb["an"], kb["t01v"], ngay(14), "DANG_CHAY", thuc=(ngay(14), None))
    dn(client, "an")
    r = client.post(f"/api/toi/chuyen/{c.id}/tu-choi", json={"ly_do": "Ốm"})
    assert r.status_code == 422 and r.json()["ma"] == "BR-87"
    dang_nhap_voi("DIEU_PHOI")
    assert client.post(f"/api/chuyen/{c.id}/tu-choi", json={"ly_do": "Ốm"}).status_code == 422
    dang_nhap_voi("KE_TOAN")
    assert client.post(f"/api/chuyen/{c.id}/tu-choi", json={"ly_do": "Ốm"}).status_code == 403
    assert client.post(f"/api/chuyen/{c.id}/tu-choi/xac-nhan", json={"tai_xe_id": 1}).status_code == 403


# ---------- AC14 – BR-101 ----------


def test_d4_ac14_xe_cho(client, dang_nhap_voi, kb, db, gio):
    """TC6-BR101-01: X1 xong chuyến ở Cần Thơ 12:00, không chuyến kế, không đơn về."""
    an_xong(kb)
    db.commit()
    gio(ngay(15))
    dang_nhap_voi("DIEU_PHOI")
    r = client.get("/api/chuyen/xe-cho")
    assert r.status_code == 200
    x1 = next(x for x in r.json() if x["bien_so"] == "51C-111.11")
    assert x1["kho"] == "kho Cần Thơ" and x1["phut_cho"] == 180 and x1["don_cho_tai_kho"] == 0
    assert x1["kho_gan"] == [{"tuyen": "T01-V", "kho": "TP.HCM", "don_cho": 0, "chi_phi_chay_rong": 750000}]
    assert not any("moc" in k or "han" in k for k in x1)  # không đặt mốc giờ
    for vai in ("TAI_XE", "KE_TOAN"):
        dang_nhap_voi(vai)
        assert client.get("/api/chuyen/xe-cho").status_code == 403


def test_d4_ac14_hang_cho_chieu_ve_khi_chot(client, dang_nhap_voi, kb, db):
    c = kb["chuyen"](kb["binh"], kb["t01"], ngay(6), x=kb["x1"])
    kh = KhachHang(ten="Khách D4", sdt="0901000000")
    db.add(kh)
    db.flush()
    ct, hcm = c.nut_cuoi_id, c.nut_dau_id
    for i, (lay, giao) in enumerate([(ct, hcm), (ct, hcm), (hcm, ct)]):  # 2 đơn ở Cần Thơ về TP.HCM, 1 đơn chiều đi
        db.add(
            DonHang(
                ma_don=f"DH-D4-{i}",
                khach_hang_id=kh.id,
                kg=Decimal(100),
                m3=Decimal(1),
                so_kien=1,
                nut_lay_id=lay,
                sdt_lay="0901116789",
                nut_giao_id=giao,
                nguoi_nhan="Chị Lan",
                sdt_nhan="0907778888",
                han_giao=ngay(18, them=1),
                don_gia_chot=1000,
                cuoc_toi_thieu_chot=50000,
                he_so_quy_doi_chot=333,
                lam_tron_chot=1000,
                kl_tinh_cuoc=Decimal(100),
                cuoc_tinh=100000,
                trang_thai="CHO_GHEP",
            )
        )
    db.commit()
    dang_nhap_voi("DIEU_PHOI")
    r = client.post(f"/api/chuyen/{c.id}/chot", json={"xac_nhan_chay_rong": True, "kho_cuoi_id": ct})
    assert r.status_code == 200, r.text
    assert r.json()["don_cho_chieu_ve"] == 2
    db.expire_all()
    assert db.get(Chuyen, c.id).trang_thai == "DA_CHOT"
