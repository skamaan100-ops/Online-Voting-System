from flask import Flask, render_template, request, redirect, session
from db import get_connection

app = Flask(__name__)
app.secret_key = "secret123"


# =========================
# HOME
# =========================
@app.route('/')
def home():
    return render_template('index.html')


# =========================
# USER SECTION
# =========================

# REGISTER
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        conn = get_connection()
        cur = conn.cursor()

        try:
            cur.execute(
                "INSERT INTO voters (name, email, password) VALUES (%s, %s, %s)",
                (request.form['name'], request.form['email'], request.form['password'])
            )
            conn.commit()
        except:
            return "User already exists!"

        cur.close()
        conn.close()
        return redirect('/login')

    return render_template('register.html')


# LOGIN
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        conn = get_connection()
        cur = conn.cursor()

        cur.execute(
            "SELECT id FROM voters WHERE email=%s AND password=%s",
            (request.form['email'], request.form['password'])
        )
        user = cur.fetchone()

        cur.close()
        conn.close()

        if user:
            session['user_id'] = user[0]
            return redirect('/vote')
        else:
            return "Invalid login"

    return render_template('login.html')


# VOTE
@app.route('/vote', methods=['GET', 'POST'])
def vote():
    if 'user_id' not in session:
        return redirect('/login')

    conn = get_connection()
    cur = conn.cursor()

    # Check if already voted
    cur.execute("SELECT has_voted FROM voters WHERE id=%s", (session['user_id'],))
    status = cur.fetchone()

    if status and status[0] == 1:
        return "You have already voted!"

    if request.method == 'POST':
        candidate_id = request.form['candidate']

        # Voting logic
        cur.execute("UPDATE candidates SET votes = votes + 1 WHERE id=%s", (candidate_id,))
        cur.execute("UPDATE voters SET has_voted = 1 WHERE id=%s", (session['user_id'],))
        cur.execute(
            "INSERT INTO votes (voter_id, candidate_id) VALUES (%s, %s)",
            (session['user_id'], candidate_id)
        )

        conn.commit()
        cur.close()
        conn.close()

        return redirect('/result')

    # Fetch candidates
    cur.execute("SELECT * FROM candidates")
    candidates = cur.fetchall()

    cur.close()
    conn.close()

    return render_template('vote.html', candidates=candidates)


# RESULT → ONLY CONFIRMATION
@app.route('/result')
def result():
    if 'user_id' not in session:
        return redirect('/login')

    return render_template('result.html')


# =========================
# ADMIN SECTION
# =========================

# ADMIN LOGIN
@app.route('/admin', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        conn = get_connection()
        cur = conn.cursor()

        cur.execute(
            "SELECT * FROM admin WHERE username=%s AND password=%s",
            (request.form['username'], request.form['password'])
        )

        admin = cur.fetchone()

        cur.close()
        conn.close()

        if admin:
            session['admin'] = True
            return redirect('/admin/dashboard')
        else:
            return "Invalid Admin Login"

    return render_template('admin_login.html')


# ADMIN DASHBOARD → RESULTS + LEADER
@app.route('/admin/dashboard')
def admin_dashboard():
    if 'admin' not in session:
        return redirect('/admin')

    conn = get_connection()
    cur = conn.cursor()

    # Get vote counts
    cur.execute("SELECT name, votes FROM candidates ORDER BY votes DESC")
    results = cur.fetchall()

    # Leading candidate
    leader = results[0][0] if results else "No votes yet"

    cur.close()
    conn.close()

    return render_template('admin_dashboard.html', results=results, leader=leader)


# =========================
# LOGOUT
# =========================
@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')


# =========================
# RUN
# =========================
if __name__ == "__main__":
    app.run(debug=True)