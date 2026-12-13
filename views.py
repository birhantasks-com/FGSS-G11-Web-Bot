import asyncio
from telegram.ext import ContextTypes

from config import (
    AUTO_DELETE_SECONDS,
    DELETE_TASKS,
    LAST_MENU_MESSAGE,
    LAST_VIEW_MESSAGE,
)
from database import get_saved_group_id, is_user_admin, welcome_text
from keyboard import build_dm_reply_keyboard, build_group_reply_keyboard


def cancel_scheduled_delete(chat_id: int, message_id: int) -> None:
    task = DELETE_TASKS.pop((chat_id, message_id), None)
    if task and not task.done():
        task.cancel()


async def delete_msg_now(context: ContextTypes.DEFAULT_TYPE, chat_id: int, message_id: int) -> None:
    cancel_scheduled_delete(chat_id, message_id)
    try:
        await context.bot.delete_message(chat_id=chat_id, message_id=message_id)
    except Exception:
        pass
    if LAST_VIEW_MESSAGE.get(chat_id) == message_id:
        LAST_VIEW_MESSAGE.pop(chat_id, None)
    if LAST_MENU_MESSAGE.get(chat_id) == message_id:
        LAST_MENU_MESSAGE.pop(chat_id, None)


async def clear_previous_messages(
    context: ContextTypes.DEFAULT_TYPE,
    chat_id: int,
    extra_msg_id: int | None = None,
) -> None:
    old_view_id = LAST_VIEW_MESSAGE.pop(chat_id, None)
    if old_view_id:
        await delete_msg_now(context, chat_id, old_view_id)
    if extra_msg_id:
        await delete_msg_now(context, chat_id, extra_msg_id)


async def _auto_delete_worker(
    context: ContextTypes.DEFAULT_TYPE,
    chat_id: int,
    message_id: int,
    delay: int,
    return_menu: bool = True,
) -> None:
    try:
        await asyncio.sleep(delay)
    except asyncio.CancelledError:
        return
    finally:
        DELETE_TASKS.pop((chat_id, message_id), None)

    try:
        await context.bot.delete_message(chat_id=chat_id, message_id=message_id)
    except Exception:
        pass

    if LAST_VIEW_MESSAGE.get(chat_id) == message_id:
        LAST_VIEW_MESSAGE.pop(chat_id, None)

    if return_menu:
        saved_gid = get_saved_group_id()
        is_group = chat_id < 0 or (saved_gid is not None and chat_id == saved_gid)
        if is_group:
            await place_group_menu_at_bottom(chat_id, context, full_welcome=False)


def schedule_auto_delete(
    context: ContextTypes.DEFAULT_TYPE,
    chat_id: int,
    message_id: int,
    delay: int = AUTO_DELETE_SECONDS,
    return_menu: bool = True,
) -> None:
    cancel_scheduled_delete(chat_id, message_id)
    task = asyncio.create_task(
        _auto_delete_worker(context, chat_id, message_id, delay, return_menu=return_menu)
    )
    DELETE_TASKS[(chat_id, message_id)] = task


async def place_group_menu_at_bottom(
    chat_id: int,
    context: ContextTypes.DEFAULT_TYPE,
    full_welcome: bool = True,
) -> None:
    old_menu_id = LAST_MENU_MESSAGE.pop(chat_id, None)
    if old_menu_id:
        await delete_msg_now(context, chat_id, old_menu_id)

    text = welcome_text() if full_welcome else "📌 *Main Menu*"
    sent = await context.bot.send_message(
        chat_id=chat_id,
        text=text,
        parse_mode="Markdown",
        reply_markup=build_group_reply_keyboard(),
    )
    LAST_MENU_MESSAGE[chat_id] = sent.message_id


async def send_main_menu(
    chat_id: int,
    user_id: int,
    is_group: bool,
    context: ContextTypes.DEFAULT_TYPE,
    full_welcome: bool = False,
) -> None:
    await clear_previous_messages(context, chat_id)

    if is_group:
        await place_group_menu_at_bottom(chat_id, context, full_welcome=full_welcome)
        return

    old_menu_id = LAST_MENU_MESSAGE.pop(chat_id, None)
    if old_menu_id:
        await delete_msg_now(context, chat_id, old_menu_id)

    saved_gid = get_saved_group_id()
    is_admin = await is_user_admin(saved_gid, user_id, context) if saved_gid else False

    text = welcome_text() if full_welcome else "🏠 *Main Menu*"
    sent = await context.bot.send_message(
        chat_id=chat_id,
        text=text,
        parse_mode="Markdown",
        reply_markup=build_dm_reply_keyboard(is_admin=is_admin),
    )
    LAST_MENU_MESSAGE[chat_id] = sent.message_id


async def send_single_view(
    chat_id: int,
    context: ContextTypes.DEFAULT_TYPE,
    text: str,
    reply_markup=None,
    auto_delete: bool = True,
    return_menu: bool = True,
) -> None:
    await clear_previous_messages(context, chat_id)

    sent = await context.bot.send_message(
        chat_id=chat_id,
        text=text,
        parse_mode="Markdown",
        reply_markup=reply_markup,
    )
    LAST_VIEW_MESSAGE[chat_id] = sent.message_id

    if auto_delete:
        schedule_auto_delete(
            context=context,
            chat_id=chat_id,
            message_id=sent.message_id,
            delay=AUTO_DELETE_SECONDS,
            return_menu=return_menu,
        )
