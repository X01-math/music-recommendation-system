from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.security import require_admin
from app.db.session import get_db
from app.models import Behavior, OperationLog, Playlist, Song, User

router = APIRouter(prefix="/admin", tags=["后台管理"])


class UserUpdateIn(BaseModel):
    is_active: bool | None = None
    role: str | None = None
    nickname: str | None = None


def user_payload(user: User) -> dict:
    return {
        "id": user.id,
        "username": user.username,
        "nickname": user.nickname,
        "role": user.role,
        "is_active": user.is_active,
        "interest_tags": user.interest_tags or [],
        "created_at": user.created_at.isoformat() if user.created_at else None,
    }


def write_log(db: Session, user_id: int, action: str, detail: str | None = None) -> None:
    db.add(OperationLog(user_id=user_id, action=action, detail=detail))


@router.get("/overview")
def admin_overview(
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    return {
        "users": db.scalar(select(func.count()).select_from(User)),
        "admins": db.scalar(
            select(func.count()).select_from(User).where(User.role == "admin")
        ),
        "songs": db.scalar(select(func.count()).select_from(Song)),
        "behaviors": db.scalar(select(func.count()).select_from(Behavior)),
        "playlists": db.scalar(select(func.count()).select_from(Playlist)),
        "logs": db.scalar(select(func.count()).select_from(OperationLog)),
    }


@router.get("/users")
def list_users(
    keyword: str = "",
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    stmt = select(User)
    if keyword.strip():
        pattern = f"%{keyword.strip()}%"
        stmt = stmt.where(or_(User.username.ilike(pattern), User.nickname.ilike(pattern)))

    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    users = db.scalars(
        stmt.order_by(User.id).offset((page - 1) * page_size).limit(page_size)
    ).all()
    return {"total": total, "page": page, "page_size": page_size,
            "items": [user_payload(user) for user in users]}


@router.patch("/users/{user_id}")
def update_user(
    user_id: int,
    payload: UserUpdateIn,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="用户不存在")

    if user.id == admin.id and (
        payload.is_active is False
        or (payload.role is not None and payload.role != "admin")
    ):
        raise HTTPException(status_code=400, detail="不能禁用或降级当前登录的管理员")

    if payload.role is not None and payload.role not in {"user", "admin"}:
        raise HTTPException(status_code=400, detail="角色只能是 user 或 admin")

    changes: list[str] = []
    if payload.nickname is not None:
        user.nickname = payload.nickname
        changes.append(f"昵称={payload.nickname}")
    if payload.role is not None:
        user.role = payload.role
        changes.append(f"角色={payload.role}")
    if payload.is_active is not None:
        user.is_active = payload.is_active
        changes.append(f"启用={payload.is_active}")

    if changes:
        write_log(db, admin.id, "更新用户", f"{user.username}: {'，'.join(changes)}")
    db.commit()
    db.refresh(user)
    return user_payload(user)


@router.get("/logs")
def list_logs(
    page: int = Query(1, ge=1),
    page_size: int = Query(15, ge=1, le=100),
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    total = db.scalar(select(func.count()).select_from(OperationLog)) or 0
    rows = db.execute(
        select(OperationLog, User.username)
        .outerjoin(User, User.id == OperationLog.user_id)
        .order_by(OperationLog.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "items": [
            {
                "id": log.id,
                "username": username or "-",
                "action": log.action,
                "detail": log.detail,
                "created_at": log.created_at.isoformat() if log.created_at else None,
            }
            for log, username in rows
        ],
    }
