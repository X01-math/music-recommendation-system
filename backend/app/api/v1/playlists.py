from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.db.session import get_db
from app.models import Playlist, PlaylistSong, Song, User
from app.services.playlist import generate_playlist

router = APIRouter(prefix="/playlists", tags=["歌单"])


class GenerateIn(BaseModel):
    tags: list[str] = Field(min_length=1)
    size: int = Field(default=20, ge=5, le=50)
    title: str | None = None
    scene: str | None = None
    mood: str | None = None


def playlist_payload(playlist: Playlist, song_count: int) -> dict:
    return {
        "id": playlist.id,
        "title": playlist.title,
        "description": playlist.description,
        "scene": playlist.scene,
        "mood": playlist.mood,
        "song_count": song_count,
        "created_at": playlist.created_at.isoformat() if playlist.created_at else None,
    }


@router.get("")
def list_playlists(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    rows = db.execute(
        select(Playlist, func.count(PlaylistSong.song_id))
        .outerjoin(PlaylistSong, PlaylistSong.playlist_id == Playlist.id)
        .where(Playlist.user_id == current_user.id)
        .group_by(Playlist.id)
        .order_by(Playlist.id.desc())
    ).all()
    return {"items": [playlist_payload(playlist, count) for playlist, count in rows]}


@router.post("/generate")
def generate(
    payload: GenerateIn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    title = payload.title or f"{' / '.join(payload.tags)} 歌单"
    playlist = generate_playlist(
        db,
        user_id=current_user.id,
        title=title,
        tag_names=payload.tags,
        size=payload.size,
        scene=payload.scene,
        mood=payload.mood,
    )
    if playlist is None:
        raise HTTPException(status_code=400, detail="没有匹配该标签的歌曲")

    count = db.scalar(
        select(func.count())
        .select_from(PlaylistSong)
        .where(PlaylistSong.playlist_id == playlist.id)
    )
    return playlist_payload(playlist, count or 0)


@router.get("/{playlist_id}")
def playlist_detail(
    playlist_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    playlist = db.get(Playlist, playlist_id)
    if playlist is None or playlist.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="歌单不存在")

    rows = db.execute(
        select(Song, PlaylistSong.position)
        .join(PlaylistSong, PlaylistSong.song_id == Song.id)
        .where(PlaylistSong.playlist_id == playlist_id)
        .order_by(PlaylistSong.position)
    ).all()

    items = [
        {
            "song_id": song.id,
            "title": song.title,
            "artist": song.artist.name if song.artist else None,
            "cover_url": song.cover_url,
            "duration_sec": song.duration_sec,
            "tags": [tag.name for tag in song.tags],
            "position": position,
        }
        for song, position in rows
    ]
    return {**playlist_payload(playlist, len(items)), "items": items}


@router.delete("/{playlist_id}")
def delete_playlist(
    playlist_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    playlist = db.get(Playlist, playlist_id)
    if playlist is None or playlist.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="歌单不存在")
    db.delete(playlist)
    db.commit()
    return {"message": "已删除"}
