from datetime import datetime, timezone

from sqlalchemy import select

from app.database import SessionLocal, init_db
from app.models import VoiceSession


def main() -> None:
    init_db()
    now = datetime.now(timezone.utc)
    count = 0
    with SessionLocal() as db:
        sessions = list(
            db.scalars(
                select(VoiceSession).where(
                    VoiceSession.status == "active",
                    VoiceSession.expires_at <= now,
                )
            )
        )
        for session in sessions:
            session.status = "expired"
            session.ended_at = now
            count += 1
        db.commit()
    print(f"Expired {count} session(s).")


if __name__ == "__main__":
    main()
