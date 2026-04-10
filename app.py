# app.py - Flask Backend with MySQL Connection
from flask import Flask, request, jsonify, session
from flask_cors import CORS
import mysql.connector
from mysql.connector import Error
import hashlib
from datetime import datetime
from flask import Flask, render_template





app = Flask(
    __name__,
    template_folder="/templates",
    static_folder="/static"
)
    
app.secret_key = 'your-secret-key-here-change-in-production'
CORS(app)

# Database configuration
db_config = {
    'host': 'localhost',
    'user': 'root',  # Change to your MySQL username
    'password': '',  # Change to your MySQL password
    'database': 'recruitment_system'
}

def get_db_connection():
    try:
        connection = mysql.connector.connect(**db_config)
        return connection
    except Error as e:
        print(f"Error connecting to MySQL: {e}")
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
                id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(100) NOT NULL,
                email VARCHAR(100) UNIQUE NOT NULL,
                password VARCHAR(255) NOT NULL,
                role ENUM('jobseeker', 'employer', 'admin') DEFAULT 'jobseeker',
                company VARCHAR(100),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS jobs (
                id INT AUTO_INCREMENT PRIMARY KEY,
                title VARCHAR(100) NOT NULL,
                company VARCHAR(100) NOT NULL,
                location VARCHAR(100),
                description TEXT,
                requirements TEXT,
                salary VARCHAR(50),
                employer_id INT,
                posted_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (employer_id) REFERENCES users(id) ON DELETE CASCADE
            )
        ''')
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS applications (
                id INT AUTO_INCREMENT PRIMARY KEY,
                job_id INT,
                seeker_id INT,
                status ENUM('pending', 'approved', 'rejected') DEFAULT 'pending',
                applied_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (job_id) REFERENCES jobs(id) ON DELETE CASCADE,
                FOREIGN KEY (seeker_id) REFERENCES users(id) ON DELETE CASCADE
            )
        ''')
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS saved_jobs (
                id INT AUTO_INCREMENT PRIMARY KEY,
                job_id INT,
                seeker_id INT,
                saved_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (job_id) REFERENCES jobs(id) ON DELETE CASCADE,
                FOREIGN KEY (seeker_id) REFERENCES users(id) ON DELETE CASCADE,
                UNIQUE KEY unique_save (job_id, seeker_id)
            )
        ''')
        # Insert default admin if not exists
        cursor.execute("SELECT * FROM users WHERE email = 'admin@recruit.com'")
        if not cursor.fetchone():
            cursor.execute("INSERT INTO users (name, email, password, role) VALUES (%s, %s, %s, %s)",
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
        cursor.execute("INSERT INTO users (name, email, password, role, company) VALUES (%s, %s, %s, %s, %s)",
                      (data['name'], data['email'], hash_password(data['password']), data['role'], data.get('company')))
        conn.commit()
        return jsonify({'success': True, 'message': 'Registration successful'})
    except Error as e:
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
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM users WHERE email = %s AND password = %s AND role = %s",
                  (data['email'], hash_password(data['password']), data['role']))
    user = cursor.fetchone()
    cursor.close()
    conn.close()
    if user:
        return jsonify({'success': True, 'user': {'id': user['id'], 'name': user['name'], 'email': user['email'], 'role': user['role'], 'company': user.get('company')}})
    return jsonify({'success': False, 'message': 'Invalid credentials'})

@app.route('/api/jobs', methods=['GET'])
def get_jobs():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM jobs ORDER BY posted_date DESC")
    jobs = cursor.fetchall()
    cursor.close()
    conn.close()
    return jsonify(jobs)

@app.route('/api/post-job', methods=['POST'])
def post_job():
    data = request.json
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO jobs (title, company, location, description, requirements, salary, employer_id) VALUES (%s, %s, %s, %s, %s, %s, %s)",
                  (data['title'], data['company'], data['location'], data['description'], data.get('requirements'), data.get('salary'), data['employer_id']))
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({'success': True})

@app.route('/api/employer-jobs/<int:employer_id>', methods=['GET'])
def get_employer_jobs(employer_id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM jobs WHERE employer_id = %s ORDER BY posted_date DESC", (employer_id,))
    jobs = cursor.fetchall()
    cursor.close()
    conn.close()
    return jsonify(jobs)

@app.route('/api/apply', methods=['POST'])
def apply_job():
    data = request.json
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO applications (job_id, seeker_id) VALUES (%s, %s)", (data['job_id'], data['seeker_id']))
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({'success': True})

@app.route('/api/applications/<int:seeker_id>', methods=['GET'])
def get_applications(seeker_id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT a.*, j.title as job_title, j.company FROM applications a JOIN jobs j ON a.job_id = j.id WHERE a.seeker_id = %s ORDER BY a.applied_date DESC", (seeker_id,))
    apps = cursor.fetchall()
    cursor.close()
    conn.close()
    return jsonify(apps)

@app.route('/api/employer-applications/<int:employer_id>', methods=['GET'])
def get_employer_applications(employer_id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT a.id as application_id, a.status, a.applied_date, j.title as job_title, u.name as applicant_name, u.email as applicant_email FROM applications a JOIN jobs j ON a.job_id = j.id JOIN users u ON a.seeker_id = u.id WHERE j.employer_id = %s ORDER BY a.applied_date DESC", (employer_id,))
    apps = cursor.fetchall()
    cursor.close()
    conn.close()
    return jsonify(apps)

@app.route('/api/update-application-status', methods=['POST'])
def update_application_status():
    data = request.json
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE applications SET status = %s WHERE id = %s", (data['status'], data['application_id']))
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({'success': True})

@app.route('/api/save-job', methods=['POST'])
def save_job():
    data = request.json
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("INSERT IGNORE INTO saved_jobs (job_id, seeker_id) VALUES (%s, %s)", (data['job_id'], data['seeker_id']))
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({'success': True})

@app.route('/api/saved-jobs/<int:seeker_id>', methods=['GET'])
def get_saved_jobs(seeker_id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT j.* FROM saved_jobs sj JOIN jobs j ON sj.job_id = j.id WHERE sj.seeker_id = %s", (seeker_id,))
    jobs = cursor.fetchall()
    cursor.close()
    conn.close()
    return jsonify(jobs)

@app.route('/api/remove-saved-job', methods=['POST'])
def remove_saved_job():
    data = request.json
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM saved_jobs WHERE job_id = %s AND seeker_id = %s", (data['job_id'], data['seeker_id']))
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({'success': True})

@app.route('/api/delete-job', methods=['POST'])
def delete_job():
    data = request.json
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM jobs WHERE id = %s", (data['job_id'],))
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({'success': True})

@app.route('/api/all-users', methods=['GET'])
def get_all_users():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT id, name, email, role FROM users")
    users = cursor.fetchall()
    cursor.close()
    conn.close()
    return jsonify(users)

@app.route('/api/all-jobs-admin', methods=['GET'])
def get_all_jobs_admin():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT j.*, u.name as employer_name FROM jobs j LEFT JOIN users u ON j.employer_id = u.id")
    jobs = cursor.fetchall()
    cursor.close()
    conn.close()
    return jsonify(jobs)

@app.route('/api/admin-stats', methods=['GET'])
def admin_stats():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT COUNT(*) as count FROM users")
    total_users = cursor.fetchone()['count']
    cursor.execute("SELECT COUNT(*) as count FROM jobs")
    total_jobs = cursor.fetchone()['count']
    cursor.execute("SELECT COUNT(*) as count FROM applications")
    total_apps = cursor.fetchone()['count']
    cursor.close()
    conn.close()
    return jsonify({'total_users': total_users, 'total_jobs': total_jobs, 'total_applications': total_apps})

@app.route('/api/delete-user', methods=['POST'])
def delete_user():
    data = request.json
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM users WHERE id = %s AND role != 'admin'", (data['user_id'],))
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({'success': True})

@app.route('/api/delete-job-admin', methods=['POST'])
def delete_job_admin():
    data = request.json
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM jobs WHERE id = %s", (data['job_id'],))
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({'success': True})

@app.route('/api/update-profile', methods=['POST'])
def update_profile():
    data = request.json
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET name = %s, email = %s WHERE id = %s", (data['name'], data['email'], data['user_id']))
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({'success': True})


if __name__ == '__main__':
    init_database()
    app.run(debug=True, port=5000)
    