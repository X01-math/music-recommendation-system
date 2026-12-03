"""目录数据清洗：繁体转简体、流派标签归并。

可重复执行。处理顺序：歌手 → 专辑 → 歌曲 → 标签 → 用户兴趣标签。

用法：python -m app.scripts.clean_catalog
"""

from opencc import OpenCC
from sqlalchemy import text

from app.db.session import SessionLocal

converter = OpenCC("t2s")


def to_simplified(value: str) -> str:
    return converter.convert(value).strip()


STANDARD_MOOD = {"轻快", "燃", "安静", "治愈", "浪漫", "伤感"}
STANDARD_SCENE = {"运动", "睡前", "通勤", "学习", "工作", "聚会"}

MOOD_ALIAS = {"疗愈": "治愈", "休闲": "轻快", "正能量音乐": "燃", "抒情": "浪漫"}
SCENE_ALIAS = {"休闲": "工作"}

GENRE_MAP = {
    "流行": "流行", "流行乐": "流行", "华语流行乐": "流行", "台湾流行乐": "流行",
    "国语流行乐": "流行", "中文流行音乐": "流行", "美声流行乐": "流行",
    "韩国流行乐": "流行", "日本流行乐": "流行", "西班牙文流行音乐": "流行",
    "当代歌手": "流行", "老歌": "流行", "原创音乐": "流行", "ok": "流行",
    "儿童音乐": "流行", "节庆": "流行",
    "创作歌手": "民谣", "歌曲作者": "民谣", "民谣": "民谣", "台湾民谣": "民谣",
    "当代民谣": "民谣", "另类民谣": "民谣", "新原音": "民谣",
    "摇滚": "摇滚", "摇滚乐": "摇滚", "华语摇滚": "摇滚", "独立摇滚": "摇滚",
    "硬摇滚": "摇滚", "前卫摇滚": "摇滚", "艺术摇滚": "摇滚", "蓝调摇滚": "摇滚",
    "金属乐": "摇滚", "另类音乐": "摇滚", "成人另类": "摇滚", "独立流行乐": "摇滚",
    "电子": "电子", "electronica": "电子", "舞曲": "电子", "浩室": "电子",
    "氛围音乐": "电子", "缓拍": "电子", "新世纪": "电子", "自然之声": "电子",
    "瑜珈音乐": "电子", "休闲": "电子",
    "嘻哈": "说唱", "华语嘻哈": "说唱", "饶舌": "说唱", "韩国嘻哈": "说唱",
    "说唱": "说唱",
    "爵士": "爵士", "爵士乐": "爵士", "巴萨诺瓦": "爵士", "蓝调": "爵士",
    "古典": "古典", "古典跨界": "古典", "声乐": "古典", "诵读": "古典",
    "灵魂乐": "R&B", "r&b": "R&B",
    "轻音乐": "轻音乐", "摇篮曲": "轻音乐", "演奏曲": "轻音乐", "美声": "轻音乐",
    "原声带": "原声带", "电视原声带": "原声带", "动画": "原声带",
    "电子游戏": "原声带", "卡拉": "原声带",
    "乡村乐": "乡村", "乡村": "乡村", "雷鬼": "雷鬼",
}


def normalize_tag(name: str, category: str) -> str | None:
    simplified = to_simplified(name)
    if category == "genre":
        return GENRE_MAP.get(simplified.lower(), "其他")
    if category == "mood":
        if simplified in STANDARD_MOOD:
            return simplified
        return MOOD_ALIAS.get(simplified)
    if category == "scene":
        if simplified in STANDARD_SCENE:
            return simplified
        return SCENE_ALIAS.get(simplified)
    return simplified


def clean_artists(db) -> int:
    changed = 0
    for artist_id, name in db.execute(text("SELECT id, name FROM artists")).all():
        target = to_simplified(name)
        if target == name:
            continue
        existing = db.execute(
            text("SELECT id FROM artists WHERE name = :name AND id <> :id"),
            {"name": target, "id": artist_id},
        ).scalar()
        if existing:
            # 先迁移专辑，遇到同名专辑则合并，避免 (title, artist_id) 唯一冲突
            albums = db.execute(
                text("SELECT id, title FROM albums WHERE artist_id = :old"),
                {"old": artist_id},
            ).all()
            for album_id, album_title in albums:
                duplicate = db.execute(
                    text(
                        "SELECT id FROM albums WHERE title = :title AND artist_id = :artist "
                        "AND id <> :id"
                    ),
                    {"title": album_title, "artist": existing, "id": album_id},
                ).scalar()
                if duplicate:
                    db.execute(
                        text("UPDATE songs SET album_id = :new WHERE album_id = :old"),
                        {"new": duplicate, "old": album_id},
                    )
                    db.execute(text("DELETE FROM albums WHERE id = :id"), {"id": album_id})
                else:
                    db.execute(
                        text("UPDATE albums SET artist_id = :new WHERE id = :id"),
                        {"new": existing, "id": album_id},
                    )

            db.execute(
                text("UPDATE songs SET artist_id = :new WHERE artist_id = :old"),
                {"new": existing, "old": artist_id},
            )
            db.execute(text("DELETE FROM artists WHERE id = :id"), {"id": artist_id})
        else:
            db.execute(
                text("UPDATE artists SET name = :name WHERE id = :id"),
                {"name": target, "id": artist_id},
            )
        changed += 1
    return changed


