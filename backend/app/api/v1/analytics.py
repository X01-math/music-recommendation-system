from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models import Album, Artist, Behavior, Playlist, Song, SongTag, Tag, User

router = APIRouter(prefix="/analytics", tags=["统计分析"])


def tag_distribution(db: Session, category: str) -> list[dict]:
    rows = db.execute(
        select(Tag.name, func.count(SongTag.song_id).label("count"))
        .join(SongTag, SongTag.tag_id == Tag.id)
        .where(Tag.category == category)
        .group_by(Tag.name)
        .order_by(func.count(SongTag.song_id).desc())
        .limit(12)
    ).all()
    return [{"name": name, "count": count} for name, count in rows]


@router.get("/overview")
def overview(db: Session = Depends(get_db)) -> dict:
    total_songs = db.scalar(
        select(func.count()).select_from(Song).where(Song.is_active.is_(True))
    )
    total_artists = db.scalar(select(func.count()).select_from(Artist))
    total_albums = db.scalar(select(func.count()).select_from(Album))
    total_tags = db.scalar(select(func.count()).select_from(Tag))
    total_users = db.scalar(select(func.count()).select_from(User))
    total_behaviors = db.scalar(select(func.count()).select_from(Behavior))
    total_playlists = db.scalar(select(func.count()).select_from(Playlist))

    # 年代分布
    year_rows = db.execute(
        select(
            func.extract("year", Song.release_date).label("year"),
            func.count().label("count"),
        )
        .where(Song.release_date.isnot(None), Song.is_active.is_(True))
        .group_by("year")
        .order_by("year")
    ).all()
    years = [
        {"year": int(year), "count": count}
        for year, count in year_rows
        if year is not None and int(year) >= 1980
    ]

    # 时长分布
    durations = db.scalars(
        select(Song.duration_sec).where(Song.is_active.is_(True))
    ).all()
    buckets = {"2分钟以内": 0, "2-4分钟": 0, "4-6分钟": 0, "6分钟以上": 0}
    for duration in durations:
        if not duration:
            continue
        if duration < 120:
            buckets["2分钟以内"] += 1
        elif duration < 240:
            buckets["2-4分钟"] += 1
        elif duration < 360:
            buckets["4-6分钟"] += 1
        else:
            buckets["6分钟以上"] += 1

    # 歌手作品数 Top10
    artist_rows = db.execute(
        select(Artist.name, func.count(Song.id).label("count"))
        .join(Song, Song.artist_id == Artist.id)
        .where(Song.is_active.is_(True))
        .group_by(Artist.name)
        .order_by(func.count(Song.id).desc())
        .limit(10)
    ).all()

    return {
        "totals": {
            "songs": total_songs,
            "artists": total_artists,
            "albums": total_albums,
            "tags": total_tags,
            "users": total_users,
            "behaviors": total_behaviors,
            "playlists": total_playlists,
        },
        "genres": tag_distribution(db, "genre"),
        "moods": tag_distribution(db, "mood"),
        "scenes": tag_distribution(db, "scene"),
        "years": years,
        "durations": [{"name": name, "count": count} for name, count in buckets.items()],
        "top_artists": [{"name": name, "count": count} for name, count in artist_rows],
    }
