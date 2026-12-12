import logging
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, Request
from fastapi.exception_handlers import http_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse, Response
from sqlalchemy import text
from sqlalchemy.exc import DataError
from sqlalchemy.orm import Session
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.auth.router import router as auth_router
from app.config import get_settings
from app.db import get_db
from app.loi import LoiNghiepVu
from app.modules.bao_cao.router import router as bao_cao_router
from app.modules.canh_bao.router import router as canh_bao_router
from app.modules.chuyen.router import router as chuyen_router
from app.modules.chuyen.router import router_su_co as su_co_router
from app.modules.chuyen.vi_tri_router import router as vi_tri_router
from app.modules.danh_muc.bang_gia.router import router as bang_gia_router
from app.modules.danh_muc.cau_hinh.router import router as cau_hinh_router
from app.modules.danh_muc.khach_hang.router import router as khach_hang_router
from app.modules.danh_muc.ly_do.router import router as ly_do_router
from app.modules.danh_muc.nut.router import router as nut_router
from app.modules.danh_muc.phu_xe.router import router as phu_xe_router
from app.modules.danh_muc.tai_xe.router import router as tai_xe_router
from app.modules.danh_muc.tuyen.router import router as tuyen_router
from app.modules.danh_muc.xe.router import router as xe_router
from app.modules.don.router import router as don_router
from app.modules.goi_y.router import router as goi_y_router
from app.modules.goi_y.router import router_ngay as du_doan_tre_router
from app.modules.nguoi_dung.router import router as nguoi_dung_router
from app.modules.quet.router import router as quet_router
from app.modules.quet.router import router_ho as xac_nhan_ho_router
from app.modules.su_co.router import router as bao_su_co_router
from app.modules.tep.router import router as tep_router
from app.modules.thong_bao.router import router as thong_bao_router
from app.modules.tien.chi_phi.router import router as chi_phi_router
from app.modules.tien.cong_no.router import router as cong_no_router
from app.modules.tien.quyet_toan.router import router as quyet_toan_router
from app.modules.tien.tam_ung.router import router as tam_ung_router
from app.modules.tim_kiem.router import router as tim_kiem_router
from app.modules.toi.router import router as toi_router
from app.modules.tong_quan.router import router as tong_quan_router
from app.modules.tra_cuu.router import router as tra_cuu_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    get_settings()  # thiếu JWT_SECRET / DATABASE_URL thì dừng ngay lúc khởi động (UC-01-AC2)
    yield


# Bản public (APP_ENV=demo) tắt Swagger: không bày sẵn danh sách API cho người lạ (góp ý Kiệt, triển khai Render)
_MO_DOCS = get_settings().app_env == "dev"
app = FastAPI(
    title="QLVC",
    lifespan=lifespan,
    docs_url="/docs" if _MO_DOCS else None,
    redoc_url="/redoc" if _MO_DOCS else None,
    openapi_url="/openapi.json" if _MO_DOCS else None,
)
# Xếp theo chữ cái: thêm router mới chèn đúng chỗ, hai người thêm cùng lúc ít khi đụng nhau (docs/nhanh-git.md mục 4)
app.include_router(auth_router)
app.include_router(bang_gia_router)
app.include_router(bao_cao_router)
app.include_router(bao_su_co_router)
app.include_router(canh_bao_router)
app.include_router(cau_hinh_router)
app.include_router(chi_phi_router)
app.include_router(chuyen_router)
app.include_router(cong_no_router)
app.include_router(don_router)
app.include_router(du_doan_tre_router)
app.include_router(goi_y_router)
app.include_router(khach_hang_router)
app.include_router(ly_do_router)
app.include_router(nguoi_dung_router)
app.include_router(nut_router)
app.include_router(phu_xe_router)
app.include_router(quet_router)
app.include_router(xac_nhan_ho_router)
app.include_router(quyet_toan_router)
app.include_router(su_co_router)
app.include_router(tai_xe_router)
app.include_router(tam_ung_router)
app.include_router(tep_router)
app.include_router(thong_bao_router)
app.include_router(tim_kiem_router)
app.include_router(tong_quan_router)
app.include_router(toi_router)
app.include_router(tra_cuu_router)
app.include_router(tuyen_router)
app.include_router(vi_tri_router)
app.include_router(xe_router)


