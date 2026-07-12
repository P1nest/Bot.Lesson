from datetime import datetime, timedelta
import threading
import time

import telebot
from config import TOKEN

bot = telebot.TeleBot(TOKEN)
from telebot import types
import schedule

from database import *
from admin import *

import os

from config import TOKEN

broadcast_mode = set()
note_mode = {}

START_HOUR = 9
END_HOUR = 19

DAYS_UA = {
    "Monday": "Понеділок",
    "Tuesday": "Вівторок",
    "Wednesday": "Середа",
    "Thursday": "Четвер",
    "Friday": "П'ятниця",
    "Saturday": "Субота",
    "Sunday": "Неділя"
}
def format_date(date_str):
    lesson_date = datetime.strptime(date_str, "%Y-%m-%d")
    day = DAYS_UA[lesson_date.strftime("%A")]
    return f"{day} ({lesson_date.strftime('%d.%m')})"

def get_main_keyboard(user_id):

    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)

    markup.add("📅 Записатися")
    markup.add("📖 Мої уроки", "ℹ️ Інформація")

    if is_admin(user_id):
        markup.add("👨‍💼 Адмін")

    return markup

@bot.message_handler(commands=["start"])
def start(message):

    bot.send_message(
        message.chat.id,
        f"""
━━━━━━━━━━━━━━━━━━━━━━

🎓 <b>Lesson Booking</b>

Привіт, <b>{message.from_user.first_name}</b> 👋

Ласкаво просимо до системи запису на уроки.

📚 Тривалість уроку: <b>1 година</b>

🕘 Робочий час:
<b>09:00 – 19:00</b>

Оберіть потрібний пункт меню 👇

━━━━━━━━━━━━━━━━━━━━━━
""",
        parse_mode="HTML",
        reply_markup=get_main_keyboard(message.from_user.id)
    )

@bot.message_handler(func=lambda message: message.text == "📅 Записатися")
def booking(message):

    markup = types.InlineKeyboardMarkup(row_width=2)

    week = [
        ("Понеділок", "Monday"),
        ("Вівторок", "Tuesday"),
        ("Середа", "Wednesday"),
        ("Четвер", "Thursday"),
        ("П'ятниця", "Friday"),
        ("Субота", "Saturday")
    ]

    today = datetime.now()

    for ua_name, eng_name in week:

        for i in range(14):

            day = today + timedelta(days=i)

            if day.strftime("%A") == eng_name:

                markup.add(
                    types.InlineKeyboardButton(
                        text=ua_name,
                        callback_data=f"date_{day.strftime('%Y-%m-%d')}"
                    )
                )

                break

    bot.send_message(
        message.chat.id,
        "📅 Оберіть зручний день для уроку:",
        reply_markup=markup
    )

@bot.callback_query_handler(func=lambda call: call.data == "back_to_dates")
def back_to_dates(call):

    markup = types.InlineKeyboardMarkup(row_width=2)

    week = [
        ("Понеділок", "Monday"),
        ("Вівторок", "Tuesday"),
        ("Середа", "Wednesday"),
        ("Четвер", "Thursday"),
        ("П'ятниця", "Friday"),
        ("Субота", "Saturday")
    ]

    today = datetime.now()

    for ua_name, eng_name in week:

        for i in range(14):

            day = today + timedelta(days=i)

            if day.strftime("%A") == eng_name:

                markup.add(
                    types.InlineKeyboardButton(
                        text=ua_name,
                        callback_data=f"date_{day.strftime('%Y-%m-%d')}"
                    )
                )

                break

    bot.edit_message_text(
        "📅 Оберіть зручний день для уроку:",
        chat_id=call.message.chat.id,
        message_id=call.message.message_id,
        reply_markup=markup
    )

