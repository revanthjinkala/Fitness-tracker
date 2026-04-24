from flask import Flask, render_template, request, redirect, session, url_for, jsonify
import sqlite3
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = 'your_secret_key'

# ---------------- DATABASE ----------------
with sqlite3.connect('users.db') as conn:
    c = conn.cursor()

    c.execute('''CREATE TABLE IF NOT EXISTS users (
                    username TEXT PRIMARY KEY,
                    password TEXT,
                    height REAL,
                    weight REAL)''')

    c.execute('''CREATE TABLE IF NOT EXISTS completed_exercises (
                    username TEXT,
                    exercise TEXT,
                    duration INTEGER,
                    date TEXT)''')

# ---------------- EXERCISES ----------------
exercise_images = {
    "push-ups": {"name": "Push Ups", "img": "pushups.jpg"},
    "jumping-jacks": {"name": "Jumping Jacks", "img": "jumpingjacks.jpg"},
    "plank": {"name": "Plank", "img": "plank.jpg"},
    "squats": {"name": "Squats", "img": "squats.jpg"},
    "lunges": {"name": "Lunges", "img": "lunges.jpg"}
}

# ---------------- ROUTES ----------------
@app.route('/')
def home():
    if 'username' in session:
        return redirect('/dashboard')
    return redirect('/login')


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username'].strip()
        password = request.form['password'].strip()
        height = float(request.form['height'])
        weight = float(request.form['weight'])

        hashed_pw = generate_password_hash(password)

        with sqlite3.connect('users.db') as conn:
            c = conn.cursor()
            c.execute('SELECT * FROM users WHERE username=?', (username,))
            if c.fetchone():
                return "Username already exists."

            c.execute(
                'INSERT INTO users VALUES (?, ?, ?, ?)',
                (username, hashed_pw, height, weight)
            )

        return redirect('/login')

    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username'].strip()
        password = request.form['password'].strip()

        with sqlite3.connect('users.db') as conn:
            c = conn.cursor()
            c.execute('SELECT password FROM users WHERE username=?', (username,))
            result = c.fetchone()

            if result and check_password_hash(result[0], password):
                session['username'] = username
                return redirect('/dashboard')

            return "Invalid credentials."

    return render_template('login.html')


@app.route('/logout')
def logout():
    session.pop('username', None)
    return redirect('/login')


@app.route('/dashboard')
def dashboard():
    if 'username' not in session:
        return redirect('/login')

    username = session['username']

    with sqlite3.connect('users.db') as conn:
        c = conn.cursor()

        c.execute('SELECT height, weight FROM users WHERE username=?', (username,))
        height, weight = c.fetchone()
        bmi = round(weight / ((height / 100) ** 2), 2)

        c.execute('''SELECT exercise, duration, date
                     FROM completed_exercises
                     WHERE username=?
                     ORDER BY date DESC LIMIT 5''', (username,))
        workouts = c.fetchall()

    suggestions = list(exercise_images.keys())

    return render_template(
        'dashboard.html',
        username=username,
        bmi=bmi,
        workouts=workouts,
        suggestions=suggestions,
        exercise_images=exercise_images
    )


@app.route('/exercise/<exercise_name>')
def exercise_page(exercise_name):
    if 'username' not in session:
        return redirect('/login')

    display_name = exercise_images.get(exercise_name, {}).get("name", exercise_name)

    return render_template('exercise.html', exercise_name=display_name)


@app.route('/save-exercise', methods=['POST'])
def save_exercise():
    if 'username' not in session:
        return jsonify({'error': 'Unauthorized'}), 401

    data = request.get_json()
    username = session['username']
    exercise = data['exercise']
    duration = data['duration']
    now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

    with sqlite3.connect('users.db') as conn:
        c = conn.cursor()
        c.execute(
            'INSERT INTO completed_exercises VALUES (?, ?, ?, ?)',
            (username, exercise, duration, now)
        )

    return jsonify({'status': 'success'})


@app.route('/history')
def history():
    if 'username' not in session:
        return redirect('/login')

    username = session['username']

    with sqlite3.connect('users.db') as conn:
        c = conn.cursor()
        c.execute(
            'SELECT exercise, duration, date FROM completed_exercises WHERE username=? ORDER BY date DESC',
            (username,)
        )
        history = c.fetchall()

    return render_template('history.html', history=history)


if __name__ == '__main__':
    app.run(debug=True)
