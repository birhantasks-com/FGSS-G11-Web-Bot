import json
import math
import os
from datetime import datetime, timezone, timedelta
from typing import Any

from telegram.ext import ContextTypes

from config import ADS_FILE, ADS_PER_PAGE, CONFIG_FILE

EAT_TZ = timezone(timedelta(hours=3))


def now_timestamp() -> str:
    return datetime.now(EAT_TZ).strftime("%Y-%m-%d %I:%M %p")


def _read_json(path: str, default: Any) -> Any:
    if not os.path.exists(path):
        return default
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError):
        return default


def _write_json(path: str, data: Any) -> None:
    tmp_path = f"{path}.tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp_path, path)


def load_ads() -> list[dict[str, Any]]:
    data = _read_json(ADS_FILE, [])
    if not isinstance(data, list):
        return []
    normalized: list[dict[str, Any]] = []
    for idx, item in enumerate(data, start=1):
        if isinstance(item, dict):
            title = str(item.get("title") or "").strip()
            text = str(item.get("text") or item.get("content") or "").strip()
            if not title:
                title = text.splitlines()[0][:60] if text else f"AD #{idx}"
            normalized.append(
                {
                    "title": title,
                    "text": text,
                    "media_type": item.get("media_type"),
                    "file_id": item.get("file_id"),
                    "file_name": item.get("file_name"),
                    "created_at": item.get("created_at") or "N/A",
                    "updated_at": item.get("updated_at"),
                }
            )
    return normalized


def save_ads(ads: list[dict[str, Any]]) -> None:
    _write_json(ADS_FILE, ads)


def load_config() -> dict[str, Any]:
    data = _read_json(CONFIG_FILE, {})
    return data if isinstance(data, dict) else {}


def save_config(cfg: dict[str, Any]) -> None:
    _write_json(CONFIG_FILE, cfg)


def get_saved_group_id() -> int | None:
    cfg = load_config()
    gid = cfg.get("group_id")
    try:
        return int(gid) if gid is not None else None
    except (TypeError, ValueError):
        return None


def set_saved_group_id(group_id: int) -> None:
    cfg = load_config()
    if cfg.get("group_id") != group_id:
        cfg["group_id"] = group_id
        save_config(cfg)


async def is_user_admin(chat_id: int, user_id: int, context: ContextTypes.DEFAULT_TYPE) -> bool:
    try:
        member = await context.bot.get_chat_member(chat_id=chat_id, user_id=user_id)
        return member.status in ("creator", "administrator")
    except Exception:
        return False


def format_ads_page(ads: list[dict[str, Any]], page: int, mode: str = "view") -> tuple[str, int, int]:
    total = len(ads)
    if total == 0:
        empty_headers = {
            "view": "📢 <b>ADs List</b>\n\nNo ADs available yet.",
            "edit": "🖍 <b>Edit ADs</b>\n\nNo ADs available to edit.",
            "del": "❌ <b>Delete ADs</b>\n\nNo ADs available to delete.",
        }
        return empty_headers.get(mode, empty_headers["view"]), 0, 1

    total_pages = max(1, math.ceil(total / ADS_PER_PAGE))
    page = max(0, min(page, total_pages - 1))
    start = page * ADS_PER_PAGE
    chunk = ads[start : start + ADS_PER_PAGE]

    headers = {
        "view": "📢 <b>ADs List</b> — Select a number below to view:",
        "edit": "🖍 <b>Edit ADs</b> — Select a number below to edit:",
        "del": "❌ <b>Delete ADs</b> — Select a number below to delete:",
    }
    lines = [headers.get(mode, headers["view"]), ""]

    num_emojis = ["1⃣", "2⃣", "3⃣", "4⃣", "5⃣"]
    for i, ad in enumerate(chunk):
        title = _escape_html(ad.get("title") or f"AD #{start + i + 1}")
        ts = _escape_html(ad.get("updated_at") or ad.get("created_at") or "")
        media_tag = f" [{ad['media_type'].upper()}]" if ad.get("media_type") else ""
        date_part = f" <i>({ts})</i>" if ts and ts != "N/A" else ""
        lines.append(f"{num_emojis[i]} <b>{title}</b>{media_tag}{date_part}")

    lines.append(f"\n📄 Page <b>{page + 1}</b> of <b>{total_pages}</b> (Total: {total})")
    return "\n".join(lines), page, total_pages


def _escape_html(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )
