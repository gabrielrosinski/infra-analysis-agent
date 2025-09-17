from fastapi import FastAPI

from src.api.routes.health import router as health_router
from src.api.routes.webhook import router as webhook_router
from src.api.routes.analysis import router as analysis_router
from src.api.routes.config import router as config_router

app = FastAPI(
    title="Infrastructure Analysis Agent",
    description="AI-powered agent for automated Prometheus alert analysis",
    version="0.1.0"
)

app.include_router(health_router)
app.include_router(webhook_router)
app.include_router(analysis_router)
app.include_router(config_router)


@app.get("/")
async def root():
    return {"message": "Infrastructure Analysis Agent API"}