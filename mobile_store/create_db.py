import sqlite3

# Connect to database (creates it if it doesn’t exist)
conn = sqlite3.connect('products.db')
c = conn.cursor()

# ------------------ CREATE TABLES ------------------ #
# Products table
c.execute('''
    CREATE TABLE IF NOT EXISTS products (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE,
        price REAL,
        image TEXT
    )
''')

# Users table
c.execute('''
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL
    )
''')

# Admin table
c.execute('''
    CREATE TABLE IF NOT EXISTS admin (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL
    )
''')

# Orders table
c.execute('''
    CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL,
        name TEXT NOT NULL,
        phone TEXT NOT NULL,
        address TEXT NOT NULL,
        payment_method TEXT,
        card_number TEXT,
        upi_id TEXT,
        total REAL NOT NULL
    )
''')

# ------------------ ADD SAMPLE DATA ------------------ #
products = [
    ("iPhone 15 Pro", 120000, "ipn15pro.png"),
    ("Samsung Galaxy S24", 95600, "s24.jpeg"),
    ("Samsung Galaxy S24fe", 75600, "s24fe.png"),
    ("Realme GT 6", 40000, "gt6.png"),
    ("Vivo X100", 50000, "vivox100.png"),
    ("Asus ROG Phone 7", 80000, "asusrog7.jpg"),
    ("OnePlus 12", 70000, "oneplus12.jpg"),
    ("Oppo Find N2 Flip", 90000, "oppon2flip.jpg"),
    ("Google Pixel 8", 85000, "pixel8.jpg"),
    ("Xiomi 14", 65000, "xiaomi14.jpg"),
    ("Redmagic 9 pro",92000, "redmagic.jpg"),
    ("iqoo 12", 48000, "iqoo.png"),
    ("OnePlus 11R 5G", 39999,"oneplus11r.png"),
    ("Redmi Note 14 Pro Plus 5G", 39999,"redminote14pro.png"),
    ("Redmi Note 13 Pro+", 37999,"RedmiNote13Pro.jpg"),
    ("Apple iPhone 15 plus ", 52990,"iphone15.jpg"),
    #("Samsung Galaxy M14 5G", 13999),
    #("Samsung Galaxy S23 FE 5G", 44999),
    #("Realme Narzo 70 5G", 11999),
    #("Realme Narzo 80 5G", 13999),
    #("iQOO Z7 5G", 16999),
    #("iQOO Z7s 5G", 19999),
    #("Motorola Moto G62 5G", 14999),
    #("Motorola Moto G73 5G", 16999),
    #("Infinix Zero 5G 2023", 12999),
    #("Infinix Hot 20i", 8999)
]

c.executemany("INSERT OR IGNORE INTO products (name, price, image) VALUES (?, ?, ?)", products)

# Add a default admin if not exists
c.execute("INSERT OR IGNORE INTO admin (username, password) VALUES (?, ?)", ("admin", "admin123"))

conn.commit()
conn.close()

print("✅ Database setup complete! All tables created and data inserted successfully.")
