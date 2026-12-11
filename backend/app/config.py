from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# .env nằm ở thư mục gốc repo (cạnh docker-compose.yml)
ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ENV_FILE, extra="ignore")

    # Không có giá trị mặc định cho bí mật: thiếu thì không khởi động (security-rules.md)
    database_url: str
    jwt_secret: str = Field(min_length=32)
    app_env: Literal["dev", "demo"] = "dev"
    luu_tru: Literal["local", "supabase"] = "local"
    # Supabase Storage (kien-truc.md KT-07): bắt buộc khi LUU_TRU=supabase; bucket private, khóa service chỉ ở máy chủ
    supabase_url: str = ""
    supabase_service_role_key: str = ""
    supabase_bucket: str = ""
    # Số proxy tin được đứng trước app (Render: 1). 0 = không đọc X-Forwarded-For (máy dev, chạy thẳng)
    so_proxy: int = Field(default=0, ge=0, le=5)
    # Mật khẩu tài khoản demo khi APP_ENV=demo (seed, tai_khoan_demo); không có mặc định
    mat_khau_demo: str = ""

    @model_validator(mode="after")
    def _kiem_luu_tru(self) -> "Settings":
        if self.luu_tru == "supabase":
            can = ("supabase_url", "supabase_service_role_key", "supabase_bucket")
            thieu = [k for k in can if not getattr(self, k)]
            if thieu:
                raise ValueError(f"LUU_TRU=supabase cần {', '.join(k.upper() for k in thieu)}")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
