from telegram import Update
from telegram.ext import ContextTypes

from config import BOT_USERNAME, CONTACT_URL, GRIEVANCE_URL, LAST_MENU_MESSAGE
from database import (
    format_ads_page,
    get_saved_group_id,
    is_user_admin,
    load_ads,
    save_ads,
    set_saved_group_id,
)
from keyboard import (
    BTN_ABOUT_US,
    BTN_ADD_ADS,
    BTN_CONTACT,
    BTN_DELETE_ADS,
    BTN_OPEN_BOT,
    BTN_OPEN_DA_CONTACT,
    BTN_RATING,
    BTN_RULES,
    BTN_VIEW_ADS,
    BTN_WEB_LEARNING,
    build_ad_detail_keyboard,
    build_ads_page_keyboard,
    build_close_view_keyboard,
    build_del_page_keyboard,
    build_link_view_keyboard,
)
from views import (
    clear_previous_messages,
    delete_msg_now,
    place_group_menu_at_bottom,
    send_main_menu,
    send_single_view,
)


async def _can_manage_ads(chat_id: int, user_id: int, is_group: bool, context: ContextTypes.DEFAULT_TYPE) -> bool:
    if is_group and await is_user_admin(chat_id, user_id, context):
        return True
    saved_gid = get_saved_group_id()
    if saved_gid and await is_user_admin(saved_gid, user_id, context):
        return True
    return False


async def _open_view_ads(chat_id: int, context: ContextTypes.DEFAULT_TYPE, page: int = 0) -> None:
    ads = load_ads()
    text, page, total_pages = format_ads_page(ads, page, mode="view")
    start = page * 5
    chunk_len = min(5, max(0, len(ads) - start))
    await send_single_view(
        chat_id=chat_id,
        context=context,
        text=text,
        reply_markup=build_ads_page_keyboard(chunk_len, page, total_pages),
    )


async def _open_delete_ads(chat_id: int, context: ContextTypes.DEFAULT_TYPE, page: int = 0) -> None:
    ads = load_ads()
    text, page, total_pages = format_ads_page(ads, page, mode="del")
    start = page * 5
    chunk_len = min(5, max(0, len(ads) - start))
    await send_single_view(
        chat_id=chat_id,
        context=context,
        text=text,
        reply_markup=build_del_page_keyboard(chunk_len, page, total_pages),
    )


async def _start_add_ad(chat_id: int, context: ContextTypes.DEFAULT_TYPE) -> None:
    context.user_data["awaiting_ad"] = True
    await send_single_view(
        chat_id=chat_id,
        context=context,
        text="✍️ Send the AD text now (or send `/cancel` to abort).",
        reply_markup=build_close_view_keyboard(),
    )


async def start_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.effective_chat or not update.effective_user:
        return

    chat = update.effective_chat
    user = update.effective_user
    is_group = chat.type in ("group", "supergroup")

    if is_group:
        set_saved_group_id(chat.id)

    context.user_data.pop("awaiting_ad", None)
    await send_main_menu(
        chat_id=chat.id,
        user_id=user.id,
        is_group=is_group,
        context=context,
        full_welcome=True,
    )


async def add_ad_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.effective_chat or not update.effective_user or not update.message:
        return

    chat = update.effective_chat
    user = update.effective_user
    is_group = chat.type in ("group", "supergroup")

    if not await _can_manage_ads(chat.id, user.id, is_group, context):
        await send_single_view(
            chat_id=chat.id,
            context=context,
            text="⛔ Only group admins or owners can add ADs.",
            reply_markup=build_close_view_keyboard(),
        )
        return

    text_arg = " ".join(context.args).strip() if context.args else ""
    if text_arg:
        ads = load_ads()
        ads.append({"text": text_arg, "title": text_arg.splitlines()[0][:60]})
        save_ads(ads)
        await send_single_view(
            chat_id=chat.id,
            context=context,
            text="✅ AD added successfully!",
            reply_markup=build_close_view_keyboard(),
        )
        return

    await _start_add_ad(chat.id, context)


