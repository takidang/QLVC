"""Vị trí xe, tài xế và các con số của chuyến theo đoạn chạy (nghiep-vu.md 0.6: mục 2, 2.1, BR-23, 71, 74–77).
Hàm thuần, test không cần CSDL."""

from dataclasses import dataclass
from datetime import datetime

from app.loi import LoiNghiepVu

KHO, BAI, TREN_DUONG = "KHO", "BAI", "TREN_DUONG"


@dataclass(frozen=True)
class ViTri:
    loai: str  # KHO | BAI | TREN_DUONG
    nut_id: int | None = None

    @classmethod
    def kho(cls, nut_id: int | None) -> "ViTri":
        return cls(KHO, nut_id) if nut_id is not None else cls(BAI)


@dataclass(frozen=True)
class ChuyenDaLap:
    """Một chuyến (khác HUY) của xe hoặc người, đủ để suy vị trí."""

    bat_dau: datetime  # giờ khởi hành thật nếu đã chạy, không thì dự kiến (giờ rời bãi nếu đi từ bãi)
    hoan_thanh: datetime  # giờ kết thúc thật nếu đã xong, không thì hoàn thành dự kiến
    da_xong: bool  # HOAN_THANH hoặc DA_QUYET_TOAN
    nut_cuoi_id: int | None
    den_bai: bool = False
    ket_thuc_bat_thuong: bool = False
    nut_dung_id: int | None = None

    @property
    def noi_den(self) -> ViTri:
        if self.ket_thuc_bat_thuong:
            return ViTri.kho(self.nut_dung_id)
        return ViTri(BAI) if self.den_bai else ViTri.kho(self.nut_cuoi_id)


@dataclass(frozen=True)
class ChinhTay:
    luc: datetime
    nut_id: int | None  # trống = bãi


def vi_tri_luc(t: datetime, chuyen: list[ChuyenDaLap], chinh_tay: list[ChinhTay], kho_goc_id: int | None) -> ViTri:
    """BR-74, 75, 77: vị trí tại thời điểm t.
    Chuyến gần nhất bắt đầu trước t: đã xong hoặc t ≥ hoàn thành thì ở nơi đến, còn không thì đang trên đường.
    Lần chỉnh tay sau khi chuyến đó hoàn thành (và trước t) thắng. Chưa có gì: kho gốc, trống thì bãi."""
    truoc = [c for c in chuyen if c.bat_dau < t]
    gan_nhat = max(truoc, key=lambda c: c.bat_dau, default=None)
    if gan_nhat is not None and not gan_nhat.da_xong and t < gan_nhat.hoan_thanh:
        return ViTri(TREN_DUONG)
    moc = gan_nhat.hoan_thanh if gan_nhat else None
    chinh = [c for c in chinh_tay if c.luc < t and (moc is None or c.luc >= moc)]
    if chinh:
        return ViTri.kho(max(chinh, key=lambda c: c.luc).nut_id)
    return gan_nhat.noi_den if gan_nhat else ViTri.kho(kho_goc_id)


def kho_cuoi_chuyen(thu_tu_giao: list[int], thu_tu_chon: int | None, thu_tu_dau: int, so_kho: int) -> int:
    """Kho cuối chuyến (mục 2, BR-23): mặc định kho giao xa nhất; chọn được kho xa hơn trên tuyến;
    chuyến 0 đơn bắt buộc chọn. Thứ tự tính trên tuyến, 1 … so_kho."""
    xa_nhat = max(thu_tu_giao, default=None)
    if thu_tu_chon is None:
        if xa_nhat is None:
            raise LoiNghiepVu("BR-23", "Chuyến không có đơn: phải chọn kho cuối chuyến")
        return xa_nhat
    if not thu_tu_dau < thu_tu_chon <= so_kho:
        raise LoiNghiepVu("KHO_CUOI_SAI", "Kho cuối phải nằm trên tuyến, sau kho đầu chuyến")
    if xa_nhat is not None and thu_tu_chon < xa_nhat:
        raise LoiNghiepVu("KHO_CUOI_SAI", "Kho cuối không được gần hơn kho giao xa nhất của chuyến")
    return thu_tu_chon


@dataclass(frozen=True)
class DinhMuc:
    dau: int
    cau_duong: int
    boc_xep: int

    @property
    def tong(self) -> int:
        return self.dau + self.cau_duong + self.boc_xep


def dinh_muc_chuyen(
    dm_dau: int, dm_cau_duong: int, dm_boc_xep: int, km_tuyen: int, km_doan: int, km_bai: int, co_don: bool, buoc: int
) -> DinhMuc:
    """Mục 2.1 "Định mức của chuyến": dầu, cầu đường = định mức tuyến × (km đoạn chạy + km bãi) / km tuyến,
    làm tròn lên bội `buoc` (CFG-06) từng khoản; bốc xếp giữ mức tuyến, chuyến 0 đơn thì 0."""

    def chia(tien: int) -> int:
        if km_tuyen <= 0:
            return tien
        # Số nguyên, không float: làm tròn lên chính xác cả khi chia hết
        return -(-tien * (km_doan + km_bai) // (km_tuyen * buoc)) * buoc

    return DinhMuc(chia(dm_dau), chia(dm_cau_duong), dm_boc_xep if co_don else 0)
