"""Story D2 (nghiệp vụ 0.6): lịch trình theo kho, nghỉ BR-20, tải theo đoạn, ghép theo kho. Số theo mục 12 (K2, K3).

T01: TP.HCM 0′ · Long An 60′ · Tiền Giang 120′ · Vĩnh Long 210′ · Cần Thơ 270′. C01 khởi hành 20/10 06:00.
CFG-08 = 20, CFG-11 = 5, CFG-18 = 15, lái liên tục tối đa 4 giờ. X1: 5.000 kg, 20 m³."""

from datetime import datetime
from decimal import Decimal

from app.domain.lich_trinh import (
    DonGhep,
    ThamSoDung,
    ket_thuc_du_kien,
    lich_trinh,
    tai_lon_nhat,
    tai_theo_doan,
    xet_ghep,
    xet_tai,
)
from app.thoi_gian import GIO_VN

HCM, LA, TG, VL, CT = 1, 2, 3, 4, 5
THU_TU = {HCM: 1, LA: 2, TG: 3, VL: 4, CT: 5}
PHUT = {HCM: 0, LA: 60, TG: 120, VL: 210, CT: 270}
TEN = {HCM: "kho TP.HCM", LA: "kho Long An", TG: "kho Tiền Giang", VL: "kho Vĩnh Long", CT: "kho Cần Thơ"}
TS = ThamSoDung(cfg08=20, cfg11=5, cfg18=15, lien_tuc=240)


def luc(gio: int, phut: int = 0, ngay: int = 20) -> datetime:
    return datetime(2030, 10, ngay, gio, phut, tzinfo=GIO_VN)


def don(id_: int, lay: int, giao: int, kg, m3, han: datetime | None = None, ma: str | None = None) -> DonGhep:
    return DonGhep(id_, ma or f"Đ{id_}", Decimal(kg), Decimal(m3), lay, giao, han or luc(18))


D1 = don(1, HCM, CT, 1800, 6, luc(14))
D2 = don(2, LA, CT, 1200, 3, luc(12))
D3 = don(3, HCM, VL, 1500, 5, luc(10))
D4 = don(4, HCM, TG, 800, 2, luc(18))
D6 = don(6, HCM, CT, 2500, 5, luc(18))
D8 = don(8, HCM, TG, 300, 1, luc(18))


def kho(diem) -> list[tuple]:
    """Mỗi kho một dòng: (kho, giờ tới, phút dừng, giờ rời)."""
    ra = []
    for d in diem:
        if not ra or ra[-1][0] != d.nut:
            ra.append((d.nut, d.eta, d.phut_dung, d.roi))
    return ra


def test_d2_ac5_lich_trinh_c01_bon_diem_dung_vinh_long_di_qua():  # TC6-BR63-01
    diem = lich_trinh(luc(6), THU_TU, PHUT, [D1, D4, D2], TS)
    assert kho(diem) == [
        (HCM, luc(6), 25, luc(6, 25)),
        (LA, luc(7, 25), 20, luc(7, 45)),
        (TG, luc(8, 45), 20, luc(9, 5)),
        (CT, luc(11, 35), 25, luc(12)),
    ]
    assert ket_thuc_du_kien(luc(6), 270, diem, 120) == luc(14)  # hoàn thành 12:00 + CFG-05 120′


def test_d2_ac5_tai_kho_giao_truoc_nhan_sau():  # TC6-BR63-02
    giao_tg = don(4, HCM, TG, 100, 1)
    nhan_tg = don(9, TG, CT, 100, 1)
    o_tg = [(d.viec, d.don.id) for d in lich_trinh(luc(6), THU_TU, PHUT, [nhan_tg, giao_tg], TS) if d.nut == TG]
    assert o_tg == [("GIAO", 4), ("LAY", 9)]


def test_d2_ac5_trong_nhom_han_som_truoc_roi_ma_don():
    a = don(1, HCM, CT, 1, 1, luc(18), "Đ-B")
    b = don(2, HCM, CT, 1, 1, luc(15), "Đ-C")
    c = don(3, HCM, CT, 1, 1, luc(18), "Đ-A")
    o_hcm = [d.don.ma_don for d in lich_trinh(luc(6), THU_TU, PHUT, [a, b, c], TS) if d.nut == HCM]
    assert o_hcm == ["Đ-C", "Đ-A", "Đ-B"]


def test_d2_ac5_muoi_don_cung_kho_dung_65_phut():  # TC6-BR63-03
    ds = [don(i, HCM, CT, 10, 0.1) for i in range(1, 11)]
    diem = lich_trinh(luc(6), THU_TU, PHUT, ds, TS)
    assert kho(diem)[0][2] == 20 + 9 * 5


def test_d2_ac6_lai_qua_4_gio_cong_15_phut_nghi():  # TC6-BR20-01
    # T01-V: Cần Thơ 0′ → TP.HCM 270′; một đơn Cần Thơ → TP.HCM, khởi hành 14:00
    thu_tu, phut = {CT: 1, HCM: 2}, {CT: 0, HCM: 270}
    diem = lich_trinh(luc(14), thu_tu, phut, [don(1, CT, HCM, 100, 1, luc(23))], TS)
    assert kho(diem) == [(CT, luc(14), 20, luc(14, 20)), (HCM, luc(19, 5), 20, luc(19, 25))]


