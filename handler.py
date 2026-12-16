from telegram import Message, Update
from telegram.ext import ContextTypes

from config import BOT_USERNAME, DA_GROUP_URL, GRIEVANCE_URL
from database import (
    _escape_html,
    format_ads_page,
    get_saved_group_id,
    is_user_admin,
    load_ads,
    now_timestamp,
    save_ads,
    set_saved_group_id,
)
from keyboard import (
    BTN_ABOUT_US,
    BTN_ADD_ADS,
    BTN_CONTACT,
    BTN_DA_CONTACT,
    BTN_DA_GROUP,
    BTN_DELETE_ADS,
    BTN_EDIT_ADS,
    BTN_OPEN_BOT,
    BTN_RATING,
    BTN_RULES,
    BTN_VIEW_ADS,
    BTN_WEB_LEARNING,
    build_ad_detail_keyboard,
    build_ads_page_keyboard,
    build_close_view_keyboard,
    build_edit_choice_keyboard,
    build_link_view_keyboard,
)
from views import (
    ABOUT_US_TEXT,
    RULES_TEXT,
    clear_previous_messages,
    delete_msg_now,
    send_ad_media_view,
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


def _clear_flow_state(context: ContextTypes.DEFAULT_TYPE) -> None:
    for key in ("ad_step", "ad_draft_title", "edit_idx", "edit_page", "edit_field"):
        context.user_data.pop(key, None)


def _extract_media_payload(msg: Message) -> dict:
    caption_or_text = (msg.caption or msg.text or "").strip()
    if msg.photo:
        return {
            "text": caption_or_text,
            "media_type": "photo",
            "file_id": msg.photo[-1].file_id,
            "file_name": None,
        }
    if msg.video:
        return {
            "text": caption_or_text,
            "media_type": "video",
            "file_id": msg.video.file_id,
            "file_name": msg.video.file_name,
        }
    if msg.audio:
        return {
            "text": caption_or_text,
            "media_type": "audio",
            "file_id": msg.audio.file_id,
            "file_name": msg.audio.file_name,
        }
    if msg.voice:
        return {
            "text": caption_or_text,
            "media_type": "voice",
            "file_id": msg.voice.file_id,
            "file_name": None,
        }
    if msg.document:
        return {
            "text": caption_or_text,
            "media_type": "document",
            "file_id": msg.document.file_id,
            "file_name": msg.document.file_name,
        }
    return {
        "text": caption_or_text,
        "media_type": None,
        "file_id": None,
        "file_name": None,
    }


async def _open_view_ads(chat_id: int, context: ContextTypes.DEFAULT_TYPE, page: int = 0) -> None:
    ads = load_ads()
    text, page, total_pages = format_ads_page(ads, page, mode="view")
    start = page * 5
    chunk_len = min(5, max(0, len(ads) - start))
    await send_single_view(
        chat_id=chat_id,
        context=context,
        text=text,
        reply_markup=build_ads_page_keyboard(
            chunk_len=chunk_len,
            page=page,
            total_pages=total_pages,
            action_prefix="ad_view",
            page_prefix="ads_page",
            show_back_on_first=True,
        ),
    )


async def _open_edit_ads(chat_id: int, context: ContextTypes.DEFAULT_TYPE, page: int = 0) -> None:
    ads = load_ads()
    text, page, total_pages = format_ads_page(ads, page, mode="edit")
    start = page * 5
    chunk_len = min(5, max(0, len(ads) - start))
    await send_single_view(
        chat_id=chat_id,
        context=context,
        text=text,
        reply_markup=build_ads_page_keyboard(
            chunk_len=chunk_len,
            page=page,
            total_pages=total_pages,
            action_prefix="ad_edit",
            page_prefix="edit_page",
            show_back_on_first=True,
        ),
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
        reply_markup=build_ads_page_keyboard(
            chunk_len=chunk_len,
            page=page,
            total_pages=total_pages,
            action_prefix="ad_del",
            page_prefix="del_page",
            show_back_on_first=True,
        ),
    )


async def _start_add_ad_flow(chat_id: int, context: ContextTypes.DEFAULT_TYPE) -> None:
    _clear_flow_state(context)
    context.user_data["ad_step"] = "awaiting_title"
    await send_single_view(
        chat_id=chat_id,
        context=context,
        text="✍️ <b>Step 1 of 2 — AD Title</b>\n\nPlease send the <b>Title</b> for the new AD (or send /cancel to abort).",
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

    _clear_flow_state(context)
    await send_main_menu(
        chat_id=chat.id,
        user_id=user.id,
        is_group=is_group,
        context=context,
        full_welcome=True,
    )


async def add_ad_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.effective_chat or not update.effective_user:
        return

    chat = update.effective_chat
    user = update.effective_user
    is_group = chat.type in ("group", "supergroup")

    if is_group:
        set_saved_group_id(chat.id)
        await send_main_menu(chat.id, user.id, True, context, full_welcome=False)
        return

    if not await _can_manage_ads(chat.id, user.id, False, context):
        await send_single_view(
            chat_id=chat.id,
            context=context,
            text="⛔ Only group admins or owners can add ADs.",
            reply_markup=build_close_view_keyboard(),
        )
        return

    await _start_add_ad_flow(chat.id, context)


async def del_ad_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.effective_chat or not update.effective_user:
        return

    chat = update.effective_chat
    user = update.effective_user
    is_group = chat.type in ("group", "supergroup")

    if is_group:
        set_saved_group_id(chat.id)
        await send_main_menu(chat.id, user.id, True, context, full_welcome=False)
        return

    if not await _can_manage_ads(chat.id, user.id, False, context):
        await send_single_view(
            chat_id=chat.id,
            context=context,
            text="⛔ Only group admins or owners can delete ADs.",
            reply_markup=build_close_view_keyboard(),
        )
        return

    _clear_flow_state(context)
    await _open_delete_ads(chat.id, context, page=0)


async def cancel_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.effective_chat or not update.effective_user:
        return

    _clear_flow_state(context)
    chat = update.effective_chat
    is_group = chat.type in ("group", "supergroup")
    await clear_previous_messages(context, chat.id)
    await send_main_menu(
        chat_id=chat.id,
        user_id=update.effective_user.id,
        is_group=is_group,
        context=context,
        full_welcome=False,
    )


async def on_user_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.effective_chat or not update.effective_user or not update.message:
        return

    chat = update.effective_chat
    user = update.effective_user
    msg = update.message
    is_group = chat.type in ("group", "supergroup")
    text = (msg.text or "").strip()
    ad_step = context.user_data.get("ad_step")

    # Group relies purely on direct Inline URL buttons; keep the menu anchored at the bottom.
    if is_group:
        set_saved_group_id(chat.id)
        await send_main_menu(
            chat_id=chat.id,
            user_id=user.id,
            is_group=True,
            context=context,
            full_welcome=False,
        )
        return

    # Handle multi-step Add / Edit AD flows in DM
    if ad_step and not text.startswith("/"):
        if not await _can_manage_ads(chat.id, user.id, False, context):
            _clear_flow_state(context)
            await send_single_view(
                chat_id=chat.id,
                context=context,
                text="⛔ Only group admins or owners can manage ADs.",
                reply_markup=build_close_view_keyboard(),
            )
            return

        if ad_step == "awaiting_title":
            if not text:
                await send_single_view(
                    chat_id=chat.id,
                    context=context,
                    text="⚠️ Please send a text <b>Title</b> for the AD.",
                    reply_markup=build_close_view_keyboard(),
                )
                return
            context.user_data["ad_draft_title"] = text[:120]
            context.user_data["ad_step"] = "awaiting_content"
            await send_single_view(
                chat_id=chat.id,
                context=context,
                text=(
                    f"✅ Title saved: <b>{_escape_html(text[:120])}</b>\n\n"
                    "📎 <b>Step 2 of 2 — AD Content</b>\n"
                    "Now send the content (text, emojis, symbols, .pdf, .doc, .mp3, .mp4, .jpg, etc.):"
                ),
                reply_markup=build_close_view_keyboard(),
            )
            return

        if ad_step == "awaiting_content":
            title = context.user_data.get("ad_draft_title") or "Untitled AD"
            payload = _extract_media_payload(msg)
            if not payload["text"] and not payload["file_id"]:
                await send_single_view(
                    chat_id=chat.id,
                    context=context,
                    text="⚠️ Unsupported empty content. Please send text or a file/media.",
                    reply_markup=build_close_view_keyboard(),
                )
                return

            ts = now_timestamp()
            ads = load_ads()
            ads.append(
                {
                    "title": title,
                    "text": payload["text"],
                    "media_type": payload["media_type"],
                    "file_id": payload["file_id"],
                    "file_name": payload["file_name"],
                    "created_at": ts,
                    "updated_at": ts,
                }
            )
            save_ads(ads)
            _clear_flow_state(context)
            await send_single_view(
                chat_id=chat.id,
                context=context,
                text=f"✅ <b>AD Published!</b>\n\n📌 <b>{_escape_html(title)}</b>\n🕒 {ts}",
                reply_markup=build_close_view_keyboard(),
            )
            return

        if ad_step == "editing_value":
            edit_idx = context.user_data.get("edit_idx")
            edit_field = context.user_data.get("edit_field")
            ads = load_ads()

            if not isinstance(edit_idx, int) or not (0 <= edit_idx < len(ads)):
                _clear_flow_state(context)
                await send_single_view(
                    chat_id=chat.id,
                    context=context,
                    text="⚠️ That AD no longer exists.",
                    reply_markup=build_close_view_keyboard(),
                )
                return

            if edit_field == "title":
                if not text:
                    await send_single_view(
                        chat_id=chat.id,
                        context=context,
                        text="⚠️ Please send a valid text <b>Title</b>.",
                        reply_markup=build_close_view_keyboard(),
                    )
                    return
                ads[edit_idx]["title"] = text[:120]
            else:
                payload = _extract_media_payload(msg)
                if not payload["text"] and not payload["file_id"]:
                    await send_single_view(
                        chat_id=chat.id,
                        context=context,
                        text="⚠️ Please send text or a file/media for the new content.",
                        reply_markup=build_close_view_keyboard(),
                    )
                    return
                ads[edit_idx]["text"] = payload["text"]
                ads[edit_idx]["media_type"] = payload["media_type"]
                ads[edit_idx]["file_id"] = payload["file_id"]
                ads[edit_idx]["file_name"] = payload["file_name"]

            ts = now_timestamp()
            ads[edit_idx]["updated_at"] = ts
            save_ads(ads)
            _clear_flow_state(context)
            await send_single_view(
                chat_id=chat.id,
                context=context,
                text=f"✅ <b>AD Updated!</b>\n\n📌 <b>{_escape_html(ads[edit_idx]['title'])}</b>\n🕒 Updated: {ts}",
                reply_markup=build_close_view_keyboard(),
            )
            return

    if not text:
        return

    _clear_flow_state(context)

    if text == BTN_VIEW_ADS:
        await _open_view_ads(chat.id, context, page=0)
    elif text == BTN_OPEN_BOT:
        bot_username = (BOT_USERNAME or "FGSS_WebBot").lstrip("@").strip() or "FGSS_WebBot"
        await send_single_view(
            chat_id=chat.id,
            context=context,
            text="🤖 <b>Open Bot</b>\n\nTap below to open the bot:",
            reply_markup=build_link_view_keyboard("🤖 Open Bot", f"https://t.me/{bot_username}"),
        )
    elif text == BTN_DA_CONTACT:
        await send_single_view(
            chat_id=chat.id,
            context=context,
            text="📡 <b>D.A Contact</b>\n\nTap below to open D.A Contact:",
            reply_markup=build_link_view_keyboard("📡 D.A Contact", GRIEVANCE_URL),
        )
    elif text == BTN_DA_GROUP:
        await send_single_view(
            chat_id=chat.id,
            context=context,
            text="👥 <b>D.A Group</b>\n\nTap below to open D.A Group:",
            reply_markup=build_link_view_keyboard("👥 D.A Group", DA_GROUP_URL),
        )
    elif text == BTN_ABOUT_US:
        await send_single_view(
            chat_id=chat.id,
            context=context,
            text=_escape_html(ABOUT_US_TEXT),
            reply_markup=build_close_view_keyboard(),
        )
    elif text == BTN_RULES:
        await send_single_view(
            chat_id=chat.id,
            context=context,
            text=_escape_html(RULES_TEXT),
            reply_markup=build_close_view_keyboard(),
        )
    elif text == BTN_CONTACT:
        await send_single_view(
            chat_id=chat.id,
            context=context,
            text="☎️ <b>Contact</b>\n\nComing Soon!!",
            reply_markup=build_close_view_keyboard(),
        )
    elif text == BTN_WEB_LEARNING:
        await send_single_view(
            chat_id=chat.id,
            context=context,
            text="💻 <b>Web Learning</b>\n\nComing Soon!!",
            reply_markup=build_close_view_keyboard(),
        )
    elif text == BTN_RATING:
        await send_single_view(
            chat_id=chat.id,
            context=context,
            text="💫 <b>Rating</b>\n\nComing Soon!!",
            reply_markup=build_close_view_keyboard(),
        )
    elif text == BTN_ADD_ADS:
        if not await _can_manage_ads(chat.id, user.id, False, context):
            await send_single_view(
                chat_id=chat.id,
                context=context,
                text="⛔ Only group admins or owners can use <b>Add ADs</b>.",
                reply_markup=build_close_view_keyboard(),
            )
            return
        await _start_add_ad_flow(chat.id, context)
    elif text == BTN_EDIT_ADS:
        if not await _can_manage_ads(chat.id, user.id, False, context):
            await send_single_view(
                chat_id=chat.id,
                context=context,
                text="⛔ Only group admins or owners can use <b>Edit ADs</b>.",
                reply_markup=build_close_view_keyboard(),
            )
            return
        await _open_edit_ads(chat.id, context, page=0)
    elif text == BTN_DELETE_ADS:
        if not await _can_manage_ads(chat.id, user.id, False, context):
            await send_single_view(
                chat_id=chat.id,
                context=context,
                text="⛔ Only group admins or owners can use <b>Delete ADs</b>.",
                reply_markup=build_close_view_keyboard(),
            )
            return
        await _open_delete_ads(chat.id, context, page=0)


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
        _clear_flow_state(context)
        await clear_previous_messages(context, chat.id, extra_msg_id=query.message.message_id)
        return

    # View ADs pagination & detail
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
            ad = ads[actual_idx]
            title = _escape_html(ad.get("title") or f"AD #{actual_idx + 1}")
            body = _escape_html(ad.get("text") or "")
            created = _escape_html(ad.get("created_at") or "N/A")
            updated = _escape_html(ad.get("updated_at") or "")
            time_line = f"🕒 Posted: {created}"
            if updated and updated != created:
                time_line += f" | Updated: {updated}"
            detail_html = f"📢 <b>{title}</b>\n{time_line}"
            if body:
                detail_html += f"\n\n{body}"

            await send_ad_media_view(
                chat_id=chat.id,
                context=context,
                ad=ad,
                caption_html=detail_html,
                reply_markup=build_ad_detail_keyboard(page),
            )
        else:
            await send_single_view(
                chat_id=chat.id,
                context=context,
                text="⚠️ AD not found.",
                reply_markup=build_ad_detail_keyboard(page),
            )
        return

    # Edit ADs pagination, selection & field prompt
    if data.startswith("edit_page:"):
        if not await _can_manage_ads(chat.id, user.id, is_group, context):
            return
        try:
            page = int(data.split(":", 1)[1])
        except ValueError:
            page = 0
        await _open_edit_ads(chat.id, context, page=page)
        return

    if data.startswith("ad_edit:"):
        if not await _can_manage_ads(chat.id, user.id, is_group, context):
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
            ad = ads[actual_idx]
            title = _escape_html(ad.get("title") or f"AD #{actual_idx + 1}")
            await send_single_view(
                chat_id=chat.id,
                context=context,
                text=f"🖍 <b>Edit AD:</b> {title}\n\nWhat would you like to edit?",
                reply_markup=build_edit_choice_keyboard(actual_idx, page),
            )
        return

    if data.startswith("edit_field:"):
        if not await _can_manage_ads(chat.id, user.id, is_group, context):
            return
        parts = data.split(":")
        try:
            field = parts[1]
            actual_idx = int(parts[2])
            page = int(parts[3])
        except (IndexError, ValueError):
            return

        ads = load_ads()
        if not (0 <= actual_idx < len(ads)):
            await _open_edit_ads(chat.id, context, page=page)
            return

        context.user_data["ad_step"] = "editing_value"
        context.user_data["edit_idx"] = actual_idx
        context.user_data["edit_page"] = page
        context.user_data["edit_field"] = field

        prompt_msg = (
            "📝 Send the <b>new Title</b> for this AD (or send /cancel to abort):"
            if field == "title"
            else "📎 Send the <b>new Content</b> (text, emoji, symbol, .pdf, .doc, .mp3, .mp4, .jpg, etc.):"
        )
        await send_single_view(
            chat_id=chat.id,
            context=context,
            text=prompt_msg,
            reply_markup=build_close_view_keyboard(),
        )
        return

    # Delete ADs pagination & deletion
    if data.startswith("del_page:"):
        if not await _can_manage_ads(chat.id, user.id, is_group, context):
            return
        try:
            page = int(data.split(":", 1)[1])
        except ValueError:
            page = 0
        await _open_delete_ads(chat.id, context, page=page)
        return

    if data.startswith("ad_del:"):
        if not await _can_manage_ads(chat.id, user.id, is_group, context):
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
            status_text = "🗑 <b>AD deleted!</b>"
        else:
            status_text = "⚠️ AD already removed."

        text, page, total_pages = format_ads_page(ads, page, mode="del")
        start = page * 5
        chunk_len = min(5, max(0, len(ads) - start))
        await send_single_view(
            chat_id=chat.id,
            context=context,
            text=f"{status_text}\n\n{text}",
            reply_markup=build_ads_page_keyboard(
                chunk_len=chunk_len,
                page=page,
                total_pages=total_pages,
                action_prefix="ad_del",
                page_prefix="del_page",
                show_back_on_first=True,
            ),
        )
        return

    await clear_previous_messages(context, chat.id)
    await delete_msg_now(context, chat.id, query.message.message_id)
