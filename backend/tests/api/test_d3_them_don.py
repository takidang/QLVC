"""Story D3 (nghiệp vụ 0.6), PR B: thêm đơn khi xe đang ở kho (BR-79…82), chờ Điều phối (BR-80), gỡ đơn thêm, bỏ kho
chưa ghé (BR-99). Kịch bản K4, K5 trên C01 của An (fixture D3 PR A): xe 5.000 kg, Đ1 TP.HCM → CT 1.800, Đ2 Long An →
CT 1.200 (hạn 12:00), Đ4 TP.HCM → TG 800; Tiền Giang 08:45, Cần Thơ 11:35. Giao Đ4 xong thì trên xe 3.000.
"""

# ruff: noqa: F811  (kb, dc là fixture nhập từ test khác)
import pytest
from sqlalchemy import select

from app.models import DonHang, Ghep, LichSuTrangThai, LuotQuet, Nut
from tests.api.test_d3_toi_roi_kho import dat, dc, diem, dung_o, gio, nut, roi, toi  # noqa: F401
from tests.api.test_uc17_xem_chuyen import kb, luc  # noqa: F401
from tests.api.test_uc19_quet_lay import dang_nhap, quet


def don(dc, so, lay, giao, kg, han=None, cuoc=1234000, m3=1):
    d = dc["don"](so, lay, giao, kg, m3, han or luc(18), trang_thai="CHO_GHEP")
    d.cuoc_tinh, d.kho_nhan_hang_luc = cuoc, luc(5)
    return d


def giao_xong(db, dc, luc_giao=None):
    """Xe ở Tiền Giang (tới 08:45 đúng giờ), Đ1, Đ2 trên xe, Đ4 giao xong lúc `luc_giao` (mặc định 09:05)."""
    dat(db, dc["d1"], "DA_LAY")
    dat(db, dc["d2"], "DA_LAY")
    dung_o(db, dc["cid"], "Tiền Giang")
    tg = diem(db, dc["cid"])["Tiền Giang"]
    tg.toi_luc, tg.tre_phut = luc(8, 45), 0
    g = db.scalar(select(Ghep).where(Ghep.don_hang_id == dc["d4"].id))
    db.get(DonHang, dc["d4"].id).trang_thai = "DA_GIAO"
    db.add(
        LuotQuet(
            ghep_id=g.id, tai_xe_id=dc["c01"].tai_xe_id, loai="GIAO", thieu_gps=True, thoi_gian=luc_giao or luc(9, 5)
        )
    )
    db.commit()


def goi_y(client, cid):
    r = client.get(f"/api/chuyen/{cid}/goi-y-them")
    assert r.status_code == 200, r.text
    return r.json()


def them(client, cid, d, **them_):
    return client.post(f"/api/chuyen/{cid}/them-don", json={"don_id": d.id, **them_})


def trang_thai(db, d) -> str:
    db.expire_all()
    return db.get(DonHang, d.id).trang_thai


@pytest.fixture
def dp(dc, dang_nhap_voi):
    """Đổi phiên sang Điều phối; `dp.tai_xe()` đổi lại An."""

    class Phien:
        def __init__(self):
            dang_nhap_voi("DIEU_PHOI")

        def dieu_phoi(self):
            dang_nhap_voi("DIEU_PHOI")

        def tai_xe(self, client):
            dang_nhap(client)

    return Phien()


# AC10 – điều kiện thêm (BR-79): TC6-BR79-01, 02
def test_d3_ac10_con_cho_tren_moi_doan(client, db, dc, dp):
    giao_xong(db, dc)
    d9 = don(dc, 9, "Tiền Giang", "Cần Thơ", 900)
    db.commit()
    assert them(client, dc["cid"], d9).status_code == 200  # trên xe 3.900, trống 1.100
    lon = don(dc, 11, "Tiền Giang", "Cần Thơ", 1101)
    vua = don(dc, 12, "Tiền Giang", "Cần Thơ", 1100)
    db.commit()
    assert [x["ma_don"] for x in goi_y(client, dc["cid"])["don"]] == ["DH-0012"]  # hết chỗ thì không gợi ý
    r = them(client, dc["cid"], lon)
    assert (r.status_code, r.json()["ma"]) == (422, "BR-79")
    assert "vượt tải" in r.json()["thong_diep"]
    assert them(client, dc["cid"], vua).status_code == 200
    assert trang_thai(db, lon) == "CHO_GHEP"


