import mysql.connector

# ================= DB CONNECTION =================
def connect_db():
    return mysql.connector.connect(
        host="localhost",
        user="root",        # change if needed
        password="Nikk@001",        # add your password
        database="attendance_db"
    )

# ================= CREATE TABLES =================
def create_db():
    conn = connect_db()
    c = conn.cursor()
    c.execute("create database if not exists attendance_db")

    c.execute("""
    CREATE TABLE IF NOT EXISTS attendance (
        id INT AUTO_INCREMENT PRIMARY KEY,
        name VARCHAR(100),
        time VARCHAR(50)
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INT AUTO_INCREMENT PRIMARY KEY,
        username VARCHAR(50),
        password VARCHAR(50)
    )
    """)

    # Default admin (avoid duplicate)
    c.execute("SELECT * FROM users WHERE id = 1")
    if not c.fetchone():
        c.execute("INSERT INTO users (id, username, password) VALUES (1, 'admin', 'admin123')")

    conn.commit()
    conn.close()

# ================= INSERT ATTENDANCE =================
def mark_attendance(name, time):
    conn = connect_db()
    c = conn.cursor()

    c.execute("INSERT INTO attendance (name, time) VALUES (%s, %s)", (name, time))

    conn.commit()
    conn.close()

# ================= FETCH DATA =================
def get_attendance():
    conn = connect_db()
    c = conn.cursor()

    c.execute("SELECT name, time FROM attendance")
    data = c.fetchall()

    conn.close()
    return data