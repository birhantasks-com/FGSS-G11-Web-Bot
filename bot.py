import os
import json
import asyncio
from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
)
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

try:
    from bot_token import BOT_TOKEN as FILE_TOKEN
except Exception:
    FILE_TOKEN = ""

TOKEN = FILE_TOKEN or os.environ.get("BOT_TOKEN", "")
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ADS_FILE = os.path.join(BASE_DIR, "ads_data.json")
CONFIG_FILE = os.path.join(BASE_DIR, "group_config.json")
GRIEVANCE_URL = "https://t.me/DAGrievance?direct"

ADS_PER_PAGE = 5
AUTO_DELETE_SECONDS = 60

LAST_MENU_MESSAGE = {}     # chat_id -> main menu message_id
LAST_VIEW_MESSAGE = {}     # chat_id -> latest interactive/detail message_id
DELETE_TASKS = {}          # (chat_id, message_id) -> asyncio.Task


def load_config() -> dict:
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data if isinstance(data, dict) else {}
        except Exception as e:
            print(f"LOAD CONFIG ERROR -> {e}")
            return {}
    return {}


def save_config(cfg: dict):
    try:
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"SAVE CONFIG ERROR -> {e}")


def get_saved_group_id():
    return load_config().get("last_group_id")


def set_saved_group_id(chat_id: int):
    cfg = load_config()
    if cfg.get("last_group_id") != chat_id:
        cfg["last_group_id"] = chat_id
        save_config(cfg)


