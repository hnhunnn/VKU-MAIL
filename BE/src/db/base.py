from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from src.config.settings import settings

engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,
    future=True,
)

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)


class Base(DeclarativeBase):
    pass


def _migrate_legacy_session_profiles() -> None:
    from sqlalchemy import inspect, text

    from src.repositories import profile_repository
    from src.services.profile_service import normalize_profile

    inspector = inspect(engine)
    tables = set(inspector.get_table_names())
    if "student_profiles" not in tables or "user_sessions" not in tables:
        return

    columns = {column["name"] for column in inspector.get_columns("user_sessions")}
    if "student_profile" not in columns:
        return

    with engine.connect() as connection:
        rows = connection.execute(
            text("SELECT email, student_profile FROM user_sessions WHERE student_profile IS NOT NULL")
        ).all()

    for email, raw in rows:
        cleaned_email = (email or "").strip().lower()
        if not cleaned_email or not isinstance(raw, dict):
            continue
        normalized = normalize_profile(raw)
        if not any(normalized.values()):
            continue
        if profile_repository.profile_exists_for_email(cleaned_email):
            continue
        profile_repository.save_profile_by_email(cleaned_email, normalized)


def init_db() -> None:
    from src.db import models  # noqa: F401

    Base.metadata.create_all(bind=engine)
    _migrate_legacy_session_profiles()
