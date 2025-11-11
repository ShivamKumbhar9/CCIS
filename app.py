from flask import Flask, render_template, request, redirect, url_for, session
import sqlite3
import os

app = Flask(__name__)
# IMPORTANT: Change this secret key in a real application!
app.secret_key = 'collegeconnectsecret' 

# --- Database Setup ---
# The database file is created when the app runs
DATABASE = 'database.db'

def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row  # This allows accessing columns by name
    return conn

def init_db():
    conn = get_db_connection()
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE,
                    password TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS posts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT,
                    content TEXT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP)''')
    conn.commit()
    conn.close()

# Initialize database tables on app start
init_db()


# --- Routes ---
@app.route('/')
def index():
    if 'username' in session:
        return redirect(url_for('feed'))
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        conn = get_db_connection()
        c = conn.cursor()
        try:
            # Check if username already exists
            c.execute("SELECT * FROM users WHERE username=?", (username,))
            if c.fetchone() is not None:
                conn.close()
                return "Username already exists! <a href='/register'>Try again</a>"
            
            # Insert new user
            c.execute("INSERT INTO users (username, password) VALUES (?, ?)", (username, password))
            conn.commit()
            return redirect(url_for('login'))
        except Exception as e:
            # Catch general errors
            return f"An error occurred: {e}"
        finally:
            conn.close()
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        conn = get_db_connection()
        c = conn.cursor()
        c.execute("SELECT * FROM users WHERE username=? AND password=?", (username, password))
        user = c.fetchone()
        conn.close()
        
        if user:
            session['username'] = username
            return redirect(url_for('feed'))
        else:
            return "Invalid credentials! <a href='/login'>Try again</a>"
    return render_template('login.html')

@app.route('/feed', methods=['GET', 'POST'])
def feed():
    if 'username' not in session:
        return redirect(url_for('login'))

    conn = get_db_connection()
    c = conn.cursor()

    if request.method == 'POST':
        content = request.form['content']
        # The timestamp is automatically added by the database schema
        c.execute("INSERT INTO posts (username, content) VALUES (?, ?)", (session['username'], content))
        conn.commit()
        # Redirect after POST to prevent resubmission
        conn.close()
        return redirect(url_for('feed')) 

    # Fetch posts in reverse chronological order
    c.execute("SELECT username, content, timestamp FROM posts ORDER BY id DESC")
    posts = c.fetchall()
    conn.close()
    
    # We pass the posts to the template
    return render_template('feed.html', username=session['username'], posts=posts)

@app.route('/logout')
def logout():
    session.pop('username', None)
    return redirect(url_for('index'))

if __name__ == "__main__":
    # Note: Flask's built-in server is only for local testing, not deployment.
    # We use gunicorn for deployment on Render.
    app.run(debug=True)