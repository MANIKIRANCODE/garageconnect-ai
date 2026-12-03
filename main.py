"""
main.py — FastAPI application entrypoint.

    uvicorn main:app --reload
    http://localhost:8000/docs
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from logging_config import setup_logging
from db import init_db

from api.auth import router as auth_router
from api.customers import router as customers_router
from api.vehicles import router as vehicles_router
from api.appointments import router as appointments_router
from api.inventory import router as inventory_router
from api.services import router as services_router
from api.mechanics import router as mechanics_router
from api.work_orders import router as work_orders_router
from api.quotations import router as quotations_router
from api.invoices import router as invoices_router
from api.assistant import router as assistant_router
from api.analytics import router as analytics_router
from ui.routes import router as ui_router
from fastapi.staticfiles import StaticFiles


setup_logging()

app = FastAPI(
    title="GarageConnect AI",
    version="0.1.0",
    description="AI-powered garage management backend (owner API).",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def _startup() -> None:
    init_db()


@app.get("/")
def root():
    return {"service": "GarageConnect AI", "status": "ok"}


@app.get("/health")
def health():
    return {"ok": True}


for r in (
    auth_router, customers_router, vehicles_router, appointments_router,
    inventory_router, services_router, mechanics_router, work_orders_router,
    quotations_router, invoices_router, assistant_router, analytics_router,
):
    app.include_router(r)
    app.include_router(r)
    # ── UI (server-rendered dashboard at /ui) ────────
    app.mount("/ui/static", StaticFiles(directory="ui/static"), name="ui-static")
    app.include_router(ui_router)