def load_ads():
    if os.path.exists(ADS_FILE):
        try:
            with open(ADS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            if not isinstance(data, list):
                return []
            normalized = []
            for idx, item in enumerate(data, 1):
                if isinstance(item, dict):
                    title = str(item.get("title", f"Announcement {idx}")).strip()
                    message = str(item.get("message", "")).strip()
                    normalized.append({"title": title, "message": message})
                elif isinstance(item, str):
                    normalized.append({"title": f"Announcement {idx}", "message": item.strip()})
            return normalized
        except Exception as e:
            print(f"LOAD ADS ERROR -> {e}")
            return []
    return []


def save_ads(ads_list):
    with open(ADS_FILE, "w", encoding="utf-8") as f:
        json.dump(ads_list, f, ensure_ascii=False, indent=2)
    print(f"SAVED ADS -> total={len(ads_list)}")


async def is_user_admin(chat_id, user_id: int, context: ContextTypes.DEFAULT_TYPE) -> bool:
    if not chat_id or not user_id:
        return False
    if user_id == 1087968824:
        return True
    try:
        member = await context.bot.get_chat_member(chat_id, user_id)
        return member.status in ("administrator", "creator")
    except Exception as e:
        print(f"ADMIN CHECK ERROR -> {e}")
        return False


def cancel_scheduled_delete(chat_id: int, message_id: int):
    key = (chat_id, message_id)
    task = DELETE_TASKS.pop(key, None)
    if task and not task.done():
        task.cancel()


async def delete_msg_now(context: ContextTypes.DEFAULT_TYPE, chat_id: int, message_id: int):
    cancel_scheduled_delete(chat_id, message_id)
    try:
        await context.bot.delete_message(chat_id=chat_id, message_id=message_id)
    except Exception:
        pass
    if LAST_VIEW_MESSAGE.get(chat_id) == message_id:
        LAST_VIEW_MESSAGE.pop(chat_id, None)
    if LAST_MENU_MESSAGE.get(chat_id) == message_id:
        LAST_MENU_MESSAGE.pop(chat_id, None)


async def clear_previous_messages(context: ContextTypes.DEFAULT_TYPE, chat_id: int, extra_msg_id: int | None = None):
    prev_view_id = LAST_VIEW_MESSAGE.pop(chat_id, None)
    if prev_view_id:
        await delete_msg_now(context, chat_id, prev_view_id)

    prev_menu_id = LAST_MENU_MESSAGE.pop(chat_id, None)
    if prev_menu_id and prev_menu_id != prev_view_id:
        await delete_msg_now(context, chat_id, prev_menu_id)

    if extra_msg_id and extra_msg_id not in (prev_view_id, prev_menu_id):
        await delete_msg_now(context, chat_id, extra_msg_id)


async def _auto_delete_worker(context: ContextTypes.DEFAULT_TYPE, chat_id: int, message_id: int, delay: int, return_menu: bool = True):
    completed = False
    try:
        await asyncio.sleep(delay)
        try:
            await context.bot.delete_message(chat_id=chat_id, message_id=message_id)
        except Exception:
            pass
        completed = True
    except asyncio.CancelledError:
        pass
    finally:
        DELETE_TASKS.pop((chat_id, message_id), None)
        was_active_view = (LAST_VIEW_MESSAGE.get(chat_id) == message_id)
        if was_active_view:
            LAST_VIEW_MESSAGE.pop(chat_id, None)
        if completed and return_menu and was_active_view:
            try:
                chat_obj = await context.bot.get_chat(chat_id)
                is_grp = chat_obj.type in ("group", "supergroup")
                if is_grp:
                    await place_group_menu_at_bottom(chat_id, context, full_welcome=False)
                else:
                    await send_main_menu(chat_id, 0, is_group=False, context=context, full_welcome=False)
            except Exception:
                pass


def schedule_auto_delete(context: ContextTypes.DEFAULT_TYPE, chat_id: int, message_id: int, delay: int = AUTO_DELETE_SECONDS, return_menu: bool = True):
    cancel_scheduled_delete(chat_id, message_id)
    task = asyncio.create_task(_auto_delete_worker(context, chat_id, message_id, delay, return_menu=return_menu))
    DELETE_TASKS[(chat_id, message_id)] = task


def build_group_menu_keyboard() -> InlineKeyboardMarkup:
    keyboard = [
        [InlineKeyboardButton("📢 ADs (Notifications)", callback_data="ads_page:0")],
        [InlineKeyboardButton("📝 Open Grievance", url=GRIEVANCE_URL)],
        [
            InlineKeyboardButton("ℹ️ About Us", callback_data="about"),
            InlineKeyboardButton("📜 Rules", callback_data="rules"),
        ],
        [InlineKeyboardButton("☎️ Contact", callback_data="contact")],
    ]
    return InlineKeyboardMarkup(keyboard)


def build_admin_dm_keyboard() -> InlineKeyboardMarkup:
    keyboard = [
        [
            InlineKeyboardButton("➕ Add AD", callback_data="dm_add_ad"),
            InlineKeyboardButton("🗑️ Delete AD", callback_data="del_page:0"),
        ],
        [InlineKeyboardButton("📢 View Current ADs", callback_data="ads_page:0")],
        [InlineKeyboardButton("📝 Open Grievance", url=GRIEVANCE_URL)],
    ]
    return InlineKeyboardMarkup(keyboard)


def build_ads_page_keyboard(total_ads: int, page: int, total_pages: int) -> InlineKeyboardMarkup:
    start_idx = page * ADS_PER_PAGE
    end_idx = min(start_idx + ADS_PER_PAGE, total_ads)

    rows = []
    num_row = []
    for idx in range(start_idx + 1, end_idx + 1):
        num_row.append(InlineKeyboardButton(f"{idx}", callback_data=f"view_ad:{idx - 1}:{page}"))
        if len(num_row) == 5:
            rows.append(num_row)
            num_row = []
    if num_row:
        rows.append(num_row)

    if total_pages > 1:
        page_nav = []
        if page > 0:
            page_nav.append(InlineKeyboardButton("◀️ Prev", callback_data=f"ads_page:{page - 1}"))
        if page < total_pages - 1:
            page_nav.append(InlineKeyboardButton("Next ➡️", callback_data=f"ads_page:{page + 1}"))
        if page_nav:
            rows.append(page_nav)

    rows.append([InlineKeyboardButton("⬅️ Back", callback_data="main_menu")])
    return InlineKeyboardMarkup(rows)


def build_del_page_keyboard(total_ads: int, page: int, total_pages: int) -> InlineKeyboardMarkup:
    start_idx = page * ADS_PER_PAGE
    end_idx = min(start_idx + ADS_PER_PAGE, total_ads)

    rows = []
    num_row = []
    for idx in range(start_idx + 1, end_idx + 1):
        num_row.append(InlineKeyboardButton(f"🗑️ {idx}", callback_data=f"del_ask:{idx - 1}:{page}"))
        if len(num_row) == 5:
            rows.append(num_row)
            num_row = []
    if num_row:
        rows.append(num_row)

    if total_pages > 1:
        page_nav = []
        if page > 0:
            page_nav.append(InlineKeyboardButton("◀️ Prev", callback_data=f"del_page:{page - 1}"))
        if page < total_pages - 1:
            page_nav.append(InlineKeyboardButton("Next ➡️", callback_data=f"del_page:{page + 1}"))
        if page_nav:
            rows.append(page_nav)

    rows.append([InlineKeyboardButton("⬅️ Back", callback_data="main_menu")])
    return InlineKeyboardMarkup(rows)


def build_ad_detail_keyboard(page: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("⬅️ Back to ADs List", callback_data=f"ads_page:{page}")]
    ])


