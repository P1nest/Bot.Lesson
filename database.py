import sqlite3
import sqlite3
from datetime import datetime

# ОЦЕЙ БЛОК МАЄ БУТИ ТУТ НА ПОЧАТКУ ФАЙЛУ 👇
WEEK_DAYS_ORDER = {
    "Понеділок": 1, 
    "Вівторок": 2, 
    "Середа": 3, 
    "Четвер": 4, 
    "П’ятниця": 5, 
    "Субота": 6
}

# Підключення до бази
conn = sqlite3.connect("lessons.db", check_same_thread=False)
cursor = conn.cursor()

try:
    cursor.execute("ALTER TABLE bookings ADD COLUMN note TEXT")
    conn.commit()
except sqlite3.OperationalError:
    pass

cursor.execute("""
CREATE TABLE IF NOT EXISTS bookings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    username TEXT,
    first_name TEXT,
    date TEXT,
    hour INTEGER
)
""")

conn.commit()


cursor.execute("""
CREATE TABLE IF NOT EXISTS blocked_slots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date TEXT,
    hour INTEGER,
    reason TEXT
)
""")

conn.commit()


def add_booking(user_id, username, first_name, date, hour):
    cursor.execute(
        "INSERT INTO bookings(user_id, username, first_name, date, hour) VALUES(?,?,?,?,?)",
        (user_id, username, first_name, date, hour)
    )
    conn.commit()

def get_today_lessons(today):
    cursor.execute("""
        SELECT user_id, first_name, hour
        FROM bookings
        WHERE date=?
        ORDER BY hour
    """, (today,))
    return cursor.fetchall()

def get_booking_by_id(booking_id):
    cursor.execute("""
        SELECT user_id, first_name, date, hour
        FROM bookings
        WHERE id=?
    """, (booking_id,))
    return cursor.fetchone()

def delete_booking_admin_db(booking_id):
    cursor.execute(
        "DELETE FROM bookings WHERE id=?",
        (booking_id,)
    )

    conn.commit()

    print("Rows deleted:", cursor.rowcount)

def save_note(booking_id, note):

    cursor.execute(
        """
        UPDATE bookings
        SET note = ?
        WHERE id = ?
        """,
        (note, booking_id)
    )

    conn.commit()

def is_booked(date, hour):
    cursor.execute(
        "SELECT * FROM bookings WHERE date=? AND hour=?",
        (date, hour)
    )
    return cursor.fetchone() is not None


def get_user_bookings(user_id):
    """Отримує всі активні уроки конкретного учня з правильним сортуванням за днями тижня"""
    try:
        cursor.execute(
            "SELECT date, hour FROM bookings WHERE user_id=?",
            (user_id,)
        )
        raw_bookings = cursor.fetchall()
        
        # Сортуємо: спочатку за днем тижня, потім за годиною
        return sorted(
    raw_bookings,
    key=lambda x: (datetime.strptime(x[0], "%Y-%m-%d"), x[1])
    )
    except Exception as e:
        print(f"Помилка в get_user_bookings: {e}")
        return []


def get_booking_count(user_id):
    cursor.execute(
        "SELECT COUNT(*) FROM bookings WHERE user_id=?",
        (user_id,)
    )
    return cursor.fetchone()[0]

def delete_booking(user_id, date, hour):
    cursor.execute(
        "DELETE FROM bookings WHERE user_id=? AND date=? AND hour=?",
        (user_id, date, hour)
    )
    conn.commit()

def get_all_bookings():
    """Функція для адміна: повертає ВСІ записи, відсортовані за днями тижня та годинами"""
    cursor.execute("""
        SELECT id, first_name, username, date, hour
        FROM bookings
    """)
    raw_bookings = cursor.fetchall()
    
    try:
        # Сортуємо розклад для адміна хронологічно від Понеділка до Суботи
        return sorted(
    raw_bookings,
    key=lambda x: (datetime.strptime(x[3], "%Y-%m-%d"), x[4])
    )
    except Exception as e:
        print(f"Помилка сортування в get_all_bookings: {e}")
        return raw_bookings

def delete_booking_by_id(booking_id):
    cursor.execute(
        "DELETE FROM bookings WHERE id=?",
        (booking_id,)
    )
    conn.commit()



def get_statistics():
    cursor.execute("SELECT COUNT(*) FROM bookings")
    return cursor.fetchone()[0]

def get_all_users():
    cursor.execute("""
        SELECT DISTINCT user_id
        FROM bookings
    """)
    return [row[0] for row in cursor.fetchall()]


def get_booking(date, hour):
    cursor.execute("""
        SELECT id, user_id, first_name, username
        FROM bookings
        WHERE date=? AND hour=?
    """, (date, hour))

    return cursor.fetchone()

def block_slot(date, hour, reason="Зайнято"):
    cursor.execute("""
        INSERT INTO blocked_slots(date, hour, reason)
        VALUES(?,?,?)
    """, (date, hour, reason))
    conn.commit()


def unblock_slot(slot_id):
    cursor.execute("""
        DELETE FROM blocked_slots
        WHERE id=?
    """, (slot_id,))
    conn.commit()


def get_blocked_slot(date, hour):
    cursor.execute("""
        SELECT id, reason
        FROM blocked_slots
        WHERE date=? AND hour=?
    """, (date, hour))

    return cursor.fetchone()


def is_blocked(date, hour):
    cursor.execute("""
        SELECT 1
        FROM blocked_slots
        WHERE date=? AND hour=?
    """, (date, hour))

    return cursor.fetchone() is not None


def delete_booking_admin_db(booking_id):
    print("Booking:", get_booking_by_id(booking_id))
    print("Booking id:", booking_id)
    cursor.execute("""
        DELETE FROM bookings
        WHERE id=?
    """, (booking_id,))
    conn.commit()



def get_today_bookings(day_name):
    """
    Повертає всі записи на вказаний день тижня.
    Наприклад: 'Понеділок'
    """

    cursor.execute("""
        SELECT user_id, first_name, hour
        FROM bookings
        WHERE date=?
        ORDER BY hour
    """, (day_name,))

    return cursor.fetchall()

# Додай це в кінець файлу database.py

def get_lessons_count_by_date(date_str):
    """Повертає кількість заброньованих уроків на певну дату"""
    cursor.execute(
        "SELECT COUNT(*) FROM bookings WHERE date=?",
        (date_str,)
    )
    result = cursor.fetchone()
    return result[0] if result else 0

def get_today_reminder_lessons(today_date):
    """Отримує уроки на сьогодні для ранкової розсилки"""
    cursor.execute("""
        SELECT user_id, first_name, hour
        FROM bookings
        WHERE date=?
        ORDER BY hour
    """, (today_date,))
    return cursor.fetchall()