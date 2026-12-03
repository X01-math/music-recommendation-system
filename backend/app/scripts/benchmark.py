"""接口压测：对比推荐接口缓存未命中与缓存命中的响应时间。

需要先启动后端服务：
    uvicorn app.main:app --port 8000

用法：
    python -m app.scripts.benchmark --mode cold     # 每次请求前清除缓存
    python -m app.scripts.benchmark --mode cached   # 预热后测缓存命中
"""

import argparse
import json
import statistics
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPConnection

from redis import Redis

HOST = "127.0.0.1"
PORT = 8000
BASE = f"http://{HOST}:{PORT}/api/v1"

_local = threading.local()


def percentile(sorted_values: list[float], ratio: float) -> float:
    if not sorted_values:
        return 0.0
    index = min(int(len(sorted_values) * ratio), len(sorted_values) - 1)
    return sorted_values[index]


def timed_get(path: str) -> float:
    """每个线程复用一条 HTTP 长连接，避免端口回收干扰压测结果。"""
    connection = getattr(_local, "connection", None)
    if connection is None:
        connection = HTTPConnection(HOST, PORT, timeout=30)
        _local.connection = connection

    start = time.perf_counter()
    try:
        connection.request("GET", path)
        response = connection.getresponse()
        response.read()
    except (ConnectionError, OSError):
        _local.connection = HTTPConnection(HOST, PORT, timeout=30)
        _local.connection.request("GET", path)
        response = _local.connection.getresponse()
        response.read()
    return (time.perf_counter() - start) * 1000


def main() -> int:
    parser = argparse.ArgumentParser(description="推荐接口压测")
    parser.add_argument("--mode", choices=["cold", "cached"], default="cached")
    parser.add_argument("--requests", type=int, default=100)
    parser.add_argument("--concurrency", type=int, default=1)
    parser.add_argument("--limit", type=int, default=10)
    parser.add_argument("--redis-url", default="redis://127.0.0.1:6379/0")
    args = parser.parse_args()

    user_id = json.load(urllib.request.urlopen(f"{BASE}/users?limit=1"))["items"][0]["id"]
    path = f"/api/v1/recommendations/{user_id}?limit={args.limit}"
    keys = [f"rec:user:{user_id}:limit:{args.limit}"]

    redis_client = Redis.from_url(args.redis_url, decode_responses=True)
    redis_client.delete(*keys)
    timed_get(path)  # 预热，避免首次导入开销干扰
    if args.mode == "cached":
        pass  # 预热后保持缓存
    else:
        redis_client.delete(*keys)

    def task(_: int) -> float:
        if args.mode == "cold":
            redis_client.delete(*keys)
        return timed_get(path)

    started = time.perf_counter()
    if args.concurrency > 1:
        with ThreadPoolExecutor(max_workers=args.concurrency) as pool:
            samples = list(pool.map(task, range(args.requests)))
    else:
        samples = [task(i) for i in range(args.requests)]
    elapsed = time.perf_counter() - started

    samples.sort()
    print(f"模式：{args.mode}")
    print(f"请求数：{args.requests}，并发：{args.concurrency}")
    print(f"P50：{statistics.median(samples):.0f} ms")
    print(f"P95：{percentile(samples, 0.95):.0f} ms")
    print(f"P99：{percentile(samples, 0.99):.0f} ms")
    print(f"平均：{statistics.fmean(samples):.0f} ms")
    print(f"QPS：{args.requests / elapsed:.1f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
