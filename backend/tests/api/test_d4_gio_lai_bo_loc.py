"""Story D4 (PR A) qua API: BR-84 lúc chốt và bắt đầu (AC5), giờ làm việc chỉ cảnh báo (AC6), danh sách tài xế BR-110
(AC7), xếp không vượt bộ lọc và phân quyền (AC8). Logic từng quy tắc ở tests/unit/test_d4_gio_lai.py."""

from datetime import datetime, timedelta

import pytest

from app.auth.bao_mat import bam_mat_khau
from app.models import Chuyen, NguoiDung, Nut, TaiXe, Tuyen, TuyenNut, Xe
from app.thoi_gian import GIO_VN

HAN_XA = datetime(2031, 12, 31).date()
PHUT = timedelta(minutes=1)
JPEG = b"\xff\xd8\xff\xe0" + b"0" * 1000


def ngay(h: int, m: int = 0, them: int = 0) -> datetime:
    """Ngày D = Thứ Ba 22/10/2030 (tương lai để lập được chuyến)."""
    return datetime(2030, 10, 22, h, m, tzinfo=GIO_VN) + timedelta(days=them)


def iso(t: datetime) -> str:
    return t.isoformat()


@pytest.fixture
def kb(db):
    return dung_kb(db)


def dung_kb(db):
    """T01 TP.HCM → Cần Thơ 270′, T01-V chiều về. X1, X4 ở TP.HCM; X2 ở Cần Thơ. An, Hòa (C) ở Cần Thơ; Bình (C),
    Phúc (B) ở TP.HCM."""
    hcm, ct = Nut(ten="TP.HCM", tinh="TP.HCM", loai="TINH"), Nut(ten="Cần Thơ", tinh="Cần Thơ", loai="TINH")
    db.add_all([hcm, ct])
    db.flush()

    def tuyen(ma, dau, cuoi):
        t = Tuyen(ma=ma, ten=ma, dm_dau=550000, dm_cau_duong=200000, dm_boc_xep=250000, dm_luong_tai_xe=600000)
        db.add(t)
        db.flush()
        db.add(TuyenNut(tuyen_id=t.id, thu_tu=1, nut_id=dau.id, phut_tu_diem_dau=0, km_tu_diem_dau=0))
        db.add(TuyenNut(tuyen_id=t.id, thu_tu=2, nut_id=cuoi.id, phut_tu_diem_dau=270, km_tu_diem_dau=170))
        return t

    t01, t01v = tuyen("T01", hcm, ct), tuyen("T01-V", ct, hcm)
    t01.tuyen_ve_id, t01v.tuyen_ve_id = t01v.id, t01.id

    def xe(bien_so, kho):
        x = Xe(
            bien_so=bien_so,
            tai_trong_kg=5000,
            the_tich_m3=20,
            ktt_toan_bo_kg=9500,
            han_dang_kiem=HAN_XA,
            han_bao_hiem=HAN_XA,
            km_dong_ho=120000,
            kho_goc_id=kho.id,
        )
        db.add(x)
        db.flush()
        return x

    def tai_xe(ten, ho_ten, hang, kho):
        nd = NguoiDung(ten_dang_nhap=ten, ho_ten=ho_ten, vai_tro="TAI_XE", mat_khau_bam=bam_mat_khau("matkhau123"))
        db.add(nd)
        db.flush()
        tx = TaiXe(
            nguoi_dung_id=nd.id,
            so_gplx=f"GPLX{nd.id}000",
            hang_gplx=hang,
            han_gplx=HAN_XA,
            sdt="0909000000",
            kho_goc_id=kho.id,
        )
        db.add(tx)
        db.flush()
        return tx

    dp = NguoiDung(ten_dang_nhap="dp-d4", ho_ten="Điều phối", vai_tro="DIEU_PHOI", mat_khau_bam="-")
    db.add(dp)
    db.flush()
    so = iter(range(1, 1000))

    def chuyen(tx, t, kh, trang_thai="LAP", x=None, thuc=None):
        """Chuyến 0 đơn: hoàn thành = khởi hành + 270′, người chạy tiếp sau 120′ (CFG-05). `thuc`: (bắt đầu, kết thúc)
        thật."""
        dau, cuoi = (hcm, ct) if t is t01 else (ct, hcm)
        c = Chuyen(
            ma_chuyen=f"CH-D4-{next(so):03d}",
            tuyen_id=t.id,
            xe_id=(x or (x1 if t is t01 else x2)).id,
            tai_xe_id=tx.id,
            khoi_hanh_du_kien=kh,
            hoan_thanh_du_kien=kh + 270 * PHUT,
            ket_thuc_du_kien=kh + 390 * PHUT,
            nut_dau_id=dau.id,
            nut_cuoi_id=cuoi.id,
            dieu_phoi_id=dp.id,
            trang_thai=trang_thai,
            khoi_hanh_thuc_te=thuc[0] if thuc else None,
            ket_thuc_thuc_te=thuc[1] if thuc else None,
        )
        db.add(c)
        db.commit()
        return c

    x1, x2, x4 = xe("51C-111.11", hcm), xe("51C-222.22", ct), xe("51C-444.44", hcm)
    ds = {
        "an": tai_xe("an", "An", "C", ct),
        "hoa": tai_xe("hoa", "Hòa", "C", ct),
        "binh": tai_xe("binh", "Bình", "C", hcm),
        "phuc": tai_xe("phuc", "Phúc", "B", hcm),
    }
    db.commit()
    return ds | {"t01": t01, "t01v": t01v, "x1": x1, "x2": x2, "x4": x4, "chuyen": chuyen}


