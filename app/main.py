from fastapi import FastAPI

from app.api import donations, health, users

app = FastAPI(title="Suspended Messages")
app.include_router(health.router)
app.include_router(users.router)
app.include_router(donations.router)
