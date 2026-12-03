"""离线评估 ItemCF 推荐效果。

按时间切分：每个用户最近 20% 的正反馈行为作为测试集，其余作为训练集。

用法：python -m app.scripts.evaluate_recommend
"""

import argparse
import random
from collections import defaultdict

from sqlalchemy import select

from app.db.session import SessionLocal
from app.models import Behavior, Song
from app.services.recommend import ItemCFRecommender


def main() -> int:
    parser = argparse.ArgumentParser(description="评估推荐算法")
    parser.add_argument("--k", type=int, default=10, help="Top-K")
    args = parser.parse_args()

    with SessionLocal() as db:
        rows = db.execute(
            select(
                Behavior.user_id,
                Behavior.song_id,
                Behavior.weight,
                Behavior.created_at,
            )
        ).all()
        total_songs = len(
            db.scalars(select(Song.id).where(Song.is_active.is_(True))).all()
        )
        library_size = total_songs
        song_popularity = {
            song_id: popularity or 0.0
            for song_id, popularity in db.execute(
                select(Song.id, Song.popularity).where(Song.is_active.is_(True))
            ).all()
        }

    if not rows:
        print("没有行为数据，请先运行 python -m app.scripts.seed_behaviors")
        return 1

    by_user: dict[int, list] = defaultdict(list)
    for user_id, song_id, weight, created_at in rows:
        by_user[user_id].append((song_id, weight, created_at))

    train: list[tuple[int, int, float]] = []
    test: dict[int, set[int]] = {}

    for user_id, items in by_user.items():
        items.sort(key=lambda item: item[2])
        if len(items) < 5:
            continue
        cut = max(1, int(len(items) * 0.2))
        test_items = {song_id for song_id, weight, _ in items[-cut:] if weight > 0}
        if not test_items:
            continue
        test[user_id] = test_items
        train.extend((user_id, song_id, weight) for song_id, weight, _ in items[:-cut])

    if not test:
        print("可用于评估的用户不足")
        return 1

    recommender = ItemCFRecommender(train)

    hit_users = 0
    total_hits = 0
    recommended_songs: set[int] = set()

    for user_id, actual in test.items():
        predicted = [song_id for song_id, _ in recommender.top_k(user_id, args.k)]
        recommended_songs.update(predicted)
        hits = len(set(predicted) & actual)
        if hits:
            hit_users += 1
        total_hits += hits

    evaluated_users = len(test)
    hit_rate = hit_users / evaluated_users
    precision = total_hits / (evaluated_users * args.k)
    coverage = len(recommended_songs) / library_size if library_size else 0.0

    # 随机推荐基线：同等预算下随机抽 K 首
    random.seed(42)
    seen_by_user: dict[int, set[int]] = defaultdict(set)
    for user_id, song_id, _ in train:
        seen_by_user[user_id].add(song_id)
    baseline_hits = 0
    for user_id, actual in test.items():
        candidates = [sid for sid in recommender.song_ids if sid not in seen_by_user[user_id]]
        sampled = random.sample(candidates, min(args.k, len(candidates)))
        if set(sampled) & actual:
            baseline_hits += 1
    baseline_rate = baseline_hits / evaluated_users
    lift = (hit_rate / baseline_rate) if baseline_rate else 0.0

    # 热门基线：按训练集中的播放次数排序，推荐用户未听过的前 K 首
    from collections import Counter

    train_popularity = Counter(
        song_id for _, song_id, weight in train if weight > 0
    )
    popular_hits = 0
    for user_id, actual in test.items():
        candidates = [sid for sid in recommender.song_ids if sid not in seen_by_user[user_id]]
        candidates.sort(key=lambda sid: train_popularity.get(sid, 0), reverse=True)
        if set(candidates[: args.k]) & actual:
            popular_hits += 1
    popular_rate = popular_hits / evaluated_users
    popular_lift = (hit_rate / popular_rate) if popular_rate else 0.0

    print(f"参与评估用户：{evaluated_users}")
    print(f"训练行为数：{len(train)}")
    print(f"曲库规模：{library_size}")
    print(f"HitRate@{args.k}：{hit_rate:.2%}")
    print(f"Precision@{args.k}：{precision:.2%}")
    print(f"覆盖率：{coverage:.2%}")
    print(f"随机基线 HitRate@{args.k}：{baseline_rate:.2%}")
    print(f"相对随机提升：{lift:.2f} 倍")
    print(f"热门基线 HitRate@{args.k}：{popular_rate:.2%}")
    print(f"相对热门提升：{popular_lift:.2f} 倍")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
