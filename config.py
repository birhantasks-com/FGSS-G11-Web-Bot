import asyncio
import os

BOT_TOKEN: str = os.environ.get("BOT_TOKEN", "").strip()
BOT_USERNAME: str = os.environ.get("BOT_USERNAME", "FGSS_WebBot").lstrip("@").strip()

GRIEVANCE_URL: str = os.environ.get("GRIEVANCE_URL", "https://t.me/DAGrievance?direct").strip()
CONTACT_URL: str = os.environ.get("CONTACT_URL", "Cooming Soon!").strip()
WEB_LEARNING_URL: str = os.environ.get("Coming Soon!", "").strip()
RATING_URL: str = os.environ.get("RATING_URL", "Coming Soon!").strip()

AUTO_DELETE_SECONDS: int = int(os.environ.get("AUTO_DELETE_SECONDS", "60"))
ADS_PER_PAGE: int = 5

ADS_FILE: str = os.environ.get("ADS_FILE", "ads_data.json").strip()
CONFIG_FILE: str = os.environ.get("CONFIG_FILE", "bot_config.json").strip()
META_FILE: str = os.environ.get("META_FILE", "bot_meta.json").strip()

LAST_VIEW_MESSAGE: dict[int, int] = {}
LAST_MENU_MESSAGE: dict[int, int] = {}
DELETE_TASKS: dict[tuple[int, int], asyncio.Task] = {}