def test_d3_ac10_kho_va_trang_thai(client, db, dc, dp):
    giao_xong(db, dc)
    ha_tien = Nut(ten="Hà Tiên", tinh="Kiên Giang", loai="TINH")
    db.add(ha_tien)
    db.flush()
    d_ht = don(dc, 13, "Tiền Giang", "Cần Thơ", 100)
    d_ht.nut_giao_id = ha_tien.id
    d_la = don(dc, 14, "Long An", "Cần Thơ", 100)  # kho lấy đã qua
    d_vl = don(dc, 15, "Tiền Giang", "Vĩnh Long", 100)  # trên tuyến nhưng không có điểm dừng
    db.commit()
    for d, chu in ((d_ht, "kho nhận"), (d_la, "kho lấy"), (d_vl, "kho nhận"), (dc["d1"], "Chờ ghép")):
        r = them(client, dc["cid"], d)
        assert (r.status_code, r.json()["ma"]) == (422, "BR-79"), d.ma_don
        assert chu in r.json()["thong_diep"]
    assert goi_y(client, dc["cid"])["don"] == []


# AC11 – kho có hàng giao (K4, TC6-BR80-01)
def test_d3_ac11_giao_xong_moi_them(client, db, dc, dp):
    giao_xong(db, dc)
    dat(db, dc["d4"], "DA_LAY")  # chưa giao Đ4
    d9 = don(dc, 9, "Tiền Giang", "Cần Thơ", 900)
    db.commit()
    g = goi_y(client, dc["cid"])
    assert (g["giao_cho"], [(x["ma_don"], x["chi_xem"]) for x in g["don"]]) == (["DH-0004"], [("DH-0009", True)])
    r = them(client, dc["cid"], d9)
    assert (r.status_code, r.json()["ma"]) == (422, "BR-80")
    dat(db, dc["d4"], "DA_GIAO")
    r = them(client, dc["cid"], d9)
    assert r.status_code == 200, r.text
    ct = r.json()
    tg = next(p for p in ct["lich_trinh"] if p["ma_don"] == "DH-0009" and p["viec"] == "LAY")
    assert (tg["phut_dung"], gio(tg["roi"])) == (25, "09:10")
    dd = {p["nut"]: p for p in ct["diem_dung"]}
    assert (gio(dd["Cần Thơ"]["gio_du_kien"]), gio(dd["Cần Thơ"]["gio_toi_moi"])) == ("11:40", "11:40")
    t = ct["tai_hien_tai"]
    assert (t["tren_xe_kg"], t["giu_cho_kg"], t["con_nhan_kg"]) == ("3000.00", "900.00", "1100.00")  # rời 3.900
    ls = db.scalar(
        select(LichSuTrangThai).where(LichSuTrangThai.doi_tuong_id == d9.id, LichSuTrangThai.sang == "DA_GHEP")
    )
    assert ls.ly_do == "Thêm khi xe đang chạy"


# AC12 – chờ Điều phối (K5, TC6-BR80-02): giao xong 09:05, CFG-12 = 10′
@pytest.mark.parametrize(("phut", "duoc"), [(14, False), (15, True)])
def test_d3_ac12_cho_dieu_phoi_toi_da(client, db, dc, dp, phut, duoc):
    giao_xong(db, dc)
    don(dc, 9, "Tiền Giang", "Cần Thơ", 900)
    db.commit()
    assert gio(goi_y(client, dc["cid"])["cho_toi"]) == "09:15"
    dp.tai_xe(client)
    dc["dong"].t = luc(9, phut)
    r = roi(client, dc["cid"])
    if duoc:
        assert r.status_code == 200, r.text
    else:
        assert (r.status_code, r.json()["ma"]) == (422, "BR-80")
        assert "09:15" in r.json()["thong_diep"]


