import os
from sqlalchemy import create_engine
from app.core.config import settings


engine = create_engine(settings.DATABASE_URL, connect_args={"check_same_thread": False})

def reset_db():

    db_path = settings.DATABASE_URL.replace('sqlite:///', '')

    if not os.path.isabs(db_path):
        db_path = os.path.abspath(os.path.join(os.path.dirname(__file__), db_path))

    if os.path.exists(db_path):
        os.remove(db_path)
        print(f"Deleted database file: {db_path}")
    else:
        print("Database file not found; nothing to delete.")

    print("Application has been fully reset.")

if __name__ == "__main__":
    reset_db()