def ma(ds: list[dict]) -> list[str]:
    return [v["ma"] for v in ds]


def ds_tai_xe(client, kb, t, kh, x):
    r = client.get("/api/chuyen/tai-xe-kha-dung", params={"tuyen_id": t.id, "khoi_hanh": iso(kh), "xe_id": x.id})
    assert r.status_code == 200, r.text
    return r.json()


def lap(client, kb, t, kh, x, tx):
    return client.post(
        "/api/chuyen", json={"tuyen_id": t.id, "khoi_hanh_du_kien": iso(kh), "xe_id": x.id, "tai_xe_id": tx.id}
    )


# AC7 – BR-110


def test_d4_ac7_danh_sach_loc_va_sap(client, dang_nhap_voi, kb):
    """TC6-BR110-03, 01: chuyến T01-V từ Cần Thơ. An (quen tuyến) ✔ trước; Hòa ✔ cảnh báo chưa quen; Bình hiện lý do
    không ở Cần Thơ; Phúc thêm hạng B."""
    kb["chuyen"](kb["an"], kb["t01"], ngay(6, them=-30), "HOAN_THANH", thuc=(ngay(6, them=-30), ngay(10, 30, -30)))
    dang_nhap_voi("DIEU_PHOI")
    ds = ds_tai_xe(client, kb, kb["t01v"], ngay(14), kb["x2"])
    assert [x["ho_ten"] for x in ds] == ["An", "Hòa", "Bình", "Phúc"]
    an, hoa, binh, phuc = ds
    assert an["kha_dung"] and an["quen_tuyen"] and an["canh_bao"] == [] and an["phut_lai_con"] == 330
    assert hoa["kha_dung"] and not hoa["quen_tuyen"]
    assert ma(hoa["canh_bao"]) == ["BR-110"] and "chưa quen tuyến" in hoa["canh_bao"][0]["thong_diep"]
    assert not binh["kha_dung"] and ma(binh["ly_do"]) == ["BR-75"] and "Cần Thơ" in binh["ly_do"][0]["thong_diep"]
    assert not phuc["kha_dung"] and set(ma(phuc["ly_do"])) == {"BR-14", "BR-75"}


@pytest.mark.parametrize(("lui_ngay", "quen"), [(90, True), (91, False)])
def test_d4_ac7_quen_tuyen_bien_90_ngay_lich(client, dang_nhap_voi, kb, lui_ngay, quen):
    """TC6-BR110-02: hoàn thành chuyến tuyến về đúng 90 ngày lịch trước ngày khởi hành → quen; 91 → chưa (giờ trong ngày
    không tính: xong 00:05 ngày D−90 vẫn quen)."""
    kb["chuyen"](
        kb["hoa"], kb["t01"], ngay(0, 5, -lui_ngay), "HOAN_THANH", thuc=(ngay(0, 5, -lui_ngay), ngay(0, 5, -lui_ngay))
    )
    dang_nhap_voi("DIEU_PHOI")
    hoa = next(x for x in ds_tai_xe(client, kb, kb["t01v"], ngay(23), kb["x2"]) if x["ho_ten"] == "Hòa")
    assert hoa["quen_tuyen"] is quen and ("BR-110" in ma(hoa["canh_bao"])) is not quen


