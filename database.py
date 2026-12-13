import json
import math
from telegram.ext import ContextTypes

from config import ADS_FILE, ADS_PER_PAGE, CONFIG_FILE


def load_config() -> dict:
    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def save_config(cfg: dict) -> None:
    try:
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def get_saved_group_id() -> int | None:
    gid = load_config().get("group_id")
    return int(gid) if gid is not None else None


def set_saved_group_id(chat_id: int) -> None:
    cfg = load_config()
    cfg["group_id"] = int(chat_id)
    save_config(cfg)


def load_ads() -> list[dict]:
    try:
        with open(ADS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            if isinstance(data, list):
                return data
            if isinstance(data, dict) and isinstance(data.get("ads"), list):
                return data["ads"]
            return []
    except Exception:
        return []


def save_ads(ads_list: list[dict]) -> None:
    try:
        with open(ADS_FILE, "w", encoding="utf-8") as f:
            json.dump(ads_list, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


async def is_user_admin(chat_id: int, user_id: int, context: ContextTypes.DEFAULT_TYPE) -> bool:
    if not chat_id or not user_id:
        return False
    try:
        member = await context.bot.get_chat_member(chat_id=chat_id, user_id=user_id)
        return member.status in ("administrator", "creator")
    except Exception:
        return False


def format_ads_page(ads_list: list[dict], page: int, mode: str = "view") -> tuple[str, int, int]:
    total = len(ads_list)
    total_pages = max(1, math.ceil(total / ADS_PER_PAGE))
    page = max(0, min(page, total_pages - 1))

    start = page * ADS_PER_PAGE
    end = start + ADS_PER_PAGE
    chunk = ads_list[start:end]

    header = "🗑 *Select an AD to delete:*\n\n" if mode == "del" else "📢 *View ADs:*\n\n"
    if not chunk:
        return f"{header}No ADs available right now.", page, total_pages

    lines = [header]
    for idx, item in enumerate(chunk, start=start + 1):
        title = item.get("title") or item.get("text") or "Untitled AD"
        short_title = str(title).splitlines()[0][:60]
        lines.append(f"{idx}. {short_title}")

    lines.append(f"\nPage {page + 1} of {total_pages}")
    return "\n".join(lines), page, total_pages


def welcome_text() -> str:
    return (
        "👋 *Welcome to FGSS G11 Web Dev.t Bot!*\n\n"
        "Use the menu buttons below to continue."
    )
