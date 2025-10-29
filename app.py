from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3

app = Flask(__name__)
app.secret_key = "clave_secreta_blog_bootstrap"

# --- Conexión y BD ---
def get_db():
    conn = sqlite3.connect("blog.db")
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS posts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            user_id INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
    """)
    conn.execute("""
       INSERT INTO posts (title, content, user_id) 
        VALUES ('Mi primer post', 'Contenido del post', 1);
    """)
    conn.commit()
    conn.close()

init_db()

# --- Rutas ---
@app.route("/")
def home():
    # Redirige directamente al login
    return redirect(url_for("index"))

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        conn = get_db()
        user = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        conn.close()
        if user and check_password_hash(user["password_hash"], password):
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            flash("Bienvenido, {}!".format(username), "success")
            return redirect(url_for("index"))
        else:
            flash("Usuario o contraseña incorrectos.", "danger")
    return render_template("login.html")

@app.route("/registro", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        if not username or not password:
            flash("Completa todos los campos", "danger")
            return redirect(url_for("registro"))
        hashed = generate_password_hash(password)
        conn = get_db()
        try:
            conn.execute("INSERT INTO users (username, password_hash) VALUES (?, ?)", (username, hashed))
            conn.commit()
            flash("Registro exitoso. Ahora inicia sesión.", "success")
            return redirect(url_for("login"))
        except:
            flash("Usuario ya existe.", "danger")
        finally:
            conn.close()
    return render_template("register.html")

@app.route("/index")
def index():
    # Solo puede entrar si está logueado
    if "user_id" not in session:
        return redirect(url_for("login"))
    conn = get_db()
    posts = conn.execute("""
        SELECT posts.*, users.username 
        FROM posts JOIN users ON posts.user_id = users.id
        ORDER BY created_at DESC
    """).fetchall()
    conn.close()
    return render_template("index.html", posts=posts)

@app.route("/dashboard", methods=["GET", "POST"])
def dashboard():
    if "user_id" not in session:
        return redirect(url_for("login"))
    conn = get_db()
    if request.method == "POST":
        title = request.form["title"]
        content = request.form["content"]
        if title and content:
            conn.execute("INSERT INTO posts (title, content, user_id) VALUES (?, ?, ?)",
                         (title, content, session["user_id"]))
            conn.commit()
            flash("Post creado con éxito.", "success")
        return redirect(url_for("dashboard"))
    posts = conn.execute("SELECT * FROM posts WHERE user_id = ? ORDER BY created_at DESC",
                         (session["user_id"],)).fetchall()
    conn.close()
    return render_template("dashboard.html", posts=posts)

@app.route("/edit/<int:id>", methods=["GET", "POST"])
def edit_post(id):
    if "user_id" not in session:
        return redirect(url_for("login"))
    conn = get_db()
    post = conn.execute("SELECT * FROM posts WHERE id = ? AND user_id = ?",
                        (id, session["user_id"])).fetchone()
    if not post:
        flash("No tienes permiso para editar este post.", "danger")
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        title = request.form["title"]
        content = request.form["content"]
        conn.execute("UPDATE posts SET title = ?, content = ? WHERE id = ?",
                     (title, content, id))
        conn.commit()
        flash("Post actualizado correctamente.", "success")
        return redirect(url_for("dashboard"))
    conn.close()
    return render_template("edit_post.html", post=post)

@app.route("/delete/<int:id>")
def delete_post(id):
    if "user_id" not in session:
        return redirect(url_for("login"))
    conn = get_db()
    conn.execute("DELETE FROM posts WHERE id = ? AND user_id = ?",
                 (id, session["user_id"]))
    conn.commit()
    conn.close()
    flash("Post eliminado correctamente.", "info")
    return redirect(url_for("dashboard"))

@app.route("/logout")
def logout():
    session.clear()
    flash("Sesión cerrada correctamente.", "info")
    return redirect(url_for("login"))

if __name__ == "__main__":
    app.run(debug=True)