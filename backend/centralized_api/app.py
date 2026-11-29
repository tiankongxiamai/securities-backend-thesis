from fastapi import FastAPI
from .routes import router

#创建 FastAPI Application Object。
app = FastAPI(title='Centralized Securities API', version='1.0.0')
app.include_router(router)
