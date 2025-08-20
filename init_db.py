import sqlite3
from werkzeug.security import generate_password_hash
import os

os.makedirs("instance", exist_ok=True)

conn = sqlite3.connect("instance/app.db")
c = conn.cursor()

# Users table
c.execute("""
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT UNIQUE NOT NULL,
    password TEXT NOT NULL,
    role TEXT NOT NULL
)
""")

# Students table
c.execute("""
CREATE TABLE IF NOT EXISTS students (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    first_name TEXT,
    last_name TEXT,
    email TEXT UNIQUE,
    dob TEXT,
    course TEXT,
    year TEXT,
    phone TEXT,
    address TEXT,
    user_id INTEGER,
    FOREIGN KEY(user_id) REFERENCES users(id)
)
""")

# Default admin user
admin_email = "admin@example.com"
admin_pass = generate_password_hash("admin123")

c.execute("SELECT * FROM users WHERE email=?", (admin_email,))
if not c.fetchone():
    c.execute("INSERT INTO users (email, password, role) VALUES (?, ?, ?)",
              (admin_email, admin_pass, "admin"))
    print("✅ Admin user created: admin@example.com / admin123")

conn.commit()
conn.close()
