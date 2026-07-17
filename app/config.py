"""
应用配置
"""
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # 应用信息
    app_name: str = "reading-backend"
    app_version: str = "1.0.0"
    debug: bool = True

    # 服务器
    host: str = "0.0.0.0"
    port: int = 8000

    # 数据库
    database_url: str = "mysql+aiomysql://root:password@localhost:3306/reading"
    db_pool_size: int = 10
    db_max_overflow: int = 20
    db_pool_timeout: int = 30

    # 自动初始化数据库
    auto_create_database: bool = True
    auto_create_tables: bool = True

    # JWT
    secret_key: str = "reading-app-secret-please-change"
    access_token_expire_minutes: int = 10080  # 7 天

    # Mock 数据
    enable_mock_data: bool = True
    mock_article_count: int = 20

    # 表前缀（便于和 panzhang 区分，或共用实例时使用）
    table_prefix: str = ""

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )


@lru_cache()
def get_settings() -> Settings:
    return Settings()
