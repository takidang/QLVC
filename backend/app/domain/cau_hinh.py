"""Tham số cấu hình CFG-xx (nghiep-vu.md mục 3): tên, đơn vị, giá trị mặc định, cách kiểm. Hàm thuần."""

import re
from collections.abc import Callable
from dataclasses import dataclass


def _so_nguyen(nho_nhat: int) -> Callable[[str], str]:
    def kiem(v: str) -> str:
        v = v.strip()
        if not re.fullmatch(r"\d+", v) or int(v) < nho_nhat:
            raise ValueError(f"Phải là số nguyên ≥ {nho_nhat}")
        return str(int(v))

    return kiem


def _gio_lai(v: str) -> str:
    """CFG-07: giờ lái tối đa trong 24 giờ liên tiếp / liên tục, ví dụ 10/4 (0.6; 0.5 là 10/48/4, 48 sang CFG-29)."""
    phan = [p.strip() for p in v.split("/")]
    if len(phan) != 2 or not all(re.fullmatch(r"\d+", p) and int(p) > 0 for p in phan):
        raise ValueError("Phải có dạng 24 giờ/liên tục, hai số nguyên > 0, ví dụ 10/4")
    return "/".join(str(int(p)) for p in phan)


@dataclass(frozen=True)
class ThamSo:
    ten: str
    don_vi: str
    mac_dinh: str
    kiem: Callable[[str], str]


# Giữ khớp với giá trị nạp trong migration 177fdcb334df và D1 (migration không import code app)
THAM_SO: dict[str, ThamSo] = {
    "CFG-01": ThamSo("Hệ số quy đổi thể tích", "kg/m³", "333", _so_nguyen(1)),
    "CFG-02": ThamSo("Cảnh báo giấy tờ sắp hết hạn trước", "ngày", "30", _so_nguyen(0)),
    "CFG-04": ThamSo("Số lần giao thất bại (phía khách) trước khi chỉ còn trả hàng", "lần", "3", _so_nguyen(1)),
    "CFG-05": ThamSo("Cách giữa hai chuyến của người (tài xế, phụ xe)", "phút", "120", _so_nguyen(0)),
    "CFG-06": ThamSo("Làm tròn cước lên bội số", "đồng", "1000", _so_nguyen(1)),
    "CFG-07": ThamSo("Giờ lái tối đa trong 24 giờ liên tiếp / liên tục", "giờ", "10/4", _gio_lai),  # BR-18, 20
    "CFG-08": ThamSo("Phút dừng cho việc đầu tiên ở một kho", "phút", "20", _so_nguyen(0)),
    "CFG-09": ThamSo("Ngưỡng trễ so với ETA để gắn cờ trễ", "phút", "15", _so_nguyen(0)),
    "CFG-10": ThamSo("Cảnh báo đơn chờ ghép khi còn dưới (tới hạn giao)", "giờ", "24", _so_nguyen(0)),
    "CFG-11": ThamSo("Phút dừng thêm cho mỗi việc khác ở cùng kho", "phút", "5", _so_nguyen(0)),
    "CFG-12": ThamSo("Chờ Điều phối thêm đơn tối đa", "phút", "10", _so_nguyen(0)),  # BR-80
    "CFG-15": ThamSo("Mốc tuyến gần: quá số giờ lái này phải có phụ xe", "giờ", "4", _so_nguyen(1)),  # BR-103
    "CFG-18": ThamSo(
        "Dừng từ ngần này phút thì ngắt lái liên tục; cũng là phút nghỉ khi lái quá giờ", "phút", "15", _so_nguyen(1)
    ),
    "CFG-19": ThamSo("Nghỉ liền tối thiểu giữa hai đợt làm việc", "giờ", "12", _so_nguyen(1)),  # BR-84
    "CFG-20": ThamSo("Hạn tài xế trả lời chạy tiếp / nghỉ sau khi xong chuyến", "phút", "30", _so_nguyen(1)),  # BR-85
    "CFG-26": ThamSo("Xe trống dưới thì gợi ý không ghé thêm", "%", "5", _so_nguyen(0)),  # BR-82
    "CFG-27": ThamSo("Cách giữa hai chuyến của xe", "phút", "30", _so_nguyen(0)),
    "CFG-28": ThamSo("Cảnh báo giờ làm việc trong 24 giờ quá", "giờ", "12", _so_nguyen(1)),  # BR-111
    "CFG-29": ThamSo("Cảnh báo giờ làm việc trong tuần quá", "giờ", "48", _so_nguyen(1)),  # BR-19, 111
    "CFG-30": ThamSo("Số ngày xét quen tuyến", "ngày", "90", _so_nguyen(0)),  # BR-110
    "CFG-31": ThamSo("Một đợt làm việc dài tối đa", "giờ", "14", _so_nguyen(1)),  # BR-84
    "CFG-32": ThamSo("Cảnh báo chưa có số giờ nghỉ liền này trong tuần", "giờ", "24", _so_nguyen(1)),  # BR-111
    "CFG-33": ThamSo("Được bắt đầu chuyến sớm tối đa", "phút", "30", _so_nguyen(0)),
    "CFG-34": ThamSo("Được bắt đầu chuyến trễ tối đa (quá thì Điều phối xác nhận)", "phút", "120", _so_nguyen(0)),
}
