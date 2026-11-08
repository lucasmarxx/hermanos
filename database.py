from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from config import DATABASE_URL

db = create_engine(DATABASE_URL, connect_args={'check_same_thread': False}) # check_same_thread só é necessário para SQLITE
Base = declarative_base()
SessionLocal = sessionmaker(bind=db, autocommit=False, autoflush=False)

