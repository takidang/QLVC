"""Story D3 (nghiệp vụ 0.6), PR A: tới / rời kho (BR-98), quét theo kho (BR-38), giao trước nhận sau, quét lấy có ảnh
và đúng số kiện (BR-39), lý do khi kho chưa ghi nhận hàng (BR-112), tải hiện tại (BR-97), trễ từ giờ tới kho (BR-73).

Kịch bản C01 của An (fixture UC-17): Đ1 TP.HCM → Cần Thơ 1.800 kg 6 m³, Đ2 Long An → Cần Thơ 1.200 kg 3 m³, Đ4 TP.HCM →
Tiền Giang 800 kg 2 m³, mỗi đơn 2 kiện; lịch trình TP.HCM 06:00, Long An 07:25, Tiền Giang 08:45, Cần Thơ 11:35.
"""

# ruff: noqa: F811  (kb là fixture nhập từ test UC-17)
from datetime import datetime

import pytest
from sqlalchemy import func, select

from app import luu_tru
from app.models import Chuyen, DiemDungKho, DonHang, Ghep, LichSuTrangThai, LuotQuet, Nut, Tep
from app.modules.chuyen import diem_dung
from app.thoi_gian import GIO_VN
from tests.api.test_uc17_xem_chuyen import kb, luc  # noqa: F401 (kb là fixture)
from tests.api.test_uc19_quet_lay import GPS, JPG, LY_DO_GIAO, LY_DO_LAY, PNG, dang_nhap, quet

KHO_QUEN_GHI = 13  # nhóm LAY_KHO (BR-112), id theo thứ tự nạp


class Dong:
    """Đồng hồ máy chủ cho tới / rời kho."""

    def __init__(self):
        self.t = luc(6)

    def __call__(self) -> datetime:
        return self.t


@pytest.fixture
def dc(db, kb, client, tmp_path, monkeypatch):
    """C01 đang chạy, có điểm dừng; Đ1, Đ4 kho đã ghi nhận hàng, Đ2 chưa (BR-112); client đăng nhập An."""
    monkeypatch.setattr(luu_tru, "THU_MUC", tmp_path)
    dong = Dong()
    monkeypatch.setattr(diem_dung, "bay_gio", dong)
    c = kb["c01"]
    c.trang_thai, c.km_bat_dau, c.khoi_hanh_thuc_te = "DANG_CHAY", 50000, luc(6)
    for ten in ("d1", "d4"):
        kb[ten].kho_nhan_hang_luc = luc(5)
    diem_dung.tao(db, c)
    db.commit()
    dang_nhap(client)
    return kb | {"dong": dong, "cid": c.id}


def nut(db, ten: str) -> int:
    return db.scalar(select(Nut.id).where(Nut.ten == ten))


def toi(client, cid, nut_id, **them):
    return client.post(f"/api/toi/chuyen/{cid}/toi-kho", json={"nut_id": nut_id, **them})


def roi(client, cid, **them):
    return client.post(f"/api/toi/chuyen/{cid}/roi-kho", json=them)


def dung_o(db, cid, ten: str) -> None:
    """Đặt thẳng vào CSDL: đã qua các kho trước, đang đứng ở kho `ten` (khi test không kiểm việc tới / rời)."""
    dich = nut(db, ten)
    for p in diem_dung.cac_diem(db, cid):
        p.toi_luc, p.roi_luc = None, None
    for p in diem_dung.cac_diem(db, cid):
        p.toi_luc = luc(6)
        if p.nut_id == dich:
            break
        p.roi_luc = luc(6)
    db.commit()


def dat(db, don, trang_thai):
    db.get(DonHang, don.id).trang_thai = trang_thai
    db.commit()


def diem(db, cid) -> dict[str, DiemDungKho]:
    db.expire_all()
    ten = dict(db.execute(select(Nut.id, Nut.ten)).all())
    return {ten[p.nut_id]: p for p in diem_dung.cac_diem(db, cid)}


def gio(t) -> str:
    t = datetime.fromisoformat(t) if isinstance(t, str) else t
    return t.astimezone(GIO_VN).strftime("%H:%M")