def test_d4_ac7_sap_theo_gio_lai_con(client, dang_nhap_voi, kb):
    """Cùng quen tuyến: còn nhiều giờ lái lên trước. An đã có T01 06:00 cùng ngày (270′) → còn 60′; Hòa còn 330′."""
    for tx in ("an", "hoa"):
        kb["chuyen"](kb[tx], kb["t01"], ngay(6, them=-10), "HOAN_THANH", thuc=(ngay(6, them=-10), ngay(10, 30, -10)))
    kb["chuyen"](kb["an"], kb["t01"], ngay(6), x=kb["x4"])
    dang_nhap_voi("DIEU_PHOI")
    ds = ds_tai_xe(client, kb, kb["t01v"], ngay(14), kb["x2"])
    assert [(x["ho_ten"], x["phut_lai_con"]) for x in ds[:2]] == [("Hòa", 330), ("An", 60)]
    assert ds[0]["kha_dung"] and ds[1]["kha_dung"]


# AC8 – BR-87 (phần chặn): xếp không vượt bộ lọc


@pytest.mark.parametrize("vai_tro", ["DIEU_PHOI", "QUAN_LY"])  # D7-AC3 (TC6-BR100-03): Quản lý cũng bị chặn
def test_d4_ac8_lap_vuot_gio_lai_va_dot(client, dang_nhap_voi, kb, db, vai_tro):
    """An (ở TP.HCM sau T01-V) đã lái T01 06:00 + T01-V 12:30 = 540′. Lập thêm T01 19:00 → 422 BR-18 (810′) và BR-84;
    05:01 hôm sau ✔ (nghỉ 12 giờ 01, 24 giờ còn 599′); 04:59 ✖ BR-84 (nghỉ 11 giờ 59)."""
    kb["chuyen"](kb["an"], kb["t01"], ngay(6), x=kb["x1"])
    kb["chuyen"](kb["an"], kb["t01v"], ngay(12, 30), x=kb["x1"])
    dang_nhap_voi(vai_tro)
    r = lap(client, kb, kb["t01"], ngay(19), kb["x1"], kb["an"])
    assert r.status_code == 422
    assert {"BR-18", "BR-84"} <= set(ma(r.json()["chi_tiet"]))
    r = lap(client, kb, kb["t01"], ngay(4, 59, 1), kb["x1"], kb["an"])
    assert r.status_code == 422 and "BR-84" in ma(r.json()["chi_tiet"])
    r = lap(client, kb, kb["t01"], ngay(5, 1, 1), kb["x1"], kb["an"])
    assert r.status_code == 201, r.text


def test_d4_ac8_doi_tai_xe_vuot_gio_lai(client, dang_nhap_voi, kb):
    """Đổi tài xế của chuyến T01 19:00 (Bình, X4) sang An đã lái 540′ → 422 BR-18."""
    kb["chuyen"](kb["an"], kb["t01"], ngay(6), x=kb["x1"])
    kb["chuyen"](kb["an"], kb["t01v"], ngay(12, 30), x=kb["x1"])
    c = kb["chuyen"](kb["binh"], kb["t01"], ngay(19), x=kb["x4"])
    dang_nhap_voi("DIEU_PHOI")
    r = client.put(f"/api/chuyen/{c.id}/phan-cong", json={"xe_id": kb["x4"].id, "tai_xe_id": kb["an"].id})
    assert r.status_code == 422 and "BR-18" in ma(r.json()["chi_tiet"])
    # Danh sách đổi tài xế cũng hiện An kèm lý do
    ds = client.get(f"/api/chuyen/{c.id}/tai-xe-kha-dung").json()
    an = next(x for x in ds if x["ho_ten"] == "An")
    assert not an["kha_dung"] and "BR-18" in ma(an["ly_do"]) and an["phut_lai_con"] < 0


