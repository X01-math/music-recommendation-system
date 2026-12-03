from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.db.session import get_db
from app.models import Album, Artist, Song, SongTag, Tag

router = APIRouter(prefix="/songs", tags=["曲库"])


def _serialize(song: Song) -> dict:
    return {
        "id": song.id,
        "title": song.title,
        "artist": song.artist.name if song.artist else None,
        "album": song.album.title if song.album else None,
        "duration_sec": song.duration_sec,
        "release_date": song.release_date.isoformat() if song.release_date else None,
        "popularity": song.popularity,
        "cover_url": song.cover_url,
        "tags": [tag.name for tag in song.tags],
    }


@router.get("/stats", tags=["曲库"])
def song_stats(db: Session = Depends(get_db)) -> dict[str, int]:
    return {
        "songs": db.scalar(select(func.count(Song.id)).where(Song.is_active.is_(True))) or 0,
        "artists": db.scalar(select(func.count(Artist.id))) or 0,
        "albums": db.scalar(select(func.count(Album.id))) or 0,
        "tags": db.scalar(select(func.count(Tag.id))) or 0,
    }


@router.get("", tags=["曲库"])
def list_songs(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    keyword: str | None = Query(None, description="按歌名模糊搜索"),
    tag: str | None = Query(None, description="按标签筛选"),
    db: Session = Depends(get_db),
) -> dict:
    filters = [Song.is_active.is_(True)]
    if keyword:
        filters.append(Song.title.ilike(f"%{keyword}%"))
    if tag:
        filters.append(
            Song.id.in_(
                select(SongTag.song_id)
                .join(Tag, Tag.id == SongTag.tag_id)
                .where(Tag.name == tag)
            )
        )

    total = db.scalar(select(func.count(Song.id)).where(*filters)) or 0
    songs = (
        db.scalars(
            select(Song)
            .where(*filters)
            .options(joinedload(Song.artist), joinedload(Song.album))
            .order_by(Song.popularity.desc(), Song.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        .unique()
        .all()
    )

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "items": [_serialize(song) for song in songs],
    }
