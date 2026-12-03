from datetime import datetime

from sqlalchemy import Boolean, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class User(Base, TimestampMixin):
    """平台用户，role 区分普通用户与管理员。"""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    nickname: Mapped[str | None] = mapped_column(String(50))
    role: Mapped[str] = mapped_column(String(20), default="user")
    interest_tags: Mapped[list[str]] = mapped_column(
        JSONB, default=list, server_default="[]"
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    behaviors: Mapped[list["Behavior"]] = relationship(back_populates="user")
    playlists: Mapped[list["Playlist"]] = relationship(back_populates="user")


class UserProfileSnapshot(Base):
    """用户画像快照，记录推荐系统使用的标签权重。"""

    __tablename__ = "user_profile_snapshots"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(index=True)
    tag_weights: Mapped[dict] = mapped_column(JSONB, default=dict, server_default="{}")
    generated_at: Mapped[datetime] = mapped_column(server_default="now()")
