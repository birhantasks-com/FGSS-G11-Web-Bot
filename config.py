import os

try:
    from bot_token import BOT_TOKEN as FILE_TOKEN
except Exception:
    FILE_TOKEN = ""

TOKEN = FILE_TOKEN or os.environ.get("BOT_TOKEN", "")
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ADS_FILE = os.path.join(BASE_DIR, "ads_data.json")
CONFIG_FILE = os.path.join(BASE_DIR, "group_config.json")

GRIEVANCE_URL = "https://t.me/DAGrievance?direct"
BOT_USERNAME = os.environ.get("BOT_USERNAME", "FGSS_G11_Web_Bot")
WEB_LEARNING_URL = os.environ.get("WEB_LEARNING_URL", "https://example.com")
CONTACT_URL = os.environ.get("CONTACT_URL", GRIEVANCE_URL)
RATING_URL = os.environ.get("RATING_URL", GRIEVANCE_URL)

ADS_PER_PAGE = 5
AUTO_DELETE_SECONDS = 60

LAST_MENU_MESSAGE: dict[int, int] = {}
LAST_VIEW_MESSAGE: dict[int, int] = {}
DELETE_TASKS: dict[tuple[int, int], object] = {}
