"""Redis 缓存封装。

缓存不可用时静默降级，不影响主流程。
"""

import json

from redis import Redis

from app.core.config import get_settings

settings = get_settings()

redis_client = Redis.from_url(
    settings.redis_url,
    decode_responses=True,
    socket_connect_timeout=1,
    socket_timeout=1,
    health_check_interval=30,
)

RECOMMEND_TTL_SECONDS = 300


def cache_key_recommend(user_id: int, limit: int) -> str:
    return f"rec:user:{user_id}:limit:{limit}"


def get_json(key: str):
    try:
        raw = redis_client.get(key)
        return json.loads(raw) if raw else None
    except Exception:
        return None


def set_json(key: str, value, ttl: int = RECOMMEND_TTL_SECONDS) -> None:
    try:
        redis_client.setex(key, ttl, json.dumps(value, ensure_ascii=False))
    except Exception:
        pass


def delete_keys(*keys: str) -> None:
    try:
        if keys:
            redis_client.delete(*keys)
    except Exception:
        pass


def invalidate_user_recommendations(user_id: int) -> None:
    """用户产生新行为后调用，清除该用户的推荐缓存。"""
    try:
        for key in redis_client.scan_iter(match=f"rec:user:{user_id}:limit:*"):
            redis_client.delete(key)
    except Exception:
        pass