# AC1 – điểm dừng tạo lúc bắt đầu chuyến, một dòng một kho có việc
def test_d3_ac1_diem_dung_theo_lich_trinh(db, dc):
    ds = diem(db, dc["cid"])
    assert [(k, p.thu_tu, gio(p.gio_du_kien)) for k, p in ds.items()] == [
        ("TP.HCM", 1, "06:00"),
        ("Long An", 2, "07:25"),
        ("Tiền Giang", 3, "08:45"),
        ("Cần Thơ", 5, "11:35"),  # Vĩnh Long không có việc: xe đi qua, không có điểm dừng
    ]
    assert all(p.toi_luc is None and p.roi_luc is None for p in ds.values())


# AC2 – tới / rời kho: giờ máy chủ, GPS, đúng thứ tự, đúng người
def test_d3_ac2_toi_roi_ghi_gio_may_chu_va_gps(client, db, dc):
    dc["dong"].t = luc(6, 2)
    r = toi(client, dc["cid"], nut(db, "TP.HCM"), lat="10.776900", lng="106.700900")
    assert r.status_code == 200, r.text
    hcm = r.json()["diem_dung"][0]
    assert (hcm["nut"], gio(hcm["toi_luc"]), hcm["roi_luc"], hcm["tre_phut"]) == ("TP.HCM", "06:02", None, 2)
    p = diem(db, dc["cid"])["TP.HCM"]
    assert (str(p.toi_lat), str(p.toi_lng)) == ("10.776900", "106.700900")
    dat(db, dc["d1"], "DA_LAY")
    dat(db, dc["d4"], "DA_LAY")
    dc["dong"].t = luc(6, 30)
    r = roi(client, dc["cid"])  # không GPS vẫn rời được
    assert r.status_code == 200, r.text
    p = diem(db, dc["cid"])["TP.HCM"]
    assert (gio(p.roi_luc), p.roi_lat) == ("06:30", None)


@pytest.mark.parametrize(
    "them", [{"toi_luc": "2030-10-22T06:00:00+07:00"}, {"lat": "10.7"}, {"lat": "91", "lng": "106.7"}]
)
def test_d3_ac2_gui_gio_hoac_gps_sai(client, db, dc, them):
    assert toi(client, dc["cid"], nut(db, "TP.HCM"), **them).status_code == 400
    assert roi(client, dc["cid"], **them).status_code == 400
    assert diem(db, dc["cid"])["TP.HCM"].toi_luc is None


def test_d3_ac2_sai_thu_tu(client, db, dc):
    r = toi(client, dc["cid"], nut(db, "Long An"))  # bỏ qua TP.HCM
    assert (r.status_code, r.json()["ma"]) == (409, "BR-98")
    assert "TP.HCM" in r.json()["thong_diep"]
    assert roi(client, dc["cid"]).status_code == 409  # chưa tới kho nào
    assert toi(client, dc["cid"], nut(db, "TP.HCM")).status_code == 200
    assert toi(client, dc["cid"], nut(db, "TP.HCM")).status_code == 409  # bấm hai lần
    r = toi(client, dc["cid"], nut(db, "Long An"))  # chưa rời TP.HCM
    assert (r.status_code, r.json()["ma"]) == (409, "BR-98")
    assert toi(client, dc["cid"], nut(db, "Vĩnh Long")).status_code == 409  # kho không có việc


def test_d3_ac2_nguoi_khac_va_vai_tro(client, db, dc, dang_nhap_voi):
    dang_nhap(client, "binh")
    assert toi(client, dc["cid"], nut(db, "TP.HCM")).status_code == 404
    assert roi(client, dc["cid"]).status_code == 404
    for vai_tro in ("DIEU_PHOI", "QUAN_LY", "KE_TOAN"):
        dang_nhap_voi(vai_tro)
        assert toi(client, dc["cid"], nut(db, "TP.HCM")).status_code == 403
        assert roi(client, dc["cid"]).status_code == 403
    assert diem(db, dc["cid"])["TP.HCM"].toi_luc is None


def test_d3_ac2_chuyen_khong_dang_chay(client, db, dc):
    db.get(Chuyen, dc["cid"]).trang_thai = "DA_CHOT"
    db.commit()
    assert toi(client, dc["cid"], nut(db, "TP.HCM")).status_code == 409


