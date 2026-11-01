import logging
import os
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    filters,
    PicklePersistence)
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
persistence = PicklePersistence(filepath="bot_persistence")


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

    application = ApplicationBuilder().token(BOT_TOKEN).persistence(persistence).post_init(post_init).build()

    application.add_handler(CommandHandler("setup", cmd_setup))
    application.add_handler(CommandHandler("start", start_private, filters=filters.ChatType.PRIVATE))

    application.add_handler(CallbackQueryHandler(handle_callback_query))

    application.add_handler(
        MessageHandler(filters.TEXT & filters.ChatType.PRIVATE & (~filters.COMMAND), handle_pm_text_input))

    application.add_handler(MessageHandler(filters.TEXT & (~filters.COMMAND), check_spam))

    logging.info("Запуск бота через Polling...")
    application.run_polling()


if __name__ == "__main__":
    main()