@pytest.mark.parametrize("vai_tro", ["TAI_XE", "KE_TOAN"])
def test_d4_ac8_phan_quyen(client, dang_nhap_voi, kb, vai_tro):
    c = kb["chuyen"](kb["binh"], kb["t01"], ngay(19), x=kb["x4"])
    dang_nhap_voi(vai_tro)
    p = {"tuyen_id": kb["t01"].id, "khoi_hanh": iso(ngay(8))}
    assert client.get("/api/chuyen/tai-xe-kha-dung", params=p).status_code == 403
    assert client.get(f"/api/chuyen/{c.id}/tai-xe-kha-dung").status_code == 403
    assert lap(client, kb, kb["t01"], ngay(8), kb["x1"], kb["binh"]).status_code == 403
    r = client.put(f"/api/chuyen/{c.id}/phan-cong", json={"xe_id": kb["x4"].id, "tai_xe_id": kb["an"].id})
    assert r.status_code == 403


# AC6 – giờ làm việc chỉ cảnh báo


def test_d4_ac6_canh_bao_khong_chan(client, dang_nhap_voi, kb):
    """CFG-28 = 8 giờ: An làm T01 06:00–10:30 rồi T01-V 12:30–17:00 (9 giờ) → lập được, kèm cảnh báo BR-111."""
    dang_nhap_voi("QUAN_LY")
    assert client.put("/api/cau-hinh/CFG-28", json={"gia_tri": "8"}).status_code == 200
    kb["chuyen"](kb["an"], kb["t01"], ngay(6), x=kb["x1"])
    dang_nhap_voi("DIEU_PHOI")
    r = lap(client, kb, kb["t01v"], ngay(12, 30), kb["x1"], kb["an"])
    assert r.status_code == 201, r.text
    cb = r.json()["canh_bao_gio"]
    assert "BR-111" in ma(cb) and "9 giờ" in next(x for x in cb if x["ma"] == "BR-111")["thong_diep"]
    assert "BR-111" in ma(client.get(f"/api/chuyen/{r.json()['id']}").json()["canh_bao_gio"])


# AC5 – BR-84 lúc chốt và bắt đầu


def test_d4_ac5_chot_dot_qua_14_gio(client, dang_nhap_voi, kb):
    """Chuyến lập trước (không qua kiểm) làm đợt quá 14 giờ thì chốt → 422 BR-84."""
    kb["chuyen"](kb["an"], kb["t01"], ngay(6), x=kb["x1"])
    kb["chuyen"](kb["an"], kb["t01v"], ngay(12, 30), x=kb["x1"])
    c = kb["chuyen"](kb["an"], kb["t01"], ngay(4, 59, 1), x=kb["x1"])
    dang_nhap_voi("DIEU_PHOI")
    r = client.post(f"/api/chuyen/{c.id}/chot", json={"xac_nhan_chay_rong": True, "kho_cuoi_id": c.nut_cuoi_id})
    assert r.status_code == 422 and "BR-84" in ma(r.json()["chi_tiet"]), r.json()


@pytest.mark.parametrize(("lui", "duoc"), [(560, True), (575, False)])
def test_d4_ac5_bat_dau_tinh_dot_theo_gio_that(client, kb, lui, duoc):
    """K6: chuyến trước (T01-V) thật xong lúc bây giờ − 125′, bắt đầu thật bây giờ − `lui` phút. Bắt đầu T01 bây giờ
    (xong + 270′): đợt dài `lui` + 270 phút → 830′ ✔, 845′ > 14 giờ ✖ BR-84."""
    bay_gio = datetime.now(GIO_VN).replace(second=0, microsecond=0)
    kb["chuyen"](
        kb["an"], kb["t01v"], bay_gio - lui * PHUT, "HOAN_THANH", kb["x1"], (bay_gio - lui * PHUT, bay_gio - 125 * PHUT)
    )
    c = kb["chuyen"](kb["an"], kb["t01"], bay_gio, "DA_CHOT", kb["x1"])
    assert client.post("/api/auth/dang-nhap", json={"ten_dang_nhap": "an", "mat_khau": "matkhau123"}).status_code == 200
    r = client.post(
        f"/api/toi/chuyen/{c.id}/bat-dau",
        data={"km_bat_dau": 120000},
        files={"anh_dong_ho": ("dong-ho.jpg", JPEG, "image/jpeg")},
    )
    if duoc:
        assert r.status_code == 200, r.text
    else:
        assert r.status_code == 422 and "BR-84" in r.text