# AC3 – quét đơn của kho khác hoặc chưa tới kho → 422 BR-38
def test_d3_ac3_quet_theo_kho_dang_dung(client, db, dc):
    r = quet(client, "DH-0001")
    assert (r.status_code, r.json()["ma"]) == (422, "BR-38")  # chưa bấm "Đã tới kho"
    assert "chưa bấm" in r.json()["thong_diep"]
    dung_o(db, dc["cid"], "TP.HCM")
    r = quet(client, "DH-0002", ly_do_id=KHO_QUEN_GHI)  # Đ2 lấy ở Long An
    assert (r.status_code, r.json()["ma"]) == (422, "BR-38")
    assert "Long An" in r.json()["thong_diep"] and "TP.HCM" in r.json()["thong_diep"]
    assert quet(client, "DH-0001").status_code == 200


def test_d3_ac3_xe_o_tien_giang_quet_don_can_tho(client, db, dc):
    # TC6-BR38-01
    dat(db, dc["d1"], "DA_LAY")
    dung_o(db, dc["cid"], "Tiền Giang")
    r = client.post("/api/toi/quet", data={"ma_don": "DH-0001", "loai": "GIAO_THAT_BAI", "ly_do_id": LY_DO_GIAO})
    assert (r.status_code, r.json()["ma"]) == (422, "BR-38")
    assert db.scalar(select(func.count()).select_from(LuotQuet)) == 0


# AC4 – giao trước, nhận sau (TC6-BR98-02)
def test_d3_ac4_giao_truoc_nhan_sau(client, db, dc):
    d5 = dc["don"](5, "Tiền Giang", "Cần Thơ", 500, 1, luc(18))
    d5.kho_nhan_hang_luc = luc(5)
    db.add(Ghep(chuyen_id=dc["cid"], don_hang_id=d5.id))
    dat(db, dc["d4"], "DA_LAY")
    dung_o(db, dc["cid"], "Tiền Giang")  # TG đã có điểm dừng (giao Đ4)
    r = quet(client, "DH-0005")
    assert (r.status_code, r.json()["ma"]) == (422, "BR-98")
    assert "DH-0004" in r.json()["thong_diep"]
    assert trang_thai(db, d5) == "DA_GHEP"
    assert bao_giao_khong_duoc(client, "DH-0004").status_code == 200  # giao không được cũng là đã xử lý
    assert quet(client, "DH-0005").status_code == 200


def test_d3_ac4_giao_xong_thi_lay_duoc(client, db, dc):
    d5 = dc["don"](5, "Tiền Giang", "Cần Thơ", 500, 1, luc(18))
    d5.kho_nhan_hang_luc = luc(5)
    db.add(Ghep(chuyen_id=dc["cid"], don_hang_id=d5.id))
    dat(db, dc["d4"], "DA_GIAO")
    dung_o(db, dc["cid"], "Tiền Giang")
    assert quet(client, "DH-0005").status_code == 200


# AC5 – quét lấy: ảnh, số kiện (TC6-BR39-01)
@pytest.mark.parametrize(
    ("anh", "so_kien", "ma"),
    [((), 2, "BR-39"), ((JPG,), 1, "BR-39"), ((JPG,), 3, "BR-39"), ((JPG,), None, "BR-39")],
    ids=["khong-anh", "thieu-1-kien", "thua-1-kien", "khong-nhap"],
)
def test_d3_ac5_quet_lay_sai(client, db, dc, anh, so_kien, ma):
    dung_o(db, dc["cid"], "TP.HCM")
    them = {} if so_kien is None else {"so_kien": so_kien}
    r = client.post(
        "/api/toi/quet",
        data={"ma_don": "DH-0001", "loai": "LAY", **GPS, **them},
        files=[("anh", ("a.jpg", b, "image/jpeg")) for b in anh] or None,
    )
    assert (r.status_code, r.json()["ma"]) == (422, ma)
    assert trang_thai(db, dc["d1"]) == "DA_GHEP"
    assert db.scalar(select(func.count()).select_from(Tep)) == 0