def test_d3_ac12_khong_them_thi_roi_ngay(client, db, dc, dp):
    giao_xong(db, dc)
    don(dc, 9, "Tiền Giang", "Cần Thơ", 900)
    db.commit()
    tb = client.get("/api/thong-bao").json()["thong_bao"]
    assert [x["tieu_de"] for x in tb if x["loai"] == "CHO_THEM_DON"] == [
        "Chuyến CH-01 đang chờ ở kho Tiền Giang: có đơn thêm được"
    ]
    dc["dong"].t = luc(9, 8)
    assert client.post(f"/api/chuyen/{dc['cid']}/khong-them").status_code == 200
    assert not any(x["loai"] == "CHO_THEM_DON" for x in client.get("/api/thong-bao").json()["thong_bao"])
    dp.tai_xe(client)
    assert roi(client, dc["cid"]).status_code == 200
    assert gio(diem(db, dc["cid"])["Tiền Giang"].roi_luc) == "09:08"


def test_d3_ac12_khong_co_don_phu_hop_thi_roi_ngay(client, db, dc, dp):
    giao_xong(db, dc)
    don(dc, 9, "Tiền Giang", "Cần Thơ", 2001)  # trống 2.000: không vừa nên không phải đơn phù hợp
    db.commit()
    assert goi_y(client, dc["cid"])["cho_toi"] is None
    dp.tai_xe(client)
    dc["dong"].t = luc(9, 6)
    assert roi(client, dc["cid"]).status_code == 200


def test_d3_ac12_da_them_thi_nhan_xong_moi_roi(client, db, dc, dp):
    giao_xong(db, dc)
    d9 = don(dc, 9, "Tiền Giang", "Cần Thơ", 900)
    don(dc, 10, "Tiền Giang", "Cần Thơ", 100)  # vẫn còn đơn phù hợp sau khi thêm Đ9
    db.commit()
    assert them(client, dc["cid"], d9).status_code == 200
    dp.tai_xe(client)
    dc["dong"].t = luc(9, 7)
    r = roi(client, dc["cid"])
    assert (r.status_code, r.json()["ma"]) == (422, "BR-98")
    assert "DH-0009" in r.json()["thong_diep"]
    assert quet(client, "DH-0009", so_kien=2).status_code == 200
    assert roi(client, dc["cid"]).status_code == 200  # đã thêm ở kho này: không chờ tiếp


# AC13 – kho phía trước chưa có trong lộ trình (TC6-BR81-01): rời TP.HCM với 4.500, lộ trình TP.HCM → TG → CT
def _bo_long_an(db, dc):
    """Đ2 hủy khỏi chuyến (Long An không còn điểm dừng), Đ1 3.700: rời TP.HCM với Đ1 + Đ4 = 4.500."""
    db.delete(diem(db, dc["cid"])["Long An"])  # diem() gọi expire_all: làm trước các thay đổi khác
    db.scalar(select(Ghep).where(Ghep.don_hang_id == dc["d2"].id)).hieu_luc = False
    db.get(DonHang, dc["d2"].id).trang_thai = "HUY"
    db.get(DonHang, dc["d1"].id).kg = 3700
    db.commit()


@pytest.mark.parametrize(("kg", "duoc"), [(500, True), (600, False)])
def test_d3_ac13_kho_phia_truoc_chua_co(client, db, dc, dp, kg, duoc):
    _bo_long_an(db, dc)
    dung_o(db, dc["cid"], "TP.HCM")
    d = don(dc, 16, "Long An", "Cần Thơ", kg)
    db.commit()
    g = goi_y(client, dc["cid"])
    assert [(x["ma_don"], x["them_diem_dung"]) for x in g["don"]] == ([("DH-0016", True)] if duoc else [])
    r = them(client, dc["cid"], d)
    if duoc:
        assert r.status_code == 200, r.text
        assert list(diem(db, dc["cid"])) == ["TP.HCM", "Long An", "Tiền Giang", "Cần Thơ"]
    else:
        assert (r.status_code, r.json()["ma"]) == (422, "BR-79")


