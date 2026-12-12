"""Story D1 (nghiệp vụ 0.6): tuyến về, vị trí xe và người, kho cuối, định mức theo đoạn. Hàm thuần."""

from datetime import UTC, datetime

import pytest

from app.domain.tuyen import NutTuyen, canh_bao_br20, dao_tuyen, kiem_br66_thoi_gian_tuyen, kiem_cau_truc_tuyen
from app.domain.vi_tri import (
    BAI,
    KHO,
    TREN_DUONG,
    ChinhTay,
    ChuyenDaLap,
    ViTri,
    dinh_muc_chuyen,
    kho_cuoi_chuyen,
    vi_tri_luc,
)
from app.loi import LoiNghiepVu

HCM, LA, TG, VL, CT = 1, 2, 3, 4, 5
# T01 mục 12: TP.HCM 0/0 · Long An 60/50 · Tiền Giang 120/75 (nghỉ) · Vĩnh Long 210/135 · Cần Thơ 270/170
T01 = [
    NutTuyen(HCM, 0, 0),
    NutTuyen(LA, 60, 50),
    NutTuyen(TG, 120, 75, la_diem_nghi=True),
    NutTuyen(VL, 210, 135),
    NutTuyen(CT, 270, 170),
]


def gio(h: int, m: int = 0, ngay: int = 22) -> datetime:
    return datetime(2026, 10, ngay, h, m, tzinfo=UTC)


# AC3 – tuyến về
def test_d1_ac3_t01_sinh_t01_v_dung_muc_12():
    assert dao_tuyen(T01) == [
        NutTuyen(CT, 0, 0),
        NutTuyen(VL, 60, 35),
        NutTuyen(TG, 150, 95, la_diem_nghi=True),
        NutTuyen(LA, 210, 120),
        NutTuyen(HCM, 270, 170),
    ]


def test_d1_ac3_tuyen_ve_van_qua_kiem_cau_truc_br66_br20():
    ve = dao_tuyen(T01)
    kiem_cau_truc_tuyen(ve)
    kiem_br66_thoi_gian_tuyen(ve, 10)
    assert canh_bao_br20(ve, {}, 4) == []  # nghỉ ở Tiền Giang: 150′ và 120′


def test_d1_ac3_tuyen_mot_kho_khong_tao_duoc_tuyen_ve():
    with pytest.raises(LoiNghiepVu):
        dao_tuyen([NutTuyen(HCM, 0, 0)])


# AC5 – vị trí
def c01(**kw) -> ChuyenDaLap:
    """C01: TP.HCM 06:00 → Cần Thơ, hoàn thành 12:00 (K2)."""
    mac_dinh = dict(bat_dau=gio(6), hoan_thanh=gio(12), da_xong=False, nut_cuoi_id=CT)
    return ChuyenDaLap(**(mac_dinh | kw))


def test_d1_ac5_chua_co_chuyen_o_kho_goc_trong_thi_bai():
    assert vi_tri_luc(gio(8), [], [], HCM) == ViTri(KHO, HCM)
    assert vi_tri_luc(gio(8), [], [], None) == ViTri(BAI)


def test_d1_ac5_sau_chuyen_o_kho_cuoi_trong_luc_chay_tren_duong():
    assert vi_tri_luc(gio(9), [c01()], [], HCM) == ViTri(TREN_DUONG)
    assert vi_tri_luc(gio(12), [c01()], [], HCM) == ViTri(KHO, CT)  # đúng giờ hoàn thành dự kiến
    assert vi_tri_luc(gio(9), [c01(da_xong=True, hoan_thanh=gio(8, 50))], [], HCM) == ViTri(KHO, CT)


def test_d1_ac5_chuyen_bat_dau_sau_thoi_diem_xet_khong_tinh():
    assert vi_tri_luc(gio(6), [c01()], [], HCM) == ViTri(KHO, HCM)  # bắt đầu đúng 06:00: chưa tính
    assert vi_tri_luc(gio(5, 59), [c01()], [], HCM) == ViTri(KHO, HCM)


def test_d1_ac5_ket_thuc_do_su_co_o_noi_dung():
    hong = c01(da_xong=True, hoan_thanh=gio(9, 30), ket_thuc_bat_thuong=True, nut_dung_id=VL)
    assert vi_tri_luc(gio(10), [hong], [], HCM) == ViTri(KHO, VL)


