"""曲库数据清洗与导入。

支持 CSV / Excel，负责字段映射、数值与日期解析、去重、歌手专辑标签建联。
"""

import re
from dataclasses import asdict, dataclass, field
from datetime import date
from pathlib import Path

import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Album, Artist, Song, Tag

# 外部文件列名 -> 标准字段
COLUMN_ALIASES: dict[str, list[str]] = {
    "title": ["title", "song", "歌名", "歌曲", "歌曲名称"],
    "artist": ["artist", "singer", "歌手", "艺人"],
    "album": ["album", "专辑"],
    "duration": ["duration", "duration_sec", "时长", "歌曲时长"],
    "release_date": ["release_date", "发行日期", "发行时间", "发行"],
    "tags": ["tags", "tag", "标签", "风格"],
    "popularity": ["popularity", "热度", "流行度"],
    "cover_url": ["cover_url", "cover", "封面", "封面链接"],
    "source": ["source", "来源"],
    "source_id": ["source_id", "来源id", "平台id"],
    "tempo": ["tempo", "bpm"],
    "energy": ["energy", "能量"],
    "valence": ["valence", "情绪值"],
}

TAG_SPLIT_PATTERN = re.compile(r"[|,，;；/、\s]+")


@dataclass
class ImportResult:
    total_rows: int = 0
    imported: int = 0
    skipped_duplicate: int = 0
    skipped_invalid: int = 0
    new_artists: int = 0
    new_albums: int = 0
    new_tags: int = 0
    errors: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


def read_table(path: Path) -> pd.DataFrame:
    """读取 CSV 或 Excel，CSV 自动尝试 UTF-8 与 GBK。"""
    suffix = path.suffix.lower()
    if suffix in {".xlsx", ".xlsm", ".xls"}:
        return pd.read_excel(path)

    last_error: Exception | None = None
    for encoding in ("utf-8-sig", "gbk"):
        try:
            return pd.read_csv(path, encoding=encoding)
        except UnicodeDecodeError as exc:
            last_error = exc
    raise ValueError(f"无法识别文件编码: {last_error}")


def normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    alias_map = {alias.lower(): canonical for canonical, aliases in COLUMN_ALIASES.items() for alias in aliases}
    renamed = {}
    for column in df.columns:
        key = str(column).strip().lower()
        if key in alias_map:
            renamed[column] = alias_map[key]
    return df.rename(columns=renamed)


def parse_duration(value) -> int | None:
    """支持秒数、mm:ss、hh:mm:ss。"""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None

    text = str(value).strip()
    if not text:
        return None

    if ":" in text:
        parts = [part.strip() for part in text.split(":")]
        if not all(part.isdigit() for part in parts):
            return None
        seconds = 0
        for part in parts:
            seconds = seconds * 60 + int(part)
        return seconds or None

    match = re.search(r"\d+", text)
    return int(match.group()) if match else None


def parse_date(value) -> date | None:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None

    text = str(value).strip().replace("/", "-")
    if not text:
        return None

    try:
        if len(text) == 4 and text.isdigit():
            return date(int(text), 1, 1)
        return date.fromisoformat(text[:10])
    except ValueError:
        return None


def parse_tags(value) -> list[str]:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return []
    seen: list[str] = []
    for name in TAG_SPLIT_PATTERN.split(str(value).strip()):
        if name and name not in seen:
            seen.append(name)
    return seen


def parse_float(value, default: float | None = None) -> float | None:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return default
    match = re.search(r"-?\d+(?:\.\d+)?", str(value))
    return float(match.group()) if match else default


def _clean_text(value) -> str | None:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    text = str(value).strip()
    return text or None


def _truncate(value: str | None, length: int) -> str | None:
    return value[:length] if value else value


def _normalize_artist(value: str) -> str:
    """超长合唱名单只保留首位歌手，并截断到字段长度。"""
    if len(value) > 80:
        value = re.split(r"[,，&、]", value, maxsplit=1)[0]
    return value.strip()[:100] or "未知歌手"


