"""建表与基础数据初始化。

用法：python -m app.db.init_db
"""

import app.models  # noqa: F401  确保所有模型注册到 metadata
from app.db.base import Base
from app.db.session import SessionLocal, engine
from app.models.music import Tag

DEFAULT_TAGS = {
    "genre": ["流行", "摇滚", "民谣", "电子", "说唱", "爵士", "古典", "R&B"],
    "scene": ["通勤", "学习", "运动", "睡前", "聚会", "工作"],
    "mood": ["治愈", "燃", "伤感", "轻快", "安静", "浪漫"],
}


def init_db() -> None:
    Base.metadata.create_all(bind=engine)

    with SessionLocal() as db:
        existing = {name for (name,) in db.query(Tag.name).all()}
        new_tags = [
            Tag(name=name, category=category)
            for category, names in DEFAULT_TAGS.items()
            for name in names
            if name not in existing
        ]
        if new_tags:
            db.add_all(new_tags)
            db.commit()

    print("数据库初始化完成")


if __name__ == "__main__":
    init_db()
