"""生成模拟用户与听歌行为，用于协同过滤训练与离线评估。

用法：
    python -m app.scripts.seed_behaviors            # 补充生成
    python -m app.scripts.seed_behaviors --reset    # 清空后重新生成
"""

import argparse
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys

from sqlalchemy import delete, select

from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models import Behavior, Song, User

DEFAULT_PASSWORD = "123456"
ACTION_WEIGHTS = [("play", 0.72), ("favorite", 0.13), ("skip", 0.15)]
BEHAVIOR_WEIGHT = {"play": 1.0, "favorite": 3.0, "skip": -0.5}
MIN_BEHAVIORS, MAX_BEHAVIORS = 100, 200


def pick_action() -> str:
    threshold = random.random()
    cumulative = 0.0
    for action, probability in ACTION_WEIGHTS:
        cumulative += probability
        if threshold <= cumulative:
            return action
    return "play"


def main() -> int:
    parser = argparse.ArgumentParser(description="生成模拟用户行为")
    parser.add_argument("--users", type=int, default=80, help="生成用户数量")
    parser.add_argument("--reset", action="store_true", help="清空历史行为与演示用户")
    args = parser.parse_args()

    random.seed(2026)

    with SessionLocal() as db:
        songs = db.scalars(select(Song).where(Song.is_active.is_(True))).all()
        if not songs:
            print("曲库为空，请先导入歌曲数据")
            return 1

        song_tags = {song.id: {tag.name for tag in song.tags} for song in songs}
        all_tags = sorted({name for names in song_tags.values() for name in names})

        if args.reset:
            db.execute(delete(Behavior))
            db.execute(delete(User).where(User.username.like("demo%")))
            db.commit()

        created_users = 0
        total_behaviors = 0
        now = datetime.now(timezone.utc)

        for index in range(1, args.users + 1):
            username = f"demo{index:03d}"
            user = db.scalar(select(User).where(User.username == username))
            if user is None:
                preferred = random.sample(all_tags, k=min(3, len(all_tags)))
                user = User(
                    username=username,
                    password_hash=hash_password(DEFAULT_PASSWORD),
                    nickname=f"听众{index:03d}",
                    role="user",
                    interest_tags=preferred,
                )
                db.add(user)
                db.flush()
                created_users += 1

            preferred = set(user.interest_tags or [])

            # 按标签偏好加权抽歌：命中偏好标签的歌曲权重更高
            weights = []
            for song in songs:
                overlap = len(song_tags[song.id] & preferred)
                weights.append(1.0 + overlap * 8.0)

            behavior_count = random.randint(MIN_BEHAVIORS, MAX_BEHAVIORS)
            picked = random.choices(songs, weights=weights, k=behavior_count)

            for song in picked:
                action = pick_action()
                duration = song.duration_sec or 210
                if action == "skip":
                    play_seconds = int(duration * random.uniform(0.02, 0.15))
                elif action == "favorite":
                    play_seconds = int(duration * random.uniform(0.9, 1.0))
                else:
                    play_seconds = int(duration * random.uniform(0.3, 1.0))

                created_at = now - timedelta(
                    days=random.randint(0, 60),
                    hours=random.randint(0, 23),
                    minutes=random.randint(0, 59),
                )
                db.add(
                    Behavior(
                        user_id=user.id,
                        song_id=song.id,
                        action=action,
                        play_seconds=play_seconds,
                        weight=BEHAVIOR_WEIGHT[action],
                        created_at=created_at,
                    )
                )
                total_behaviors += 1

            if index % 20 == 0:
                db.flush()

        db.commit()

    print(f"新增用户：{created_users}")
    print(f"新增行为：{total_behaviors}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
