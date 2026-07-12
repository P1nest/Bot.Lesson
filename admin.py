from telebot import types
from database import *

ADMINS = [
    1071989826,
    746844839
]


def is_admin(user_id):
    return user_id in ADMINS


def open_admin_panel(bot, message):

    if not is_admin(message.from_user.id):
        bot.send_message(
            message.chat.id,
            "⛔ У вас немає доступу."
        )
        return

    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)

    markup.row(
        "📅 Розклад",
        "📊 Статистика"
    )

    markup.row(
        "📢 Розсилка"
    )

    markup.row(
        "🏠 Головне меню"
    )

    bot.send_message(
        message.chat.id,
        "👨‍💼 Адмін-панель",
        reply_markup=markup
    )


def show_statistics(bot, message):

    if not is_admin(message.from_user.id):
        return

    total = get_statistics()

    bot.send_message(
        message.chat.id,
        f"""
📊 <b>Статистика</b>

📚 Усього записів:
<b>{total}</b>
""",
        parse_mode="HTML"
    )


def delete_booking_callback(bot, call):

    if not is_admin(call.from_user.id):
        bot.answer_callback_query(
            call.id,
            "Немає доступу."
        )
        return

    booking_id = int(call.data.split("_")[2])

    booking = get_booking_by_id(booking_id)

    if not booking:
        bot.answer_callback_query(
            call.id,
            "Запис не знайдено."
        )
        return

    delete_booking_admin_db(booking_id)

    bot.edit_message_text(
        "✅ Запис успішно скасовано адміністратором.",
        chat_id=call.message.chat.id,
        message_id=call.message.message_id
    )

    bot.answer_callback_query(
        call.id,
        "Урок скасовано."
    )