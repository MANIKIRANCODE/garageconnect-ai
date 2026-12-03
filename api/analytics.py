"""api/analytics.py — Business metrics."""
from fastapi import APIRouter, Depends

from auth import require_owner
import tools
from db import get_dashboard_metrics

router = APIRouter(prefix="/api/analytics", tags=["analytics"],
                   dependencies=[Depends(require_owner)])


@router.get("/revenue")
def revenue():
    return tools.revenue_summary()


@router.get("/services")
def services():
    return {"popular": tools.popular_services(),
            "conversion": tools.booking_conversion()}


@router.get("/customers")
def customers():
    return {"returning": tools.returning_customers()}


@router.get("/inventory")
def inventory():
    return {"low_stock": [i.model_dump(mode="json") for i in tools.low_stock_items()],
            "reorder_alerts": tools.reorder_alerts()}


@router.get("/dashboard")
def dashboard():
    return get_dashboard_metrics()