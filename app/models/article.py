"""文章模型"""
from datetime import datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Article(Base):
    __tablename__ = "articles"

    id: Mapped[int] = mapped_column(
        BigInteger, primary_key=True, autoincrement=True
    )
    title: Mapped[str] = mapped_column(String(255), comment="标题")
    content: Mapped[str] = mapped_column(Text, comment="文章正文（Markdown/HTML）")
    category: Mapped[str] = mapped_column(
        String(20), default="daily", index=True, comment="tech/business/culture/daily"
    )
    difficulty: Mapped[str] = mapped_column(
        String(20),
        default="beginner",
        index=True,
        comment="beginner/intermediate/advanced",
    )
    word_count: Mapped[int] = mapped_column(Integer, default=0, comment="字数")
    is_published: Mapped[bool] = mapped_column(Boolean, default=True, comment="是否发布")
    version: Mapped[int] = mapped_column(Integer, default=1, comment="版本号")
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )
