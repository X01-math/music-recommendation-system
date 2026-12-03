import argparse
import sys
from pathlib import Path

from app.db.session import SessionLocal
from app.services.import_service import import_songs, read_table

DEFAULT_FILE = Path(__file__).resolve().parents[2] / "data" / "samples" / "songs_sample.csv"


def main() -> int:
    parser = argparse.ArgumentParser(description="导入曲库 CSV/Excel")
    parser.add_argument("file", nargs="?", default=str(DEFAULT_FILE), help="数据文件路径")
    parser.add_argument("--source", default="manual", help="缺失来源字段时的默认来源")
    args = parser.parse_args()

    path = Path(args.file)
    if not path.exists():
        print(f"文件不存在：{path}")
        return 1

    df = read_table(path)
    with SessionLocal() as db:
        result = import_songs(db, df, default_source=args.source)

    print(f"总行数：{result.total_rows}")
    print(f"成功导入：{result.imported}")
    print(f"重复跳过：{result.skipped_duplicate}")
    print(f"无效跳过：{result.skipped_invalid}")
    print(f"新增歌手：{result.new_artists}，专辑：{result.new_albums}，标签：{result.new_tags}")
    for error in result.errors[:10]:
        print(f"  - {error}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
