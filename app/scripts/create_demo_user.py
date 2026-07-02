import argparse

from sqlalchemy import select

from app.database import SessionLocal, init_db
from app.models import User
from app.security import hash_password


def main() -> None:
    parser = argparse.ArgumentParser(description="Create or update a local demo user.")
    parser.add_argument("--username", default="demo")
    parser.add_argument("--password", default="demo-pass-123")
    args = parser.parse_args()

    init_db()
    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.username == args.username))
        if user:
            user.password_hash = hash_password(args.password)
            user.is_active = True
            action = "updated"
        else:
            user = User(username=args.username, password_hash=hash_password(args.password))
            db.add(user)
            action = "created"
        db.commit()
    print(f"Demo user {action}: username={args.username} password={args.password}")


if __name__ == "__main__":
    main()
