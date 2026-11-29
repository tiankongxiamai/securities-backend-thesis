from contextlib import asynccontextmanager
from fastapi import FastAPI
from .database import initialize
from .routes import router

@asynccontextmanager
async def lifespan(app:FastAPI):
    initialize()
    yield

app=FastAPI(title='PostgreSQL Securities API',version='1.0.0',lifespan=lifespan)
app.include_router(router)
