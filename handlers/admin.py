from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.constants import ChatMemberStatus, ChatType
from telegram.ext import ContextTypes
from database import add_stop_word, remove_stop_word, get_stop_words, get_banned_users
import errors


def get_main_menu_markup():
    """Клавиатура главного меню управления чатом"""
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📋 Список стоп-слов", callback_data="menu_list")],
        [InlineKeyboardButton("➕ Добавить стоп-слово", callback_data="menu_add")],
        [InlineKeyboardButton("🗑 Удалить стоп-слово", callback_data="menu_del_menu")],
        [InlineKeyboardButton("🛡 История банов", callback_data="menu_bans")],
    ])


async def handle_callback_query(update: Update, context: ContextTypes):
    query = update.callback_query
    await query.answer()
    data = query.data

    target_chat_id = context.user_data.get("active_chat_id")
    target_chat_title = context.user_data.get("active_chat_title")

    if not target_chat_id:
        await update.message.reply_text("⚠️ Сначала выберите чат. Зайдите в группу и отправьте `/setup`.")
        return

    if data == "menu_list":
        words = await get_stop_words(target_chat_id)
        if not words:
            text = f"📭 В чате *{target_chat_title}* пока нет стоп-слов."
        else:
            words_list = ", ".join(f"`{w}`" for w in words)
            text = f"📋 **Стоп-слова для *{target_chat_title}*:**\n{words_list}"

        keyboard = [[InlineKeyboardButton("🔙 Назад в меню", callback_data="menu_back")]]
        await query.edit_message_text(text, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(keyboard))

    elif data == "menu_add":
        context.user_data["waiting_for_word"] = True
        keyboard = [[InlineKeyboardButton("🔙 Отмена", callback_data="menu_back")]]
        await query.edit_message_text(
            f"💬 Отправьте следующим сообщением слово или фразу, которую хотите добавить в стоп-лист для *{target_chat_title}*:",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

    elif data == "menu_del_menu":
        words = await get_stop_words(target_chat_id)
        if not words:
            keyboard = [[InlineKeyboardButton("🔙 Назад в меню", callback_data="menu_back")]]
            await query.edit_message_text("📭 В этом чате нет стоп-слов для удаления.",
                                          reply_markup=InlineKeyboardMarkup(keyboard))
            return

        # Создаем кнопку удаления для каждого стоп-слова
        buttons = [[InlineKeyboardButton(f"❌ Удалить «{w}»", callback_data=f"del_{w}")] for w in words]
        buttons.append([InlineKeyboardButton("🔙 Назад в меню", callback_data="menu_back")])
        await query.edit_message_text("🗑 Выберите стоп-слово для удаления:", reply_markup=InlineKeyboardMarkup(buttons))

    elif data.startswith("del_"):
        word_to_del = data.replace("del_", "")
        await remove_stop_word(target_chat_id, word_to_del)

        # Обновляем список кнопок удаления
        words = await get_stop_words(target_chat_id)
        if not words:
            keyboard = [[InlineKeyboardButton("🔙 Назад в меню", callback_data="menu_back")]]
            await query.edit_message_text(f"✅ Слово `{word_to_del}` удалено. Больше стоп-слов нет.",
                                          parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(keyboard))
            return

        buttons = [[InlineKeyboardButton(f"❌ Удалить «{w}»", callback_data=f"del_{w}")] for w in words]
        buttons.append([InlineKeyboardButton("🔙 Назад в меню", callback_data="menu_back")])
        await query.edit_message_text(f"✅ Слово `{word_to_del}` удалено. Выберите следующее:", parse_mode="Markdown",
                                      reply_markup=InlineKeyboardMarkup(buttons))

    elif data == "menu_bans":
        banned_records = await get_banned_users(target_chat_id, limit=5)
        if not banned_records:
            text = f"📭 В чате *{target_chat_title}* нет записей о банах."
        else:
            text = f"🛡 **Последние забаненные в *{target_chat_title}*:**\n\n"
            for row in banned_records:
                username, banned_at, word, msg = row
                if len(msg) > 100:
                    msg = msg[:100] + "..."
                text += (
                    f"👤 **{username}** (`{banned_at}`)\n"
                    f"🔍 Триггер: `{word}`\n"
                    f"💬 Сообщение: *{msg}*\n"
                    f"-----------------------------------\n"
                )

        keyboard = [[InlineKeyboardButton("🔙 Назад в меню", callback_data="menu_back")]]
        await query.edit_message_text(text, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(keyboard))

    elif data == "menu_back":
        context.user_data["waiting_for_word"] = False
        await query.edit_message_text(
            f"⚙️ Меню управления чатом: *{target_chat_title}*\nВыберите действие:",
            parse_mode="Markdown",
            reply_markup=get_main_menu_markup()
        )


async def handle_pm_text_input(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Перехват текста в ЛС, если пользователь нажал 'Добавить стоп-слово'"""
    if update.effective_chat.type != "private":
        return

    if context.user_data.get("waiting_for_word"):
        target_chat_id = context.user_data.get("active_chat_id")
        target_chat_title = context.user_data.get("active_chat_title")

        if not target_chat_id:
            await update.message.reply_text("⚠️ Ошибка: чат не выбран. Начните с команды `/setup` в группе.")
            context.user_data["waiting_for_word"] = False
            return

        word = update.message.text.strip().lower()
        admin_name = update.effective_user.username or update.effective_user.full_name

        await add_stop_word(target_chat_id, target_chat_title, word, admin_name)
        context.user_data["waiting_for_word"] = False

        keyboard = InlineKeyboardMarkup([
            [InlineKeyboardButton("➕ Добавить еще", callback_data="menu_add")],
            [InlineKeyboardButton("🔙 В главное меню", callback_data="menu_back")]
        ])

        await update.message.reply_text(
            f"✅ Успешно добавлено стоп-слово: `{word}` для чата *{target_chat_title}*.",
            parse_mode="Markdown",
            reply_markup=keyboard
        )


async def cmd_setup(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat = update.effective_chat
    user = update.effective_user

    if chat.type == ChatType.PRIVATE:
        await update.message.reply_text(errors.NOT_CHANNEL_ERROR)
        return

    member = await chat.get_member(user.id)
    if member.status not in (ChatMemberStatus.ADMINISTRATOR, ChatMemberStatus.OWNER):
        await update.message.reply_text(errors.NOT_ADMIN_COMMAND_ERROR)
        return

    bot_user = await context.bot.get_me()
    deep_link = f"https://t.me/{bot_user.username}?start=chat_{chat.id}"

    keyboard = [[InlineKeyboardButton("⚙️ Настроить стоп-слова в ЛС", url=deep_link)]]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.message.reply_text(
        f"Настройка чата *{chat.title}*.\nНажмите кнопку ниже, чтобы перейти в личные сообщения с ботом:",
        parse_mode="Markdown",
        reply_markup=reply_markup
    )


async def start_private(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat = update.effective_chat
    if chat.type != ChatType.PRIVATE:
        return

    if context.args and context.args[0].startswith("chat_"):
        chat_id_str = context.args[0].replace("chat_", "")
        try:
            target_chat_id = int(chat_id_str)
            member = await context.bot.get_chat_member(target_chat_id, update.effective_user.id)
            if member.status not in (ChatMemberStatus.ADMINISTRATOR, ChatMemberStatus.OWNER):
                await update.message.reply_text(errors.DONT_HAVE_PERMISSIONS_ERROR)
                return

            target_chat = await context.bot.get_chat(target_chat_id)
            context.user_data["active_chat_id"] = target_chat_id
            context.user_data["active_chat_title"] = target_chat.title
            context.user_data["waiting_for_word"] = False

            await update.message.reply_text(
                f"✅ Выбран чат: *{target_chat.title}*.\n\n"
                f"Выберите действие в меню ниже:",
                parse_mode="Markdown",
                reply_markup=get_main_menu_markup()
            )
        except Exception as e:
            await update.message.reply_text(f"Не удалось подключиться к чату: {e}")
    else:
        await update.message.reply_text(
            "👋🏻 Привет! Я бот-модератор. Чтобы настроить группу, зайдите в неё и отправьте команду `/setup`.",
            parse_mode="Markdown"
        )
