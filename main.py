import logging
import os
from telegram.ext import ApplicationBuilder, CommandHandler, CallbackQueryHandler, MessageHandler, filters
from dotenv import load_dotenv

from database import init_db
from handlers.admin import (
    cmd_setup,
    start_private,
    handle_callback_query,
    handle_pm_text_input
)
from handlers.moderation import check_spam

load_dotenv()
BOT_TOKEN = os.getenv('BOT_TOKEN')

WEBHOOK_HOST = os.getenv('WEBHOOK_HOST', "127.0.0.1")
WEBHOOK_PATH = f"/bot/{BOT_TOKEN}"
WEBHOOK_URL = f"{WEBHOOK_HOST}{WEBHOOK_PATH}"
PORT = int(os.getenv('PORT', 8080))


async def post_init(application):
    await init_db()
    logging.info("Database created")


def main():
    if not BOT_TOKEN:
        raise ValueError("BOT_TOKEN must be set")

    logging.basicConfig(
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        level=logging.INFO
    )

    application = ApplicationBuilder().token(BOT_TOKEN).post_init(post_init).build()

    application.add_handler(CommandHandler("setup", cmd_setup))
    application.add_handler(CommandHandler("start", start_private, filters=filters.ChatType.PRIVATE))

    application.add_handler(CallbackQueryHandler(handle_callback_query))

    application.add_handler(MessageHandler(filters.TEXT & filters.ChatType.PRIVATE & (~filters.COMMAND), handle_pm_text_input))

    application.add_handler(MessageHandler(filters.TEXT & (~filters.COMMAND), check_spam))

    use_webhook = os.getenv("USE_WEBHOOK", "false").lower() == "true"

    if use_webhook:
        logging.info(f"Запуск бота через Webhook на порту {PORT}...")
        application.run_webhook(
            listen="0.0.0.0",
            port=PORT,
            url_path=WEBHOOK_PATH,
            webhook_url=WEBHOOK_URL
        )
    else:
        logging.info("Запуск бота через Polling...")
        application.run_polling()


if __name__ == "__main__":
    main()
