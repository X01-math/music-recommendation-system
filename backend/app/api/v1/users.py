from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models import User

router = APIRouter(prefix="/users", tags=["用户"])


@router.get("")
def list_demo_users(
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
) -> dict:
    users = (
        db.scalars(
            select(User)
            .where(User.username.like("demo%"))
            .order_by(User.id)
            .limit(limit)
        )
        .all()
    )
    return {
        "items": [
            {
                "id": user.id,
                "username": user.username,
                "nickname": user.nickname,
                "interest_tags": user.interest_tags,
            }
            for user in users
        ]
    }
