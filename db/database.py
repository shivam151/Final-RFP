import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class Database:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            db_host = os.getenv("DB_HOST")
            db_port = os.getenv("DB_PORT", "5432")
            db_user = os.getenv("DB_USER")
            db_password = os.getenv("DB_PASSWORD")
            db_name = os.getenv("DB_NAME")
            db_url = f"postgresql+psycopg2://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}"
            cls._instance = super(Database, cls).__new__(cls)
            cls._instance.engine = create_engine(
                db_url,
                pool_pre_ping=True,
                pool_recycle=3600,
                pool_size=20,
                max_overflow=30
            )
            cls._instance.SessionLocal = sessionmaker(
                autocommit=False,
                autoflush=False,
                bind=cls._instance.engine
            )
        return cls._instance

    def get_db(self):
        """Dependency for FastAPI to get database session"""
        db = self.SessionLocal()
        try:
            yield db
        finally:
            db.close()

# Create a global instance
db_instance = Database()

# Export the dependency function
get_db = db_instance.get_db
