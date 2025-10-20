import os
import sqlite3
from flask import Flask, render_template, request, redirect, url_for, session, send_from_directory, flash

app = Flask(__name__)
app.secret_key = "supersecretkey"

# ---------- Upload settings ----------
UPLOAD_FOLDER = os.path.join("static", "uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif"}
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

# ---------- Databases ----------
LISTINGS_DB = "listings.db"
CONTACT_DB = "instance2.db"


# ---------- Init Listings DB ----------
def init_listings_db():
    conn = sqlite3.connect(LISTINGS_DB)
    c = conn.cursor()
    c.execute("""
    CREATE TABLE IF NOT EXISTS listings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        property_type TEXT NOT NULL,
        size TEXT NOT NULL,
        city TEXT NOT NULL,
        deal_type TEXT NOT NULL,
        bathrooms INTEGER NOT NULL,
        price REAL NOT NULL,
        photos TEXT
    )
    """)
    conn.commit()
    conn.close()


# ---------- Init Contact DB ----------
def init_contact_db():
    conn = sqlite3.connect(CONTACT_DB)
    c = conn.cursor()
    c.execute("""
    CREATE TABLE IF NOT EXISTS contacts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT NOT NULL,
        message TEXT NOT NULL
    )
    """)
    conn.commit()
    conn.close()


# Initialize both DBs
init_listings_db()
init_contact_db()


def get_db_connection(db_name):
    conn = sqlite3.connect(db_name)
    conn.row_factory = sqlite3.Row
    return conn


# ---------- Helpers ----------
def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


# ---------- Routes ----------
@app.route("/")
def home():
    conn = get_db_connection(LISTINGS_DB)
    c = conn.cursor()
    c.execute("SELECT * FROM listings")
    listings = c.fetchall()
    conn.close()
    return render_template("realestate.html", listings=listings)


@app.route("/about")
def about():
    return render_template("about.html")


@app.route("/contact", methods=["GET", "POST"])
def contact():
    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        message = request.form["message"]

        conn = get_db_connection(CONTACT_DB)
        c = conn.cursor()
        c.execute("INSERT INTO contacts (name, email, message) VALUES (?, ?, ?)",
                  (name, email, message))
        conn.commit()
        conn.close()

        flash("✅ Your message has been sent successfully!")
        return redirect(url_for("contact"))

    return render_template("contact.html")


# ---------- Admin route to view contacts ----------
@app.route("/admin/contacts")
def view_contacts():
    if "logged_in" not in session:
        return redirect(url_for("login"))

    conn = get_db_connection(CONTACT_DB)
    c = conn.cursor()
    c.execute("SELECT * FROM contacts ORDER BY id DESC")
    contacts = c.fetchall()
    conn.close()
    return render_template("contacts_admin.html", contacts=contacts)


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        if username == "user1" and password == "password2":
            session["logged_in"] = True
            return redirect(url_for("newhome"))
        else:
            flash("Invalid credentials. Try again.")
            return redirect(url_for("login"))

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.pop("logged_in", None)
    return redirect(url_for("home"))


@app.route("/newhome", methods=["GET", "POST"])
def newhome():
    if "logged_in" not in session:
        return redirect(url_for("login"))

    conn = get_db_connection(LISTINGS_DB)
    c = conn.cursor()

    if request.method == "POST":
        property_type = request.form["type"]
        size = request.form["size"]
        city = request.form["city"]
        deal_type = request.form["deal_type"]
        bathrooms = request.form["bathrooms"]
        price = request.form["price"]

        photos = request.files.getlist("photos")
        saved_photos = []

        for photo in photos[:3]:  # Limit to 3
            if photo and allowed_file(photo.filename):
                filename = photo.filename
                path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
                photo.save(path)
                saved_photos.append(filename)

        photos_str = ",".join(saved_photos)

        c.execute("""
            INSERT INTO listings (property_type, size, city, deal_type, bathrooms, price, photos)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (property_type, size, city, deal_type, bathrooms, price, photos_str))
        conn.commit()

    c.execute("SELECT * FROM listings")
    listings = c.fetchall()
    conn.close()

    return render_template("newhome.html", listings=listings)


@app.route("/uploads/<filename>")
def uploaded_file(filename):
    return send_from_directory(app.config["UPLOAD_FOLDER"], filename)


@app.route("/update/<int:id>", methods=["GET", "POST"])
def update_listing(id):
    if "logged_in" not in session:
        return redirect(url_for("login"))

    conn = get_db_connection(LISTINGS_DB)
    c = conn.cursor()

    if request.method == "POST":
        property_type = request.form["type"]
        size = request.form["size"]
        city = request.form["city"]
        deal_type = request.form["deal_type"]
        bathrooms = request.form["bathrooms"]
        price = request.form["price"]

        c.execute("""
            UPDATE listings
            SET property_type=?, size=?, city=?, deal_type=?, bathrooms=?, price=?
            WHERE id=?
        """, (property_type, size, city, deal_type, bathrooms, price, id))
        conn.commit()
        conn.close()
        return redirect(url_for("newhome"))

    c.execute("SELECT * FROM listings WHERE id=?", (id,))
    listing = c.fetchone()
    conn.close()
    return render_template("update.html", listing=listing)


@app.route("/delete/<int:id>")
def delete_listing(id):
    if "logged_in" not in session:
        return redirect(url_for("login"))

    conn = get_db_connection(LISTINGS_DB)
    c = conn.cursor()
    c.execute("DELETE FROM listings WHERE id=?", (id,))
    conn.commit()
    conn.close()
    return redirect(url_for("newhome"))


if __name__ == "__main__":
    app.run(debug=True)
