"""
bot.py — Telegram bot for GarageConnect AI.

Customer path  : any non-owner message → team.run_agent()
Owner path     : ONLY OWNER_TELEGRAM_ID → /pending /approve /reject /appointments
                 /inventory /lowstock /revenue /help /start
Notifications  : tools.set_telegram_sender() is registered at startup so
                 notify_customer / notify_owner deliver real Telegram messages.
"""
from __future__ import annotations

import logging

from telegram import Update
from telegram.ext import (
    Application, CommandHandler, MessageHandler, ContextTypes, filters,
)

from config import settings
from logging_config import setup_logging
import tools
from team import run_agent
from agents.owner_approval import (
    handle_approve, handle_reject, list_pending_for_owner,
)

log = logging.getLogger(__name__)


# ─────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────

def is_owner(update: Update) -> bool:
    uid = update.effective_user.id if update.effective_user else 0
    return settings.owner_telegram_id > 0 and uid == settings.owner_telegram_id


def _resolve_appointment_prefix(prefix: str) -> str | None:
    """Accept an 8-char prefix (as shown in /pending) and return full ID."""
    prefix = prefix.strip().lower()
    for a in tools.get_pending_appointments():
        if a.id.startswith(prefix):
            return a.id
    # also check non-pending in case owner typo'd
    from db import get_records
    for a in get_records("appointments"):
        if a.id.startswith(prefix):
            return a.id
    return None


# ─────────────────────────────────────────────────────────
# Public commands (customer + owner)
# ─────────────────────────────────────────────────────────

async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    text = (
        "Welcome to Shree Auto Works 🚗\n\n"
        "I can help you:\n"
        "• Ask about services & prices\n"
        "• Check spare-parts availability\n"
        "• Book an appointment\n"
        "• Check your repair status\n"
        "• Answer FAQs (hours, address, policies)\n\n"
        "Just type your question."
    )
    await update.message.reply_text(text)


