"""ItemCF 协同过滤推荐。

行为权重：收藏 3、播放 1、跳过 -0.5，负值在评分时被截断为 0 参与相似度，
但在候选排序中会降低对应歌曲的推荐分。
"""

from dataclasses import dataclass, field
from typing import Iterable

import numpy as np
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Behavior, Song, User


@dataclass
class Recommendation:
    song_id: int
    title: str
    artist: str | None
    score: float
    reason: str
    cover_url: str | None = None
    duration_sec: int | None = None
    tags: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "song_id": self.song_id,
            "title": self.title,
            "artist": self.artist,
            "score": round(self.score, 4),
            "reason": self.reason,
            "cover_url": self.cover_url,
            "duration_sec": self.duration_sec,
            "tags": self.tags,
        }


def build_matrix(
    behaviors: Iterable[tuple[int, int, float]],
) -> tuple[list[int], list[int], np.ndarray]:
    user_ids = sorted({row[0] for row in behaviors})
    song_ids = sorted({row[1] for row in behaviors})
    user_index = {user_id: i for i, user_id in enumerate(user_ids)}
    song_index = {song_id: i for i, song_id in enumerate(song_ids)}
    matrix = np.zeros((len(user_ids), len(song_ids)), dtype=float)
    for user_id, song_id, weight in behaviors:
        matrix[user_index[user_id], song_index[song_id]] += weight
    return user_ids, song_ids, matrix


def item_similarity(matrix: np.ndarray) -> np.ndarray:
    """物品余弦相似度；负反馈先截断为 0，避免相似度被抵消。"""
    positive = np.clip(matrix, a_min=0.0, a_max=None)
    norms = np.linalg.norm(positive, axis=0, keepdims=True)
    norms[norms == 0] = 1.0
    normalized = positive / norms
    similarity = normalized.T @ normalized
    np.fill_diagonal(similarity, 0.0)
    return similarity


class ItemCFRecommender:
    def __init__(self, behaviors: list[tuple[int, int, float]]) -> None:
        self.behaviors = behaviors
        self.user_ids, self.song_ids, self.matrix = build_matrix(behaviors)
        self.similarity = item_similarity(self.matrix)
        self.user_index = {user_id: i for i, user_id in enumerate(self.user_ids)}
        self.song_index = {song_id: i for i, song_id in enumerate(self.song_ids)}

    def scores(self, user_id: int) -> dict[int, float]:
        """返回该用户对每个未交互歌曲的预测分数。"""
        row_index = self.user_index.get(user_id)
        if row_index is None:
            return {}

        user_row = self.matrix[row_index]
        interacted = np.nonzero(user_row)[0]
        if len(interacted) == 0:
            return {}

        # 只把正反馈作为推荐种子
        seed_weights = np.clip(user_row[interacted], 0.0, None)
        candidate_scores = self.similarity[interacted].T @ seed_weights

        result: dict[int, float] = {}
        for index, score in enumerate(candidate_scores):
            if user_row[index] != 0 or score <= 0:
                continue
            result[self.song_ids[index]] = float(score)
        return result

    def top_k(self, user_id: int, k: int = 10) -> list[tuple[int, float]]:
        scores = self.scores(user_id)
        return sorted(scores.items(), key=lambda item: item[1], reverse=True)[:k]


def load_behaviors(db: Session) -> list[tuple[int, int, float]]:
    rows = db.execute(select(Behavior.user_id, Behavior.song_id, Behavior.weight)).all()
    return [(row[0], row[1], float(row[2])) for row in rows]


def _user_tag_preferences(db: Session, user_id: int) -> dict[str, int]:
    """统计用户正反馈歌曲的标签分布，用于生成推荐理由。"""
    songs = (
        db.scalars(
            select(Song)
            .join(Behavior, Behavior.song_id == Song.id)
            .where(Behavior.user_id == user_id, Behavior.weight > 0)
        )
        .unique()
        .all()
    )
    counter: dict[str, int] = {}
    for song in songs:
        for tag in song.tags:
            counter[tag.name] = counter.get(tag.name, 0) + 1
    return counter


def cold_start(db: Session, user: User | None, limit: int) -> list[Recommendation]:
    """无行为用户：兴趣标签匹配优先，其次按热度排序。"""
    songs = db.scalars(select(Song).where(Song.is_active.is_(True))).all()
    preferred = set(user.interest_tags or []) if user else set()

    def sort_key(song: Song) -> tuple[int, float]:
        overlap = len({tag.name for tag in song.tags} & preferred)
        return overlap, song.popularity

    ranked = sorted(songs, key=sort_key, reverse=True)[:limit]
    return [
        Recommendation(
            song_id=song.id,
            title=song.title,
            artist=song.artist.name if song.artist else None,
            score=round((1.0 + len({t.name for t in song.tags} & preferred)) * 10, 2),
            reason="匹配你的兴趣标签" if preferred else "热门歌曲",
            cover_url=song.cover_url,
            duration_sec=song.duration_sec,
            tags=[tag.name for tag in song.tags],
        )
        for song in ranked
    ]


def recommend_for_user(
    db: Session, user_id: int, limit: int = 10
) -> list[Recommendation]:
    user = db.get(User, user_id)
    behaviors = load_behaviors(db)
    if not behaviors:
        return cold_start(db, user, limit)

    recommender = ItemCFRecommender(behaviors)
    top_items = recommender.top_k(user_id, limit)

    if not top_items:
        return cold_start(db, user, limit)

    song_ids = [song_id for song_id, _ in top_items]
    songs = db.scalars(select(Song).where(Song.id.in_(song_ids))).all()
    song_map = {song.id: song for song in songs}
    tag_preferences = _user_tag_preferences(db, user_id)

    results: list[Recommendation] = []
    for song_id, score in top_items:
        song = song_map.get(song_id)
        if song is None:
            continue
        matched = {tag.name for tag in song.tags} & set(tag_preferences)
        reason = (
            f"因为你常听「{max(matched, key=tag_preferences.get)}」"
            if matched
            else "相似用户也在听"
        )
        results.append(
            Recommendation(
                song_id=song.id,
                title=song.title,
                artist=song.artist.name if song.artist else None,
                score=score,
                reason=reason,
                cover_url=song.cover_url,
                duration_sec=song.duration_sec,
                tags=[tag.name for tag in song.tags],
            )
        )
    return results
