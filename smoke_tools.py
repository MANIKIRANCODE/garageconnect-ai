from logging_config import setup_logging
from db import init_db, seed_demo_data, get_records
import tools
from datetime import date, time, timedelta

setup_logging()
init_db()
seed_demo_data()

# 1. Services + prices come from real DB
print("Services:", [(s.name, s.price_inr) for s in tools.get_services()])
print("Price lookup:", tools.get_service_price("Oil Change"))

# 2. Booking flow → PENDING, never auto-approved
cust = tools.search_customer("Ravi")[0]
veh = tools.search_vehicle("KA01")[0]
svc = tools.find_service_by_name("Brake")

# ✅ use a future date
future_day = date.today() + timedelta(days=7)
appt = tools.create_appointment_request(
    cust.id, veh.id, [svc.id], future_day, time(11, 0))
print("New appointment status:", appt.status)   # MUST be 'pending'

# 3. Duplicate approval must fail
tools.approve_appointment(appt.id, owner_telegram_id=999)
try:
    tools.approve_appointment(appt.id, owner_telegram_id=999)
    print("BUG: duplicate approval allowed")
except ValueError as e:
    print("Duplicate approval blocked:", e)

# 4. Inventory
print("Low stock:", [i.part_name for i in tools.low_stock_items()])
print("Reorder alerts:", tools.reorder_alerts())

# 5. Revenue
print("Revenue:", tools.revenue_summary())

# 6. Analytics
print("Popular services:", tools.popular_services())
print("Conversion:", tools.booking_conversion())
print("Returning:", tools.returning_customers())