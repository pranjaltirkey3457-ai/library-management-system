from flask import Flask, render_template, request, redirect, session
import sqlite3
from datetime import datetime

app = Flask(__name__)
app.secret_key = "library_secret_key"

# ---------- DATABASE ----------
def get_db():
    return sqlite3.connect("library.db")

def create_tables():
    db = get_db()
    cur = db.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS books (
        book_id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT,
        author TEXT,
        quantity INTEGER
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS issued_books (
        issue_id INTEGER PRIMARY KEY AUTOINCREMENT,
        book_id INTEGER,
        student_name TEXT,
        issue_date TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS users (
        user_id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT,
        password TEXT
    )
    """)

    cur.execute("SELECT * FROM users WHERE username='admin'")
    if not cur.fetchone():
        cur.execute(
            "INSERT INTO users (username, password) VALUES (?, ?)",
            ("admin", "admin123")
        )

    db.commit()
    db.close()

# ---------- FINE ----------
def calculate_fine(issue_date):
    allowed_days = 7
    fine_per_day = 2
    issue_date = datetime.strptime(issue_date, "%Y-%m-%d")
    days = (datetime.now() - issue_date).days
    return max(0, (days - allowed_days) * fine_per_day)

# ---------- LOGIN ----------
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        u = request.form['username']
        p = request.form['password']

        db = get_db()
        cur = db.cursor()
        cur.execute("SELECT * FROM users WHERE username=? AND password=?", (u, p))
        user = cur.fetchone()
        db.close()

        if user:
            session['user'] = u
            return redirect('/')
        return "Invalid Credentials"

    return render_template("login.html")

# ---------- LOGOUT ----------
@app.route('/logout')
def logout():
    session.pop('user', None)
    return redirect('/login')

# ---------- HOME ----------
@app.route('/')
def home():
    if 'user' not in session:
        return redirect('/login')

    db = get_db()
    cur = db.cursor()
    cur.execute("SELECT * FROM books")
    books = cur.fetchall()
    db.close()

    return render_template("home.html", books=books)

# ---------- ADD BOOK ----------
@app.route('/add_book', methods=['GET', 'POST'])
def add_book():
    if request.method == 'POST':
        db = get_db()
        cur = db.cursor()
        cur.execute(
            "INSERT INTO books (title, author, quantity) VALUES (?, ?, ?)",
            (request.form['title'], request.form['author'], request.form['quantity'])
        )
        db.commit()
        db.close()
        return redirect('/')
    return render_template("add_book.html")

# ---------- ISSUE ----------
@app.route('/issue/<int:book_id>', methods=['GET', 'POST'])
def issue_book(book_id):
    if request.method == 'POST':
        db = get_db()
        cur = db.cursor()
        cur.execute(
            "INSERT INTO issued_books (book_id, student_name, issue_date) VALUES (?, ?, ?)",
            (book_id, request.form['student_name'], datetime.now().strftime("%Y-%m-%d"))
        )
        cur.execute("UPDATE books SET quantity = quantity - 1 WHERE book_id=?", (book_id,))
        db.commit()
        db.close()
        return redirect('/issued')
    return render_template("issue_book.html")

# ---------- ISSUED ----------
@app.route('/issued')
def issued():
    db = get_db()
    cur = db.cursor()
    cur.execute("""
        SELECT issue_id, books.title, student_name, issue_date
        FROM issued_books JOIN books
        ON issued_books.book_id = books.book_id
    """)
    data = cur.fetchall()
    db.close()
    return render_template("issued_books.html", data=data, fine_func=calculate_fine)

# ---------- RETURN ----------
@app.route('/return/<int:issue_id>')
def return_book(issue_id):
    db = get_db()
    cur = db.cursor()
    cur.execute("SELECT book_id, issue_date FROM issued_books WHERE issue_id=?", (issue_id,))
    book_id, issue_date = cur.fetchone()

    fine = calculate_fine(issue_date)

    cur.execute("DELETE FROM issued_books WHERE issue_id=?", (issue_id,))
    cur.execute("UPDATE books SET quantity = quantity + 1 WHERE book_id=?", (book_id,))
    db.commit()
    db.close()

    return f"Returned Successfully. Fine = ₹{fine}"

# ---------- RUN ----------
if __name__ == '__main__':
    create_tables()
    app.run(debug=True)
