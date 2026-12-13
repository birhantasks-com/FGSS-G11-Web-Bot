import logging
from telegram.ext import ApplicationBuilder, CallbackQueryHandler, CommandHandler, MessageHandler, filters

from config import TOKEN
from handler import add_ad_cmd, cancel_cmd, del_ad_cmd, handle_callback, on_text_message, start_cmd

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)


def main() -> None:
    if not TOKEN or TOKEN == "PUT_YOUR_REAL_BOT_TOKEN_HERE":
        raise RuntimeError("Put your real bot token inside BOT_TOKEN environment variable.")

    app = ApplicationBuilder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start_cmd))
    app.add_handler(CommandHandler("menu", start_cmd))
    app.add_handler(CommandHandler("addad", add_ad_cmd))
    app.add_handler(CommandHandler("delad", del_ad_cmd))
    app.add_handler(CommandHandler("cancel", cancel_cmd))

    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_text_message))
    app.add_handler(CallbackQueryHandler(handle_callback))

    print("FGSS G11 Web Dev.t Bot is running...")
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()