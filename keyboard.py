from telegram import InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup

# Shared / URL Buttons
BTN_OPEN_BOT = "🤖 Open Bot"
BTN_DA_CONTACT = "📡 D.A Contact"
BTN_DA_GROUP = "👥 D.A Group"

# DM Menu Buttons
BTN_VIEW_ADS = "📢 View ADs"
BTN_RULES = "🗞 Rules"
BTN_WEB_LEARNING = "💻 Web Learning"
BTN_RATING = "💫 Rating"
BTN_CONTACT = "☎️ Contact"
BTN_ABOUT_US = "ℹ️ About Us"

# DM Admin / Owner Buttons
BTN_ADD_ADS = "➕ Add ADs"
BTN_EDIT_ADS = "🖍 Edit ADs"
BTN_DELETE_ADS = "❌ Delete ADs"

NUM_BUTTONS = ["1⃣", "2⃣", "3⃣", "4⃣", "5⃣"]


def build_group_inline_keyboard(bot_username: str, grievance_url: str, da_group_url: str) -> InlineKeyboardMarkup:
    clean_user = (bot_username or "FGSS_WebBot").lstrip("@").strip() or "FGSS_WebBot"
    bot_url = f"https://t.me/{clean_user}"
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(BTN_OPEN_BOT, url=bot_url),
                InlineKeyboardButton(BTN_DA_CONTACT, url=grievance_url),
            ],
            [
                InlineKeyboardButton(BTN_DA_GROUP, url=da_group_url),
            ],
        ]
    )


def build_dm_main_keyboard(is_admin: bool) -> ReplyKeyboardMarkup:
    rows = [
        [BTN_VIEW_ADS, BTN_DA_CONTACT],
        [BTN_RULES, BTN_WEB_LEARNING],
        [BTN_DA_GROUP, BTN_RATING],
        [BTN_CONTACT, BTN_ABOUT_US],
    ]
    if is_admin:
        rows.append([BTN_ADD_ADS, BTN_EDIT_ADS])
        rows.append([BTN_DELETE_ADS])
    return ReplyKeyboardMarkup(rows, resize_keyboard=True)


def build_link_view_keyboard(label: str, url: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton(label, url=url)],
            [InlineKeyboardButton("❌ Cancel", callback_data="close_view")],
        ]
    )


def build_close_view_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [[InlineKeyboardButton("❌ Cancel", callback_data="close_view")]]
    )


def build_ads_page_keyboard(
    chunk_len: int,
    page: int,
    total_pages: int,
    action_prefix: str = "ad_view",
    page_prefix: str = "ads_page",
    show_back_on_first: bool = True,
) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []

    if chunk_len > 0:
        num_row = [
            InlineKeyboardButton(NUM_BUTTONS[i], callback_data=f"{action_prefix}:{i}:{page}")
            for i in range(min(chunk_len, 5))
        ]
        rows.append(num_row)

    nav_row: list[InlineKeyboardButton] = []
    if page > 0:
        nav_row.append(InlineKeyboardButton("⬅️ Back", callback_data=f"{page_prefix}:{page - 1}"))
    elif show_back_on_first:
        nav_row.append(InlineKeyboardButton("⬅️ Back", callback_data="close_view"))

    if page + 1 < total_pages:
        nav_row.append(InlineKeyboardButton("➡️ Next", callback_data=f"{page_prefix}:{page + 1}"))

    if nav_row:
        rows.append(nav_row)

    rows.append([InlineKeyboardButton("❌ Cancel", callback_data="close_view")])
    return InlineKeyboardMarkup(rows)


def build_ad_detail_keyboard(page: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("⬅️ Back", callback_data=f"ads_page:{page}")],
            [InlineKeyboardButton("❌ Cancel", callback_data="close_view")],
        ]
    )


def build_edit_choice_keyboard(actual_idx: int, page: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("📝 Edit Title", callback_data=f"edit_field:title:{actual_idx}:{page}"),
                InlineKeyboardButton("📄 Edit Content", callback_data=f"edit_field:content:{actual_idx}:{page}"),
            ],
            [InlineKeyboardButton("⬅️ Back", callback_data=f"edit_page:{page}")],
            [InlineKeyboardButton("❌ Cancel", callback_data="close_view")],
        ]
    )
