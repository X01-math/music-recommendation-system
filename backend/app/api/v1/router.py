from fastapi import APIRouter
from sqlalchemy import text

from app.api.v1 import (
    admin,
    analytics,
    auth,
    behaviors,
    imports,
    playlists,
    recommend,
    songs,
    tags,
    users,
)
from app.db.session import engine

router = APIRouter()

router.include_router(auth.router)
router.include_router(songs.router)
router.include_router(imports.router)
router.include_router(admin.router)
router.include_router(recommend.router)
router.include_router(behaviors.router)
router.include_router(playlists.router)
router.include_router(analytics.router)
router.include_router(tags.router)
router.include_router(users.router)


@router.get("/health", tags=["系统"])
def health_check() -> dict[str, str]:
    return {"status": "ok", "service": "backend"}


@router.get("/health/db", tags=["系统"])
def database_health() -> dict[str, str]:
    with engine.connect() as conn:
        database = conn.execute(text("SELECT current_database()")).scalar_one()
    return {"status": "ok", "database": database}