def build_back_to_menu_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("⬅️ Back", callback_data="main_menu")]
    ])


def format_ads_page(ads_list: list, page: int, mode: str = "view") -> tuple[str, int, int]:
    total_ads = len(ads_list)
    total_pages = max(1, (total_ads + ADS_PER_PAGE - 1) // ADS_PER_PAGE)
    page = max(0, min(page, total_pages - 1))

    start_idx = page * ADS_PER_PAGE
    end_idx = min(start_idx + ADS_PER_PAGE, total_ads)

    if mode == "delete":
        header = "🗑️ DELETE ANNOUNCEMENT"
        footer = "\n👇 Tap the number of the AD you want to delete:"
    else:
        header = "📢 ANNOUNCEMENTS & NOTIFICATIONS"
        footer = "\n👇 Tap a number button below to read:"

    if total_pages > 1:
        text = f"{header} (Page {page + 1}/{total_pages})\n\n"
    else:
        text = f"{header}\n\n"

    for i in range(start_idx, end_idx):
        text += f"{i + 1}. {ads_list[i]['title']}\n"
    text += footer
    return text, page, total_pages


def welcome_text() -> str:
    return (
        "👋 Welcome to FGSS G11 Web Dev.t!\n\n"
        "Your learning community for Web Development, "
        "creativity, collaboration, and digital innovation.\n\n"
        "Explore our group services using the buttons below.\n\n"
        "💻 Learn • Share • Collaborate • Innovate"
    )


async def place_group_menu_at_bottom(chat_id: int, context: ContextTypes.DEFAULT_TYPE, full_welcome: bool = True):
    old_id = LAST_MENU_MESSAGE.get(chat_id)
    if old_id:
        await delete_msg_now(context, chat_id, old_id)

    text = welcome_text() if full_welcome else "👇 FGSS G11 Web Dev.t"
    msg = await context.bot.send_message(
        chat_id=chat_id,
        text=text,
        reply_markup=build_group_menu_keyboard(),
    )
    LAST_MENU_MESSAGE[chat_id] = msg.message_id


async def send_main_menu(chat_id: int, user_id: int, is_group: bool, context: ContextTypes.DEFAULT_TYPE, full_welcome: bool = False):
    await clear_previous_messages(context, chat_id)
    if is_group:
        await place_group_menu_at_bottom(chat_id, context, full_welcome=full_welcome)
    else:
        saved_group = get_saved_group_id()
        is_admin = await is_user_admin(saved_group, user_id, context) if saved_group and user_id else False
        if is_admin:
            msg = await context.bot.send_message(
                chat_id=chat_id,
                text="👑 Admin / Owner Panel\n\nManage group announcements using the buttons below or commands:\n• /addad — Add new AD\n• /delad — Delete existing AD",
                reply_markup=build_admin_dm_keyboard(),
            )
            LAST_MENU_MESSAGE[chat_id] = msg.message_id
        else:
            msg = await context.bot.send_message(
                chat_id=chat_id,
                text=welcome_text(),
                reply_markup=build_group_menu_keyboard(),
            )
            LAST_MENU_MESSAGE[chat_id] = msg.message_id


async def send_single_view(
    chat_id: int,
    text: str,
    context: ContextTypes.DEFAULT_TYPE,
    is_group: bool,
    src_msg_id: int | None = None,
    reply_markup: InlineKeyboardMarkup | None = None,
    delay: int = AUTO_DELETE_SECONDS,
):
    await clear_previous_messages(context, chat_id, extra_msg_id=src_msg_id)
    sent = await context.bot.send_message(
        chat_id=chat_id,
        text=text,
        reply_markup=reply_markup,
    )
    LAST_VIEW_MESSAGE[chat_id] = sent.message_id
    if delay and delay > 0:
        schedule_auto_delete(context, chat_id, sent.message_id, delay, return_menu=True)
    LAST_VIEW_MESSAGE[chat_id] = sent.message_id
    if is_group:
        schedule_auto_delete(context, chat_id, sent.message_id, delay)
    return sent


async def start_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat = update.effective_chat
    user = update.effective_user
    is_group = chat.type in ("group", "supergroup")

    if is_group:
        set_saved_group_id(chat.id)
        if update.message:
            await delete_msg_now(context, chat.id, update.message.message_id)
        await send_main_menu(chat.id, user.id if user else 0, is_group=True, context=context, full_welcome=True)
    else:
        await send_main_menu(chat.id, user.id if user else 0, is_group=False, context=context, full_welcome=True)


async def add_ad_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat = update.effective_chat
    user = update.effective_user
    is_group = chat.type in ("group", "supergroup")

    if is_group:
        set_saved_group_id(chat.id)
        if update.message:
            await delete_msg_now(context, chat.id, update.message.message_id)

    target_group = chat.id if is_group else get_saved_group_id()
    if not await is_user_admin(target_group, user.id, context):
        await send_single_view(
            chat.id,
            "⛔ Only Group Owner and Admins can add ADs.",
            context,
            is_group=is_group,
            delay=AUTO_DELETE_SECONDS,
        )
        return

    context.user_data["ad_step"] = "waiting_title"
    context.user_data.pop("draft_ad_title", None)
    await send_single_view(
        chat.id,
        "📝 Step 1/2: Please enter the AD Title (or /cancel):",
        context,
        is_group=is_group,
        delay=AUTO_DELETE_SECONDS,
    )


async def del_ad_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat = update.effective_chat
    user = update.effective_user
    is_group = chat.type in ("group", "supergroup")

    if is_group:
        set_saved_group_id(chat.id)
        if update.message:
            await delete_msg_now(context, chat.id, update.message.message_id)

    target_group = chat.id if is_group else get_saved_group_id()
    if not await is_user_admin(target_group, user.id, context):
        await send_single_view(
            chat.id,
            "⛔ Only Group Owner and Admins can delete ADs.",
            context,
            is_group=is_group,
            delay=AUTO_DELETE_SECONDS,
        )
        return

    ads_list = load_ads()
    if not ads_list:
        await send_single_view(
            chat.id,
            "📭 There are no ADs to delete.",
            context,
            is_group=is_group,
            reply_markup=build_back_to_menu_keyboard(),
            delay=AUTO_DELETE_SECONDS,
        )
        return

    total_ads = len(ads_list)
    text, page, total_pages = format_ads_page(ads_list, 0, mode="delete")
    await send_single_view(
        chat.id,
        text,
        context,
        is_group=is_group,
        reply_markup=build_del_page_keyboard(total_ads, page, total_pages),
    )


async def cancel_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat = update.effective_chat
    user = update.effective_user
    is_group = chat.type in ("group", "supergroup")
    context.user_data.pop("ad_step", None)
    context.user_data.pop("draft_ad_title", None)
    if update.message:
        await delete_msg_now(context, chat.id, update.message.message_id)
    await send_main_menu(chat.id, user.id if user else 0, is_group=is_group, context=context, full_welcome=False)


async def on_text_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat = update.effective_chat
    user = update.effective_user
    if not update.message or not chat or not user:
        return

    text_in = (update.message.text or "").strip()
    if not text_in:
        return

    is_group = chat.type in ("group", "supergroup")
    if is_group:
        set_saved_group_id(chat.id)

    ad_step = context.user_data.get("ad_step")
    target_group = chat.id if is_group else get_saved_group_id()

    if ad_step == "waiting_title":
        if await is_user_admin(target_group, user.id, context):
            context.user_data["draft_ad_title"] = text_in
            context.user_data["ad_step"] = "waiting_message"
            await send_single_view(
                chat.id,
                f"✅ Title set: {text_in}\n\n✍️ Step 2/2: Now send the AD Message (or /cancel):",
                context,
                is_group=is_group,
                delay=AUTO_DELETE_SECONDS,
            )
            return

    if ad_step == "waiting_message":
        if await is_user_admin(target_group, user.id, context):
            title = context.user_data.pop("draft_ad_title", "Announcement")
            context.user_data.pop("ad_step", None)

            ads_list = load_ads()
            ads_list.append({"title": title, "message": text_in})
            save_ads(ads_list)

            notice = await context.bot.send_message(
                chat_id=chat.id,
                text=f"✅ AD published!\n\n📌 Title: {title}\nTotal ADs: {len(ads_list)}",
            )
            if is_group:
                schedule_auto_delete(context, chat.id, notice.message_id, AUTO_DELETE_SECONDS)
            await send_main_menu(chat.id, user.id, is_group=is_group, context=context, full_welcome=False)
            return

    if is_group and chat.id in LAST_MENU_MESSAGE:
        await place_group_menu_at_bottom(chat.id, context, full_welcome=False)


async def handle_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    chat = update.effective_chat
    user = update.effective_user
    data = query.data
    is_group = bool(chat and chat.type in ("group", "supergroup"))
    src_msg_id = query.message.message_id if query.message else None
    target_group = chat.id if is_group else get_saved_group_id()

    if data == "dm_add_ad":
        if not await is_user_admin(target_group, user.id, context):
            await query.answer("⛔ Only Group Owner and Admins can add ADs.", show_alert=True)
            return
        context.user_data["ad_step"] = "waiting_title"
        context.user_data.pop("draft_ad_title", None)
        await send_single_view(
            chat.id,
            "📝 Step 1/2: Please enter the AD Title (or /cancel):",
            context,
            is_group=is_group,
            src_msg_id=src_msg_id,
            delay=AUTO_DELETE_SECONDS,
        )
        return

    if data.startswith("del_page:"):
        if not await is_user_admin(target_group, user.id, context):
            await query.answer("⛔ Only Group Owner and Admins can delete ADs.", show_alert=True)
            return

        try:
            req_page = int(data.split(":", 1)[1])
        except ValueError:
            req_page = 0

        ads_list = load_ads()
        if not ads_list:
            await send_single_view(
                chat.id,
                "📭 There are no ADs to delete.",
                context,
                is_group=is_group,
                src_msg_id=src_msg_id,
                reply_markup=build_back_to_menu_keyboard(),
                delay=AUTO_DELETE_SECONDS,
            )
            return

        total_ads = len(ads_list)
        text, page, total_pages = format_ads_page(ads_list, req_page, mode="delete")
        await send_single_view(
            chat.id,
            text,
            context,
            is_group=is_group,
            src_msg_id=src_msg_id,
            reply_markup=build_del_page_keyboard(total_ads, page, total_pages),
        )
        return

    if data.startswith("del_ask:"):
        if not await is_user_admin(target_group, user.id, context):
            await query.answer("⛔ Only Group Owner and Admins can delete ADs.", show_alert=True)
            return

        parts = data.split(":")
        try:
            idx = int(parts[1])
            page = int(parts[2]) if len(parts) > 2 else 0
        except ValueError:
            return

        ads_list = load_ads()
        if not (0 <= idx < len(ads_list)):
            await query.answer("This AD no longer exists.", show_alert=True)
            return

        chosen = ads_list[idx]
        confirm_kb = InlineKeyboardMarkup([
            [
                InlineKeyboardButton("✅ Yes, Delete", callback_data=f"del_confirm:{idx}"),
                InlineKeyboardButton("❌ Cancel", callback_data=f"del_page:{page}"),
            ]
        ])
        await send_single_view(
            chat.id,
            f"⚠️ Are you sure you want to delete this AD?\n\n📌 #{idx + 1} — {chosen['title']}",
            context,
            is_group=is_group,
            src_msg_id=src_msg_id,
            reply_markup=confirm_kb,
        )
        return

    if data.startswith("del_confirm:"):
        if not await is_user_admin(target_group, user.id, context):
            await query.answer("⛔ Only Group Owner and Admins can delete ADs.", show_alert=True)
            return

        try:
            idx = int(data.split(":", 1)[1])
        except ValueError:
            return

        await clear_previous_messages(context, chat.id, extra_msg_id=src_msg_id)

        ads_list = load_ads()
        if 0 <= idx < len(ads_list):
            removed = ads_list.pop(idx)
            save_ads(ads_list)
            notice = await context.bot.send_message(
                chat_id=chat.id,
                text=f"🗑️ Deleted AD: {removed['title']}\nRemaining ADs: {len(ads_list)}",
            )
            if is_group:
                schedule_auto_delete(context, chat.id, notice.message_id, AUTO_DELETE_SECONDS)
            await send_main_menu(chat.id, user.id if user else 0, is_group=is_group, context=context, full_welcome=False)
        else:
            await query.answer("This AD was already deleted.", show_alert=True)
        return

    if data == "main_menu":
        if src_msg_id:
            await delete_msg_now(context, chat.id, src_msg_id)
        await send_main_menu(chat.id, user.id if user else 0, is_group=is_group, context=context, full_welcome=False)
        return

    if data.startswith("ads_page:"):
        try:
            req_page = int(data.split(":", 1)[1])
        except ValueError:
            req_page = 0

        ads_list = load_ads()
        if ads_list:
            total_ads = len(ads_list)
            text, page, total_pages = format_ads_page(ads_list, req_page, mode="view")
            await send_single_view(
                chat.id,
                text,
                context,
                is_group=is_group,
                src_msg_id=src_msg_id,
                reply_markup=build_ads_page_keyboard(total_ads, page, total_pages),
            )
        else:
            await send_single_view(
                chat.id,
                "📢 ANNOUNCEMENTS & NOTIFICATIONS\n\nNo announcements have been posted yet. Stay tuned!",
                context,
                is_group=is_group,
                src_msg_id=src_msg_id,
                reply_markup=build_back_to_menu_keyboard(),
            )
        return

    if data.startswith("view_ad:"):
        parts = data.split(":")
        try:
            idx = int(parts[1])
            page = int(parts[2]) if len(parts) > 2 else 0
        except ValueError:
            return

        ads_list = load_ads()
        if 0 <= idx < len(ads_list):
            chosen = ads_list[idx]
            detail = (
                f"📌 AD #{idx + 1} — {chosen['title']}\n\n"
                f"{chosen['message']}"
            )
            await send_single_view(
                chat.id,
                detail,
                context,
                is_group=is_group,
                src_msg_id=src_msg_id,
                reply_markup=build_ad_detail_keyboard(page),
            )
        else:
            await query.answer("This AD is no longer available.", show_alert=True)
        return

    rules_and_regs_text = (
        "ደንቦችና መመሪያዎች (Rules & Regulations)\n\n"
        "FGSS G11 Web Dev.t\n\n"
        "እንኳን ወደ FGSS G11 Web Dev.t በደህና መጡ!\n\n"
        "ይህ መድረክ ለተማሪዎች የድረ-ገጽ ልማት (Web Development) እውቀትን ለማሳደግ፣ ሀሳቦችን ለመለዋወጥ፣ ክህሎትን ለማዳበር እና በቡድን ለመማማር የተፈጠረ መድረክ ነው።\n\n"
        "ለሁሉም ተጠቃሚዎች ደህንነቱ የተጠበቀ፣ አክብሮት የሰፈነበትና ውጤታማ የመማማር አካባቢ ለመፍጠር የሚከተሉትን ደንቦች መከተል ይጠበቅባችኋል።\n\n"
        "1. ለሁሉም አክብሮት መስጠት\n\n"
        "- ሁሉንም አባላት በአክብሮትና በትህትና ማስተናገድ።\n"
        "- የሌሎችን ሀሳብና አስተያየት ማክበር።\n"
        "- ስድብ፣ ማስፈራራት፣ ማንቋሸሽና መድልዎ አይፈቀድም።\n\n"
        "2. በመማር ላይ ተሳትፎ ማድረግ\n\n"
        "- በመድረኩ ላይ በንቃት መሳተፍ።\n"
        "- ጠቃሚ እውቀትን፣ ሀሳብንና የመማሪያ ምንጮችን ማጋራት።\n"
        "- ሌሎች እንዲማሩና እንዲያድጉ መርዳት።\n\n"
        "3. ይዘትን በኃላፊነት ማጋራት\n\n"
        "- ከትምህርትና ከቴክኖሎጂ ጋር የተያያዙ ይዘቶችን ብቻ ማጋራት።\n"
        "- አላስፈላጊ ማስታወቂያዎችን (Spam) እና አሳሳች መረጃዎችን አለመለጠፍ።\n"
        "- የሌሎችን የፈጠራ ሥራ ሲጠቀሙ ምንጩን መጥቀስ።\n\n"
        "4. የድረ-ገጽ ደህንነትን መጠበቅ\n\n"
        "- ድረ-ገጹን ለመጉዳት ወይም በሕገወጥ መንገድ ለመጠቀም አለመሞከር።\n"
        "- የይለፍ ቃልና የግል መረጃዎችን አለማጋራት።\n"
        "- የደህንነት ችግር ካጋጠመ ለአስተዳዳሪዎች ማሳወቅ።\n\n"
        "5. መድረኩን በአግባቡ መጠቀም\n\n"
        "- መድረኩን ለትምህርታዊና ለጠቃሚ ዓላማዎች ብቻ መጠቀም።\n"
        "- የሌሎችን ተጠቃሚዎች ሥራ አለማወክ።\n"
        "- የድረ-ገጹን አስተዳዳሪዎች መመሪያዎች መከተል።\n\n"
        "6. ደንቦችን በመጣስ የሚወሰድ እርምጃ\n\n"
        "ደንቦቹን የሚጥስ ተጠቃሚ እንደ ጥፋቱ ክብደት፦\n\n"
        "- የማስጠንቀቂያ መልዕክት ሊሰጠው ይችላል።\n"
        "- ለጊዜው ከመድረኩ ሊገደብ ይችላል።\n"
        "- የሚጥሰው ይዘት ሊወገድ ይችላል።\n"
        "- ተደጋጋሚና ከባድ ጥፋት ሲኖር ከመድረኩ ሊታገድ ይችላል።\n\n"
        "7. የመጨረሻ መልዕክት\n\n"
        "የFGSS G11 Web Dev.t ተጠቃሚ በመሆንዎ እነዚህን ደንቦች ለመከተልና ለሁሉም ሰው ጠቃሚ፣ አክብሮት የሰፈነበትና ውጤታማ የዲጂታል መድረክ እንዲኖር የድርሻዎን ለመወጣት ይስማማሉ።\n\n"
        "መማር በጋራ። መከባበር በሁሉም። የወደፊቱን በጋራ መገንባት።\n\n"
        "FGSS G11 Web Dev.t – የእውቀት፣ የፈጠራና የፈጠራ ሥራ ማዕከል!"
    )

    texts = {
        "about": rules_and_regs_text,
        "rules": rules_and_regs_text,
        "contact": "Coming Soon!!",
    }
    text = texts.get(data, "Unknown option.")
    await send_single_view(
        chat.id,
        text,
        context,
        is_group=is_group,
        src_msg_id=src_msg_id,
        reply_markup=build_back_to_menu_keyboard(),
    )


def main():
    if not TOKEN:
        raise RuntimeError("Put your real bot token inside bot_token.py (BOT_TOKEN = '...')")

    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start_cmd))
    app.add_handler(CommandHandler("menu", start_cmd))
    app.add_handler(CommandHandler("addad", add_ad_cmd))
    app.add_handler(CommandHandler("delad", del_ad_cmd))
    app.add_handler(CommandHandler("cancel", cancel_cmd))
    app.add_handler(CallbackQueryHandler(handle_callback))
    app.add_handler(MessageHandler(filters.ALL & ~filters.COMMAND, on_text_message))

    print("FGSS G11 Web Dev.t Bot is running...")
    app.run_polling()


if __name__ == "__main__":
    main()
