import time
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.database import Base, engine
from app.routes import router


def create_tables():
    # MySQL needs a few seconds to start, so we try again until it is ready.
    for attempt in range(1, 31):
        try:
            Base.metadata.create_all(bind=engine)
            return
        except Exception as error:
            print(f'Database not ready (try {attempt}/30): {error}')
            time.sleep(2)
    raise RuntimeError('Could not connect to the database')


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_tables()
    yield


app = FastAPI(
    title='Library Management API',
    description='Add books and members, issue and return books, and see fines.',
    version='1.0.0',
    lifespan=lifespan,
)
app.include_router(router)


@app.get('/health', tags=['health'])
def health():
    return {'status': 'ok'}
