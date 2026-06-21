from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.forge import router as forge_router
from app.config import get_settings

settings = get_settings()

app = FastAPI(
    title="IdeaForge API",
    description="异域创意熔炉：以随机跨域机制碰撞为核心的创新发现引擎",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(forge_router)


@app.get("/health")
async def health():
    return {
        "app": settings.app_name,
        "status": "ok",
        "principle": "IdeaForge does not answer questions; it forges new mechanisms and hypotheses.",
    }
