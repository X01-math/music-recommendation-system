from datetime import date

from sqlalchemy import Date, Float, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class Artist(Base, TimestampMixin):
    __tablename__ = "artists"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    region: Mapped[str | None] = mapped_column(String(50))
    avatar_url: Mapped[str | None] = mapped_column(String(500))

    albums: Mapped[list["Album"]] = relationship(back_populates="artist")
    songs: Mapped[list["Song"]] = relationship(back_populates="artist")


class Album(Base, TimestampMixin):
    __tablename__ = "albums"
    __table_args__ = (UniqueConstraint("title", "artist_id", name="uq_album_title_artist"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(200), index=True)
    artist_id: Mapped[int] = mapped_column(ForeignKey("artists.id"), index=True)
    release_date: Mapped[date | None] = mapped_column(Date)
    cover_url: Mapped[str | None] = mapped_column(String(500))

    artist: Mapped["Artist"] = relationship(back_populates="albums")
    songs: Mapped[list["Song"]] = relationship(back_populates="album")


class Song(Base, TimestampMixin):
    __tablename__ = "songs"
    __table_args__ = (UniqueConstraint("source", "source_id", name="uq_song_source"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(200), index=True)
    artist_id: Mapped[int] = mapped_column(ForeignKey("artists.id"), index=True)
    album_id: Mapped[int | None] = mapped_column(ForeignKey("albums.id"), index=True)
    duration_sec: Mapped[int | None] = mapped_column(Integer)
    release_date: Mapped[date | None] = mapped_column(Date)
    popularity: Mapped[float] = mapped_column(Float, default=0.0)
    cover_url: Mapped[str | None] = mapped_column(String(500))
    # 音频特征：tempo、energy、valence、danceability 等
    audio_features: Mapped[dict] = mapped_column(JSONB, default=dict, server_default="{}")
    source: Mapped[str] = mapped_column(String(50), default="manual")
    source_id: Mapped[str | None] = mapped_column(String(100))
    is_active: Mapped[bool] = mapped_column(default=True)

    artist: Mapped["Artist"] = relationship(back_populates="songs")
    album: Mapped["Album"] = relationship(back_populates="songs")
    tags: Mapped[list["Tag"]] = relationship(
        secondary="song_tags", back_populates="songs", lazy="selectin"
    )


class Tag(Base, TimestampMixin):
    """风格(genre) / 场景(scene) / 心情(mood) 标签。"""

    __tablename__ = "tags"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    category: Mapped[str] = mapped_column(String(20), default="genre", index=True)

    songs: Mapped[list["Song"]] = relationship(
        secondary="song_tags", back_populates="tags"
    )


class SongTag(Base):
    __tablename__ = "song_tags"

    song_id: Mapped[int] = mapped_column(ForeignKey("songs.id", ondelete="CASCADE"), primary_key=True)
    tag_id: Mapped[int] = mapped_column(ForeignKey("tags.id", ondelete="CASCADE"), primary_key=True)
    weight: Mapped[float] = mapped_column(Float, default=1.0)
