from flask import Flask, render_template, request, redirect, session
import sqlite3
import os
from datetime import datetime
from openpyxl import Workbook, load_workbook
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = "financial_kiosk_key"

UPLOAD_FOLDER = "uploads"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

# ---------------- USERS ----------------
users = {
    "Naveen": "9344",
    "Srikavin": "1234",
    "Mallika": "4321",
    "Sabarish": "2006"
}

# ---------------- INIT DB ----------------
def init_db():
    conn = sqlite3.connect("database.db")
    c = conn.cursor()

    c.execute("""
        CREATE TABLE IF NOT EXISTS chats (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT,
            question TEXT,
            response TEXT
        )
    """)

    conn.commit()
    conn.close()

init_db()

# ---------------- SAVE LOGIN TO EXCEL ----------------
def save_login_excel(username):
    file = "login_logs.xlsx"
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    if not os.path.exists(file):
        wb = Workbook()
        ws = wb.active
        ws.append(["Username", "Login Time"])
        wb.save(file)

    wb = load_workbook(file)
    ws = wb.active
    ws.append([username, now])
    wb.save(file)

# ---------------- LOGIN ----------------
@app.route("/", methods=["GET", "POST"])
def login():
    error = ""

    if request.method == "POST":
        u = request.form.get("username")
        p = request.form.get("password")

        if u in users and users[u] == p:
            session["user"] = u

            # ✅ SAVE LOGIN IN EXCEL
            save_login_excel(u)

            return redirect("/kyc")
        else:
            error = "Invalid login"

    return render_template("login.html", error=error)

# ---------------- KYC UPLOAD ----------------
@app.route("/kyc", methods=["GET", "POST"])
def kyc():
    if "user" not in session:
        return redirect("/")

    if request.method == "POST":
        file = request.files.get("document")

        if file and file.filename != "":

            username = session["user"]

            user_folder = os.path.join(UPLOAD_FOLDER, username)
            os.makedirs(user_folder, exist_ok=True)

            filename = secure_filename(file.filename)
            filepath = os.path.join(user_folder, filename)

            file.save(filepath)

            return redirect("/dashboard")

    return render_template("kyc.html")

# ---------------- DASHBOARD ----------------
@app.route("/dashboard")
def dashboard():
    if "user" not in session:
        return redirect("/")
    return render_template("dashboard.html", user=session["user"])

# ---------------- AI ADVISOR ----------------
@app.route("/ai", methods=["GET", "POST"])
def ai():
    if "user" not in session:
        return redirect("/")

    response = ""

    if request.method == "POST":

        q = request.form.get("question", "").lower()
        income = request.form.get("income", "")
        expense = request.form.get("expense", "")
        age = request.form.get("age", "")

        if "save" in q:
            response = "Save 20% income monthly"

        elif "loan" in q:
            response = "Keep EMI below 30%"

        elif "budget" in q:
            response = "Use 50-30-20 rule"

        elif income and expense and age:
            income = float(income)
            expense = float(expense)
            age = int(age)

            saving = income - expense
            percent = (saving / income) * 100

            if percent < 10:
                response = "Low savings"
            elif percent < 25:
                response = "Medium savings"
            else:
                response = "Good savings"

            if age < 25:
                response += " | Start investing early"

        else:
            response = "Enter valid input"

        # save history
        conn = sqlite3.connect("database.db")
        c = conn.cursor()

        c.execute("""
            INSERT INTO chats (username, question, response)
            VALUES (?, ?, ?)
        """, (session["user"], q, response))

        conn.commit()
        conn.close()

    return render_template("ai.html", response=response)

# ---------------- FRAUD ----------------
@app.route("/fraud", methods=["GET", "POST"])
def fraud():
    if "user" not in session:
        return redirect("/")

    result = ""

    if request.method == "POST":
        amount = float(request.form.get("amount", 0))
        attempts = int(request.form.get("attempts", 0))

        if amount > 50000:
            result = "HIGH RISK"
        elif attempts > 3:
            result = "FRAUD ALERT"
        else:
            result = "SAFE"

    return render_template("fraud.html", result=result)

# ---------------- HISTORY ----------------
@app.route("/history")
def history():
    if "user" not in session:
        return redirect("/")

    conn = sqlite3.connect("database.db")
    c = conn.cursor()

    c.execute("""
        SELECT username, question, response
        FROM chats
        WHERE username=?
    """, (session["user"],))

    data = c.fetchall()
    conn.close()

    return render_template("history.html", data=data)

# ---------------- LOGOUT ----------------
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

# ---------------- RUN ----------------
if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5050, debug=False)
