from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models import Tag

router = APIRouter(prefix="/tags", tags=["标签"])


@router.get("")
def list_tags(db: Session = Depends(get_db)) -> dict:
    tags = db.scalars(select(Tag).order_by(Tag.category, Tag.name)).all()
    return {
        "items": [
            {"id": tag.id, "name": tag.name, "category": tag.category}
            for tag in tags
        ]
    }
