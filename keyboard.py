from telegram import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
)

BTN_VIEW_ADS = "📢 View ADs"
BTN_OPEN_BOT = "🤖 Open Bot"
BTN_OPEN_DA_CONTACT = "📡 Open D.A Contact"
BTN_ABOUT_US = "ℹ️ About Us"
BTN_CONTACT = "☎️ Contact"
BTN_ADD_ADS = "➕ Add ADs"
BTN_DELETE_ADS = "🗑 Delete ADs"
BTN_WEB_LEARNING = "💻 Web Learning"
BTN_RATING = "💫 Rating"
BTN_RULES = "🧾 Rules"


def build_group_reply_keyboard() -> ReplyKeyboardMarkup:
    rows: list[list[KeyboardButton]] = [
        [KeyboardButton(BTN_VIEW_ADS), KeyboardButton(BTN_OPEN_BOT)],
        [KeyboardButton(BTN_OPEN_DA_CONTACT), KeyboardButton(BTN_ABOUT_US)],
        [KeyboardButton(BTN_CONTACT), KeyboardButton(BTN_RATING)],
        [KeyboardButton(BTN_RULES)],
    ]
    return ReplyKeyboardMarkup(
        rows,
        resize_keyboard=True,
        is_persistent=True,
    )


def build_dm_reply_keyboard(is_admin: bool = False) -> ReplyKeyboardMarkup:
    rows: list[list[KeyboardButton]] = [
        [KeyboardButton(BTN_WEB_LEARNING), KeyboardButton(BTN_VIEW_ADS), KeyboardButton(BTN_RULES)],
        [KeyboardButton(BTN_OPEN_DA_CONTACT), KeyboardButton(BTN_ABOUT_US)],
        [KeyboardButton(BTN_CONTACT), KeyboardButton(BTN_RATING)],
    ]
    if is_admin:
        rows.append([KeyboardButton(BTN_ADD_ADS), KeyboardButton(BTN_DELETE_ADS)])

    return ReplyKeyboardMarkup(
        rows,
        resize_keyboard=True,
        is_persistent=True,
    )


def build_ads_page_keyboard(total_ads: int, page: int, total_pages: int) -> InlineKeyboardMarkup:
    keyboard: list[list[InlineKeyboardButton]] = []

    for i in range(total_ads):
        keyboard.append(
            [InlineKeyboardButton(f"📢 View AD #{i + 1}", callback_data=f"ad_view:{i}:{page}")]
        )

    nav_row: list[InlineKeyboardButton] = []
    if page > 0:
        nav_row.append(InlineKeyboardButton("⬅️ Prev", callback_data=f"ads_page:{page - 1}"))
    if page < total_pages - 1:
        nav_row.append(InlineKeyboardButton("Next ➡️", callback_data=f"ads_page:{page + 1}"))
    if nav_row:
        keyboard.append(nav_row)

    keyboard.append([InlineKeyboardButton("❌ Close", callback_data="close_view")])
    return InlineKeyboardMarkup(keyboard)


def build_del_page_keyboard(total_ads: int, page: int, total_pages: int) -> InlineKeyboardMarkup:
    keyboard: list[list[InlineKeyboardButton]] = []

    for i in range(total_ads):
        keyboard.append(
            [InlineKeyboardButton(f"🗑 Delete #{i + 1}", callback_data=f"ad_del:{i}:{page}")]
        )

    nav_row: list[InlineKeyboardButton] = []
    if page > 0:
        nav_row.append(InlineKeyboardButton("⬅️ Prev", callback_data=f"del_page:{page - 1}"))
    if page < total_pages - 1:
        nav_row.append(InlineKeyboardButton("Next ➡️", callback_data=f"del_page:{page + 1}"))
    if nav_row:
        keyboard.append(nav_row)

    keyboard.append([InlineKeyboardButton("❌ Close", callback_data="close_view")])
    return InlineKeyboardMarkup(keyboard)


def build_ad_detail_keyboard(page: int) -> InlineKeyboardMarkup:
    keyboard = [
        [InlineKeyboardButton("⬅️ Back to List", callback_data=f"ads_page:{page}")],
        [InlineKeyboardButton("❌ Close", callback_data="close_view")],
    ]
    return InlineKeyboardMarkup(keyboard)


def build_link_view_keyboard(button_text: str, url: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton(button_text, url=url)],
            [InlineKeyboardButton("❌ Close", callback_data="close_view")],
        ]
    )


def build_close_view_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[InlineKeyboardButton("❌ Close", callback_data="close_view")]])
