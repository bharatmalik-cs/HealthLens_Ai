from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.db import close_pool, init_pool
from app.routers import (
    admin,
    auth,
    documents,
    eligibility,
    emergency,
    facilities,
    patients,
    population,
    scheme_applications,
    search,
    trends,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_pool()
    yield
    await close_pool()


app = FastAPI(title="Health Intelligence Platform API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.cors_origins.split(",")],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(admin.router)
app.include_router(patients.router)
app.include_router(documents.router)
app.include_router(scheme_applications.router)
app.include_router(search.router)
app.include_router(trends.router)
app.include_router(emergency.router)
app.include_router(eligibility.router)
app.include_router(facilities.router)
app.include_router(population.router)


@app.get("/health")
async def health():
    return {"status": "ok", "service": "health-intelligence-platform-backend"}