# FastAPI mặc định trả 422 cho dữ liệu sai kiểu; 422 dành cho vi phạm BR (kien-truc.md mục 7).
@app.exception_handler(RequestValidationError)
async def loi_du_lieu(request: Request, exc: RequestValidationError) -> JSONResponse:
    # Bỏ "input" (có thể là mật khẩu) và "ctx" (có thể chứa object không đổi sang JSON được)
    chi_tiet = [{k: e[k] for k in ("loc", "msg", "type")} for e in exc.errors()]
    return JSONResponse(
        status_code=400,
        content={"ma": "DU_LIEU_KHONG_HOP_LE", "thong_diep": "Dữ liệu không hợp lệ", "chi_tiet": chi_tiet},
    )


@app.exception_handler(LoiNghiepVu)
async def loi_nghiep_vu(request: Request, exc: LoiNghiepVu) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code, content={"ma": exc.ma, "thong_diep": exc.thong_diep, "chi_tiet": exc.chi_tiet}
    )


@app.exception_handler(DataError)
@app.exception_handler(OverflowError)
async def loi_vuot_gioi_han(request: Request, exc: Exception) -> JSONResponse:
    # Số vượt cột CSDL (bigint, numeric) hay ngày tràn (năm 9999 + thời gian chạy): lỗi người nhập, không phải 500
    # Vẫn ghi log để dò được lỗi lập trình bị đổi thành 400. Chỉ dòng đầu lỗi gốc, không ghi SQL và tham số
    goc = str(getattr(exc, "orig", exc)).splitlines()
    logging.getLogger(__name__).warning(
        "VUOT_GIOI_HAN %s %s: %s %s", request.method, request.url.path, type(exc).__name__, goc[0] if goc else ""
    )
    return JSONResponse(
        status_code=400,
        content={"ma": "VUOT_GIOI_HAN", "thong_diep": "Giá trị vượt giới hạn cho phép", "chi_tiet": []},
    )


@app.get("/api/health")
def health(db: Annotated[Session, Depends(get_db)]) -> dict:
    # Chạm CSDL: cron GitHub Actions gọi định kỳ để project Supabase miễn phí không bị tạm dừng (README, triển khai)
    db.execute(text("select 1"))
    return {"trang_thai": "ok"}


# KT-02: một service trên Render phục vụ luôn bản build React (frontend/dist, Dockerfile chép vào). Máy dev không có
# thư mục này thì như cũ: Vite chạy riêng ở cổng 5173. Chỉ xử lý khi router đã trả 404 cho GET/HEAD ngoài /api, nên
# mọi route API (kể cả 405 sai phương thức, 404 API không có) giữ nguyên.
THU_MUC_WEB = Path(__file__).resolve().parents[2] / "frontend" / "dist"


@app.exception_handler(StarletteHTTPException)
async def giao_dien(request: Request, exc: StarletteHTTPException) -> Response:
    goc = THU_MUC_WEB.resolve()
    duong = request.url.path.lstrip("/")
    if (
        exc.status_code != 404
        or request.method not in ("GET", "HEAD")
        or duong == "api"
        or duong.startswith("api/")
        or not (goc / "index.html").is_file()
    ):
        return await http_exception_handler(request, exc)
    tep = (goc / duong).resolve()
    if duong and tep.is_relative_to(goc) and tep.is_file():  # chặn ../ ra ngoài thư mục build
        # Tên file trong assets/ có mã băm theo nội dung: lưu lâu được; file khác (logo, favicon) giữ ngắn
        han = "public, max-age=31536000, immutable" if duong.startswith("assets/") else "public, max-age=3600"
        return FileResponse(tep, headers={"Cache-Control": han, "X-Content-Type-Options": "nosniff"})
    # Đường dẫn của React Router (/dieu-phoi/chuyen/5, F5 giữa chừng): trả index.html, không lưu đệm để bản mới về ngay
    return FileResponse(goc / "index.html", headers={"Cache-Control": "no-cache"})
