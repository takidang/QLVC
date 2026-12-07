import re
from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, model_validator

from app.kieu import ChuBatBuoc, SoDienThoai


def chuan_hoa_ma(v: str) -> str:
    v = re.sub(r"\s", "", v).upper()
    if not re.fullmatch(r"[A-Z0-9\-]{2,20}", v):
        raise ValueError("Mã phụ xe gồm 2–20 chữ cái, chữ số hoặc dấu -")
    return v


def chuan_hoa_cccd(v: str) -> str:
    v = re.sub(r"\s", "", v)
    if not re.fullmatch(r"\d{12}", v):
        raise ValueError("CCCD gồm đúng 12 chữ số")
    return v


Ma = Annotated[str, AfterValidator(chuan_hoa_ma)]
Cccd = Annotated[str, AfterValidator(chuan_hoa_cccd)]
HoTen = Annotated[ChuBatBuoc, Field(max_length=100)]


class PhuXeVao(BaseModel):
    """BR-104: mã, họ tên, SĐT (không trùng), CCCD, ngày vào làm, kho gốc. Không có bằng lái, không tài khoản."""

    model_config = ConfigDict(extra="forbid")

    ma: Ma
    ho_ten: HoTen
    sdt: SoDienThoai
    cccd: Cccd
    ngay_vao_lam: date
    kho_goc_id: int | None = None  # vị trí ban đầu (BR-75); trống = ở bãi


class PhuXeSua(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ho_ten: HoTen | None = None
    sdt: SoDienThoai | None = None
    cccd: Cccd | None = None
    ngay_vao_lam: date | None = None
    kho_goc_id: int | None = None
    trang_thai: Literal["HOAT_DONG", "NGUNG"] | None = None  # BR-104: không xóa, chỉ ngừng

    @model_validator(mode="after")
    def khong_xoa_truong_bat_buoc(self):
        for truong in self.model_fields_set - {"kho_goc_id"}:
            if getattr(self, truong) is None:
                raise ValueError(f"{truong} không được để trống")
        return self


class PhuXeRa(BaseModel):
    id: int
    ma: str
    ho_ten: str
    sdt: str
    cccd: str
    ngay_vao_lam: date
    kho_goc_id: int | None
    trang_thai: str
    nghi_tu: datetime | None
    san_sang_luc: datetime | None
