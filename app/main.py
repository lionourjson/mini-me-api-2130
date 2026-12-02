from fastapi import FastAPI

from app.mini.me import router as profile_router

app = FastAPI(title="Mini Member Profile API", version="1.0.0")
app.include_router(profile_router)
