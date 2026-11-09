import hashlib
import hmac

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import make_url
from typing import Optional


def derive_market_internal_token(jwt_secret: str) -> str:
    """Derive the local market-service token used by the official launchers.

    Keeping this fallback in application settings also makes direct uvicorn
    startup behave like ``scripts/run-backend.py``.  The derived value never
    reaches the browser.
    """

    return hmac.new(
        jwt_secret.encode("utf-8"),
        b"career-guardian-market-admin-v1",
        hashlib.sha256,
    ).hexdigest()


class Settings(BaseSettings):
    APP_NAME: str = "职护 API"
    APP_VERSION: str = "0.2.0"
    APP_ENV: str = "development"
    DEBUG: bool = False

    DATABASE_URL: str
    REDIS_URL: str = "redis://localhost:6379/0"

    JWT_SECRET: str
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_HOURS: int = 72

    LLM_BASE_URL: Optional[str] = None
    LLM_API_KEY: Optional[str] = None
    LLM_MODEL: str = "gpt-4o-mini"
    AI_CONFIG_ENCRYPTION_KEY: Optional[str] = None
    AI_ALLOWED_BASE_HOSTS: str = "api.senseaudio.cn,dashscope.aliyuncs.com"
    IMAGE_MODEL: str = "senseaudio-image-2.0-260319"
    IMAGE_LANDSCAPE_SIZE: str = "1536x864"
    IMAGE_SQUARE_SIZE: str = "1024x1024"
    IMAGE_POLL_INTERVAL_SECONDS: int = 3
    IMAGE_TIMEOUT_SECONDS: int = 900
    IMAGE_MAX_DOWNLOAD_BYTES: int = 16 * 1024 * 1024

    # Cashflow OCR defaults to local RapidOCR. Tencent is optional fallback only.
    TENCENT_OCR_ENABLED: bool = False
    TENCENT_OCR_SECRET_ID: Optional[str] = None
    TENCENT_OCR_SECRET_KEY: Optional[str] = None
    TENCENT_OCR_REGION: str = "ap-guangzhou"
    TENCENT_OCR_REQUEST_TIMEOUT_SECONDS: int = 35
    TENCENT_OCR_MAX_CALLS_PER_BATCH: int = 40
    TENCENT_OCR_MONTHLY_INCLUDED_QUOTA: int = 1000
    TENCENT_OCR_MONTHLY_SOFT_LIMIT: int = 900
    # Legacy name: kept for env compatibility. Local RapidOCR is always preferred;
    # when True and Tencent is enabled, cloud OCR may be used only after local failure.
    TENCENT_OCR_FALLBACK_TO_TESSERACT: bool = True

    MARKET_API_URL: str = "http://127.0.0.1:8100"
    MARKET_API_TIMEOUT_SECONDS: float = 8.0
    MARKET_INTERNAL_TOKEN: Optional[str] = None
    MARKET_STRATEGY_AUTO_REPAIR_ENABLED: bool = True
    MARKET_STRATEGY_AUTO_REPAIR_INTERVAL_SECONDS: float = 8.0
    MARKET_STRATEGY_AUTO_REPAIR_LEASE_SECONDS: int = 180
    MARKET_STRATEGY_AUTO_REPAIR_MAX_ATTEMPTS: int = 3
    MARKET_STRATEGY_AUTO_REPAIR_RETRY_DELAY_SECONDS: int = 30

    UPLOAD_DIR: str = "./uploads"
    MAX_UPLOAD_SIZE: int = 20 * 1024 * 1024
    ATTACHMENT_CLEANUP_INTERVAL_SECONDS: float = 60.0
    ATTACHMENT_ORPHAN_GRACE_SECONDS: int = 3600

    CORS_ORIGINS: list[str] = ["http://localhost:3000"]

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @model_validator(mode="after")
    def validate_runtime_security(self):
        try:
            database_url = make_url(self.DATABASE_URL)
        except Exception as exc:
            raise ValueError(f"DATABASE_URL 无效：{exc}") from exc
        if database_url.drivername not in {"mysql", "mysql+pymysql"}:
            raise ValueError(
                "职护后端运行时只支持 MySQL/PyMySQL；"
                "单元测试如需内存数据库，应直接创建隔离引擎，不能把 SQLite 配成 DATABASE_URL"
            )
        environment = self.APP_ENV.strip().lower()
        if environment in {"staging", "production"}:
            if self.DEBUG:
                raise ValueError("staging/production 环境不能启用 DEBUG")
            if len(self.JWT_SECRET) < 32 or self.JWT_SECRET == "zhihu-dev-secret-change-in-production":
                raise ValueError("staging/production 环境必须配置独立的强 JWT_SECRET")
        if not (self.MARKET_INTERNAL_TOKEN or "").strip():
            self.MARKET_INTERNAL_TOKEN = derive_market_internal_token(self.JWT_SECRET)
        return self


settings = Settings()