def clean_albums(db) -> int:
    changed = 0
    rows = db.execute(text("SELECT id, title, artist_id FROM albums")).all()
    for album_id, title, artist_id in rows:
        target = to_simplified(title)
        if target == title:
            continue
        existing = db.execute(
            text(
                "SELECT id FROM albums WHERE title = :title AND artist_id = :artist "
                "AND id <> :id"
            ),
            {"title": target, "artist": artist_id, "id": album_id},
        ).scalar()
        if existing:
            db.execute(
                text("UPDATE songs SET album_id = :new WHERE album_id = :old"),
                {"new": existing, "old": album_id},
            )
            db.execute(text("DELETE FROM albums WHERE id = :id"), {"id": album_id})
        else:
            db.execute(
                text("UPDATE albums SET title = :title WHERE id = :id"),
                {"title": target, "id": album_id},
            )
        changed += 1
    return changed


def clean_songs(db) -> int:
    changed = 0
    for song_id, title in db.execute(text("SELECT id, title FROM songs")).all():
        target = to_simplified(title)
        if target and target != title:
            db.execute(
                text("UPDATE songs SET title = :title WHERE id = :id"),
                {"title": target, "id": song_id},
            )
            changed += 1
    return changed


def clean_tags(db) -> tuple[int, dict[str, str]]:
    """返回 (处理数量, 旧标签名 -> 标准标签名 映射)。"""
    renamed: dict[str, str] = {}
    processed = 0

    rows = db.execute(text("SELECT id, name, category FROM tags")).all()
    for tag_id, name, category in rows:
        target = normalize_tag(name, category)
        if target is None:
            db.execute(text("DELETE FROM song_tags WHERE tag_id = :id"), {"id": tag_id})
            db.execute(text("DELETE FROM tags WHERE id = :id"), {"id": tag_id})
            renamed[name] = ""
            processed += 1
            continue

        if target != name:
            existing = db.execute(
                text("SELECT id FROM tags WHERE name = :name AND id <> :id"),
                {"name": target, "id": tag_id},
            ).scalar()
            if existing:
                db.execute(
                    text(
                        "INSERT INTO song_tags (song_id, tag_id, weight) "
                        "SELECT song_id, :new, weight FROM song_tags WHERE tag_id = :old "
                        "ON CONFLICT DO NOTHING"
                    ),
                    {"new": existing, "old": tag_id},
                )
                db.execute(text("DELETE FROM song_tags WHERE tag_id = :id"), {"id": tag_id})
                db.execute(text("DELETE FROM tags WHERE id = :id"), {"id": tag_id})
            else:
                db.execute(
                    text("UPDATE tags SET name = :name WHERE id = :id"),
                    {"name": target, "id": tag_id},
                )
            renamed[name] = target
            processed += 1
        else:
            renamed[name] = name

    return processed, renamed


def clean_user_tags(db, renamed: dict[str, str]) -> int:
    changed = 0
    rows = db.execute(text("SELECT id, interest_tags FROM users")).all()
    for user_id, tags in rows:
        if not tags:
            continue
        new_tags: list[str] = []
        for tag in tags:
            target = renamed.get(tag, to_simplified(tag))
            if target and target not in new_tags:
                new_tags.append(target)
        if new_tags != tags:
            db.execute(
                text("UPDATE users SET interest_tags = CAST(:tags AS JSONB) WHERE id = :id"),
                {"tags": __import__("json").dumps(new_tags, ensure_ascii=False), "id": user_id},
            )
            changed += 1
    return changed


def main() -> None:
    with SessionLocal() as db:
        artists = clean_artists(db)
        albums = clean_albums(db)
        songs = clean_songs(db)
        tags, renamed = clean_tags(db)
        users = clean_user_tags(db, renamed)
        db.commit()

        remaining = db.execute(text("SELECT count(*) FROM tags")).scalar_one()

    print(f"歌手处理：{artists}")
    print(f"专辑处理：{albums}")
    print(f"歌曲处理：{songs}")
    print(f"标签处理：{tags}")
    print(f"用户兴趣标签更新：{users}")
    print(f"剩余标签数：{remaining}")


if __name__ == "__main__":
    main()
