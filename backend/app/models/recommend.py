from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Index, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class RecommendLog(Base):
    """推荐曝光与点击记录，用于计算点击率、覆盖率等指标。"""

    __tablename__ = "recommend_logs"
    __table_args__ = (Index("ix_recommend_logs_user_time", "user_id", "exposed_at"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    song_id: Mapped[int] = mapped_column(ForeignKey("songs.id", ondelete="CASCADE"))
    score: Mapped[float] = mapped_column(Float, default=0.0)
    algorithm: Mapped[str] = mapped_column(String(50), default="itemcf")
    reason: Mapped[str | None] = mapped_column(String(200))
    clicked: Mapped[bool] = mapped_column(Boolean, default=False)
    exposed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