@bot.callback_query_handler(func=lambda call: call.data.startswith("date_"))
def choose_date(call):

    date = call.data.replace("date_", "")

    lesson_date = datetime.strptime(date, "%Y-%m-%d")
    pretty_day = DAYS_UA[lesson_date.strftime("%A")]

    markup = types.InlineKeyboardMarkup(row_width=3)
    buttons = []

    for hour in range(START_HOUR, END_HOUR):

        if is_booked(date, hour) or is_blocked(date, hour):
            continue

        buttons.append(
            types.InlineKeyboardButton(
                text=f"{hour:02d}:00",
                callback_data=f"book_{date}_{hour}"
            )
        )

    if buttons:
        markup.add(*buttons)
    else:
        markup.add(
            types.InlineKeyboardButton(
                "❌ Вільних годин немає",
                callback_data="no_slots"
            )
        )

    markup.add(
        types.InlineKeyboardButton(
            "⬅️ Назад до вибору дня",
            callback_data="back_to_dates"
        )
    )

    bot.edit_message_text(
        f"📅 <b>{pretty_day}</b>\n\nОберіть час:",
        chat_id=call.message.chat.id,
        message_id=call.message.message_id,
        parse_mode="HTML",
        reply_markup=markup
    )

@bot.callback_query_handler(func=lambda call: call.data == "no_slots")
def no_slots(call):

    bot.answer_callback_query(
        call.id,
        "На цей день немає вільних годин."
    )

@bot.callback_query_handler(func=lambda call: call.data.startswith("book_"))
def booking_confirm(call):

    _, date, hour = call.data.split("_")
    hour = int(hour)

    lesson_date = datetime.strptime(date, "%Y-%m-%d")
    pretty_day = DAYS_UA[lesson_date.strftime("%A")]

    markup = types.InlineKeyboardMarkup()

    markup.add(
        types.InlineKeyboardButton(
            "✅ Підтвердити",
            callback_data=f"confirm_{date}_{hour}"
        )
    )

    markup.add(
        types.InlineKeyboardButton(
            "❌ Назад",
            callback_data=f"date_{date}"
        )
    )

    bot.edit_message_text(
        f"""
📅 {pretty_day}

🕒 {hour:02d}:00 - {hour+1:02d}:00

Підтвердити запис?
""",
        chat_id=call.message.chat.id,
        message_id=call.message.message_id,
        reply_markup=markup
    )


@bot.callback_query_handler(func=lambda call: call.data.startswith("confirm_"))
def confirm(call):

    _, date, hour = call.data.split("_")
    hour = int(hour)

    lesson_date = datetime.strptime(date, "%Y-%m-%d")
    pretty_day = DAYS_UA[lesson_date.strftime("%A")]

    if is_booked(date, hour):
        bot.answer_callback_query(call.id, "❌ Цей час вже зайнятий.")
        return

    if is_blocked(date, hour):
        bot.answer_callback_query(call.id, "🔒 Цей час заблокований.")
        return

    if get_booking_count(call.from_user.id) >= 2:
        bot.answer_callback_query(call.id, "❌ Максимум 2 активні записи!")
        return

    add_booking(
        call.from_user.id,
        call.from_user.username,
        call.from_user.first_name,
        date,
        hour
    )

    username = (
        f"@{call.from_user.username}"
        if call.from_user.username
        else "немає username"
    )

    for admin_id in ADMINS:
        try:
            bot.send_message(
                admin_id,
                f"""
🔔 <b>Новий запис на урок!</b>

👤 Учень: <b>{call.from_user.first_name}</b>

📅 День: <b>{pretty_day}</b>

🕒 Час: <b>{hour:02d}:00 - {hour+1:02d}:00</b>

🆔 ID: <code>{call.from_user.id}</code>

📱 Username: <b>{username}</b>
""",
                parse_mode="HTML"
            )
        except Exception as e:
            print(e)

    bot.edit_message_text(
        f"""✅ Ви успішно записалися!

📅 {pretty_day}
🕒 {hour:02d}:00 - {hour+1:02d}:00
""",
        chat_id=call.message.chat.id,
        message_id=call.message.message_id
    )

    bot.answer_callback_query(
        call.id,
        "✅ Запис підтверджено!"
    )