async def del_ad_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.effective_chat or not update.effective_user:
        return

    chat = update.effective_chat
    user = update.effective_user
    is_group = chat.type in ("group", "supergroup")

    if not await _can_manage_ads(chat.id, user.id, is_group, context):
        await send_single_view(
            chat_id=chat.id,
            context=context,
            text="⛔ Only group admins or owners can delete ADs.",
            reply_markup=build_close_view_keyboard(),
        )
        return

    await _open_delete_ads(chat.id, context, page=0)


async def cancel_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.effective_chat or not update.effective_user:
        return

    context.user_data.pop("awaiting_ad", None)
    chat = update.effective_chat
    is_group = chat.type in ("group", "supergroup")
    await send_main_menu(
        chat_id=chat.id,
        user_id=update.effective_user.id,
        is_group=is_group,
        context=context,
        full_welcome=False,
    )


async def on_text_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.effective_chat or not update.effective_user or not update.message or not update.message.text:
        return

    chat = update.effective_chat
    user = update.effective_user
    msg = update.message
    text = msg.text.strip()
    is_group = chat.type in ("group", "supergroup")

    if is_group:
        set_saved_group_id(chat.id)

    if context.user_data.get("awaiting_ad") and not text.startswith("/"):
        if not await _can_manage_ads(chat.id, user.id, is_group, context):
            context.user_data.pop("awaiting_ad", None)
            await send_single_view(
                chat_id=chat.id,
                context=context,
                text="⛔ Only group admins or owners can add ADs.",
                reply_markup=build_close_view_keyboard(),
            )
            return

        context.user_data.pop("awaiting_ad", None)
        ads = load_ads()
        ads.append({"text": text, "title": text.splitlines()[0][:60]})
        save_ads(ads)
        await send_single_view(
            chat_id=chat.id,
            context=context,
            text="✅ AD added successfully!",
            reply_markup=build_close_view_keyboard(),
        )
        if is_group and chat.id in LAST_MENU_MESSAGE:
            await place_group_menu_at_bottom(chat.id, context, full_welcome=False)
        return

    if text == BTN_VIEW_ADS:
        await _open_view_ads(chat.id, context, page=0)
    elif text == BTN_OPEN_BOT:
        bot_username = BOT_USERNAME.lstrip("@")
        if bot_username and bot_username != "YOUR_BOT_USERNAME":
            bot_link = f"https://t.me/{bot_username}"
            await send_single_view(
                chat_id=chat.id,
                context=context,
                text="🤖 *Open Bot*\n\nTap the button below to open the bot in DM:",
                reply_markup=build_link_view_keyboard("🤖 Open Bot in DM", bot_link),
            )
        else:
            await send_single_view(
                chat_id=chat.id,
                context=context,
                text="🤖 *Open Bot*\n\nBot link is not configured yet.",
                reply_markup=build_close_view_keyboard(),
            )
    elif text == BTN_OPEN_DA_CONTACT:
        if GRIEVANCE_URL:
            await send_single_view(
                chat_id=chat.id,
                context=context,
                text="📡 *Open D.A Contact*\n\nTap the button below to open D.A Contact:",
                reply_markup=build_link_view_keyboard("📡 Open D.A Contact", GRIEVANCE_URL),
            )
        else:
            await send_single_view(
                chat_id=chat.id,
                context=context,
                text="📡 *Open D.A Contact*\n\nD.A Contact link is not configured yet.",
                reply_markup=build_close_view_keyboard(),
            )
    elif text == BTN_ABOUT_US:
        await send_single_view(
            chat_id=chat.id,
            context=context,
            text="ℹ️ *About Us*\n\nFGSS Grade 11 Web Development community & notification bot.",
            reply_markup=build_close_view_keyboard(),
        )
    elif text == BTN_CONTACT:
        await send_single_view(
            chat_id=chat.id,
            context=context,
            text=f"☎️ *Contact*\n\nReach out here: [Contact Support]({CONTACT_URL})",
            reply_markup=build_close_view_keyboard(),
        )
    elif text == BTN_ADD_ADS:
        if not await _can_manage_ads(chat.id, user.id, is_group, context):
            await send_single_view(
                chat_id=chat.id,
                context=context,
                text="⛔ Only group admins or owners can use *Add ADs*.",
                reply_markup=build_close_view_keyboard(),
            )
            return
        await _start_add_ad(chat.id, context)
    elif text == BTN_DELETE_ADS:
        if not await _can_manage_ads(chat.id, user.id, is_group, context):
            await send_single_view(
                chat_id=chat.id,
                context=context,
                text="⛔ Only group admins or owners can use *Delete ADs*.",
                reply_markup=build_close_view_keyboard(),
            )
            return
        await _open_delete_ads(chat.id, context, page=0)
    elif text == BTN_WEB_LEARNING:
        await send_single_view(
            chat_id=chat.id,
            context=context,
            text="💻 *Web Learning*\n\nComing Soon!!",
            reply_markup=build_close_view_keyboard(),
        )
    elif text == BTN_RATING:
        await send_single_view(
            chat_id=chat.id,
            context=context,
            text="💫 *Rating*\n\nComing Soon!!",
            reply_markup=build_close_view_keyboard(),
        )
    elif text == BTN_RULES:
        await send_single_view(
            chat_id=chat.id,
            context=context,
            text="🧾 *Rules*\n\n1. Be respectful to members and admins.\n2. Keep discussions relevant to Web Development.\n3. No spam or unauthorized promotions.",
            reply_markup=build_close_view_keyboard(),
        )

    if is_group and chat.id in LAST_MENU_MESSAGE:
        await place_group_menu_at_bottom(chat.id, context, full_welcome=False)