def test_d2_ac6_dung_kho_tu_15_phut_ngat_lai_lien_tuc():  # TC6-BR20-02
    diem = lich_trinh(luc(6), THU_TU, PHUT, [D1, D4, D2], TS)
    assert kho(diem)[-1][1] == luc(11, 35)  # không cộng nghỉ: lái liên tục lâu nhất 150′ (Tiền Giang → Cần Thơ)


def test_d2_ac6_dung_240_phut_khong_nghi_241_thi_nghi():
    thu_tu = {HCM: 1, CT: 2}
    vua = lich_trinh(luc(6), thu_tu, {HCM: 0, CT: 240}, [don(1, HCM, CT, 1, 1, luc(23))], TS)
    qua = lich_trinh(luc(6), thu_tu, {HCM: 0, CT: 241}, [don(1, HCM, CT, 1, 1, luc(23))], TS)
    assert kho(vua)[-1][1] == luc(10, 20)  # rời 06:20 + 240′
    assert kho(qua)[-1][1] == luc(10, 36)  # 240′, nghỉ 15′, thêm 1′


def test_d2_ac7_tai_theo_doan_k3_bien_5000():  # TC6-BR01-01
    them = [don(11, LA, CT, 1200, 1), don(12, TG, CT, 2000, 1)]
    doan = tai_theo_doan([D1, D4, *them], THU_TU)
    assert [(k, kg) for k, kg, _ in doan] == [(HCM, 2600), (LA, 3800), (TG, 5000)]
    assert xet_tai([D1, D4, *them], THU_TU, 5000, Decimal(20)) == []


def test_d2_ac7_vuot_1_kg_bao_dung_kho():  # TC6-BR01-02
    them = [don(11, LA, CT, 1200, 1), don(12, TG, CT, 2001, 1)]
    vp = xet_tai([D1, D4, *them], THU_TU, 5000, Decimal(20), TEN)
    assert [v["ma"] for v in vp] == ["BR-01"]
    assert "kho Tiền Giang" in vp[0]["thong_diep"] and "5.001 kg" in vp[0]["thong_diep"]


def test_d2_ac7_cach_cong_tong_cu_khong_chan_oan():
    # 0.5 cộng tổng 5.800 kg sẽ chặn; theo đoạn chỉ 5.000
    them = [don(11, LA, CT, 1200, 1), don(12, TG, CT, 2000, 1)]
    assert sum(x.kg for x in [D1, D4, *them]) == 5800
    assert tai_lon_nhat([D1, D4, *them], THU_TU)[0] == 5000


def test_d2_ac7_them_d6_vuot_luc_roi_tp_hcm():  # TC6-BR01-03
    vp = xet_tai([D1, D4, D6], THU_TU, 5000, Decimal(20), TEN)
    assert [v["ma"] for v in vp] == ["BR-01"]
    assert "kho TP.HCM" in vp[0]["thong_diep"] and "5.100 kg" in vp[0]["thong_diep"]


def test_d2_ac7_the_tich_vuot_o_dung_doan():  # TC6-BR02-01
    them = [don(11, LA, CT, 1200, 3), don(12, TG, CT, 100, Decimal("11.5"))]  # rời TG: 6 + 3 + 11,5 = 20,5 m³
    vp = xet_tai([D1, D4, *them], THU_TU, 5000, Decimal(20), TEN)
    assert [v["ma"] for v in vp] == ["BR-02"]
    assert "kho Tiền Giang" in vp[0]["thong_diep"] and "20,5 m³" in vp[0]["thong_diep"]


def test_d2_ac8_kho_khong_thuoc_tuyen_br03():  # TC6-BR03-01
    binh_duong = 99
    _, vp = xet_ghep([don(7, binh_duong, CT, 1, 1)], {7}, THU_TU, PHUT, luc(6), TS, 5000, Decimal(20))
    assert [v["ma"] for v in vp] == ["BR-03"]


def test_d2_ac8_nguoc_chieu_br04():  # TC6-BR04-01
    _, vp = xet_ghep([don(7, VL, LA, 1, 1)], {7}, THU_TU, PHUT, luc(6), TS, 5000, Decimal(20))
    assert [v["ma"] for v in vp] == ["BR-04"]


def test_d2_ac8_d3_toi_vinh_long_1020_tre_han_br06():  # TC6-BR06-01
    _, vp = xet_ghep([D1, D4, D3], {3}, THU_TU, PHUT, luc(6), TS, 5000, Decimal(20))
    assert [(v["ma"], v["don_id"]) for v in vp] == [("BR-06", 3)]
    assert "10:20" in vp[0]["thong_diep"]


def test_d2_ac8_them_d8_duoc_can_tho_1145():  # TC6-BR06-02
    diem, vp = xet_ghep([D1, D4, D2, D8], {8}, THU_TU, PHUT, luc(6), TS, 5000, Decimal(20))
    assert vp == []
    assert kho(diem)[0][2] == 30  # TP.HCM 3 việc
    assert kho(diem)[-1][1] == luc(11, 45)


def test_d2_ac8_d2_han_1140_loi_neu_dung_don_cu():  # TC6-BR67-01
    d2 = don(2, LA, CT, 1200, 3, luc(11, 40))
    assert xet_ghep([D1, D4, d2], set(), THU_TU, PHUT, luc(6), TS, 5000, Decimal(20))[1] == []  # 11:35 được
    _, vp = xet_ghep([D1, D4, d2, D8], {8}, THU_TU, PHUT, luc(6), TS, 5000, Decimal(20))
    assert [(v["ma"], v["don_id"]) for v in vp] == [("BR-06", 2)]
    assert vp[0]["thong_diep"].startswith("Đơn đã ghép Đ2")
