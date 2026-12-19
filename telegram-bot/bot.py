"""FF Nexus Telegram Bot with inline navigation, RBAC, rate limiting, and all 12 commands."""

from __future__ import annotations

import logging
import os
import re
import time
from collections import defaultdict, deque
from typing import Deque, Dict, Set

from dotenv import load_dotenv
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
)

from client import NexusApiClient

load_dotenv()
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("ff_nexus_bot")

UID_RE = re.compile(r"^\d{6,16}$")
DEFAULT_REGIONS = ["SG", "IND", "BD", "PK", "ID", "TH", "VN", "BR", "NA", "EU", "ME"]


class UserRateLimiter:
    """Sliding-window per-Telegram-user request throttle."""

    def __init__(self, max_requests: int = 20, window_sec: int = 60) -> None:
        self.max_requests = max_requests
        self.window_sec = window_sec
        self._hits: Dict[int, Deque[float]] = defaultdict(deque)

    def allow(self, user_id: int) -> bool:
        now = time.monotonic()
        q = self._hits[user_id]
        while q and q[0] < now - self.window_sec:
            q.popleft()
        if len(q) >= self.max_requests:
            return False
        q.append(now)
        return True


def parse_admin_ids(raw: str) -> Set[int]:
    ids: Set[int] = set()
    for part in (raw or "").split(","):
        p = part.strip()
        if p.isdigit():
            ids.add(int(p))
    return ids


def validate_player_uid(uid: str) -> bool:
    return bool(UID_RE.match((uid or "").strip()))


api_client = NexusApiClient()
rate_limiter = UserRateLimiter()
user_region_prefs: Dict[int, str] = {}


def main_menu_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("Overview Stats", callback_data="menu:stats"),
                InlineKeyboardButton("Servers", callback_data="menu:servers"),
            ],
            [
                InlineKeyboardButton("Guild Glory", callback_data="menu:glory"),
                InlineKeyboardButton("Squads", callback_data="menu:squad"),
            ],
            [
                InlineKeyboardButton("Select Region", callback_data="menu:region_picker"),
                InlineKeyboardButton("System Status", callback_data="menu:status"),
            ],
        ]
    )


def region_keyboard() -> InlineKeyboardMarkup:
    rows = []
    chunk = []
    for code in DEFAULT_REGIONS:
        chunk.append(InlineKeyboardButton(code, callback_data=f"setreg:{code}"))
        if len(chunk) == 4:
            rows.append(chunk)
            chunk = []
    if chunk:
        rows.append(chunk)
    return InlineKeyboardMarkup(rows)


async def _guard_request(update: Update) -> bool:
    uid = update.effective_user.id if update.effective_user else 0
    if not rate_limiter.allow(uid):
        if update.effective_message:
            await update.effective_message.reply_text("Rate limit reached. Please wait a minute.")
        return False
    return True


def _is_admin(user_id: int) -> bool:
    admins = parse_admin_ids(os.getenv("TELEGRAM_ADMIN_IDS", ""))
    return user_id in admins


async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not await _guard_request(update):
        return
    uid = update.effective_user.id if update.effective_user else 0
    region = user_region_prefs.get(uid, "SG")
    await update.effective_message.reply_text(
        f"Welcome to *FF Nexus* Control Bot.\nSelected Region: `{region}`\nUse `/help` for commands.",
        parse_mode="Markdown",
        reply_markup=main_menu_keyboard(),
    )


