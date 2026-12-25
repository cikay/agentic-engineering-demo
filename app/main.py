from fastapi import FastAPI

from app.api import health

app = FastAPI(title="Suspended Messages")
app.include_router(health.router)
