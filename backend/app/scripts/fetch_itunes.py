"""从 iTunes 公开搜索接口采集歌曲元数据，生成可直接导入的 CSV。

说明：
- 使用 Apple 公开 Search API，无需密钥，非网页爬取。
- 仅采集公开的歌曲元数据（歌名、歌手、专辑、时长、流派、发行日期、封面）。
- 接口有限流，脚本默认每次请求间隔 2 秒。

用法：
    python -m app.scripts.fetch_itunes --limit 120
"""

import argparse
import csv
import re
import sys
import time
from collections import Counter
from pathlib import Path

import requests

API_URL = "https://itunes.apple.com/search"
OUTPUT_PATH = Path(__file__).resolve().parents[2] / "data" / "raw" / "itunes_songs.csv"

TERMS = [
    # 华语歌手
    "周杰伦", "林俊杰", "陈奕迅", "邓紫棋", "薛之谦", "李荣浩", "毛不易",
    "赵雷", "朴树", "许嵩", "汪苏泷", "张杰", "王力宏", "陶喆", "孙燕姿",
    "梁静茹", "刘若英", "田馥甄", "蔡依林", "五月天", "苏打绿", "Beyond",
    "张国荣", "张学友", "方大同", "华晨宇", "周深", "告五人", "房东的猫",
    "痛仰乐队", "新裤子", "万能青年旅店", "李宗盛", "罗大佑", "陈粒",
    "宋冬野", "马頔", "郭顶", "徐佳莹", "杨丞琳",
    # 海外歌手
    "Taylor Swift", "Ed Sheeran", "Coldplay", "Adele", "Bruno Mars",
    "Billie Eilish", "The Weeknd", "Imagine Dragons", "Maroon 5", "Queen",
    # 风格词
    "华语流行", "摇滚", "民谣", "电子音乐", "说唱", "爵士", "古典音乐", "轻音乐",
]

GD_MAP = {
    "華語流行樂": "流行",
    "國語流行樂": "流行",
    "流行樂": "流行",
    "Mandopop": "流行",
    "Pop": "流行",
    "粵語流行樂": "流行",
    "Cantopop": "流行",
    "搖滾": "摇滚",
    "Rock": "摇滚",
    "另類音樂": "摇滚",
    "Alternative": "摇滚",
    "民謠": "民谣",
    "Folk": "民谣",
    "Singer/Songwriter": "民谣",
    "電子音樂": "电子",
    "電子": "电子",
    "Electronic": "电子",
    "Dance": "电子",
    "嘻哈/說唱": "说唱",
    "Hip-Hop/Rap": "说唱",
    "爵士": "爵士",
    "Jazz": "爵士",
    "古典音樂": "古典",
    "古典": "古典",
    "Classical": "古典",
    "R&B/Soul": "R&B",
    "靈魂樂": "R&B",
    "輕音樂": "轻音乐",
    "New Age": "轻音乐",
    "世界音樂": "民谣",
    "World": "民谣",
}

MOOD_RULES = {
    "摇滚": ["燃", "运动"],
    "电子": ["燃", "运动"],
    "说唱": ["燃", "运动"],
    "民谣": ["安静", "治愈"],
    "爵士": ["安静", "睡前"],
    "古典": ["安静", "睡前"],
    "轻音乐": ["安静", "睡前"],
    "流行": ["轻快"],
    "R&B": ["浪漫"],
}


def clean_title(title: str) -> str:
    """去掉 iTunes 版本后缀，避免同一首歌重复入库。"""
    return re.sub(r"\s*[\(（\[].*?[\)）\]]\s*$", "", title).strip()


def fetch(term: str, country: str, limit: int, session: requests.Session) -> list[dict]:
    params = {"term": term, "entity": "song", "limit": limit, "country": country}
    response = session.get(API_URL, params=params, timeout=20)
    response.raise_for_status()
    return response.json().get("results", [])


def main() -> int:
    parser = argparse.ArgumentParser(description="采集 iTunes 歌曲元数据")
    parser.add_argument("--limit", type=int, default=120, help="每个关键词返回条数，最大 200")
    parser.add_argument("--country", default="tw", help="商店区域，中文歌曲建议 tw")
    parser.add_argument("--sleep", type=float, default=2.0, help="请求间隔秒数")
    parser.add_argument("--output", default=str(OUTPUT_PATH))
    args = parser.parse_args()

    session = requests.Session()
    session.headers.update({"User-Agent": "MusicRec-Graduation-Project/1.0"})

    records: dict[str, dict] = {}
    for index, term in enumerate(TERMS, start=1):
        try:
            results = fetch(term, args.country, min(args.limit, 200), session)
        except requests.RequestException as exc:
            print(f"[{index}/{len(TERMS)}] {term} 请求失败：{exc}")
            time.sleep(args.sleep)
            continue

        added = 0
        for item in results:
            track_id = item.get("trackId")
            title = clean_title(item.get("trackName") or "")
            artist = (item.get("artistName") or "").strip()
            if not track_id or not title or not artist:
                continue
            if track_id in records:
                continue

            genre_raw = item.get("primaryGenreName") or ""
            genre = GD_MAP.get(genre_raw, genre_raw or "流行")

            tags = [genre]
            tags.extend(MOOD_RULES.get(genre, []))

            release = (item.get("releaseDate") or "")[:10]
            cover = item.get("artworkUrl100") or ""
            duration_ms = item.get("trackTimeMillis") or 0

            records[track_id] = {
                "title": title,
                "artist": artist,
                "album": (item.get("collectionName") or "").strip(),
                "duration": round(duration_ms / 1000) if duration_ms else "",
                "release_date": release,
                "tags": "|".join(dict.fromkeys(tags)),
                "popularity": 0,
                "cover_url": cover.replace("100x100", "600x600"),
                "source": "itunes",
                "source_id": str(track_id),
            }
            added += 1

        print(f"[{index}/{len(TERMS)}] {term}：新增 {added}，累计 {len(records)}")
        time.sleep(args.sleep)

    if not records:
        print("没有采集到数据")
        return 1

    # 用同歌手歌曲数量作为热度代理值
    artist_counter = Counter(row["artist"] for row in records.values())
    for row in records.values():
        row["popularity"] = min(100, 40 + artist_counter[row["artist"]] * 3)

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    columns = ["title", "artist", "album", "duration", "release_date", "tags",
               "popularity", "cover_url", "source", "source_id"]
    with output.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        writer.writerows(records.values())

    print(f"完成：{len(records)} 首歌曲 -> {output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