@bot.message_handler(func=lambda message: message.text in ["📖 Мої уроки", "📖 Мої записи"])
def my_lessons(message):

    bookings = get_user_bookings(message.from_user.id)

    if not bookings:
        bot.send_message(
            message.chat.id,
            """
━━━━━━━━━━━━━━━━━━━━━━

📚 <b>Мої уроки</b>

У вас поки що немає активних записів.

Натисніть <b>«📅 Записатися»</b>, щоб обрати зручний час.

━━━━━━━━━━━━━━━━━━━━━━
""",
            parse_mode="HTML"
        )
        return

    for date, hour in bookings:

        pretty_day = format_date(date)

        markup = types.InlineKeyboardMarkup()

        markup.add(
            types.InlineKeyboardButton(
                "❌ Скасувати",
                callback_data=f"delete_{date}_{hour}"
            )
        )

        bot.send_message(
            message.chat.id,
            f"""
━━━━━━━━━━━━━━━━━━━━━━

📚 <b>Ваш урок</b>

📅 <b>{pretty_day}</b>

🕒 <b>{hour:02d}:00 - {hour+1:02d}:00</b>

📍 Статус: <b>Запис підтверджено ✅</b>

━━━━━━━━━━━━━━━━━━━━━━
""",
            parse_mode="HTML",
            reply_markup=markup
        )


@bot.callback_query_handler(func=lambda call: call.data.startswith("delete_"))
def delete_lesson(call):

    _, date, hour = call.data.split("_")
    hour = int(hour)

    delete_booking(
        call.from_user.id,
        date,
        hour
    )

    bot.answer_callback_query(
        call.id,
        "✅ Урок скасовано!"
    )

    bot.edit_message_text(
        """
✅ Запис успішно скасовано.

Будемо чекати вас знову 😊
""",
        chat_id=call.message.chat.id,
        message_id=call.message.message_id
    )

@bot.message_handler(commands=["admin"])
@bot.message_handler(
    func=lambda message: message.text in [
        "👨‍💼 Адмін",
        "👨‍💼 Адмін-панель",
        "/admin"
    ]
)
def admin(message):

    open_admin_panel(bot, message)


@bot.message_handler(func=lambda message: message.text == "📊 Статистика")
def admin_statistics(message):

    show_statistics(bot, message)


@bot.message_handler(func=lambda message: message.from_user.id in broadcast_mode)
def send_broadcast(message):

    users = get_all_users()

    total = len(users)
    success = 0
    failed = 0

    status = bot.send_message(
        message.chat.id,
        f"""
📢 Розсилка

Прогрес:

0/{total}
"""
    )

    for index, user_id in enumerate(users, start=1):

        try:

            bot.send_message(
                user_id,
                message.text,
                parse_mode="HTML"
            )

            success += 1

        except Exception:
            failed += 1

        if index % 5 == 0 or index == total:

            bot.edit_message_text(
                f"""
📢 Розсилка

Прогрес: {index}/{total}

✅ Надіслано: {success}
❌ Помилок: {failed}
""",
                chat_id=message.chat.id,
                message_id=status.message_id
            )

    broadcast_mode.remove(message.from_user.id)

    bot.edit_message_text(
        f"""
✅ <b>Розсилку завершено!</b>

👥 Усього користувачів: <b>{total}</b>

📨 Надіслано: <b>{success}</b>

❌ Не доставлено: <b>{failed}</b>
""",
        chat_id=message.chat.id,
        message_id=status.message_id,
        parse_mode="HTML"
    )


@bot.message_handler(commands=["cancel"])
def cancel_broadcast(message):

    if message.from_user.id in broadcast_mode:

        broadcast_mode.remove(message.from_user.id)

        bot.send_message(
            message.chat.id,
            "❌ Розсилку скасовано."
        )


@bot.message_handler(func=lambda message: message.text == "🏠 Головне меню")
def back_to_main(message):

    bot.send_message(
        message.chat.id,
        "🏠 Ви повернулися до головного меню.",
        reply_markup=get_main_keyboard(message.from_user.id)
    )


