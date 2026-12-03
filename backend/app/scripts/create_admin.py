"""创建或重置管理员账号。

用法：python -m app.scripts.create_admin --username admin --password 123456
"""

import argparse

from sqlalchemy import select

from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models import User


def main() -> int:
    parser = argparse.ArgumentParser(description="创建管理员账号")
    parser.add_argument("--username", default="admin")
    parser.add_argument("--password", default="123456")
    parser.add_argument("--nickname", default="系统管理员")
    args = parser.parse_args()

    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.username == args.username))
        if user:
            user.password_hash = hash_password(args.password)
            user.role = "admin"
            user.is_active = True
            print(f"已重置管理员：{args.username}")
        else:
            db.add(
                User(
                    username=args.username,
                    password_hash=hash_password(args.password),
                    nickname=args.nickname,
                    role="admin",
                    interest_tags=[],
                )
            )
            print(f"已创建管理员：{args.username}")
        db.commit()

    print(f"账号：{args.username}  密码：{args.password}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
