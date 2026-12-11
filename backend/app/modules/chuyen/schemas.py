from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

from app.kieu import ChuBatBuoc
from app.modules.don.schemas import DonRa

TrangThaiChuyen = Literal["LAP", "DA_CHOT", "DANG_CHAY", "HOAN_THANH", "DA_QUYET_TOAN", "HUY"]  # ST-T


class ChuyenVao(BaseModel):
    # Giờ phải có múi giờ, thiếu → 400 (như UC-08)
    model_config = ConfigDict(extra="forbid")

    tuyen_id: int
    khoi_hanh_du_kien: AwareDatetime
    xe_id: int
    tai_xe_id: int


class LyDo(BaseModel):
    ma: str
    thong_diep: str


class ChuyenRa(BaseModel):
    id: int
    ma_chuyen: str
    tuyen_id: int | None  # chuyến điều xe không có tuyến (BR-77)
    ma_tuyen: str
    ten_tuyen: str
    xe_id: int
    bien_so: str
    tai_xe_id: int
    ten_tai_xe: str
    khoi_hanh_du_kien: datetime
    ket_thuc_du_kien: datetime
    trang_thai: str
    # D4: cảnh báo, không chặn – chưa quen tuyến (BR-110), giờ làm việc (BR-19, 111); chỉ khi LAP, DA_CHOT
    canh_bao_gio: list[LyDo] = []


class XeKhaDung(BaseModel):
    id: int
    bien_so: str
    tai_trong_kg: int
    the_tich_m3: Decimal
    ktt_toan_bo_kg: int
    vi_tri: str  # nơi đứng lúc rời đi (BR-74)
    kha_dung: bool
    ly_do: list[LyDo]


class TaiXeKhaDung(BaseModel):
    id: int
    ho_ten: str
    hang_gplx: str
    han_gplx: date
    vi_tri: str  # BR-75
    kha_dung: bool
    ly_do: list[LyDo]
    canh_bao: list[LyDo] = []  # D4: chưa quen tuyến (BR-110), giờ làm việc (BR-19, 111); vẫn chọn được
    quen_tuyen: bool = True
    phut_lai_con: int = 0  # BR-18: phút lái còn trong 24 giờ quanh chuyến (âm khi đã vượt)
    trang_thai_nhan: str = "SAN_SANG"  # BR-85: DANG_CHAY|SAN_SANG|NGHI|CHO_TRA_LOI lúc chuyến bắt đầu
    goi_y: bool = False  # BR-86: tài xế cũ "chạy tiếp" ở đúng kho đầu
    som_nhat: datetime | None = None


class DieuXeVao(BaseModel):
    """BR-77: đưa xe rỗng từ nơi đang đứng tới kho khác (`den_nut_id`) hoặc về bãi (bỏ trống)."""

    model_config = ConfigDict(extra="forbid")

    xe_id: int
    tai_xe_id: int
    khoi_hanh_du_kien: AwareDatetime
    den_nut_id: int | None = None
    phut_du_kien: int = Field(gt=0, le=600)
    km_du_kien: int = Field(ge=0, le=1000)
    ly_do: ChuBatBuoc = Field(max_length=300)


class PhanCongVao(BaseModel):
    model_config = ConfigDict(extra="forbid")

    xe_id: int
    tai_xe_id: int


class GhepVao(BaseModel):
    # Chỉ nhận danh sách đơn: không có cách ghép một phần đơn (BR-08), trường lạ → 400
    model_config = ConfigDict(extra="forbid")

    don_ids: list[int] = Field(min_length=1)


class TaiTrong(BaseModel):
    da_dung_kg: Decimal
    toi_da_kg: int


class TheTich(BaseModel):
    da_dung_m3: Decimal
    toi_da_m3: Decimal


class DiemRa(BaseModel):
    thu_tu: int
    nut: str
    viec: Literal["LAY", "GIAO"]
    don_id: int
    ma_don: str
    eta: datetime  # giờ tới kho (mọi việc cùng kho chung giờ tới, BR-63)
    roi: datetime | None = None  # giờ rời kho
    phut_dung: int = 0  # CFG-08 + (n − 1) × CFG-11
    # UC-32: so ETA kế hoạch (lưu lúc chốt) với giờ quét thực tế
    eta_ke_hoach: datetime | None = None
    thuc_te: datetime | None = None
    ket_qua: str | None = None  # LAY|KHONG_LAY|GIAO|GIAO_THAT_BAI|BO (không lấy được thì bỏ điểm giao)
    tre_phut: int | None = None
    lat: Decimal | None = None  # tọa độ nút, vẽ bản đồ chi tiết chuyến
    lng: Decimal | None = None


class ViTriQuet(BaseModel):
    lat: Decimal
    lng: Decimal
    luc: datetime
    nut: str | None


