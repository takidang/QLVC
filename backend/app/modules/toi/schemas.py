from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.kieu import ChuBatBuoc
from app.modules.chuyen.schemas import ChuyenRa, DiemDungRa, TaiHienTai


class ChuyenCuaToi(ChuyenRa):
    """Một dòng "Chuyến của tôi" (UC-17). Không có trường tiền."""

    so_don: int


class DiemCuaToi(BaseModel):
    """Một điểm dừng kèm đơn ở điểm đó: đủ để tài xế tìm đường, gọi điện, kiểm hàng. Không có cước (UC-17 số 3)."""

    thu_tu: int
    nut: str
    viec: Literal["LAY", "GIAO"]
    eta: datetime
    roi: datetime | None  # giờ rời kho dự kiến (mục 2.1)
    phut_dung: int
    don_id: int
    ma_don: str
    ten_khach: str
    mo_ta: str | None
    kg: Decimal
    m3: Decimal
    so_kien: int
    trang_thai_don: str
    da_lay: bool  # đã quét lấy trong chuyến này (nhãn điểm Lấy khi đơn giao thất bại)
    nguoi_lien_he: str | None
    sdt: str
    han_giao: datetime | None
    tra_hang: bool = False  # D6 BR-90: lần ghép chở đơn trả về kho gửi (không hạn, không giao không được)


class ChuyenCuaToiChiTiet(ChuyenCuaToi):
    luong_tai_xe_chot: int | None  # BR-71: lương khoán đã chốt của chính tài xế
    lich_trinh: list[DiemCuaToi]
    diem_dung: list[DiemDungRa] = []  # D3: kho có việc, tới / rời (BR-98), trễ (BR-73)
    tu_choi_cho: bool = False  # BR-87
    tai_hien_tai: TaiHienTai | None = None  # BR-97, khi chuyến đang chạy
    ten_phu_xe: str | None = None  # D5: phụ xe đi cùng (còn trên xe)
    sdt_phu_xe: str | None = None


class CauHoiNhan(BaseModel):
    chuyen_id: int
    ma_chuyen: str
    han: datetime


class TrangThaiNhan(BaseModel):
    """BR-85: DANG_CHAY|SAN_SANG|NGHI|CHO_TRA_LOI."""

    trang_thai: str
    hoi: CauHoiNhan | None = None
    nghi_den: datetime | None = None


class TiepTucVao(BaseModel):
    model_config = ConfigDict(extra="forbid")

    chay_tiep: bool


class TuChoiToiVao(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ly_do: ChuBatBuoc = Field(max_length=300)


class ToiRoiKhoVao(BaseModel):
    """BR-98: giờ do máy chủ ghi, gửi giờ (hay trường lạ) → 400. GPS nếu có, gửi đủ cả hai."""

    model_config = ConfigDict(extra="forbid")

    nut_id: int | None = None  # "Đã tới kho": kho đang tới, phải đúng kho kế tiếp trong lộ trình
    lat: Decimal | None = Field(default=None, ge=-90, le=90)
    lng: Decimal | None = Field(default=None, ge=-180, le=180)
