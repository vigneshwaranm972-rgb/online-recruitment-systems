# app.py - Flask Backend with SQLite Connection
from flask import Flask, request, jsonify, session, redirect, url_for
from flask_cors import CORS
import sqlite3
import hashlib
from datetime import datetime
from flask import render_template
import os

app = Flask(__name__, static_folder='static', static_url_path='/static')
    
app.secret_key = 'your-secret-key-here-change-in-production'
CORS(app)

# Database configuration
DB_PATH = 'recruitment_system.db'

def get_db_connection():
    try:
        connection = sqlite3.connect(DB_PATH)
        connection.row_factory = sqlite3.Row  # Enable column access by name
        return connection
    except Exception as e:
        print(f"Error connecting to SQLite: {e}")
        return None

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

# Initialize database tables
def init_database():
    conn = get_db_connection()
    if conn:
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                role TEXT DEFAULT 'jobseeker' CHECK(role IN ('jobseeker', 'employer', 'admin')),
                company TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS jobs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                company TEXT NOT NULL,
                location TEXT,
                description TEXT,
                requirements TEXT,
                salary TEXT,
                employer_id INTEGER,
                posted_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (employer_id) REFERENCES users(id) ON DELETE CASCADE
            )
        ''')
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS applications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                job_id INTEGER,
                seeker_id INTEGER,
                status TEXT DEFAULT 'pending' CHECK(status IN ('pending', 'approved', 'rejected')),
                applied_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (job_id) REFERENCES jobs(id) ON DELETE CASCADE,
                FOREIGN KEY (seeker_id) REFERENCES users(id) ON DELETE CASCADE
            )
        ''')
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS saved_jobs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                job_id INTEGER,
                seeker_id INTEGER,
                saved_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (job_id) REFERENCES jobs(id) ON DELETE CASCADE,
                FOREIGN KEY (seeker_id) REFERENCES users(id) ON DELETE CASCADE,
                UNIQUE (job_id, seeker_id)
            )
        ''')
        # Insert default admin if not exists
        cursor.execute("SELECT * FROM users WHERE email = ?", ('admin@recruit.com',))
        if not cursor.fetchone():
            cursor.execute("INSERT INTO users (name, email, password, role) VALUES (?, ?, ?, ?)",
                         ('Administrator', 'admin@recruit.com', hash_password('admin123'), 'admin'))
        conn.commit()
        cursor.close()
        conn.close()

# API Routes
@app.route('/api/register', methods=['POST'])
def register():
    data = request.json
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database connection failed'})
    cursor = conn.cursor()
    try:
        cursor.execute("INSERT INTO users (name, email, password, role, company) VALUES (?, ?, ?, ?, ?)",
                      (data['name'], data['email'], hash_password(data['password']), data['role'], data.get('company')))
        conn.commit()
        return jsonify({'success': True, 'message': 'Registration successful'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})
    finally:
        cursor.close()
        conn.close()

@app.route('/api/login', methods=['POST'])
def login():
    data = request.json
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database connection failed'})
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE email = ? AND password = ? AND role = ?",
                  (data['email'], hash_password(data['password']), data['role']))
    user = cursor.fetchone()
    cursor.close()
    conn.close()
    if user:
        user_dict = dict(user)
        return jsonify({'success': True, 'user': {'id': user_dict['id'], 'name': user_dict['name'], 'email': user_dict['email'], 'role': user_dict['role'], 'company': user_dict.get('company')}})
    return jsonify({'success': False, 'message': 'Invalid credentials'})

@app.route('/api/jobs', methods=['GET'])
def get_jobs():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM jobs ORDER BY posted_date DESC")
    jobs = [dict(row) for row in cursor.fetchall()]
    cursor.close()
    conn.close()
    return jsonify(jobs)

@app.route('/api/post-job', methods=['POST'])
def post_job():
    data = request.json
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO jobs (title, company, location, description, requirements, salary, employer_id) VALUES (?, ?, ?, ?, ?, ?, ?)",
                  (data['title'], data['company'], data['location'], data['description'], data.get('requirements'), data.get('salary'), data['employer_id']))
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({'success': True})

@app.route('/api/employer-jobs/<int:employer_id>', methods=['GET'])
def get_employer_jobs(employer_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM jobs WHERE employer_id = ? ORDER BY posted_date DESC", (employer_id,))
    jobs = [dict(row) for row in cursor.fetchall()]
    cursor.close()
    conn.close()
    return jsonify(jobs)

@app.route('/api/apply', methods=['POST'])
def apply_job():
    data = request.json
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO applications (job_id, seeker_id) VALUES (?, ?)", (data['job_id'], data['seeker_id']))
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({'success': True})

@app.route('/api/applications/<int:seeker_id>', methods=['GET'])
def get_applications(seeker_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT a.*, j.title as job_title, j.company FROM applications a JOIN jobs j ON a.job_id = j.id WHERE a.seeker_id = ? ORDER BY a.applied_date DESC", (seeker_id,))
    apps = [dict(row) for row in cursor.fetchall()]
    cursor.close()
    conn.close()
    return jsonify(apps)

@app.route('/api/employer-applications/<int:employer_id>', methods=['GET'])
def get_employer_applications(employer_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT a.id as application_id, a.status, a.applied_date, j.title as job_title, u.name as applicant_name, u.email as applicant_email FROM applications a JOIN jobs j ON a.job_id = j.id JOIN users u ON a.seeker_id = u.id WHERE j.employer_id = ? ORDER BY a.applied_date DESC", (employer_id,))
    apps = [dict(row) for row in cursor.fetchall()]
    cursor.close()
    conn.close()
    return jsonify(apps)

@app.route('/api/update-application-status', methods=['POST'])
def update_application_status():
    data = request.json
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE applications SET status = ? WHERE id = ?", (data['status'], data['application_id']))
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({'success': True})

@app.route('/api/save-job', methods=['POST'])
def save_job():
    data = request.json
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("INSERT INTO saved_jobs (job_id, seeker_id) VALUES (?, ?)", (data['job_id'], data['seeker_id']))
        conn.commit()
    except sqlite3.IntegrityError:
        pass  # Ignore if already saved
    cursor.close()
    conn.close()
    return jsonify({'success': True})

@app.route('/api/saved-jobs/<int:seeker_id>', methods=['GET'])
def get_saved_jobs(seeker_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT j.* FROM saved_jobs sj JOIN jobs j ON sj.job_id = j.id WHERE sj.seeker_id = ?", (seeker_id,))
    jobs = [dict(row) for row in cursor.fetchall()]
    cursor.close()
    conn.close()
    return jsonify(jobs)

@app.route('/api/remove-saved-job', methods=['POST'])
def remove_saved_job():
    data = request.json
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM saved_jobs WHERE job_id = ? AND seeker_id = ?", (data['job_id'], data['seeker_id']))
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({'success': True})

@app.route('/api/delete-job', methods=['POST'])
def delete_job():
    data = request.json
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM jobs WHERE id = ?", (data['job_id'],))
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({'success': True})

@app.route('/api/all-users', methods=['GET'])
def get_all_users():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, name, email, role FROM users")
    users = [dict(row) for row in cursor.fetchall()]
    cursor.close()
    conn.close()
    return jsonify(users)

@app.route('/api/all-jobs-admin', methods=['GET'])
def get_all_jobs_admin():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT j.*, u.name as employer_name FROM jobs j LEFT JOIN users u ON j.employer_id = u.id")
    jobs = [dict(row) for row in cursor.fetchall()]
    cursor.close()
    conn.close()
    return jsonify(jobs)

@app.route('/api/admin-stats', methods=['GET'])
def admin_stats():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) as count FROM users")
    total_users = dict(cursor.fetchone())['count']
    cursor.execute("SELECT COUNT(*) as count FROM jobs")
    total_jobs = dict(cursor.fetchone())['count']
    cursor.execute("SELECT COUNT(*) as count FROM applications")
    total_apps = dict(cursor.fetchone())['count']
    cursor.close()
    conn.close()
    return jsonify({'total_users': total_users, 'total_jobs': total_jobs, 'total_applications': total_apps})

@app.route('/api/delete-user', methods=['POST'])
def delete_user():
    data = request.json
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM users WHERE id = ? AND role != 'admin'", (data['user_id'],))
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({'success': True})

@app.route('/api/delete-job-admin', methods=['POST'])
def delete_job_admin():
    data = request.json
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM jobs WHERE id = ?", (data['job_id'],))
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({'success': True})

@app.route('/api/update-profile', methods=['POST'])
def update_profile():
    data = request.json
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET name = ?, email = ? WHERE id = ?", (data['name'], data['email'], data['user_id']))
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({'success': True})


# HTML Routes - Serve Frontend Pages
@app.route('/')
def index():
    return render_template('index.html', url_for=url_for)

@app.route('/login')
def login_page():
    return render_template('login.html', url_for=url_for)

@app.route('/register')
def register_page():
    return render_template('register.html', url_for=url_for)

@app.route('/jobseeker-dashboard')
def jobseeker_dashboard():
    return render_template('jobseeker_dashboard.html', url_for=url_for)

@app.route('/employer-dashboard')
def employer_dashboard():
    return render_template('employer_dashboard.html', url_for=url_for)

@app.route('/admin-dashboard')
def admin_dashboard():
    return render_template('admin_dashboard.html', url_for=url_for)

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login_page'))


if __name__ == '__main__':
    init_database()
    app.run(debug=True, port=5000)
    