def test_d3_ac5_quet_lay_dung_so_kien_luu_anh(client, db, dc):
    dung_o(db, dc["cid"], "TP.HCM")
    r = quet(client, "DH-0001", anh=[JPG], so_kien=2)  # biên: đúng bằng số kiện đơn
    assert (r.status_code, r.json()["trang_thai"]) == (200, "DA_LAY")
    assert [t.loai for t in db.scalars(select(Tep))] == ["ANH"]
    # Sai số kiện thì báo "không lấy được" kèm lý do, ảnh → THAT_BAI
    r = quet(client, "DH-0004", "KHONG_LAY", anh=[JPG], ly_do_id=LY_DO_LAY)
    assert (r.status_code, r.json()["trang_thai"]) == (200, "THAT_BAI")


# AC6 – kho chưa ghi đã nhận hàng: quét lấy phải chọn lý do LAY_KHO (TC6-BR112-02)
@pytest.mark.parametrize(("ly_do", "ma"), [(None, 422), (LY_DO_LAY, 422), (LY_DO_GIAO, 422), (999, 422)])
def test_d3_ac6_chua_ghi_kho_nhan_can_ly_do(client, db, dc, ly_do, ma):
    dung_o(db, dc["cid"], "Long An")
    them = {} if ly_do is None else {"ly_do_id": ly_do}
    r = quet(client, "DH-0002", **them)
    assert (r.status_code, r.json()["ma"]) == (ma, "BR-112")
    assert trang_thai(db, dc["d2"]) == "DA_GHEP"


def test_d3_ac6_co_ly_do_thi_lay_duoc(client, db, dc):
    dung_o(db, dc["cid"], "Long An")
    r = quet(client, "DH-0002", ly_do_id=KHO_QUEN_GHI)
    assert (r.status_code, r.json()["trang_thai"]) == (200, "DA_LAY")
    db.expire_all()
    (lq,) = db.scalars(select(LuotQuet)).all()
    assert lq.ly_do_id == KHO_QUEN_GHI
    ls = db.scalar(select(LichSuTrangThai.ly_do).where(LichSuTrangThai.doi_tuong_id == dc["d2"].id))
    assert ls == "Kho quên ghi"


def test_d3_ac6_da_ghi_thi_khong_can_ly_do(client, db, dc):
    dung_o(db, dc["cid"], "TP.HCM")
    assert quet(client, "DH-0001").status_code == 200  # Đ1 đã ghi kho nhận hàng


# AC7 – rời kho khi còn đơn chưa quét (TC6-BR98-01): phải quét hoặc báo không lấy / giao được kèm lý do
def test_d3_ac7_roi_kho_con_don_chua_xu_ly(client, db, dc):
    dat(db, dc["d4"], "DA_LAY")
    dung_o(db, dc["cid"], "Tiền Giang")
    r = roi(client, dc["cid"])
    assert (r.status_code, r.json()["ma"]) == (422, "BR-98")
    assert [x["ma_don"] for x in r.json()["chi_tiet"]] == ["DH-0004"]
    assert diem(db, dc["cid"])["Tiền Giang"].roi_luc is None
    assert bao_giao_khong_duoc(client, "DH-0004").status_code == 200
    assert roi(client, dc["cid"]).status_code == 200
    assert diem(db, dc["cid"])["Tiền Giang"].roi_luc is not None


def test_d3_ac7_roi_kho_lay_con_don(client, db, dc):
    dung_o(db, dc["cid"], "TP.HCM")
    assert quet(client, "DH-0001").status_code == 200
    r = roi(client, dc["cid"])
    assert (r.status_code, [x["ma_don"] for x in r.json()["chi_tiet"]]) == (422, ["DH-0004"])
    assert quet(client, "DH-0004", "KHONG_LAY", anh=[JPG], ly_do_id=LY_DO_LAY).status_code == 200
    assert roi(client, dc["cid"]).status_code == 200