async def cmd_help(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not await _guard_request(update):
        return
    text = (
        "*FF Nexus Commands*\n"
        "/start — Main menu\n"
        "/help — Command list\n"
        "/player `<uid>` `[region]` — Player lookup & EXP progress\n"
        "/likes `<uid>` `[region]` — Profile likes analytics\n"
        "/guild — Guild roster & details\n"
        "/glory — Guild Glory & Activity summary\n"
        "/squad — 4-player squad status\n"
        "/servers — Regional servers & isolation notes\n"
        "/stats — Platform overview counts\n"
        "/simulation — Recent match simulation reports\n"
        "/status — Backend & DB health\n"
        "/admin `<sim_start|logs>` — Admin controls"
    )
    await update.effective_message.reply_text(text, parse_mode="Markdown")


async def cmd_player(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not await _guard_request(update):
        return
    if not context.args or not validate_player_uid(context.args[0]):
        await update.effective_message.reply_text("Usage: /player <6-16 digit UID> [REGION]")
        return
    uid = context.args[0].strip()
    user_id = update.effective_user.id if update.effective_user else 0
    region = (context.args[1] if len(context.args) > 1 else user_region_prefs.get(user_id, "SG")).upper()
    try:
        data = await api_client.lookup_player(uid, region)
        if not data.get("found"):
            await update.effective_message.reply_text(
                f"Player {uid} ({region}) unavailable: {data.get('message', 'Not found')}"
            )
            return
        prog = data["progress"]
        msg = (
            f"*{data['nickname']}* (`{data['uid']}` · {data['region']})\n"
            f"Source: `{data['data_source']}`\n"
            f"Level: *{data['level']}* ({prog['progress_pct']}% to Lvl {prog['next_level']})\n"
            f"EXP: `{data['exp']:,}` | Remaining: `{prog['remaining_exp']:,}`\n"
            f"Likes: `{data['current_likes']:,}` (Delta: `{data['likes_delta']:+d}`)"
        )
        await update.effective_message.reply_text(msg, parse_mode="Markdown")
    except Exception as exc:
        await update.effective_message.reply_text(f"Error looking up player: {exc}")


async def cmd_likes(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not await _guard_request(update):
        return
    if not context.args or not validate_player_uid(context.args[0]):
        await update.effective_message.reply_text("Usage: /likes <6-16 digit UID> [REGION]")
        return
    uid = context.args[0].strip()
    user_id = update.effective_user.id if update.effective_user else 0
    region = (context.args[1] if len(context.args) > 1 else user_region_prefs.get(user_id, "SG")).upper()
    try:
        data = await api_client.get_likes(uid, region)
        if not data.get("found"):
            await update.effective_message.reply_text(f"No likes history recorded for {uid} ({region}).")
            return
        msg = (
            f"*Likes Analytics: {data.get('nickname', uid)}*\n"
            f"Current: `{data['current_likes']:,}` | Previous: `{data['previous_likes']:,}`\n"
            f"Total Growth: `+{data['growth_total']:,}` | Source: `{data['data_source']}`"
        )
        await update.effective_message.reply_text(msg, parse_mode="Markdown")
    except Exception as exc:
        await update.effective_message.reply_text(f"Error fetching likes: {exc}")


async def _format_guilds_text(glory_focus: bool = False) -> str:
    data = await api_client.list_guilds()
    guilds = data.get("guilds", [])
    if not guilds:
        return "No guilds tracked yet."
    lines = ["*Guild Glory & Activity Summary*" if glory_focus else "*Tracked Guilds*"]
    for g in guilds[:5]:
        lines.append(
            f"• *{g['name']}* (`{g['guild_uid']}` · {g['region']}) — Lvl {g['level']} | "
            f"Activity: `{g['activity_points']:,}` | Glory: `{g['glory_points']:,}` "
            f"(Daily `{g['daily_glory_earned']}/{g['daily_glory_cap']}`) | "
            f"Wars: `{g['guild_wars_points']:,}` | DogTags: `{g['dog_tags_total']:,}`"
        )
    return "\n".join(lines)


async def cmd_guild(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not await _guard_request(update):
        return
    try:
        await update.effective_message.reply_text(await _format_guilds_text(False), parse_mode="Markdown")
    except Exception as exc:
        await update.effective_message.reply_text(f"Error loading guilds: {exc}")


async def cmd_glory(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not await _guard_request(update):
        return
    try:
        await update.effective_message.reply_text(await _format_guilds_text(True), parse_mode="Markdown")
    except Exception as exc:
        await update.effective_message.reply_text(f"Error loading glory stats: {exc}")


async def cmd_squad(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not await _guard_request(update):
        return
    try:
        data = await api_client.list_squads()
        squads = data.get("squads", [])
        if not squads:
            await update.effective_message.reply_text("No 4-player squads configured.")
            return
        lines = ["*4-Player Guild Squads*"]
        for sq in squads[:5]:
            slots = ", ".join(f"{m['role']}:{m['nickname']}" for m in sq["members"])
            lines.append(f"• #{sq['id']} *{sq['name']}* [{sq['status']}] ({sq['region']}): {slots}")
        await update.effective_message.reply_text("\n".join(lines), parse_mode="Markdown")
    except Exception as exc:
        await update.effective_message.reply_text(f"Error loading squads: {exc}")


async def cmd_servers(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not await _guard_request(update):
        return
    try:
        data = await api_client.get_regions()
        lines = ["*Free Fire Regional Servers* (No public official REST API)"]
        for r in data.get("regions", [])[:16]:
            lines.append(f"• `{r['code']}` ({r['name']}) — {r['cluster']} [{r['status']}]")
        await update.effective_message.reply_text("\n".join(lines), parse_mode="Markdown")
    except Exception as exc:
        await update.effective_message.reply_text(f"Error loading servers: {exc}")


async def cmd_stats(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not await _guard_request(update):
        return
    try:
        data = await api_client.get_overview()
        c = data["counts"]
        a = data["aggregates"]
        msg = (
            "*FF Nexus Platform Stats*\n"
            f"Regions: `{c['regions']}` | Players: `{c['players']}` | Guilds: `{c['guilds']}`\n"
            f"Managed Accounts: `{c['managed_accounts']}` | Virtual Guests: `{c['virtual_guest_pool']}`\n"
            f"Match Sims: `{c['match_simulations']}` | Like Sims: `{c['like_simulations']}`\n"
            f"Total Glory: `{a['total_guild_glory']:,}` | EXP Simulated: `{a['total_simulated_exp_awarded']:,}`"
        )
        await update.effective_message.reply_text(msg, parse_mode="Markdown")
    except Exception as exc:
        await update.effective_message.reply_text(f"Error loading stats: {exc}")


async def cmd_simulation(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not await _guard_request(update):
        return
    try:
        data = await api_client.list_simulations()
        runs = data.get("runs", [])
        if not runs:
            await update.effective_message.reply_text("No simulation runs recorded yet.")
            return
        lines = ["*Recent Squad Match Simulations*"]
        for r in runs[:5]:
            lines.append(
                f"• Sim #{r['id']} (Squad {r['squad_id']}): `{r['state']}` | "
                f"+{r['exp_awarded']} EXP | +{r['glory_awarded']} Glory"
            )
        await update.effective_message.reply_text("\n".join(lines), parse_mode="Markdown")
    except Exception as exc:
        await update.effective_message.reply_text(f"Error loading simulation runs: {exc}")


async def cmd_status(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not await _guard_request(update):
        return
    try:
        data = await api_client.get_system_health()
        m = data["metrics"]
        msg = (
            f"*System Health*: `{data['status'].upper()}`\n"
            f"DB OK: `{data['database_ok']}` ({data['database_latency_ms']} ms) | Cache: `{data['cache_mode']}`\n"
            f"Active Workers: `{data['active_workers']}` | RSS: `{m['process_rss_mb']} MB`"
        )
        await update.effective_message.reply_text(msg, parse_mode="Markdown")
    except Exception as exc:
        await update.effective_message.reply_text(f"Error checking system status: {exc}")


async def cmd_admin(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not await _guard_request(update):
        return
    uid = update.effective_user.id if update.effective_user else 0
    if not _is_admin(uid):
        await update.effective_message.reply_text("Access denied: Telegram user ID is not in TELEGRAM_ADMIN_IDS.")
        return
    sub = context.args[0].lower() if context.args else "help"
    try:
        if sub == "logs":
            logs = (await api_client.get_activity_logs(5)).get("logs", [])
            text = "\n".join(f"• [{l['category']}] {l['message']}" for l in logs) or "No logs."
            await update.effective_message.reply_text(text)
        elif sub == "sim_start":
            squad_id = int(context.args[1]) if len(context.args) > 1 else 1
            res = await api_client.start_simulation(squad_id=squad_id, cycles=1)
            await update.effective_message.reply_text(f"Simulation started: task `{res.get('task_id')}`", parse_mode="Markdown")
        else:
            await update.effective_message.reply_text("Admin usage: /admin logs | /admin sim_start [squad_id]")
    except Exception as exc:
        await update.effective_message.reply_text(f"Admin command failed: {exc}")


async def on_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    if query is None:
        return
    await query.answer()
    data = query.data or ""
    uid = update.effective_user.id if update.effective_user else 0
    if data == "menu:region_picker":
        await query.edit_message_text("Choose your default Free Fire region:", reply_markup=region_keyboard())
    elif data.startswith("setreg:"):
        code = data.split(":", 1)[1]
        user_region_prefs[uid] = code
        await query.edit_message_text(f"Default region set to `{code}`.", parse_mode="Markdown", reply_markup=main_menu_keyboard())
    elif data == "menu:stats":
        ov = await api_client.get_overview()
        await query.edit_message_text(f"Players: {ov['counts']['players']} | Guilds: {ov['counts']['guilds']} | Glory: {ov['aggregates']['total_guild_glory']}", reply_markup=main_menu_keyboard())
    elif data == "menu:servers":
        regs = await api_client.get_regions()
        await query.edit_message_text(f"Tracked Regions: {len(regs.get('regions', []))}", reply_markup=main_menu_keyboard())
    elif data == "menu:glory":
        await query.edit_message_text(await _format_guilds_text(True), parse_mode="Markdown", reply_markup=main_menu_keyboard())
    elif data == "menu:squad":
        sq = await api_client.list_squads()
        await query.edit_message_text(f"Active Squads: {len(sq.get('squads', []))}", reply_markup=main_menu_keyboard())
    elif data == "menu:status":
        h = await api_client.get_system_health()
        await query.edit_message_text(f"System: {h['status']} | Workers: {h['active_workers']}", reply_markup=main_menu_keyboard())


def build_application(token: str) -> Application:
    app = Application.builder().token(token).build()
    handlers = [
        ("start", cmd_start),
        ("help", cmd_help),
        ("player", cmd_player),
        ("likes", cmd_likes),
        ("guild", cmd_guild),
        ("glory", cmd_glory),
        ("squad", cmd_squad),
        ("servers", cmd_servers),
        ("stats", cmd_stats),
        ("simulation", cmd_simulation),
        ("status", cmd_status),
        ("admin", cmd_admin),
    ]
    for name, fn in handlers:
        app.add_handler(CommandHandler(name, fn))
    app.add_handler(CallbackQueryHandler(on_callback))
    return app


def main() -> None:
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    if not token:
        raise RuntimeError("TELEGRAM_BOT_TOKEN is not set. Configure it in .env before running the bot.")
    app = build_application(token)
    logger.info("Starting FF Nexus Telegram Bot...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
