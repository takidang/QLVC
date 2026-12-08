from datetime import datetime
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator

from app.kieu import ChuBatBuoc, SoDienThoai

SoKg = Annotated[Decimal, Field(gt=0, max_digits=10, decimal_places=2)]
SoKhoi = Annotated[Decimal, Field(gt=0, max_digits=8, decimal_places=2)]
Ten = Annotated[ChuBatBuoc, Field(max_length=100)]
TrangThaiDon = Literal["CHO_GHEP", "DA_GHEP", "DA_LAY", "DA_GIAO", "THAT_BAI", "TRA_HANG", "HUY"]  # ST-O


class TinhCuocVao(BaseModel):
    nut_lay_id: int
    nut_giao_id: int
    kg: SoKg
    m3: SoKhoi


class TinhCuocRa(BaseModel):
    kl_quy_doi: Decimal
    kl_tinh_cuoc: Decimal
    don_gia_kg: int
    cuoc_toi_thieu: int
    cuoc: int


class DonVao(BaseModel):
    # Thời gian phải có múi giờ (AwareDatetime): thiếu múi giờ → 400 (quyết định UC-08 số 2)
    model_config = ConfigDict(extra="forbid")

    khach_hang_id: int
    mo_ta: Annotated[str, Field(max_length=300)] | None = None
    kg: SoKg
    m3: SoKhoi
    so_kien: Annotated[int, Field(ge=1)]

    # 0.6: đơn kho → kho (story D2); khách mang hàng tới kho gửi, người nhận tới kho nhận
    nut_lay_id: int  # kho gửi
    nguoi_lien_he_lay: Ten | None = None  # người gửi
    sdt_lay: SoDienThoai
    nut_giao_id: int  # kho nhận
    nguoi_nhan: Ten
    sdt_nhan: SoDienThoai
    han_giao: AwareDatetime
    # BR-112: kho đã nhận hàng của khách (ghi lúc tạo nếu khách đã mang tới); có thì phải đủ cả hai
    kho_nhan_hang_luc: AwareDatetime | None = None
    nguoi_nhan_tai_kho: Ten | None = None

    @model_validator(mode="after")
    def _kho_nhan_du_hai(self):
        if (self.kho_nhan_hang_luc is None) != (self.nguoi_nhan_tai_kho is None):
            raise ValueError("Kho nhận hàng lúc và người nhận tại kho phải có cả hai hoặc để trống cả hai")
        return self


class KhoNhanHangVao(BaseModel):
    """BR-112: Điều phối ghi kho đã nhận hàng của khách (sau khi tạo đơn)."""

    model_config = ConfigDict(extra="forbid")

    kho_nhan_hang_luc: AwareDatetime
    nguoi_nhan_tai_kho: Ten


class DonSua(BaseModel):
    """UC-10: gửi trường nào sửa trường đó. Không có khách, nút lấy / giao (quyết định 1): gửi lên → 400."""

    model_config = ConfigDict(extra="forbid")

    mo_ta: Annotated[str, Field(max_length=300)] | None = None
    kg: SoKg | None = None
    m3: SoKhoi | None = None
    so_kien: Annotated[int, Field(ge=1)] | None = None
    nguoi_lien_he_lay: Ten | None = None
    sdt_lay: SoDienThoai | None = None
    nguoi_nhan: Ten | None = None
    sdt_nhan: SoDienThoai | None = None
    han_giao: AwareDatetime | None = None

    @model_validator(mode="after")
    def _kiem(self):
        if not self.model_fields_set:
            raise ValueError("Không có trường nào để sửa")
        # Chỉ cột cho phép trống mới nhận null (mô tả, người gửi)
        cam_null = {
            "kg",
            "m3",
            "so_kien",
            "sdt_lay",
            "nguoi_nhan",
            "sdt_nhan",
            "han_giao",
        }
        if sai := sorted(k for k in self.model_fields_set & cam_null if getattr(self, k) is None):
            raise ValueError("Không được để trống: " + ", ".join(sai))
        return self


class HuyDonVao(BaseModel):
    """UC-10: hủy đơn, lý do bắt buộc (BR-34), lưu vào lịch sử trạng thái (BR-30)."""

    model_config = ConfigDict(extra="forbid")

    ly_do: ChuBatBuoc = Field(max_length=300)


class GhepLaiVao(BaseModel):
    """UC-22: ghép lại đơn THAT_BAI; nơi giữ hàng bắt buộc khi đã lấy (BR-69), được đổi hạn giao."""

    model_config = ConfigDict(extra="forbid")

    han_giao: AwareDatetime | None = None
    nut_giu_id: int | None = None  # kho đang giữ hàng (BR-69)


class TraHangVao(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ly_do: Annotated[ChuBatBuoc, Field(max_length=300)] | None = None


class DonRa(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    ma_don: str
    khach_hang_id: int
    ten_khach: str
    mo_ta: str | None
    kg: Decimal
    m3: Decimal
    so_kien: int
    nut_lay_id: int  # kho gửi
    ten_kho_lay: str
    tinh_lay: str
    nguoi_lien_he_lay: str | None
    sdt_lay: str
    nut_giao_id: int  # kho nhận
    ten_kho_giao: str
    tinh_giao: str
    nguoi_nhan: str
    sdt_nhan: str
    han_giao: datetime
    kl_tinh_cuoc: Decimal
    cuoc_tinh: int
    trang_thai: str
    tao_luc: datetime
    kho_nhan_hang_luc: datetime | None = None  # BR-112
    nguoi_nhan_tai_kho: str | None = None
    trang_thai_chuyen: str | None = None  # chỉ có ở danh sách: chuyến của đơn đang ghép (BR-33, 34)
    nut_giu_id: int | None = None  # kho đang giữ hàng (BR-69, 88)
    chieu_tra: bool = False  # D6 BR-90: đơn trả, lấy ở kho giữ, giao về kho gửi
    nut_giao_goc_id: int | None = None  # kho nhận ban đầu của đơn trả
    so_lan_kho_tu_choi: int = 0  # D6 BR-37, 89


class DonCanXuLyRa(DonRa):
    """UC-22 bước 1: đơn THAT_BAI kèm thông tin chọn cách xử lý (BR-36, 37)."""

    da_lay: bool
    so_lan_giao_tb_khach: int
    nguong: int  # CFG-04
    ly_do_cuoi: str | None
    cho_chuyen_xong: bool  # còn ghép hiệu lực: chuyến chưa kết thúc, chưa xử lý được
    o_kho_nhan: bool  # D6 BR-89: hàng đang ở kho nhận, Điều phối ghi kho nhận lại được
    tren_xe_su_co: bool  # BR-69: phải dỡ ở kho trước


class KhoVanTuChoiVao(BaseModel):
    """D6 BR-89: Điều phối đề nghị kho nhận lại mà kho vẫn từ chối."""

    model_config = ConfigDict(extra="forbid")

    ly_do: str = Field(min_length=1, max_length=300)
