from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
import os
import json
import qrcode

app = Flask(__name__)
app.secret_key = "secretkey"
DB_PATH = "products.db"

# ------------------ Load product specs JSON ------------------ #
SPEC_FILE = "product_specs.json"
if os.path.exists(SPEC_FILE):
    with open(SPEC_FILE, "r", encoding="utf-8") as f:
        specs_data = json.load(f)
else:
    specs_data = {}

# ------------------ DB CONNECTION ------------------ #
def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

# ------------------ CREATE DB IF NOT EXISTS ------------------ #
def init_db():
    conn = get_db_connection()
    c = conn.cursor()

    c.execute('''
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE,
            price REAL,
            image TEXT
        )
    ''')

    c.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            password TEXT
        )
    ''')

    c.execute('''
        CREATE TABLE IF NOT EXISTS admin (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            password TEXT
        )
    ''')

    c.execute('''
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT,
            name TEXT,
            phone TEXT,
            address TEXT,
            total REAL,
            payment_method TEXT
        )
    ''')

    # Create default admin
    c.execute("SELECT COUNT(*) FROM admin")
    if c.fetchone()[0] == 0:
        c.execute("INSERT INTO admin(username, password) VALUES (?, ?)", ("admin", "admin123"))

    # Sample products (only once)
    c.execute("SELECT COUNT(*) FROM products")
    if c.fetchone()[0] == 0:
        products = [
            ("Asus ROG Phone 7", 80000, "asusrog7.jpg"),
            ("Realme GT 6t", 40000, "gt6.png"),
            ("iPhone 15 Pro", 120000, "ipn15pro.png"),
            ("OnePlus 12", 70000, "oneplus12.jpg"),
            ("Samsung Galaxy S24", 95600, "s24.jpeg"),
            ("Samsung Galaxy S24 FE", 75600, "s24fe.png"),
            ("Vivo X100", 50000, "vivox100.png"),
            ("Oppo Find N2 Flip", 90000, "oppon2flip.jpg"),
            ("Google Pixel 8", 85000, "pixel8.jpg"),
            ("Xiaomi 14", 65000, "xiaomi14.jpg"),
            ("Redmagic 9 Pro", 92000, "redmagic.jpg"),
            ("iQOO 12", 48000, "iqoo.png")
        ]
        c.executemany("INSERT OR IGNORE INTO products(name, price, image) VALUES (?, ?, ?)", products)

    conn.commit()
    conn.close()

# ------------------ ROUTES ------------------ #

@app.route("/")
def index():
    if "user" in session:
        return redirect(url_for("home"))
    return redirect(url_for("login"))

# ------------------ REGISTER ------------------ #
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"]

        if not username or not password:
            flash("Enter username & password.", "danger")
            return redirect(url_for("register"))

        conn = get_db_connection()
        try:
            conn.execute("INSERT INTO users(username, password) VALUES (?, ?)", (username, password))
            conn.commit()
            flash("Registration successful!", "success")
            return redirect(url_for("login"))
        except sqlite3.IntegrityError:
            flash("Username already exists.", "danger")
        finally:
            conn.close()
    return render_template("register.html")

# ------------------ LOGIN ------------------ #
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"]

        conn = get_db_connection()
        user = conn.execute("SELECT * FROM users WHERE username=? AND password=?", (username, password)).fetchone()
        conn.close()

        if user:
            session["user"] = username
            session.permanent = False
            flash("Login successful!", "success")
            return redirect(url_for("home"))
        flash("Invalid credentials.", "danger")
    return render_template("login.html")

# ------------------ ADMIN LOGIN ------------------ #
@app.route("/admin_login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"]

        conn = get_db_connection()
        admin = conn.execute("SELECT * FROM admin WHERE username=? AND password=?", (username, password)).fetchone()
        conn.close()

        if admin:
            session["admin"] = username
            flash("Admin login successful!", "success")
            return redirect(url_for("admin_dashboard"))
        flash("Invalid admin login.", "danger")
    return render_template("admin_login.html")

# ------------------ ADMIN DASHBOARD ------------------ #
@app.route("/admin_dashboard")
def admin_dashboard():
    if "admin" not in session:
        return redirect(url_for("admin_login"))

    conn = get_db_connection()
    orders = conn.execute("SELECT * FROM orders ORDER BY id DESC").fetchall()
    products = conn.execute("SELECT * FROM products").fetchall()
    conn.close()

    return render_template("admin_dashboard.html", orders=orders, products=products, admin=session["admin"])

@app.route("/admin_logout")
def admin_logout():
    session.pop("admin", None)
    flash("Admin logged out.", "info")
    return redirect(url_for("admin_login"))

# ------------------ ADD PRODUCT (ADMIN) ------------------ #
@app.route("/add_product", methods=["POST"])
def add_product():
    if "admin" not in session:
        return redirect(url_for("admin_login"))

    name = request.form.get("name", "").strip()
    price = request.form.get("price", "")
    image = request.form.get("image", "").strip()

    if not name or not price or not image:
        flash("All fields are required.", "danger")
        return redirect(url_for("admin_dashboard"))

    try:
        price = float(price)
        if price < 0:
            raise ValueError()
    except ValueError:
        flash("Price must be a valid positive number.", "danger")
        return redirect(url_for("admin_dashboard"))

    conn = get_db_connection()
    try:
        conn.execute("INSERT INTO products(name, price, image) VALUES (?, ?, ?)", (name, price, image))
        conn.commit()
        flash(f"Product '{name}' added successfully!", "success")
    except sqlite3.IntegrityError:
        flash("Product with this name already exists.", "danger")
    finally:
        conn.close()

    return redirect(url_for("admin_dashboard"))

# ------------------ REMOVE PRODUCT (ADMIN) ------------------ #
@app.route("/remove_product/<int:product_id>", methods=["POST"])
def remove_product(product_id):
    if "admin" not in session:
        return redirect(url_for("admin_login"))

    conn = get_db_connection()
    product = conn.execute("SELECT name FROM products WHERE id=?", (product_id,)).fetchone()

    if not product:
        flash("Product not found.", "danger")
        conn.close()
        return redirect(url_for("admin_dashboard"))

    conn.execute("DELETE FROM products WHERE id=?", (product_id,))
    conn.commit()
    conn.close()

    flash(f"Product '{product['name']}' removed successfully!", "success")
    return redirect(url_for("admin_dashboard"))

# ------------------ LOGOUT ------------------ #
@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("login"))

# ------------------ HOME ------------------ #
@app.route("/home")
def home():
    if "user" not in session:
        return redirect(url_for("login"))

    conn = get_db_connection()
    products = conn.execute("SELECT * FROM products").fetchall()
    conn.close()

    return render_template("home.html", products=products)

# ------------------ PRODUCT DETAILS ------------------ #
@app.route("/product/<int:id>")
def product_details(id):
    conn = get_db_connection()
    product = conn.execute("SELECT * FROM products WHERE id=?", (id,)).fetchone()
    conn.close()

    if not product:
        return "Product not found", 404

    specs = specs_data.get(product["name"], {})

    return render_template("product_details.html", product=product, specs=specs)

# ------------------ CART ------------------ #
@app.route("/add_to_cart/<int:pid>")
def add_to_cart(pid):
    if "user" not in session:
        return redirect(url_for("login"))

    session.setdefault("cart", []).append(pid)
    session.modified = True
    flash("Added to cart!", "success")

    return redirect(url_for("cart"))

@app.route("/remove_from_cart/<int:pid>")
def remove_from_cart(pid):
    if "user" not in session:
        return redirect(url_for("login"))

    if "cart" in session and pid in session["cart"]:
        session["cart"].remove(pid)
        session.modified = True
        flash("Removed from cart!", "success")
    else:
        flash("Product not in cart.", "warning")

    return redirect(url_for("cart"))

@app.route("/cart")
def cart():
    if "user" not in session:
        return redirect(url_for("login"))

    conn = get_db_connection()
    items = []
    total = 0

    if "cart" in session:
        for pid in session["cart"]:
            p = conn.execute("SELECT * FROM products WHERE id=?", (pid,)).fetchone()
            if p:
                items.append(p)
                total += p["price"]

    conn.close()
    return render_template("cart.html", cart=items, total=total)

# ------------------ CHECKOUT ------------------ #
@app.route("/checkout")
def checkout():
    if "user" not in session:
        return redirect(url_for("login"))

    if "cart" not in session or len(session.get("cart", [])) == 0:
        flash("Cart is empty.", "warning")
        return redirect(url_for("home"))

    conn = get_db_connection()
    items = []
    total = 0

    for pid in session.get("cart", []):
        p = conn.execute("SELECT * FROM products WHERE id=?", (pid,)).fetchone()
        if p:
            items.append(p)
            total += p["price"]

    conn.close()
    return render_template("checkout.html", cart=items, total=total)

# ------------------ PROCESS PAYMENT ------------------ #
@app.route("/process_payment", methods=["POST"])
def process_payment():
    if "user" not in session:
        return redirect(url_for("login"))

    name = request.form["name"]
    phone = request.form["phone"]
    address = request.form["address"]
    payment_method = request.form["payment_method"]

    # Validate phone number (must be exactly 10 digits)
    if not phone.isdigit() or len(phone) != 10:
        flash("Phone number must be exactly 10 digits.", "danger")
        return redirect(url_for("checkout"))

    # ---------- GET CART PRODUCTS (SAFE VERSION) ----------
    conn = get_db_connection()
    total = 0
    products = []

    for pid in session.get("cart", []):
        p = conn.execute("SELECT * FROM products WHERE id=?", (pid,)).fetchone()
        if p:
            p = dict(p)        # FIX: convert Row → dict
            products.append(p)
            total += p["price"]

    conn.close()

    # ---------- CASH ON DELIVERY ----------
    if payment_method == "cod":
        session["pending_cod"] = {
            "username": session["user"],
            "name": name,
            "phone": phone,
            "address": address,
            "total": total,
            "products": products
        }
        return render_template("cod_processing.html")

    # ---------- UPI PAYMENT ----------
    if payment_method == "upi":
        session["pending_order"] = {
            "username": session["user"],
            "name": name,
            "phone": phone,
            "address": address,
            "total": total
        }
        return redirect(url_for("upi_payment", amount=total))
# ------------------ COD SUCCESS ------------------ #
@app.route("/cod_success")
def cod_success():
    pending = session.get("pending_cod")

    if not pending:
        return redirect(url_for("home"))

    conn = get_db_connection()
    conn.execute(
        "INSERT INTO orders(username, name, phone, address, total, payment_method) VALUES (?, ?, ?, ?, ?, ?)",
        (pending["username"], pending["name"], pending["phone"], pending["address"], pending["total"], "COD")
    )
    conn.commit()
    conn.close()

    products = pending["products"]

    session.pop("pending_cod", None)
    session.pop("cart", None)

    return render_template("success.html", name=pending["name"], address=pending["address"], products=products)

# ------------------ UPI PAYMENT ------------------ #
@app.route("/upi_payment")
def upi_payment():
    amount = request.args.get("amount")

    upi_id = "demo@upi"
    upi_string = f"upi://pay?pa={upi_id}&pn=MobileStore&am={amount}&cu=INR"

    if not os.path.exists("static"):
        os.makedirs("static")

    qr = qrcode.make(upi_string)
    qr.save("static/upi_qr.png")

    return render_template("upi_payment.html", amount=amount, qr="upi_qr.png")

# ------------------ UPI SUCCESS ------------------ #
@app.route("/upi_success")
def upi_success():
    pending = session.get("pending_order")

    if not pending:
        return redirect(url_for("home"))

    conn = get_db_connection()
    conn.execute(
        "INSERT INTO orders(username, name, phone, address, total, payment_method) VALUES (?, ?, ?, ?, ?, ?)",
        (pending["username"], pending["name"], pending["phone"], pending["address"], pending["total"], "UPI")
    )
    conn.commit()
    conn.close()

    session.pop("pending_order", None)
    session.pop("cart", None)

    return render_template("upi_success.html")
# ------------------ UPI PROCESSING ------------------ #
@app.route("/upi_processing")
def upi_processing():
    return render_template("upi_processing.html")

@app.route("/search")
def search():
    if "user" not in session:
        return redirect(url_for("login"))

    query = request.args.get("query", "")

    conn = get_db_connection()
    results = conn.execute(
        "SELECT * FROM products WHERE name LIKE ?", (f"%{query}%",)
    ).fetchall()
    conn.close()

    return render_template("search_results.html", products=results, query=query)

# ------------------ RUN ------------------ #
if __name__ == "__main__":
    init_db()
    app.run(debug=True)