async def cmd_help(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if is_owner(update):
        await update.message.reply_text(
            "Owner commands:\n"
            "/pending — list pending appointments\n"
            "/approve <id> — approve an appointment\n"
            "/reject <id> — reject an appointment\n"
            "/appointments — all appointments\n"
            "/inventory — inventory list\n"
            "/lowstock — low-stock alerts\n"
            "/revenue — revenue summary\n"
            "/help — this message"
        )
    else:
        await update.message.reply_text(
            "Just type your question — I'll help with services, prices, "
            "bookings, parts, and repair status."
        )


# ─────────────────────────────────────────────────────────
# Owner-only commands
# ─────────────────────────────────────────────────────────

async def cmd_pending(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_owner(update):
        await update.message.reply_text("Not available.")
        return
    await update.message.reply_text(list_pending_for_owner())


async def cmd_approve(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_owner(update):
        await update.message.reply_text("Not available.")
        return
    if not context.args:
        await update.message.reply_text("Usage: /approve <appointment_id_prefix>")
        return
    full_id = _resolve_appointment_prefix(context.args[0])
    if not full_id:
        await update.message.reply_text(f"No appointment matches '{context.args[0]}'.")
        return
    result = handle_approve(full_id, settings.owner_telegram_id)
    await update.message.reply_text(result)


async def cmd_reject(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_owner(update):
        await update.message.reply_text("Not available.")
        return
    if not context.args:
        await update.message.reply_text("Usage: /reject <appointment_id_prefix>")
        return
    full_id = _resolve_appointment_prefix(context.args[0])
    if not full_id:
        await update.message.reply_text(f"No appointment matches '{context.args[0]}'.")
        return
    reason = " ".join(context.args[1:]) or None
    result = handle_reject(full_id, settings.owner_telegram_id, reason=reason)
    await update.message.reply_text(result)


async def cmd_appointments(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_owner(update):
        await update.message.reply_text("Not available.")
        return
    from db import get_records
    appts = get_records("appointments")
    if not appts:
        await update.message.reply_text("No appointments.")
        return
    lines = [f"Appointments ({len(appts)}):"]
    for a in appts[:30]:  # cap message size
        lines.append(
            f"  {a.id[:8]} | {a.status:11s} | {a.preferred_date} "
            f"{a.preferred_time.strftime('%H:%M')}"
        )
    await update.message.reply_text("\n".join(lines))


async def cmd_inventory(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_owner(update):
        await update.message.reply_text("Not available.")
        return
    from db import get_records
    items = get_records("inventory")
    lines = [f"Inventory ({len(items)} items):"]
    for i in items:
        flag = "⚠️" if i.is_low_stock else "  "
        lines.append(f"{flag} {i.part_name}: {i.quantity} @ ₹{i.unit_price_inr:.0f}")
    await update.message.reply_text("\n".join(lines))


async def cmd_lowstock(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_owner(update):
        await update.message.reply_text("Not available.")
        return
    alerts = tools.reorder_alerts()
    if not alerts:
        await update.message.reply_text("No low-stock items. ✅")
        return
    lines = ["Low-stock alerts:"]
    for a in alerts:
        lines.append(
            f"  {a['part_name']}: have {a['quantity']}, "
            f"reorder at {a['reorder_level']} → order ~{a['suggested_order_qty']}"
        )
    await update.message.reply_text("\n".join(lines))


async def cmd_revenue(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_owner(update):
        await update.message.reply_text("Not available.")
        return
    r = tools.revenue_summary()
    await update.message.reply_text(
        f"Revenue summary:\n"
        f"  Invoices: {r['invoices']}\n"
        f"  Invoiced: ₹{r['total_invoiced_inr']:.2f}\n"
        f"  Collected: ₹{r['total_collected_inr']:.2f}\n"
        f"  Outstanding: ₹{r['outstanding_inr']:.2f}"
    )


# ─────────────────────────────────────────────────────────
# Free-text message handler (customer + owner)
# ─────────────────────────────────────────────────────────

async def on_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    text = (update.message.text or "").strip()
    if not text:
        return
    uid = update.effective_user.id

    # Owner asking a business question → retention agent directly
    if is_owner(update) and any(k in text.lower() for k in
                                ("revenue", "conversion", "returning",
                                 "popular", "best selling", "business")):
        from langchain_core.messages import HumanMessage
        from agents import retention_node
        from team import run_agent as _unused  # noqa: F401 (keep import warm)
        result = retention_node({
            "messages": [HumanMessage(content=text)],
            "intent": "", "reply": "", "telegram_id": uid,
        })
        await update.message.reply_text(result.get("reply", "(no reply)"))
        return

    # Everyone else → customer graph
    try:
        result = run_agent(text, telegram_id=uid)
    except Exception as e:  # noqa: BLE001
        log.exception("run_agent failed")
        await update.message.reply_text(
            "Sorry, something went wrong. Please try again in a moment."
        )
        return

    await update.message.reply_text(result["reply"] or "(no reply)")


# ─────────────────────────────────────────────────────────
# Entrypoint
# ─────────────────────────────────────────────────────────

def main() -> None:
    setup_logging()
    if not settings.telegram_configured():
        raise SystemExit(
            "TELEGRAM_BOT_TOKEN and OWNER_TELEGRAM_ID must be set in .env"
        )

    app = Application.builder().token(settings.telegram_bot_token).build()

    # Register notification sender so tools.notify_* work
    async def _send(chat_id: int, text: str) -> None:
        await app.bot.send_message(chat_id=chat_id, text=text)

    def sync_send(chat_id: int, text: str) -> None:
        # tools.py calls this synchronously; schedule on the bot loop.
        import asyncio
        loop = asyncio.get_event_loop()
        if loop.is_running():
            asyncio.run_coroutine_threadsafe(_send(chat_id, text), loop)
        else:
            loop.run_until_complete(_send(chat_id, text))

    tools.set_telegram_sender(sync_send)

    # Handlers
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("help", cmd_help))
    app.add_handler(CommandHandler("pending", cmd_pending))
    app.add_handler(CommandHandler("approve", cmd_approve))
    app.add_handler(CommandHandler("reject", cmd_reject))
    app.add_handler(CommandHandler("appointments", cmd_appointments))
    app.add_handler(CommandHandler("inventory", cmd_inventory))
    app.add_handler(CommandHandler("lowstock", cmd_lowstock))
    app.add_handler(CommandHandler("revenue", cmd_revenue))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_text))

    log.info("Bot starting (owner_id=%s)", settings.owner_telegram_id)
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()