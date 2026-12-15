import os

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy.pool import StaticPool

# Docker gives us a MySQL address. Without it we use a small local SQLite file.
DATABASE_URL = os.getenv('DATABASE_URL', 'sqlite:///./library.db')

if DATABASE_URL.startswith('sqlite'):
    options = {'connect_args': {'check_same_thread': False}}
    if DATABASE_URL == 'sqlite://':
        options['poolclass'] = StaticPool
else:
    options = {'pool_pre_ping': True}

engine = create_engine(DATABASE_URL, **options)
SessionLocal = sessionmaker(bind=engine, autoflush=False)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