# AC8 – tải hiện tại (TC6-BR97-01): C01 chỉ có Đ1, Đ4, rời TP.HCM 2.600; giao Đ4 ở Tiền Giang → trên xe 1.800
def test_d3_ac8_tai_hien_tai_tru_ngay(client, db, dc, dang_nhap_voi):
    db.execute(Ghep.__table__.update().where(Ghep.don_hang_id == dc["d2"].id).values(hieu_luc=False))
    db.commit()
    t = client.get(f"/api/toi/chuyen/{dc['cid']}").json()["tai_hien_tai"]
    assert (t["tren_xe_kg"], t["giu_cho_kg"], t["con_nhan_kg"]) == ("0.00", "2600.00", "2400.00")
    dat(db, dc["d1"], "DA_LAY")
    dat(db, dc["d4"], "DA_LAY")
    dung_o(db, dc["cid"], "Tiền Giang")
    t = client.get(f"/api/toi/chuyen/{dc['cid']}").json()["tai_hien_tai"]
    assert (t["tren_xe_kg"], t["giu_cho_kg"], t["con_nhan_kg"]) == ("2600.00", "0.00", "2400.00")
    files = {"anh": ("a.jpg", JPG, "image/jpeg"), "chu_ky": ("k.png", PNG, "image/png")}
    r = client.post("/api/toi/quet", data={"ma_don": "DH-0004", "loai": "GIAO", "ten_nguoi_nhan": "Lan"}, files=files)
    assert r.status_code == 200, r.text
    t = client.get(f"/api/toi/chuyen/{dc['cid']}").json()["tai_hien_tai"]
    assert (t["tren_xe_kg"], t["tren_xe_m3"], t["giu_cho_kg"], t["con_nhan_kg"], t["con_nhan_m3"]) == (
        "1800.00",
        "6.00",
        "0.00",
        "3200.00",
        "14.00",
    )
    assert t["cap_nhat_luc"] is not None
    dang_nhap_voi("DIEU_PHOI")  # Điều phối thấy cùng ba số
    ct = client.get(f"/api/chuyen/{dc['cid']}").json()
    assert ct["tai_hien_tai"]["tren_xe_kg"] == "1800.00"
    assert [p["nut"] for p in ct["diem_dung"]] == ["TP.HCM", "Long An", "Tiền Giang", "Cần Thơ"]


def test_d3_ac8_chuyen_chua_chay_khong_co_tai_hien_tai(client, db, dc):
    db.get(Chuyen, dc["cid"]).trang_thai = "DA_CHOT"
    db.commit()
    assert client.get(f"/api/toi/chuyen/{dc['cid']}").json()["tai_hien_tai"] is None


# AC9 – trễ tính từ giờ tới kho (TC6-BR73-01): ETA Tiền Giang 08:45, CFG-09 = 15′
@pytest.mark.parametrize(("phut", "tre", "can_tho"), [(0, False, "11:50"), (1, True, "11:51")])
def test_d3_ac9_tre_tu_gio_toi_kho(client, db, dc, dang_nhap_voi, phut, tre, can_tho):
    dat(db, dc["d4"], "DA_GIAO")
    dat(db, dc["d1"], "DA_LAY")
    dat(db, dc["d2"], "DA_LAY")
    dung_o(db, dc["cid"], "Long An")
    dc["dong"].t = luc(8)
    assert roi(client, dc["cid"]).status_code == 200
    dc["dong"].t = luc(9, phut)
    r = toi(client, dc["cid"], nut(db, "Tiền Giang"))
    assert r.status_code == 200, r.text
    dd = {p["nut"]: p for p in r.json()["diem_dung"]}
    assert (dd["Tiền Giang"]["tre_phut"], dd["Tiền Giang"]["tre"]) == (15 + phut, tre)
    assert gio(dd["Cần Thơ"]["gio_du_kien"]) == "11:35"
    assert gio(dd["Cần Thơ"]["gio_toi_moi"]) == can_tho  # kho sau lùi theo
    dang_nhap_voi("DIEU_PHOI")
    ct = client.get(f"/api/chuyen/{dc['cid']}").json()
    assert ("TRE" in ct["co"]) is tre


