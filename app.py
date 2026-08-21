import sqlite3
import os
from flask import Flask, g
from flask import Flask, g, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash


app = Flask(__name__)
app.secret_key = "change-this-secret-key-later"

DATABASE = "marketplace.db"


def get_db():
    # Reuses one database connection per request instead of opening a new one every time
    db = getattr(g, "_database", None)
    if db is None:
        db = g._database = sqlite3.connect(DATABASE)
        db.row_factory = sqlite3.Row
    return db


@app.teardown_appcontext
def close_connection(exception):
    # Closes the database connection when the request is finished
    db = getattr(g, "_database", None)
    if db is not None:
        db.close()


def init_db():
    # Only creates the database file if it doesn't already exist
    if not os.path.exists(DATABASE):
        with app.app_context():
            db = get_db()
            with open("schema.sql", "r") as f:
                db.executescript(f.read())
            db.commit()
        print("Database created: marketplace.db")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        if username == "" or password == "":
            flash("Please fill in both username and password.")
            return redirect(url_for("register"))

        db = get_db()
        existing = db.execute(
            "SELECT id FROM users WHERE username = ?", (username,)
        ).fetchone()

        if existing:
            flash("That username is already taken. Please choose another.")
            return redirect(url_for("register"))

        password_hash = generate_password_hash(password)
        db.execute(
            "INSERT INTO users (username, password_hash) VALUES (?, ?)",
            (username, password_hash),
        )
        db.commit()

        flash("Account created! Please log in.")
        return redirect(url_for("login"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        db = get_db()
        user = db.execute(
            "SELECT * FROM users WHERE username = ?", (username,)
        ).fetchone()

        if user is None or not check_password_hash(user["password_hash"], password):
            flash("Incorrect username or password.")
            return redirect(url_for("login"))

        session["user_id"] = user["id"]
        session["username"] = user["username"]
        flash("Logged in successfully!")
        return redirect(url_for("home"))

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.")
    return redirect(url_for("home"))

CATEGORIES = ["Electronics", "Furniture", "Clothing", "Books", "Vehicles", "Other"]


@app.route("/")
def home():
    search = request.args.get("q", "").strip()
    category = request.args.get("category", "").strip()

    db = get_db()
    query = """
        SELECT products.*, users.username AS seller_name
        FROM products
        JOIN users ON products.seller_id = users.id
        WHERE 1 = 1
    """
    params = []

    if search:
        query += " AND products.title LIKE ?"
        params.append(f"%{search}%")

    if category and category in CATEGORIES:
        query += " AND products.category = ?"
        params.append(category)

    query += " ORDER BY products.created_at DESC"

    products = db.execute(query, params).fetchall()

    return render_template(
        "index.html",
        products=products,
        categories=CATEGORIES,
        search=search,
        selected_category=category,
    )

if __name__ == "__main__":
    init_db()
    app.run(debug=True)