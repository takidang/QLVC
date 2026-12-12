"""Lưu ảnh, chữ ký (kien-truc.md KT-07, mục 9). Dùng chung cho UC-18…21, 33, 39.

`LUU_TRU=local` (dev): thư mục `backend/uploads/`. `LUU_TRU=supabase` (bản public trên Render, ổ đĩa không giữ file):
bucket private của Supabase Storage, gọi REST bằng khóa service chỉ máy chủ có. Trình duyệt không bao giờ thấy URL
Supabase: ảnh luôn đi qua backend (kiểm quyền, link ký HMAC ở `modules/tep`).
"""

import logging
import re
import urllib.error
import urllib.request
import uuid
from pathlib import Path
from urllib.parse import quote

from app.config import get_settings
from app.loi import LoiNghiepVu

KICH_THUOC_TOI_DA = 500 * 1024  # NFR-PER-03: trình duyệt nén trước, máy chủ vẫn chặn
THU_MUC = Path(__file__).resolve().parents[1] / "uploads"  # .gitignore: backend/uploads/
# Nhận diện theo vài byte đầu file, không tin đuôi tên hay Content-Type người dùng gửi (security-rules)
_DAU_FILE = {b"\xff\xd8\xff": ".jpg", b"\x89PNG\r\n\x1a\n": ".png"}
# Chỉ nhận đúng tên do máy chủ sinh (32 hex thường + .jpg/.png), chặn .., /, \, ký tự xuống dòng
_TEN_HOP_LE = re.compile(r"[0-9a-f]{32}\.(?:jpg|png)")
LOAI_ANH = {".jpg": "image/jpeg", ".png": "image/png"}


def _duong_dan(ten: str) -> Path:
    if not isinstance(ten, str) or _TEN_HOP_LE.fullmatch(ten) is None:
        raise ValueError("Tên tệp không hợp lệ")
    return THU_MUC / ten


def kiem_anh(du_lieu: bytes) -> str:
    """Trả đuôi file theo loại thật; sai thì 400, lớn quá thì 413 (kien-truc.md mục 7)."""
    if not du_lieu:
        raise LoiNghiepVu("ANH_RONG", "Chưa có ảnh", 400)
    if len(du_lieu) > KICH_THUOC_TOI_DA:
        raise LoiNghiepVu("ANH_QUA_LON", "Ảnh lớn hơn 500 KB", 413)
    for dau, duoi in _DAU_FILE.items():
        if du_lieu.startswith(dau):
            return duoi
    raise LoiNghiepVu("ANH_SAI_LOAI", "Ảnh phải là JPEG hoặc PNG", 400)


HAN_GOI = 20  # giây chờ Supabase mỗi lần gọi


def _supabase(phuong_thuc: str, ten: str, du_lieu: bytes | None = None) -> bytes:
    """Gọi Storage REST. Thiếu đối tượng → FileNotFoundError; lỗi khác → 503 (không lộ chi tiết Supabase ra ngoài)."""
    cfg = get_settings()
    goc = f"{cfg.supabase_url.rstrip('/')}/storage/v1/object"
    # Bucket private: đọc qua /authenticated/ bằng khóa service; ghi, xóa ở /object/<bucket>/<tên>
    duong = f"{'/authenticated' if phuong_thuc == 'GET' else ''}/{quote(cfg.supabase_bucket)}/{ten}"
    khoa = cfg.supabase_service_role_key
    tieu_de = {"apikey": khoa}
    if not khoa.startswith("sb_"):  # khóa service_role kiểu cũ là JWT: gửi thêm Bearer; khóa mới sb_secret_ chỉ apikey
        tieu_de["Authorization"] = f"Bearer {khoa}"
    if du_lieu is not None:
        tieu_de |= {"Content-Type": LOAI_ANH[Path(ten).suffix], "x-upsert": "false"}
    yc = urllib.request.Request(goc + duong, data=du_lieu, method=phuong_thuc, headers=tieu_de)
    try:
        with urllib.request.urlopen(yc, timeout=HAN_GOI) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        # Storage báo thiếu đối tượng bằng 404, hoặc 400 kèm "statusCode":"404". Sai khóa cũng có thể là 400
        # (kèm "statusCode":"403"): không coi là thiếu tệp, để log chỉ ra đúng nguyên nhân (góp ý review #157)
        than = e.read(300).decode(errors="replace")
        thieu = e.code == 404 or (e.code == 400 and '"statusCode":"404"' in than.replace(" ", ""))
        if thieu and phuong_thuc != "POST":
            raise FileNotFoundError(ten) from None
        logging.getLogger(__name__).warning("SUPABASE %s %s → %s %s", phuong_thuc, ten, e.code, than)
    except (urllib.error.URLError, TimeoutError) as e:
        logging.getLogger(__name__).warning("SUPABASE %s %s → %s", phuong_thuc, ten, type(e).__name__)
    raise LoiNghiepVu("LUU_TRU_LOI", "Kho ảnh đang bận, vui lòng thử lại", 503)


def _dung_supabase() -> bool:
    return get_settings().luu_tru == "supabase"


def luu(du_lieu: bytes, duoi: str) -> str:
    """Ghi file với tên do máy chủ sinh; trả tên để lưu vào CSDL."""
    ten = f"{uuid.uuid4().hex}{duoi}"
    if _dung_supabase():
        _supabase("POST", _duong_dan(ten).name, du_lieu)
        return ten
    THU_MUC.mkdir(parents=True, exist_ok=True)
    (THU_MUC / ten).write_bytes(du_lieu)
    return ten


def doc(ten: str) -> bytes:
    """Đọc nội dung ảnh đã lưu; tên sai dạng → ValueError, thiếu file → FileNotFoundError."""
    duong_dan = _duong_dan(ten)  # kiểm tên trước mọi nơi lưu: chặn .., /, ký tự lạ
    if _dung_supabase():
        return _supabase("GET", duong_dan.name)
    if not duong_dan.is_file():
        raise FileNotFoundError(ten)
    return duong_dan.read_bytes()


def xoa(ten: str) -> None:
    duong_dan = _duong_dan(ten)
    if not _dung_supabase():
        duong_dan.unlink(missing_ok=True)
        return
    try:
        _supabase("DELETE", duong_dan.name)
    except (FileNotFoundError, LoiNghiepVu):
        # Như missing_ok: xóa chỉ để dọn (lưu hỏng giữa chừng, đổi ảnh đại diện); hỏng thì để rác trong bucket,
        # không che lỗi gốc đang xử lý (lỗi đã ghi log ở _supabase)
        pass
