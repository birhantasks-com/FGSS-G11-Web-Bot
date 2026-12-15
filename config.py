import os

BOT_TOKEN: str = os.environ.get("BOT_TOKEN", "").strip()
BOT_USERNAME: str = os.environ.get("BOT_USERNAME", "FGSS_WebBot").lstrip("@").strip()

GRIEVANCE_URL: str = os.environ.get("GRIEVANCE_URL", "https://t.me/DAGrievance?direct").strip()
DA_GROUP_URL: str = os.environ.get("DA_GROUP_URL", "https://t.me/DA_TopicGroup").strip()
CONTACT_URL: str = os.environ.get("CONTACT_URL", "").strip()
WEB_LEARNING_URL: str = os.environ.get("WEB_LEARNING_URL", "").strip()
RATING_URL: str = os.environ.get("RATING_URL", "").strip()

ADS_PER_PAGE: int = 5
ADS_FILE: str = os.environ.get("ADS_FILE", "ads_data.json").strip()
CONFIG_FILE: str = os.environ.get("CONFIG_FILE", "bot_config.json").strip()

LAST_VIEW_MESSAGE: dict[int, int] = {}
LAST_MENU_MESSAGE: dict[int, int] = {}