def import_songs(db: Session, df: pd.DataFrame, default_source: str = "manual") -> ImportResult:
    """把 DataFrame 中的歌曲写入数据库，返回导入统计。"""
    result = ImportResult()
    df = normalize_columns(df).fillna("")
    result.total_rows = len(df)

    if "title" not in df.columns or "artist" not in df.columns:
        result.errors.append("文件缺少必需列：歌名(title) 或 歌手(artist)")
        return result

    artist_cache: dict[str, Artist] = {a.name: a for a in db.scalars(select(Artist))}
    tag_cache: dict[str, Tag] = {t.name: t for t in db.scalars(select(Tag))}
    album_cache: dict[tuple[str, int], Album] = {
        (a.title, a.artist_id): a for a in db.scalars(select(Album))
    }
    existing_source_keys: set[tuple[str, str]] = set()
    existing_title_keys: set[tuple[str, int]] = set()
    for song in db.scalars(select(Song)):
        if song.source_id:
            existing_source_keys.add((song.source, song.source_id))
        existing_title_keys.add((song.title, song.artist_id))

    for index, row in df.iterrows():
        row_number = index + 2  # 含表头，便于定位 Excel 行号
        title = _truncate(_clean_text(row.get("title")), 200)
        artist_name = _clean_text(row.get("artist"))
        artist_name = _normalize_artist(artist_name) if artist_name else None
        if not title or not artist_name:
            result.skipped_invalid += 1
            result.errors.append(f"第 {row_number} 行：歌名或歌手为空")
            continue

        artist = artist_cache.get(artist_name)
        if artist is None:
            artist = Artist(name=artist_name)
            db.add(artist)
            db.flush()
            artist_cache[artist_name] = artist
            result.new_artists += 1

        album_title = _truncate(_clean_text(row.get("album")), 200)
        album: Album | None = None
        if album_title:
            album_key = (album_title, artist.id)
            album = album_cache.get(album_key)
            if album is None:
                album = Album(
                    title=album_title,
                    artist_id=artist.id,
                    release_date=parse_date(row.get("release_date")),
                )
                db.add(album)
                db.flush()
                album_cache[album_key] = album
                result.new_albums += 1

        source = _truncate(_clean_text(row.get("source")), 50) or default_source
        source_id = _truncate(_clean_text(row.get("source_id")), 100)
        if source_id and (source, source_id) in existing_source_keys:
            result.skipped_duplicate += 1
            continue
        if (title, artist.id) in existing_title_keys:
            result.skipped_duplicate += 1
            continue

        audio_features = {}
        for feature in ("tempo", "energy", "valence"):
            parsed = parse_float(row.get(feature))
            if parsed is not None:
                audio_features[feature] = parsed

        popularity = parse_float(row.get("popularity"), 0.0) or 0.0

        song = Song(
            title=title,
            artist_id=artist.id,
            album_id=album.id if album else None,
            duration_sec=parse_duration(row.get("duration")),
            release_date=parse_date(row.get("release_date")),
            popularity=min(max(popularity, 0.0), 100.0),
            cover_url=_truncate(_clean_text(row.get("cover_url")), 500),
            audio_features=audio_features,
            source=source,
            source_id=source_id,
        )
        db.add(song)

        for tag_name in parse_tags(row.get("tags")):
            tag_name = _truncate(tag_name, 50)
            tag = tag_cache.get(tag_name)
            if tag is None:
                tag = Tag(name=tag_name, category="genre")
                db.add(tag)
                db.flush()
                tag_cache[tag_name] = tag
                result.new_tags += 1
            song.tags.append(tag)

        if source_id:
            existing_source_keys.add((source, source_id))
        existing_title_keys.add((title, artist.id))
        result.imported += 1

    db.commit()
    return result
