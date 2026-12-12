"""Create all tables in the development database (no Alembic in this project)."""
import app.models  # noqa: F401  (registers every table on Base.metadata)
from app.config import get_settings
from app.database import Base, make_engine


def main() -> None:
    engine = make_engine(get_settings().database_url)
    Base.metadata.create_all(engine)
    engine.dispose()
    print("Tables created.")


if __name__ == "__main__":
    main()