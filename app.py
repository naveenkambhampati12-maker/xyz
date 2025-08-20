from flask import Flask, render_template, request, redirect, url_for, flash, session, send_file
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3, os, csv
from io import StringIO
from datetime import datetime

app = Flask(__name__)
app.secret_key = "supersecretkey"  # change this in production!

DATABASE = os.path.join("instance", "app.db")

def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


# ---------- AUTH ----------
@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]

        con = get_db()
        cur = con.cursor()
        cur.execute("SELECT * FROM users WHERE email=?", (email,))
        user = cur.fetchone()
        con.close()

        if user and check_password_hash(user["password"], password):
            session["user_id"] = user["id"]
            session["role"] = user["role"]
            session["email"] = user["email"]

            if user["role"] == "admin":
                return redirect(url_for("admin_dashboard"))
            else:
                return redirect(url_for("student_dashboard"))
        else:
            flash("Invalid credentials", "danger")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# ---------- ADMIN DASHBOARD ----------
@app.route("/admin")
def admin_dashboard():
    if session.get("role") != "admin":
        return redirect(url_for("login"))
    return render_template("dashboard_admin.html")


@app.route("/students")
def students():
    if session.get("role") != "admin":
        return redirect(url_for("login"))

    con = get_db()
    students = con.execute("SELECT * FROM students").fetchall()
    con.close()
    return render_template("students.html", students=students)


@app.route("/student/add", methods=["GET", "POST"])
def add_student():
    if session.get("role") != "admin":
        return redirect(url_for("login"))

    if request.method == "POST":
        first = request.form["first_name"]
        last = request.form["last_name"]
        email = request.form["email"]
        dob = request.form["dob"]
        course = request.form["course"]
        year = request.form["year"]
        phone = request.form["phone"]
        address = request.form["address"]

        con = get_db()
        cur = con.cursor()
        cur.execute("""INSERT INTO students
            (first_name,last_name,email,dob,course,year,phone,address)
            VALUES (?,?,?,?,?,?,?,?)""",
            (first,last,email,dob,course,year,phone,address))
        con.commit()

        # Optionally create user login
        if "create_login" in request.form:
            pw = generate_password_hash("changeme123")
            cur.execute("INSERT INTO users (email,password,role) VALUES (?,?,?)", (email, pw, "student"))
            user_id = cur.lastrowid
            cur.execute("UPDATE students SET user_id=? WHERE email=?", (user_id,email))
            con.commit()

        con.close()
        flash("Student added successfully","success")
        return redirect(url_for("students"))

    return render_template("student_form.html")


@app.route("/student/edit/<int:id>", methods=["GET","POST"])
def edit_student(id):
    if session.get("role") != "admin":
        return redirect(url_for("login"))

    con = get_db()
    cur = con.cursor()
    if request.method == "POST":
        cur.execute("""UPDATE students SET first_name=?, last_name=?, email=?, dob=?, course=?, year=?, phone=?, address=? WHERE id=?""",
                    (request.form["first_name"], request.form["last_name"], request.form["email"], request.form["dob"],
                     request.form["course"], request.form["year"], request.form["phone"], request.form["address"], id))
        con.commit()
        con.close()
        flash("Student updated","success")
        return redirect(url_for("students"))

    student = cur.execute("SELECT * FROM students WHERE id=?", (id,)).fetchone()
    con.close()
    return render_template("student_form.html", student=student)


@app.route("/student/delete/<int:id>")
def delete_student(id):
    if session.get("role") != "admin":
        return redirect(url_for("login"))

    con = get_db()
    con.execute("DELETE FROM students WHERE id=?", (id,))
    con.commit()
    con.close()
    flash("Student deleted","warning")
    return redirect(url_for("students"))


# ---------- CSV IMPORT ----------
@app.route("/import_csv", methods=["GET","POST"])
def import_csv():
    if session.get("role") != "admin":
        return redirect(url_for("login"))

    if request.method == "POST":
        file = request.files["csvfile"]
        if not file.filename.endswith(".csv"):
            flash("Please upload a CSV file","danger")
            return redirect(url_for("import_csv"))

        stream = StringIO(file.stream.read().decode("UTF8"))
        reader = csv.DictReader(stream)

        con = get_db()
        cur = con.cursor()
        for row in reader:
            cur.execute("SELECT * FROM students WHERE email=?", (row["email"],))
            exists = cur.fetchone()
            if exists:
                cur.execute("""UPDATE students SET first_name=?,last_name=?,dob=?,course=?,year=?,phone=?,address=? WHERE email=?""",
                            (row["first_name"],row["last_name"],row["dob"],row["course"],row["year"],row["phone"],row["address"],row["email"]))
            else:
                cur.execute("""INSERT INTO students (first_name,last_name,email,dob,course,year,phone,address) 
                               VALUES (?,?,?,?,?,?,?,?)""",
                            (row["first_name"],row["last_name"],row["email"],row["dob"],row["course"],row["year"],row["phone"],row["address"]))

                if "create_login" in request.form:
                    pw = generate_password_hash("changeme123")
                    cur.execute("INSERT INTO users (email,password,role) VALUES (?,?,?)", (row["email"], pw, "student"))
                    user_id = cur.lastrowid
                    cur.execute("UPDATE students SET user_id=? WHERE email=?", (user_id,row["email"]))

        con.commit()
        con.close()
        flash("CSV imported successfully","success")
        return redirect(url_for("students"))

    return render_template("import_csv.html")


# ---------- STUDENT DASHBOARD ----------
@app.route("/student")
def student_dashboard():
    if session.get("role") != "student":
        return redirect(url_for("login"))

    email = session["email"]
    con = get_db()
    student = con.execute("SELECT * FROM students WHERE email=?", (email,)).fetchone()
    con.close()
    return render_template("dashboard_student.html", student=student)


@app.route("/profile")
def profile():
    if session.get("role") != "student":
        return redirect(url_for("login"))

    email = session["email"]
    con = get_db()
    student = con.execute("SELECT * FROM students WHERE email=?", (email,)).fetchone()
    con.close()
    return render_template("profile.html", student=student)


@app.route("/change_password", methods=["GET","POST"])
def change_password():
    if "user_id" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":
        old_pw = request.form["old_password"]
        new_pw = request.form["new_password"]

        con = get_db()
        cur = con.cursor()
        cur.execute("SELECT * FROM users WHERE id=?", (session["user_id"],))
        user = cur.fetchone()

        if user and check_password_hash(user["password"], old_pw):
            cur.execute("UPDATE users SET password=? WHERE id=?", (generate_password_hash(new_pw), session["user_id"]))
            con.commit()
            flash("Password changed successfully","success")
        else:
            flash("Old password incorrect","danger")
        con.close()
        return redirect(url_for("change_password"))

    return render_template("change_password.html")


if __name__ == "__main__":
    app.run(debug=True)
