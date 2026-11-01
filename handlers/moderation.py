from telegram import Update
from telegram.constants import ChatMemberStatus, ChatType
from telegram.ext import ContextTypes
from database import log_banned_user, get_stop_words


async def check_spam(update: Update, context: ContextTypes):
    message = update.message
    if not message or not message.text:
        return

    chat = message.chat
    if chat.type not in (ChatType.GROUP, ChatType.SUPERGROUP):
        return

    user = message.from_user
    try:
        member = await chat.get_member(user.id)
        if member.status in (ChatMemberStatus.ADMINISTRATOR, ChatMemberStatus.OWNER):
            return
    except Exception:
        pass

    stop_words = await get_stop_words(chat.id)
    if not stop_words:
        return

    text = message.text.lower()
    found_word = next((word for word in stop_words if word in text), None)

    if found_word:
        try:
            await message.delete()

            await log_banned_user(
                chat_id=chat.id,
                user_id=user.id,
                username=user.username or user.full_name,
                triggered_word=found_word,
                message=message.text
            )

            await chat.ban_member(user.id)
        except Exception as e:
            print(f"Ошибка модерации: {e}")