# AC14 – gợi ý (K4, TC6-BR82-01): Đ10 Vĩnh Long → Cần Thơ sau khi đã thêm Đ9; tới Cần Thơ 12:00 = hạn Đ2
@pytest.mark.parametrize(("tre", "canh_bao"), [(0, False), (1, True)])
def test_d3_ac14_canh_bao_tre_han(client, db, dc, dp, tre, canh_bao):
    giao_xong(db, dc)
    d9 = don(dc, 9, "Tiền Giang", "Cần Thơ", 900)
    d10 = don(dc, 10, "Vĩnh Long", "Cần Thơ", 500)
    db.commit()
    assert them(client, dc["cid"], d9).status_code == 200
    diem(db, dc["cid"])["Tiền Giang"].tre_phut = tre
    db.commit()
    [x] = goi_y(client, dc["cid"])["don"]
    assert (x["ma_don"], x["them_diem_dung"], x["tre_them_phut"]) == ("DH-0010", True, 20)
    if not canh_bao:
        assert x["canh_bao"] == []
        assert them(client, dc["cid"], d10).status_code == 200
        return
    assert x["canh_bao"] == ["Đơn DH-0002 có thể trễ hạn: tới kho nhận 12:01, hạn 12:00"]
    r = them(client, dc["cid"], d10)
    assert (r.status_code, r.json()["ma"]) == (422, "BR-82")
    r = them(client, dc["cid"], d10, ly_do="Khách Đ10 gấp, đã báo khách Đ2")
    assert r.status_code == 200, r.text
    ls = db.scalar(
        select(LichSuTrangThai).where(LichSuTrangThai.doi_tuong_id == d10.id, LichSuTrangThai.sang == "DA_GHEP")
    )
    assert ls.ly_do == "Thêm khi xe đang chạy: Khách Đ10 gấp, đã báo khách Đ2"


def test_d3_ac14_thu_tu_va_khong_nen_ghe(client, db, dc, dp):
    giao_xong(db, dc)
    db.get(DonHang, dc["d1"].id).kg = 3600  # trên xe 4.800, trống 200 = 4% < CFG-26 5%
    for so, lay, han, cuoc in (
        (20, "Tiền Giang", luc(15), 1000000),
        (21, "Vĩnh Long", luc(15), 2000000),
        (22, "Tiền Giang", luc(15), 3000000),
        (23, "Vĩnh Long", luc(13), 500000),
    ):
        don(dc, so, lay, "Cần Thơ", 50, han, cuoc)
    db.commit()
    g = goi_y(client, dc["cid"])
    # sát hạn → không thêm điểm dừng → cước cao
    assert [x["ma_don"] for x in g["don"]] == ["DH-0023", "DH-0022", "DH-0020", "DH-0021"]
    assert g["khong_nen_ghe"] is True


# AC15 – BR-99
def test_d3_ac15_bo_kho_chua_ghe(client, db, dc, dp):
    # TC6-BR99-01: đơn Long An → CT thêm khi xe ở TP.HCM; xe đi thẳng tới Tiền Giang
    _bo_long_an(db, dc)
    dung_o(db, dc["cid"], "TP.HCM")
    d = don(dc, 16, "Long An", "Cần Thơ", 500)
    db.commit()
    assert them(client, dc["cid"], d).status_code == 200
    dp.tai_xe(client)
    assert quet(client, "DH-0001").status_code == 200
    assert quet(client, "DH-0004").status_code == 200
    dc["dong"].t = luc(6, 30)
    assert roi(client, dc["cid"]).status_code == 200
    ct = client.get(f"/api/toi/chuyen/{dc['cid']}").json()
    assert {p["nut"]: p["bo_qua_duoc"] for p in ct["diem_dung"]} == {
        "TP.HCM": False,
        "Long An": True,
        "Tiền Giang": False,
        "Cần Thơ": False,
    }
    dc["dong"].t = luc(8, 0)
    r = toi(client, dc["cid"], nut(db, "Tiền Giang"))
    assert r.status_code == 200, r.text
    assert list(diem(db, dc["cid"])) == ["TP.HCM", "Tiền Giang", "Cần Thơ"]
    assert trang_thai(db, d) == "CHO_GHEP"
    dp.dieu_phoi()
    tb = [x for x in client.get("/api/thong-bao").json()["thong_bao"] if x["loai"] == "DON_BO_KHO"]
    assert [(x["tieu_de"], x["doi_tuong"]["id"]) for x in tb] == [
        ("Đơn DH-0016 về chờ ghép, cần xếp chuyến khác", d.id)
    ]
    assert "Long An" in tb[0]["noi_dung"]


