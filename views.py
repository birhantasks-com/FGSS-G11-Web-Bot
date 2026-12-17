from telegram import InlineKeyboardMarkup
from telegram.constants import ParseMode
from telegram.ext import ContextTypes

from config import BOT_USERNAME, DA_GROUP_URL, GRIEVANCE_URL, LAST_MENU_MESSAGE, LAST_VIEW_MESSAGE
from database import get_saved_group_id, is_user_admin
from keyboard import build_dm_main_keyboard, build_group_inline_keyboard

ABOUT_US_TEXT = (
    "ስለ እኛ (About Us) – T.G Bot\n\n"
    "እንኳን ወደ T.G Bot በደህና መጡ!"
    "🤖 T.G Bot በFGSS ለ11ኛ ክፍል Web Development ተማሪዎች "
    "የተዘጋጀ ዘመናዊ ቻትቦት ነው። ዓላማችን በቴክኖሎጂ እገዛ ቀላል፣ ፈጣንና ጠቃሚ የመረጃ ልውውጥ ማቅረብ ነው። 💻"
)

RULES_TEXT = (
    "📌 የ T.G Bot ህጎች (Rules)\n\n"
    "1. ለቦቱ ግልጽና ትክክለኛ ጥያቄዎችን ያቅርቡ።\n"
    "2. አግባብ የሌላቸውን ወይም አፀያፊ ቃላትን አይጠቀሙ።\n"
    "3. ቦቱን ለትምህርትና ለጠቃሚ መረጃ ፍለጋ ይጠቀሙ።\n"
    "4. የሌሎችን ግላዊነት ያክብሩ።\n"
    "5. የቦቱን ምላሽ በጥንቃቄ ያንብቡ እና ያረጋግጡ።\n"
    "6. ቦቱን በአግባቡና በኃላፊነት ይጠቀሙ።\n\n"
    "🙏 T.G Botን ስለተጠቀሙ እናመሰግናለን!"
)


async def delete_msg_now(context: ContextTypes.DEFAULT_TYPE, chat_id: int, message_id: int | None) -> None:
    if not message_id:
        return
    try:
        await context.bot.delete_message(chat_id=chat_id, message_id=message_id)
    except Exception:
        pass


async def clear_previous_messages(
    context: ContextTypes.DEFAULT_TYPE,
    chat_id: int,
    extra_msg_id: int | None = None,
) -> None:
    prev_id = LAST_VIEW_MESSAGE.pop(chat_id, None)
    await delete_msg_now(context, chat_id, prev_id)
    if extra_msg_id and extra_msg_id != prev_id:
        await delete_msg_now(context, chat_id, extra_msg_id)


async def send_single_view(
    chat_id: int,
    context: ContextTypes.DEFAULT_TYPE,
    text: str,
    reply_markup: InlineKeyboardMarkup | None = None,
    parse_mode: str | None = ParseMode.HTML,
) -> None:
    await clear_previous_messages(context, chat_id)
    sent = await context.bot.send_message(
        chat_id=chat_id,
        text=text,
        reply_markup=reply_markup,
        parse_mode=parse_mode,
        disable_web_page_preview=True,
    )
    LAST_VIEW_MESSAGE[chat_id] = sent.message_id


async def send_ad_media_view(
    chat_id: int,
    context: ContextTypes.DEFAULT_TYPE,
    ad: dict,
    caption_html: str,
    reply_markup: InlineKeyboardMarkup,
) -> None:
    await clear_previous_messages(context, chat_id)
    media_type = ad.get("media_type")
    file_id = ad.get("file_id")

    try:
        if media_type == "photo" and file_id:
            sent = await context.bot.send_photo(
                chat_id=chat_id,
                photo=file_id,
                caption=caption_html,
                parse_mode=ParseMode.HTML,
                reply_markup=reply_markup,
            )
        elif media_type == "video" and file_id:
            sent = await context.bot.send_video(
                chat_id=chat_id,
                video=file_id,
                caption=caption_html,
                parse_mode=ParseMode.HTML,
                reply_markup=reply_markup,
            )
        elif media_type == "audio" and file_id:
            sent = await context.bot.send_audio(
                chat_id=chat_id,
                audio=file_id,
                caption=caption_html,
                parse_mode=ParseMode.HTML,
                reply_markup=reply_markup,
            )
        elif media_type == "voice" and file_id:
            sent = await context.bot.send_voice(
                chat_id=chat_id,
                voice=file_id,
                caption=caption_html,
                parse_mode=ParseMode.HTML,
                reply_markup=reply_markup,
            )
        elif media_type == "document" and file_id:
            sent = await context.bot.send_document(
                chat_id=chat_id,
                document=file_id,
                caption=caption_html,
                parse_mode=ParseMode.HTML,
                reply_markup=reply_markup,
            )
        else:
            sent = await context.bot.send_message(
                chat_id=chat_id,
                text=caption_html,
                parse_mode=ParseMode.HTML,
                reply_markup=reply_markup,
                disable_web_page_preview=True,
            )
        LAST_VIEW_MESSAGE[chat_id] = sent.message_id
    except Exception:
        await send_single_view(
            chat_id=chat_id,
            context=context,
            text=caption_html,
            reply_markup=reply_markup,
            parse_mode=ParseMode.HTML,
        )


async def send_main_menu(
    chat_id: int,
    user_id: int,
    is_group: bool,
    context: ContextTypes.DEFAULT_TYPE,
    full_welcome: bool = True,
) -> None:
    if is_group:
        old_menu_id = LAST_MENU_MESSAGE.pop(chat_id, None)
        await delete_msg_now(context, chat_id, old_menu_id)
        group_text = (
            "👋 <b>Welcome to FGSS G11 Web Bot!</b>\n\nUse the buttons below:"
            if full_welcome
            else "🏠 <b>FGSS G11 Web Bot Menu</b>"
        )
        sent = await context.bot.send_message(
            chat_id=chat_id,
            text=group_text,
            parse_mode=ParseMode.HTML,
            reply_markup=build_group_inline_keyboard(BOT_USERNAME, GRIEVANCE_URL, DA_GROUP_URL),
        )
        LAST_MENU_MESSAGE[chat_id] = sent.message_id
        return

    saved_gid = get_saved_group_id()
    admin_flag = bool(saved_gid and await is_user_admin(saved_gid, user_id, context))
    dm_text = (
        "👋 <b>Welcome to FGSS G11 Web Bot!</b>\n\nChoose an option from the menu below:"
        if full_welcome
        else "📌 <b>Main Menu</b>"
    )
    await context.bot.send_message(
        chat_id=chat_id,
        text=dm_text,
        parse_mode=ParseMode.HTML,
        reply_markup=build_dm_main_keyboard(admin_flag),
    )