# AC9 với lượt quét thật (review #131): tới Tiền Giang đúng 08:45, giao Đ4 lúc 09:05 (trễ 20′ so ETA giao) → chuyến
# không trễ, vì trễ chỉ tính từ giờ tới kho; tới kho trễ quá ngưỡng thì vẫn có cờ
@pytest.mark.parametrize(("toi_luc", "tre_phut"), [(luc(8, 45), 0), (luc(9, 1), 16)])
def test_d3_ac9_quet_giao_muon_khong_tinh_tre(client, db, dc, dang_nhap_voi, toi_luc, tre_phut):
    from tests.api.test_uc20_quet_giao import giao

    g = db.scalar(select(Ghep).where(Ghep.don_hang_id == dc["d4"].id))
    g.eta_giao_ke_hoach = luc(8, 45)
    dat(db, dc["d4"], "DA_LAY")
    dat(db, dc["d1"], "DA_LAY")
    dat(db, dc["d2"], "DA_LAY")
    dung_o(db, dc["cid"], "Long An")
    assert roi(client, dc["cid"]).status_code == 200
    dc["dong"].t = toi_luc
    assert toi(client, dc["cid"], nut(db, "Tiền Giang")).status_code == 200
    r = giao(client, "DH-0004")
    assert r.status_code == 200, r.text
    db.scalar(select(LuotQuet).where(LuotQuet.ghep_id == g.id)).thoi_gian = luc(9, 5)  # giờ quét do CSDL ghi
    db.commit()
    tre = tre_phut > 15  # CFG-09
    dang_nhap_voi("DIEU_PHOI")
    ct = client.get(f"/api/chuyen/{dc['cid']}").json()
    assert ("TRE" in ct["co"]) is tre
    [dong] = [
        x for x in client.get("/api/chuyen", params={"ngay": "2030-10-22"}).json()["du_lieu"] if x["id"] == dc["cid"]
    ]
    assert (dong["theo_doi"]["tre_phut"], "TRE" in dong["theo_doi"]["co"]) == (tre_phut, tre)
    chuyen_tre = client.get("/api/canh-bao").json()["chuyen_tre"]
    assert [x["tre_phut"] for x in chuyen_tre if x["chuyen_id"] == dc["cid"]] == ([tre_phut] if tre else [])


# Chuyến đang chạy từ trước khi nâng CSDL (0.6) chưa có điểm dừng: bấm tới kho đầu tiên thì tạo, rồi quét được
def test_d3_chuyen_cu_chua_co_diem_dung(client, db, dc):
    for p in diem_dung.cac_diem(db, dc["cid"]):
        db.delete(p)
    db.commit()
    r = toi(client, dc["cid"], nut(db, "Long An"))
    assert (r.status_code, r.json()["ma"]) == (409, "BR-98")  # vẫn theo thứ tự lộ trình
    assert "TP.HCM" in r.json()["thong_diep"]
    assert toi(client, dc["cid"], nut(db, "TP.HCM")).status_code == 200
    assert list(diem(db, dc["cid"])) == ["TP.HCM", "Long An", "Tiền Giang", "Cần Thơ"]
    assert quet(client, "DH-0001").status_code == 200


def trang_thai(db, don) -> str:
    db.expire_all()
    return db.scalar(select(DonHang.trang_thai).where(DonHang.id == don.id))


def bao_giao_khong_duoc(client, ma):
    files = [("anh", ("a.jpg", JPG, "image/jpeg")), ("chu_ky", ("k.png", PNG, "image/png"))]
    data = {"ma_don": ma, "loai": "GIAO_THAT_BAI", "ly_do_id": LY_DO_GIAO}
    data |= {"tinh_trang_hang": "Thùng móp, hàng bể", "ten_nguoi_ky_giu": "Thủ kho Cần Thơ"}  # D6 BR-88
    return client.post("/api/toi/quet", data=data, files=files)


# AC9 ở bảng cảnh báo (review Kiệt 22/12): trễ 30′ ở TP.HCM, tới Long An sớm 5′. Cờ trễ vẫn bật vì TP.HCM, nên khung
# "Cần chú ý" phải ghi số của kho trễ nhiều nhất (30′), không phải kho tới gần nhất (-5′)
def test_d3_ac9_canh_bao_lay_kho_tre_nhat(client, db, dc, dang_nhap_voi):
    cid = dc["cid"]
    dung_o(db, cid, "Long An")
    db.commit()
    d = diem(db, cid)
    d["TP.HCM"].tre_phut, d["Long An"].tre_phut = 30, -5
    db.commit()
    dang_nhap_voi("DIEU_PHOI")
    assert client.get(f"/api/chuyen/{cid}").json()["co"].count("TRE") == 1
    [t] = client.get("/api/canh-bao").json()["chuyen_tre"]
    assert (t["chuyen_id"], t["tre_phut"]) == (cid, 30)