@bot.message_handler(func=lambda message: message.text == "📅 Розклад")
def teacher_schedule(message):

    if not is_admin(message.from_user.id):
        return

    markup = types.InlineKeyboardMarkup(row_width=2)

    week = [
        ("Понеділок", "Monday"),
        ("Вівторок", "Tuesday"),
        ("Середа", "Wednesday"),
        ("Четвер", "Thursday"),
        ("П'ятниця", "Friday"),
        ("Субота", "Saturday")
    ]

    today = datetime.now()

    for ua_name, eng_name in week:

        for i in range(14):

            day = today + timedelta(days=i)

            if day.strftime("%A") == eng_name:

                date = day.strftime("%Y-%m-%d")

                cursor.execute(
                    """
                    SELECT COUNT(*)
                    FROM bookings
                    WHERE date=?
                    """,
                    (date,)
                )

                lessons = cursor.fetchone()[0]

                if lessons == 0:
                    icon = "🟢"
                elif lessons <= 2:
                    icon = "🟡"
                else:
                    icon = "🔴"

                markup.add(
                    types.InlineKeyboardButton(
                        text=f"{icon} {ua_name}",
                        callback_data=f"schedule_{date}"
                    )
                )

                break

    bot.send_message(
        message.chat.id,
        "📅 Оберіть день",
        reply_markup=markup
    )


@bot.callback_query_handler(func=lambda call: call.data.startswith("schedule_"))
def open_schedule(call):
    
    bot.answer_callback_query(call.id)

    date = call.data.replace("schedule_", "")

    pretty_day = format_date(date)

    markup = types.InlineKeyboardMarkup(row_width=2)

    for hour in range(9, 19):

        lesson = get_booking(date, hour)
        blocked = get_blocked_slot(date, hour)

        if lesson:
            icon = "🔴"
            title = lesson[2]

        elif blocked:
            icon = "🔒"
            title = "Заблоковано"

        else:
            icon = "🟢"
            title = "Вільно"

        markup.add(
            types.InlineKeyboardButton(
                text=f"{icon} {hour:02d}:00 • {title}",
                callback_data=f"slot_{date}_{hour}"
            )
        )

    markup.add(
        types.InlineKeyboardButton(
            "⬅️ Назад",
            callback_data="admin_menu"
        )
    )

    bot.edit_message_text(
        f"📅 <b>{pretty_day}</b>",
        chat_id=call.message.chat.id,
        message_id=call.message.message_id,
        parse_mode="HTML",
        reply_markup=markup
    )


@bot.message_handler(func=lambda message: message.text == "📢 Розсилка")
def start_broadcast(message):

    if not is_admin(message.from_user.id):
        return

    broadcast_mode.add(message.from_user.id)

    bot.send_message(
        message.chat.id,
        "📢 Надішліть повідомлення для розсилки.\n\nДля скасування введіть /cancel."
    )

@bot.callback_query_handler(func=lambda call: call.data.startswith("slot_"))
def open_slot(call):

    _, date, hour = call.data.split("_")
    hour = int(hour)

    booking = get_booking(date, hour)
    blocked = get_blocked_slot(date, hour)

    markup = types.InlineKeyboardMarkup()

    if booking:

        booking_id, user_id, name, username = booking

        username_text = (
            f"@{username}"
            if username
            else "немає username"
        )

        
        markup.add(
            types.InlineKeyboardButton(
                "❌ Скасувати",
                callback_data=f"delete_{date}_{hour}"
            )
        )

        markup.add(
            types.InlineKeyboardButton(
                "📝 Нотатка",
                callback_data=f"note_{booking_id}"
            )
        )

        text = f"""
👤 <b>{name}</b>

📅 {format_date(date)}

🕒 {hour:02d}:00 - {hour+1:02d}:00

📱 {username_text}

🆔 <code>{user_id}</code>
"""

    elif blocked:

        block_id, reason = blocked

        markup.add(
            types.InlineKeyboardButton(
                "🔓 Розблокувати",
                callback_data=f"unblock_{block_id}"
            )
        )

        text = f"""
🔒 <b>Час заблоковано</b>

📅 {format_date(date)}

🕒 {hour:02d}:00 - {hour+1:02d}:00
"""

    else:

        markup.add(
            types.InlineKeyboardButton(
                "🔒 Заблокувати",
                callback_data=f"block_{date}_{hour}"
            )
        )

        text = f"""
🟢 <b>Вільний час</b>

📅 {format_date(date)}

🕒 {hour:02d}:00 - {hour+1:02d}:00
"""

    markup.add(
        types.InlineKeyboardButton(
            "⬅️ Назад",
            callback_data=f"schedule_{date}"
        )
    )

    bot.edit_message_text(
        text,
        chat_id=call.message.chat.id,
        message_id=call.message.message_id,
        parse_mode="HTML",
        reply_markup=markup
    )

