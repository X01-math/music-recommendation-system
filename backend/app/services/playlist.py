"""按标签生成主题歌单。"""

import random

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models import Playlist, PlaylistSong, Song, Tag


def generate_playlist(
    db: Session,
    user_id: int,
    title: str,
    tag_names: list[str],
    size: int = 20,
    scene: str | None = None,
    mood: str | None = None,
) -> Playlist | None:
    tag_rows = db.scalars(select(Tag).where(Tag.name.in_(tag_names))).all()
    wanted = {tag.name for tag in tag_rows}

    songs = db.scalars(
        select(Song)
        .where(Song.is_active.is_(True))
        .options(selectinload(Song.tags), selectinload(Song.artist))
        .limit(5000)
    ).all()
    if not songs:
        return None

    scored: list[tuple[int, float, Song]] = []
    for song in songs:
        names = {tag.name for tag in song.tags}
        hits = len(names & wanted)
        if wanted and hits == 0:
            continue
        scored.append((hits, song.popularity or 0.0, song))

    if not scored:
        return None

    # 先取高分候选，再打散，避免每次生成结果完全一致
    scored.sort(key=lambda item: (item[0], item[1]), reverse=True)
    pool = scored[: max(size * 2, size)]
    random.shuffle(pool)
    picked = pool[:size]
    picked.sort(key=lambda item: item[1], reverse=True)

    playlist = Playlist(
        user_id=user_id,
        title=title,
        description=f"按标签「{'、'.join(tag_names)}」自动生成",
        scene=scene,
        mood=mood,
    )
    db.add(playlist)
    db.flush()

    for position, (_, _, song) in enumerate(picked):
        db.add(
            PlaylistSong(
                playlist_id=playlist.id, song_id=song.id, position=position
            )
        )

    db.commit()
    db.refresh(playlist)
    return playlist
