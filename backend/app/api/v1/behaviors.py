from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.cache import invalidate_user_recommendations
from app.core.security import get_current_user
from app.db.session import get_db
from app.models import Behavior, Song, User

router = APIRouter(prefix="/behaviors", tags=["行为"])

ACTION_WEIGHTS = {"play": 1.0, "favorite": 3.0, "skip": -0.5}


class BehaviorIn(BaseModel):
    song_id: int
    action: Literal["play", "favorite", "skip"]
    play_seconds: int = 0


def song_payload(song: Song) -> dict:
    return {
        "song_id": song.id,
        "title": song.title,
        "artist": song.artist.name if song.artist else None,
        "cover_url": song.cover_url,
        "duration_sec": song.duration_sec,
        "tags": [tag.name for tag in song.tags],
    }


@router.post("")
def record_behavior(
    payload: BehaviorIn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    song = db.get(Song, payload.song_id)
    if song is None or not song.is_active:
        raise HTTPException(status_code=404, detail="歌曲不存在")

    behavior = Behavior(
        user_id=current_user.id,
        song_id=payload.song_id,
        action=payload.action,
        play_seconds=max(payload.play_seconds, 0),
        weight=ACTION_WEIGHTS[payload.action],
    )
    db.add(behavior)
    db.commit()
    db.refresh(behavior)

    # 行为变化后清除该用户的推荐缓存，下次请求重新计算
    invalidate_user_recommendations(current_user.id)
    return {"id": behavior.id, "action": behavior.action, "message": "已记录"}


@router.get("/summary")
def behavior_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    rows = db.execute(
        select(Behavior.action, func.count())
        .where(Behavior.user_id == current_user.id)
        .group_by(Behavior.action)
    ).all()
    counts = {action: 0 for action in ACTION_WEIGHTS}
    counts.update({action: count for action, count in rows})
    return {"counts": counts, "total": sum(counts.values())}


@router.get("/favorites")
def list_favorites(
    limit: int = Query(30, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    behaviors = (
        db.scalars(
            select(Behavior)
            .where(
                Behavior.user_id == current_user.id,
                Behavior.action == "favorite",
            )
            .order_by(Behavior.created_at.desc())
            .limit(limit * 4)
        )
        .all()
    )

    items: list[dict] = []
    seen: set[int] = set()
    for behavior in behaviors:
        if behavior.song_id in seen:
            continue
        seen.add(behavior.song_id)
        song = db.get(Song, behavior.song_id)
        if song:
            items.append(song_payload(song))
        if len(items) >= limit:
            break

    return {"items": items, "count": len(items)}