async def handle_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    if not query or not query.data or not query.message or not update.effective_user:
        return

    await query.answer()

    data = query.data
    chat = query.message.chat
    user = update.effective_user
    is_group = chat.type in ("group", "supergroup")

    if data == "close_view":
        context.user_data.pop("awaiting_ad", None)
        await clear_previous_messages(context, chat.id, extra_msg_id=query.message.message_id)
        return

    if data.startswith("ads_page:"):
        try:
            page = int(data.split(":", 1)[1])
        except ValueError:
            page = 0
        await _open_view_ads(chat.id, context, page=page)
        return

    if data.startswith("ad_view:"):
        parts = data.split(":")
        try:
            idx_in_page = int(parts[1])
            page = int(parts[2])
        except (IndexError, ValueError):
            return

        ads = load_ads()
        actual_idx = page * 5 + idx_in_page
        if 0 <= actual_idx < len(ads):
            item = ads[actual_idx]
            title = item.get("title") or f"AD #{actual_idx + 1}"
            body = item.get("text") or ""
            detail_text = f"📢 *{title}*\n\n{body}".strip()
        else:
            detail_text = "⚠️ AD not found."

        await send_single_view(
            chat_id=chat.id,
            context=context,
            text=detail_text,
            reply_markup=build_ad_detail_keyboard(page),
        )
        return

    if data.startswith("del_page:"):
        if not await _can_manage_ads(chat.id, user.id, is_group, context):
            await send_single_view(
                chat_id=chat.id,
                context=context,
                text="⛔ Only group admins or owners can delete ADs.",
                reply_markup=build_close_view_keyboard(),
            )
            return
        try:
            page = int(data.split(":", 1)[1])
        except ValueError:
            page = 0
        await _open_delete_ads(chat.id, context, page=page)
        return

    if data.startswith("ad_del:"):
        if not await _can_manage_ads(chat.id, user.id, is_group, context):
            await send_single_view(
                chat_id=chat.id,
                context=context,
                text="⛔ Only group admins or owners can delete ADs.",
                reply_markup=build_close_view_keyboard(),
            )
            return

        parts = data.split(":")
        try:
            idx_in_page = int(parts[1])
            page = int(parts[2])
        except (IndexError, ValueError):
            return

        ads = load_ads()
        actual_idx = page * 5 + idx_in_page
        if 0 <= actual_idx < len(ads):
            ads.pop(actual_idx)
            save_ads(ads)
            status_text = "🗑 AD deleted!"
        else:
            status_text = "⚠️ AD already removed."

        text, page, total_pages = format_ads_page(ads, page, mode="del")
        start = page * 5
        chunk_len = min(5, max(0, len(ads) - start))
        await send_single_view(
            chat_id=chat.id,
            context=context,
            text=f"{status_text}\n\n{text}",
            reply_markup=build_del_page_keyboard(chunk_len, page, total_pages),
        )
        return

    await clear_previous_messages(context, chat.id)
    await delete_msg_now(context, chat.id, query.message.message_id)
