"""
ui/routes.py — Owner dashboard (server-rendered HTML).

Mounted at /ui. All pages except /ui/login require a JWT session cookie.
Data comes from the same tools.py / ChromaDB used by the API and agents.
"""
from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, Request, Form, Depends, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from config import settings
from auth import verify_password, create_access_token
from jose import JWTError, jwt
import tools
from db import get_records, get_dashboard_metrics
from schemas import AppointmentStatus

router = APIRouter(prefix="/ui", tags=["ui"])

_TEMPLATES_DIR = Path(__file__).parent / "templates"
_STATIC_DIR = Path(__file__).parent / "static"

templates = Jinja2Templates(directory=str(_TEMPLATES_DIR))


# ─────────────────────────────────────────────────────────
# Session helpers (cookie-based)
# ─────────────────────────────────────────────────────────

COOKIE = "gc_session"


def _current_owner(request: Request) -> str | None:
    token = request.cookies.get(COOKIE)
    if not token:
        return None
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=["HS256"])
        if payload.get("is_owner") and payload.get("sub") == settings.owner_username:
            return payload["sub"]
    except JWTError:
        return None
    return None


def _require_owner_page(request: Request) -> str:
    owner = _current_owner(request)
    if not owner:
        # raise a redirect via exception handler
        raise HTTPException(status_code=307, headers={"Location": "/ui/login"})
    return owner


# ─────────────────────────────────────────────────────────
# Auth pages
# ─────────────────────────────────────────────────────────

@router.get("/login", response_class=HTMLResponse)
def login_page(request: Request):
    return templates.TemplateResponse(request, "login.html", {"error": None})

@router.post("/login", response_class=HTMLResponse)
def login_submit(request: Request, username: str = Form(...), password: str = Form(...)):
    if username != settings.owner_username or not settings.owner_password_hash:
        return templates.TemplateResponse(
            request, "login.html", {"error": "Invalid credentials"},
            status_code=401,
        )
    if not verify_password(password, settings.owner_password_hash):
        return templates.TemplateResponse(
            request, "login.html", {"error": "Invalid credentials"},
            status_code=401,
        )
    token = create_access_token(username)
    resp = RedirectResponse("/ui/dashboard", status_code=303)
    resp.set_cookie(
        COOKIE, token,
        httponly=True, samesite="lax",
        max_age=settings.access_token_expire_minutes * 60,
    )
    return resp


@router.get("/logout")
def logout():
    resp = RedirectResponse("/ui/login", status_code=303)
    resp.delete_cookie(COOKIE)
    return resp


# ─────────────────────────────────────────────────────────
# Dashboard
# ─────────────────────────────────────────────────────────

@router.get("/dashboard", response_class=HTMLResponse)
def dashboard(request: Request, owner: str = Depends(_require_owner_page)):
    metrics = get_dashboard_metrics()
    pending = [a for a in get_records("appointments")
               if a.status == AppointmentStatus.PENDING]
    return templates.TemplateResponse(request, "dashboard.html", {
        "owner": owner, "metrics": metrics, "pending": pending,
    })

# ─────────────────────────────────────────────────────────
# Customers
# ─────────────────────────────────────────────────────────

@router.get("/customers", response_class=HTMLResponse)
def customers_page(request: Request, owner: str = Depends(_require_owner_page)):
    rows = get_records("customers")
    return templates.TemplateResponse(request, "customers.html", {
        "customers": rows,
    })


# ─────────────────────────────────────────────────────────
# Appointments
# ─────────────────────────────────────────────────────────

@router.get("/appointments", response_class=HTMLResponse)
def appointments_page(request: Request, owner: str = Depends(_require_owner_page)):
    appts = get_records("appointments")
    rows = []
    for a in appts:
        try:
            cust = tools.get_customer(a.customer_id)
            veh = tools.get_vehicle(a.vehicle_id)
            svcs = ", ".join(tools.get_service(s).name for s in a.service_ids)
        except ValueError:
            cust, veh, svcs = "—", "—", "—"
        rows.append({
            "id": a.id, "short_id": a.id[:8], "status": a.status,
            "date": a.preferred_date.isoformat(),
            "time": a.preferred_time.strftime("%H:%M"),
            "customer": cust.name if hasattr(cust, "name") else cust,
            "vehicle": f"{veh.make} {veh.model} ({veh.registration})" if hasattr(veh, "make") else veh,
            "services": svcs,
        })
    return templates.TemplateResponse(request, "appointments.html", {
        "appointments": rows,
    })

@router.post("/appointments/{appointment_id}/approve")
def ui_approve(appointment_id: str, owner: str = Depends(_require_owner_page)):
    try:
        a = tools.approve_appointment(appointment_id, settings.owner_telegram_id)
        tools.notify_customer_booking_decision(a)
    except ValueError:
        pass
    return RedirectResponse("/ui/appointments", status_code=303)


@router.post("/appointments/{appointment_id}/reject")
def ui_reject(appointment_id: str, owner: str = Depends(_require_owner_page)):
    try:
        a = tools.reject_appointment(appointment_id, settings.owner_telegram_id)
        tools.notify_customer_booking_decision(a)
    except ValueError:
        pass
    return RedirectResponse("/ui/appointments", status_code=303)


# ─────────────────────────────────────────────────────────
# Inventory, Services, Invoices
# ─────────────────────────────────────────────────────────

@router.get("/inventory", response_class=HTMLResponse)
def inventory_page(request: Request, owner: str = Depends(_require_owner_page)):
    return templates.TemplateResponse(request, "inventory.html", {
        "items": get_records("inventory"),
        "alerts": tools.reorder_alerts(),
    })


@router.get("/services", response_class=HTMLResponse)
def services_page(request: Request, owner: str = Depends(_require_owner_page)):
    return templates.TemplateResponse(request, "services.html", {
        "services": get_records("services"),
    })


@router.get("/invoices", response_class=HTMLResponse)
def invoices_page(request: Request, owner: str = Depends(_require_owner_page)):
    return templates.TemplateResponse(request, "invoices.html", {
        "invoices": get_records("invoices"),
        "summary": tools.revenue_summary(),
    })

# ─────────────────────────────────────────────────────────
# Chat (talks to the same LangGraph agents via team.run_agent)
# ─────────────────────────────────────────────────────────

@router.get("/chat", response_class=HTMLResponse)
def chat_page(request: Request, owner: str = Depends(_require_owner_page)):
        return templates.TemplateResponse(request, "chat.html", {"reply": None, "user_text": ""})


@router.post("/chat", response_class=HTMLResponse)
def chat_submit(request: Request, message: str = Form(...),
                owner: str = Depends(_require_owner_page)):
    from team import run_agent
    try:
        result = run_agent(message, telegram_id=settings.owner_telegram_id)
        reply = result.get("reply", "(no reply)")
    except Exception as e:  # noqa: BLE001
        reply = f"Error: {e}"
    return templates.TemplateResponse(request, "chat.html", {
        "reply": reply, "user_text": message,
    })