@bot.callback_query_handler(func=lambda call: call.data.startswith("note_"))
def note_callback(call):

    booking_id = int(call.data.split("_")[1])

    msg = bot.send_message(
        call.message.chat.id,
        "📝 Напишіть нотатку:"
    )

    bot.register_next_step_handler(
        msg,
        save_note_handler,
        booking_id
    )


    bot.answer_callback_query(call.id)
def save_note_handler(message, booking_id):

    note = message.text

    save_note(booking_id, note)

    bot.send_message(
        message.chat.id,
        "✅ Нотатку збережено."
    )


@bot.callback_query_handler(func=lambda call: call.data.startswith("unblock_"))
def unblock_time(call):

    block_id = int(call.data.split("_")[1])

    unblock_slot(block_id)

    bot.answer_callback_query(
        call.id,
        "✅ Час розблоковано."
    )

    bot.edit_message_text(
        "✅ Час успішно розблоковано.\n\nПоверніться до розкладу.",
        chat_id=call.message.chat.id,
        message_id=call.message.message_id
    )


@bot.callback_query_handler(func=lambda call: call.data.startswith("block_"))
def block_time(call):

    _, date, hour = call.data.split("_")
    hour = int(hour)

    block_slot(date, hour)

    bot.answer_callback_query(
        call.id,
        "🔒 Час заблоковано"
    )

    bot.edit_message_text(
        f"""
🔒 <b>Час заблоковано</b>

📅 {format_date(date)}

🕒 {hour:02d}:00 - {hour+1:02d}:00
""",
        chat_id=call.message.chat.id,
        message_id=call.message.message_id,
        parse_mode="HTML"
    )


@bot.callback_query_handler(func=lambda call: call.data.startswith("delete_admin_"))
def admin_delete_booking_callback(call):

    booking_id = int(call.data.split("_")[2])

    booking = get_booking_by_id(booking_id)

    if not booking:
        bot.answer_callback_query(
            call.id,
            "Запис не знайдено."
        )
        return

    user_id, first_name, date, hour = booking

    delete_booking_admin_db(booking_id)

    try:
        bot.send_message(
            user_id,
            f"""
❌ <b>Ваш урок було скасовано викладачем.</b>

📅 <b>{format_date(date)}</b>

🕒 <b>{hour:02d}:00 - {hour+1:02d}:00</b>

Будь ласка, запишіться на інший час ❤️
""",
            parse_mode="HTML"
        )
    except Exception as e:
        print(e)

    bot.answer_callback_query(
        call.id,
        "✅ Урок скасовано."
    )

    markup = types.InlineKeyboardMarkup()

    
    markup.add(
        types.InlineKeyboardButton(
            "🔒 Заблокувати",
            callback_data=f"block_{date}_{hour}"
        )
    )

    markup.add(
        types.InlineKeyboardButton(
            "⬅️ Назад",
            callback_data=f"schedule_{date}"
        )
    )

    bot.edit_message_text(
        f"""
🟢 <b>Вільний час</b>

📅 {format_date(date)}

🕒 {hour:02d}:00 - {hour+1:02d}:00
""",
        chat_id=call.message.chat.id,
        message_id=call.message.message_id,
        parse_mode="HTML",
        reply_markup=markup
    )


