from contextlib import asynccontextmanager
from fastapi import FastAPI
from .repository import initialize
from .routes import router

@asynccontextmanager
async def lifespan(app: FastAPI):
    initialize()          # create tables once, not inside every request
    yield

#创建 FastAPI Application Object。
app = FastAPI(title='SQLite Securities API', version='2.0.0', lifespan=lifespan)
app.include_router(router)