def test_d3_ac15_hai_dieu_phoi_cung_them(client, db, dc, dp):
    # TC6-BR99-02: trống 1.100, hai người cùng thêm 900: người sau bị chặn khi kiểm lại lúc bấm
    giao_xong(db, dc)
    d9 = don(dc, 9, "Tiền Giang", "Cần Thơ", 900)
    db.commit()
    assert them(client, dc["cid"], d9).status_code == 200
    a, b = don(dc, 24, "Tiền Giang", "Cần Thơ", 900), don(dc, 25, "Tiền Giang", "Cần Thơ", 900)
    db.commit()
    goi = goi_y(client, dc["cid"])["don"]
    assert {x["ma_don"] for x in goi} == {"DH-0024", "DH-0025"}  # cả hai cùng thấy gợi ý
    assert them(client, dc["cid"], a).status_code == 200
    r = them(client, dc["cid"], b)
    assert (r.status_code, r.json()["ma"]) == (422, "BR-79")


def test_d3_ac15_go_don_them(client, db, dc, dp):
    # TC6-BR99-03
    _bo_long_an(db, dc)
    dung_o(db, dc["cid"], "TP.HCM")
    d16 = don(dc, 16, "Long An", "Cần Thơ", 300)
    d17 = don(dc, 17, "TP.HCM", "Cần Thơ", 200)
    db.commit()
    assert them(client, dc["cid"], d16).status_code == 200
    assert them(client, dc["cid"], d17).status_code == 200
    assert [x["ma_don"] for x in goi_y(client, dc["cid"])["don_them"]] == ["DH-0016", "DH-0017"]
    go = lambda d: client.post(f"/api/chuyen/{dc['cid']}/go-don-them", json={"don_id": d.id})  # noqa: E731
    r = go(dc["d1"])  # đơn ghép từ lúc lập
    assert (r.status_code, r.json()["ma"]) == (422, "BR-99")
    dat(db, d17, "DA_LAY")
    r = go(d17)
    assert (r.status_code, r.json()["ma"]) == (422, "BR-99")
    assert go(d16).status_code == 200
    assert trang_thai(db, d16) == "CHO_GHEP"
    assert list(diem(db, dc["cid"])) == ["TP.HCM", "Tiền Giang", "Cần Thơ"]  # Long An hết việc thì bỏ


def test_d3_ac15_giua_hai_kho_va_vai_tro(client, db, dc, dp, dang_nhap_voi):
    giao_xong(db, dc)
    d9 = don(dc, 9, "Tiền Giang", "Cần Thơ", 900)
    db.commit()
    tg = diem(db, dc["cid"])["Tiền Giang"]
    tg.roi_luc = luc(9, 20)
    db.commit()
    r = them(client, dc["cid"], d9)
    assert (r.status_code, r.json()["ma"]) == (422, "BR-99")
    assert goi_y(client, dc["cid"])["kho"] is None
    for vai in ("TAI_XE", "KE_TOAN"):
        if vai == "TAI_XE":
            dp.tai_xe(client)
        else:
            dang_nhap_voi("KE_TOAN")
        assert client.get(f"/api/chuyen/{dc['cid']}/goi-y-them").status_code == 403
        for duong in ("them-don", "go-don-them"):
            assert client.post(f"/api/chuyen/{dc['cid']}/{duong}", json={"don_id": d9.id}).status_code == 403
        assert client.post(f"/api/chuyen/{dc['cid']}/khong-them").status_code == 403