class TheoDoi(BaseModel):
    """Một dòng của bảng chuyến trong ngày (UC-32 bước 1)."""

    xong: int
    tong: int
    ty_le_lap_day: Decimal
    co: list[str]  # TRE|SU_CO|THAT_BAI|CHUA_QUYET_TOAN|CHONG_LICH|DUT_CHUOI
    chong: list[str]  # mã chuyến kế tiếp bị chồng (BR-73)
    diem: list[str]  # XONG|THAT_BAI|DANG_TOI|CHUA từng điểm dừng theo thứ tự lịch trình
    tre_phut: int | None  # trễ của lượt quét gần nhất, âm là sớm; chưa quét thì null
    vi_tri: ViTriQuet | None  # lượt quét mới nhất có GPS
    ket_thuc_dang_chay: datetime | None = None  # kết thúc dự kiến khi đang chạy (BR-73), như ở chi tiết chuyến


class ChuyenNgay(ChuyenRa):
    theo_doi: TheoDoi | None = None


class SuKien(BaseModel):
    luc: datetime
    loai: str  # TRANG_THAI|QUET|SU_CO
    noi_dung: str
    nguoi: str | None = None


class TienChuyen(BaseModel):
    dinh_muc: int
    luong: int
    tam_ung_hieu_luc: int
    doanh_thu: int


class SuCoRa(BaseModel):
    id: int
    loai: str
    ghi_chu: str | None
    trang_thai: str
    cach_xu_ly: str | None
    luc: datetime


class DiemDungRa(BaseModel):
    """Một kho có việc của chuyến đang chạy (D3): giờ tới dự kiến, giờ tới mới (BR-73), tới / rời thật (BR-98)."""

    nut_id: int
    nut: str
    thu_tu: int
    gio_du_kien: datetime
    gio_toi_moi: datetime
    toi_luc: datetime | None
    roi_luc: datetime | None
    tre_phut: int | None
    tre: bool  # trễ quá CFG-09
    bo_qua_duoc: bool = False  # BR-99: kho chỉ còn việc nhận đơn thêm, tài xế được bỏ


class TaiHienTai(BaseModel):
    """BR-97: trên xe, giữ chỗ, còn nhận được (kg, m³), lúc số liệu đổi gần nhất."""

    tren_xe_kg: Decimal
    tren_xe_m3: Decimal
    giu_cho_kg: Decimal
    giu_cho_m3: Decimal
    con_nhan_kg: Decimal
    con_nhan_m3: Decimal
    cap_nhat_luc: datetime | None


class GioLaiThat(BaseModel):
    du_kien: int  # phút
    tinh: float  # phút lái thật đang dùng cho BR-18 / 84 (đã sửa nếu có)
    sua: int | None = None


class TuChoiRa(BaseModel):
    ten_tai_xe: str
    ly_do: str
    qua_dien_thoai: bool
    luc: datetime


class ChuyenChiTiet(ChuyenRa):
    """Tổng quan + thẻ Hàng (UC-13); cũng là kết quả của ghép, gỡ (api.md mục 3.1)."""

    tai_trong: TaiTrong
    the_tich: TheTich
    ty_le_lap_day: Decimal
    lich_trinh: list[DiemRa]
    lai_du_kien: int
    canh_bao_lai_am: bool
    chay_rong: bool
    cho_bat_dau_ngoai_khung: bool = False  # BR-26: đã cho bắt đầu ngoài khung giờ
    chua_ghi_kho_nhan: list[str] = []  # BR-112: mã đơn chưa ghi kho đã nhận hàng (cảnh báo khi chốt)
    don: list[DonRa]
    # UC-32 (chỉ có ở GET /api/chuyen/{id})
    co: list[str] | None = None
    chong: list[str] | None = None
    ket_thuc_dang_chay: datetime | None = None
    diem_dung: list[DiemDungRa] | None = None
    tai_hien_tai: TaiHienTai | None = None
    ket_thuc_bat_thuong: bool | None = None
    ly_do_ket_thuc: str | None = None
    km_bat_dau: int | None = None
    km_ket_thuc: int | None = None
    dong_thoi_gian: list[SuKien] | None = None
    tien: TienChuyen | None = None
    su_co: list[SuCoRa] | None = None
    # D4 PR B
    gio_lai_that: GioLaiThat | None = None  # BR-83: chuyến đã xong
    tu_choi: TuChoiRa | None = None  # BR-87: lần từ chối đang chờ xác nhận
    don_cho_chieu_ve: int | None = None  # BR-101: đơn chờ ở kho cuối đi theo tuyến về (chuyến chưa chạy)
    # D5 phụ xe
    phu_xe_id: int | None = None
    ten_phu_xe: str | None = None
    phu_xe_roi_luc: datetime | None = None  # BR-107
    luong_phu_xe: int = 0  # BR-106: đã trừ trong lãi dự kiến
    nhac_phu_xe: list[LyDo] = []  # BR-103 (nhắc / sẽ chặn khi chốt), BR-108


