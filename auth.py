import mysql.connector

def connect_db():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="Nikk@001",
        database="attendance_db"
    )

def login(username, password):
    conn = connect_db()
    c = conn.cursor()

    c.execute("SELECT * FROM users WHERE username=%s AND password=%s",
              (username, password))

    user = c.fetchone()
    conn.close()

    return user is not None