def test_d1_ac5_chinh_tay_sau_chuyen_cuoi_thang_truoc_thi_khong():
    chinh = [ChinhTay(gio(13), HCM)]
    assert vi_tri_luc(gio(14), [c01()], chinh, HCM) == ViTri(KHO, HCM)  # kéo xe về
    assert vi_tri_luc(gio(12, 30), [c01()], chinh, HCM) == ViTri(KHO, CT)  # chưa tới lúc chỉnh
    truoc_chuyen = [ChinhTay(gio(5), TG)]
    assert vi_tri_luc(gio(14), [c01()], truoc_chuyen, HCM) == ViTri(KHO, CT)  # chuyến sau đó thắng
    assert vi_tri_luc(gio(14), [c01()], [ChinhTay(gio(13), None)], HCM) == ViTri(BAI)


def test_d1_ac5_chuyen_dieu_xe_ve_bai():
    ve_bai = ChuyenDaLap(gio(13), gio(13, 30), da_xong=True, nut_cuoi_id=None, den_bai=True)
    assert vi_tri_luc(gio(14), [c01(da_xong=True), ve_bai], [], HCM) == ViTri(BAI)


def test_d1_ac5_lay_chuyen_gan_nhat_theo_gio_bat_dau():
    t01v = ChuyenDaLap(gio(14), gio(19, 25), da_xong=True, nut_cuoi_id=HCM)
    assert vi_tri_luc(gio(20), [t01v, c01(da_xong=True)], [], None) == ViTri(KHO, HCM)
    assert vi_tri_luc(gio(13), [t01v, c01(da_xong=True)], [], None) == ViTri(KHO, CT)


# AC13 – kho cuối (thứ tự trên tuyến T01: HCM 1 … Cần Thơ 5)
def test_d1_ac13_kho_cuoi_mac_dinh_la_kho_giao_xa_nhat():
    assert kho_cuoi_chuyen([3, 5], None, 1, 5) == 5  # giao Tiền Giang và Cần Thơ → Cần Thơ
    assert kho_cuoi_chuyen([3], None, 1, 5) == 3  # chỉ giao Tiền Giang


def test_d1_ac13_chon_kho_xa_hon_duoc_gan_hon_thi_khong():
    assert kho_cuoi_chuyen([3], 5, 1, 5) == 5
    assert kho_cuoi_chuyen([3], 3, 1, 5) == 3  # biên: đúng kho giao xa nhất
    with pytest.raises(LoiNghiepVu, match="gần hơn"):
        kho_cuoi_chuyen([3], 2, 1, 5)
    with pytest.raises(LoiNghiepVu):
        kho_cuoi_chuyen([], 6, 1, 5)  # ngoài tuyến
    with pytest.raises(LoiNghiepVu):
        kho_cuoi_chuyen([], 1, 1, 5)  # không sau kho đầu


def test_d1_ac13_chuyen_0_don_bat_buoc_chon_kho_cuoi():
    with pytest.raises(LoiNghiepVu) as e:
        kho_cuoi_chuyen([], None, 1, 5)
    assert e.value.ma == "BR-23"
    assert kho_cuoi_chuyen([], 4, 1, 5) == 4


# AC13 – định mức theo đoạn chạy (K9): dầu 550.000, cầu đường 200.000, bốc xếp 250.000, T01 170 km
def test_d1_ac13_dinh_muc_ket_thuc_o_tien_giang():
    dm = dinh_muc_chuyen(550_000, 200_000, 250_000, 170, 75, 0, co_don=True, buoc=1000)
    assert (dm.dau, dm.cau_duong, dm.boc_xep, dm.tong) == (243_000, 89_000, 250_000, 582_000)


def test_d1_ac13_dinh_muc_chuyen_0_don_khong_co_boc_xep():
    dm = dinh_muc_chuyen(550_000, 200_000, 250_000, 170, 75, 0, co_don=False, buoc=1000)
    assert (dm.boc_xep, dm.tong) == (0, 332_000)


def test_d1_ac13_dinh_muc_di_tu_bai_va_chay_het_tuyen():
    tu_bai = dinh_muc_chuyen(550_000, 200_000, 250_000, 170, 170, 10, co_don=True, buoc=1000)
    assert (tu_bai.dau, tu_bai.cau_duong) == (583_000, 212_000)
    het = dinh_muc_chuyen(550_000, 200_000, 250_000, 170, 170, 0, co_don=True, buoc=1000)
    assert het.tong == 1_000_000  # chia hết: không làm tròn thêm


def test_ten_noi_tren_duong_khong_lap_chu_dang():
    """Câu ghép "đang ở {nơi}" không thành "đang ở đang trên đường" (góp ý review D4)."""
    from app.modules.chuyen.vi_tri import ten_noi

    assert ten_noi(None, ViTri(TREN_DUONG)) == "trên đường (chuyến khác)"