class PhuXeKhaDung(BaseModel):
    id: int
    ma: str
    ho_ten: str
    sdt: str
    vi_tri: str  # BR-75
    kha_dung: bool
    ly_do: list[LyDo]
    goi_y: bool = False  # BR-105: người cũ vừa xong ở đúng kho đầu


class GanPhuXeVao(BaseModel):
    model_config = ConfigDict(extra="forbid")

    phu_xe_id: int | None  # null = bỏ phụ xe


class PhuXeRoiVao(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nut_id: int  # kho phụ xe rời xe
    ly_do: ChuBatBuoc = Field(max_length=300)


class KetThucSuCoVao(BaseModel):
    """BR-68: lý do bắt buộc; km cuối nếu biết (BR-70)."""

    model_config = ConfigDict(extra="forbid")

    ly_do: ChuBatBuoc = Field(max_length=300)
    km_ket_thuc: int | None = Field(default=None, ge=0, le=9_999_999)
    nut_dung_id: int  # 0.6 (BR-68): kho gần nơi xe dừng, bắt buộc


class DongSuCoVao(BaseModel):
    model_config = ConfigDict(extra="forbid")

    cach_xu_ly: ChuBatBuoc = Field(max_length=500)


class HuyVao(BaseModel):
    """Hủy chuyến (UC-16): lý do bắt buộc (BR-25), lưu vào lịch sử trạng thái."""

    model_config = ConfigDict(extra="forbid")

    ly_do: ChuBatBuoc = Field(max_length=300)


class SuaGioLaiVao(BaseModel):
    """BR-83: Điều phối sửa giờ lái thật, bắt buộc lý do."""

    model_config = ConfigDict(extra="forbid")

    phut: int = Field(ge=0, le=10_000)
    ly_do: ChuBatBuoc = Field(max_length=250)


class TuChoiVao(BaseModel):
    """BR-87: từ chối chuyến phải có lý do chính đáng."""

    model_config = ConfigDict(extra="forbid")

    ly_do: ChuBatBuoc = Field(max_length=300)


class XacNhanTuChoiVao(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tai_xe_id: int  # quyết định 13: chọn luôn người thay


class KhoGan(BaseModel):
    tuyen: str
    kho: str
    don_cho: int
    chi_phi_chay_rong: int


class XeCho(BaseModel):
    """BR-101: chỉ số liệu, không mốc giờ."""

    xe_id: int
    bien_so: str
    kho: str
    cho_tu: datetime | None
    phut_cho: int | None
    don_cho_tai_kho: int
    kho_gan: list[KhoGan]


class ChotVao(BaseModel):
    """Xác nhận khi chốt (UC-15): chuyến không có đơn (BR-23), lãi dự kiến âm (BR-52)."""

    model_config = ConfigDict(extra="forbid")

    xac_nhan_chay_rong: bool = False
    xac_nhan_lai_am: bool = False
    # 0.6: kho cuối chuyến; trống = kho giao xa nhất, chuyến 0 đơn bắt buộc chọn (BR-23)
    kho_cuoi_id: int | None = None


# ---------- Story D3 PR B: thêm đơn khi xe đang ở kho (BR-79…82, 99) ----------


class ThemDonVao(BaseModel):
    model_config = ConfigDict(extra="forbid")

    don_id: int
    ly_do: ChuBatBuoc | None = Field(None, max_length=300)  # bắt buộc khi có cảnh báo trễ (BR-82)


class GoDonThemVao(BaseModel):
    model_config = ConfigDict(extra="forbid")

    don_id: int


class GoiYDon(BaseModel):
    don_id: int
    ma_don: str
    kho_lay: str
    kho_nhan: str
    kg: Decimal
    m3: Decimal
    han_giao: datetime
    cuoc_them: int
    them_diem_dung: bool  # kho lấy chưa có trong lộ trình (BR-81)
    tre_them_phut: int  # kho cuối lùi thêm
    canh_bao: list[str]  # đơn có thể trễ hạn (BR-82)
    chi_xem: bool  # BR-80: kho đang đứng còn đơn giao chưa xử lý


class DonThem(BaseModel):
    don_id: int
    ma_don: str
    trang_thai: str


class GoiYThem(BaseModel):
    kho: str | None  # kho xe đang đứng; None khi xe giữa hai kho hoặc chuyến không chạy
    dang_o_kho: bool  # đã bấm "Đã tới kho" (False: ở kho đầu chưa bấm)
    giao_cho: list[str]  # đơn giao chưa xử lý ở kho đang đứng (BR-80)
    khong_nen_ghe: bool  # xe trống dưới CFG-26
    cho_toi: datetime | None  # tài xế đang chờ Điều phối tới giờ này (BR-80)
    don: list[GoiYDon]
    don_them: list[DonThem]  # đơn đã thêm khi đang chạy, gỡ được khi chưa lấy
