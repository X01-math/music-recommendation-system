from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.cache import cache_key_recommend, get_json, set_json
from app.db.session import get_db
from app.models import Behavior, User
from app.services.recommend import recommend_for_user

router = APIRouter(prefix="/recommendations", tags=["推荐"])


@router.get("/{user_id}")
def get_recommendations(
    user_id: int,
    limit: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db),
) -> dict:
    cache_key = cache_key_recommend(user_id, limit)
    cached = get_json(cache_key)
    if cached is not None:
        return cached

    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="用户不存在")

    has_behavior = (
        db.scalar(select(Behavior.id).where(Behavior.user_id == user_id).limit(1))
        is not None
    )
    items = recommend_for_user(db, user_id, limit)
    payload = {
        "user_id": user_id,
        "nickname": user.nickname,
        "interest_tags": user.interest_tags,
        "strategy": "itemcf" if has_behavior else "cold_start",
        "count": len(items),
        "items": [item.to_dict() for item in items],
    }
    set_json(cache_key, payload)
    return payload