@bot.message_handler(func=lambda message: message.text == "ℹ️ Інформація")
def information(message):

    markup = types.InlineKeyboardMarkup()

    markup.add(
        types.InlineKeyboardButton(
            "💬 Написати мені",
            url="https://t.me/Iryna_piekna"
        )
    )

    bot.send_message(
        message.chat.id,
        """
━━━━━━━━━━━━━━━━━━━━━━

ℹ️ <b>Інформація</b>

👨‍🏫 Індивідуальні онлайн-уроки англійської.

📚 Тривалість уроку:
<b>1 година</b>

🕘 Робочий час:
<b>09:00 – 19:00</b>

❓ Якщо виникли питання або потрібно перенести урок — натисніть кнопку нижче.

━━━━━━━━━━━━━━━━━━━━━━
""",
        parse_mode="HTML",
        reply_markup=markup
    )


def morning_reminder():

    today = datetime.now().strftime("%Y-%m-%d")

    lessons = get_today_lessons(today)

    for user_id, name, hour in lessons:

        try:

            bot.send_message(
                user_id,
                f"""
━━━━━━━━━━━━━━━━━━━━━━

🌅 <b>Доброго ранку, {name}!</b>

Нагадуємо, що сьогодні у вас запланований урок.

🕒 <b>Початок уроку:</b> {hour:02d}:00

Будь ласка, не запізнюйтесь 😊

━━━━━━━━━━━━━━━━━━━━━━
""",
                parse_mode="HTML"
            )

        except Exception as e:
            print(f"Помилка надсилання нагадування: {e}")


schedule.every().day.at("09:00").do(morning_reminder)


def scheduler_loop():

    print("✅ Планувальник запущений")

    while True:
        schedule.run_pending()
        time.sleep(30)


threading.Thread(
    target=scheduler_loop,
    daemon=True
).start()

@bot.message_handler(commands=["start"])
def start(message):

    bot.send_message(
        message.chat.id,
        f"""
━━━━━━━━━━━━━━━━━━━━━━

🎓 <b>Lesson Booking</b>

Привіт, <b>{message.from_user.first_name}</b> 👋

Ласкаво просимо до системи запису на уроки.

📚 Тривалість уроку: <b>1 година</b>

🕘 Робочий час:
<b>09:00 – 19:00</b>

Оберіть потрібний пункт меню 👇

━━━━━━━━━━━━━━━━━━━━━━
""",
        parse_mode="HTML",
        reply_markup=get_main_keyboard(message.from_user.id)
    )


@bot.message_handler(commands=["admin"])
@bot.message_handler(
    func=lambda message: message.text in [
        "👨‍💼 Адмін",
        "👨‍💼 Адмін-панель"
    ]
)
def admin(message):

    open_admin_panel(bot, message)


@bot.message_handler(func=lambda message: message.text == "📊 Статистика")
def admin_statistics(message):

    show_statistics(bot, message)


@bot.message_handler(commands=["cancel"])
def cancel_broadcast(message):

    if message.from_user.id in broadcast_mode:

        broadcast_mode.remove(message.from_user.id)

        bot.send_message(
            message.chat.id,
            "❌ Розсилку скасовано."
        )


@bot.message_handler(func=lambda message: message.text == "🏠 Головне меню")
def back_to_main(message):

    bot.send_message(
        message.chat.id,
        "🏠 Ви повернулися до головного меню.",
        reply_markup=get_main_keyboard(message.from_user.id)
    )


@bot.message_handler(func=lambda message: message.from_user.id in broadcast_mode)
def send_broadcast(message):

    users = get_all_users()

    success = 0
    failed = 0

    for user_id in users:

        try:
            bot.send_message(
                user_id,
                message.text,
                parse_mode="HTML"
            )
            success += 1

        except Exception:
            failed += 1

    broadcast_mode.remove(message.from_user.id)

    bot.send_message(
        message.chat.id,
        f"""
✅ <b>Розсилку завершено!</b>

👥 Усього: <b>{len(users)}</b>

📨 Надіслано: <b>{success}</b>

❌ Помилки: <b>{failed}</b>
""",
        parse_mode="HTML"
    )


def start_polling():
    print("🤖 Бот успішно запущений!")

    while True:
        try:
            bot.infinity_polling(
                skip_pending=True,
                timeout=30,
                long_polling_timeout=30
            )
        except Exception as e:
            print("\nПОМИЛКА:")
            print(type(e).__name__)
            print(e)


if __name__ == "__main__":
    start_polling()