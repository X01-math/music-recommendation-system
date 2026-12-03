from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Index, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Behavior(Base):
    """用户行为：play / favorite / skip。

    play_seconds 用于区分完整播放与快速切歌，是反馈迭代的权重依据。
    """

    __tablename__ = "behaviors"
    __table_args__ = (
        Index("ix_behaviors_user_song", "user_id", "song_id"),
        Index("ix_behaviors_created_at", "created_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    song_id: Mapped[int] = mapped_column(ForeignKey("songs.id", ondelete="CASCADE"))
    action: Mapped[str] = mapped_column(String(20), index=True)
    play_seconds: Mapped[int] = mapped_column(Integer, default=0)
    weight: Mapped[float] = mapped_column(Float, default=1.0)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    user: Mapped["User"] = relationship(back_populates="behaviors")
