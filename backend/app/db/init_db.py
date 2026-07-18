from app.core.config import ensure_runtime_dirs
from app.db.database import init_db


if __name__ == "__main__":
    ensure_runtime_dirs()
    init_db()
    print("TripMate SQLite database initialized.")
