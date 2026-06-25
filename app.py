import os
import sqlite3
from flask import Flask, request, jsonify, render_template
from flask_cors import CORS

# This forces the template folder to be exactly where app.py is
base_dir = os.path.dirname(os.path.abspath(__file__))
template_dir = os.path.join(base_dir, 'templates')

app = Flask(__name__, template_folder=template_dir)
CORS(app)

# ==========================================
# DATABASE SETUP
# ==========================================
def init_db():
    db_path = os.path.join(base_dir, 'padane.db')
    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    # 1. Existing Users Table
    c.execute('''CREATE TABLE IF NOT EXISTS users
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, fullname TEXT, address TEXT, 
                  contactperson TEXT, contactnumber TEXT, username TEXT UNIQUE, password TEXT)''')
    
    # 2. NEW: Alerts Table
    c.execute('''CREATE TABLE IF NOT EXISTS alerts
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, 
                  username TEXT, 
                  latitude REAL, 
                  longitude REAL, 
                  status TEXT DEFAULT 'active',
                  timestamp DATETIME DEFAULT CURRENT_TIMESTAMP)''')
    conn.commit()
    conn.close()

init_db()

# ==========================================
# ROUTES TO SERVE HTML PAGES
# ==========================================
@app.route('/')
def home():
    # FIXED: Directs user to login.html first instead of index.html
    return render_template('login.html')

@app.route('/login.html')
def serve_login():
    return render_template('login.html')

@app.route('/register.html')
def serve_register():
    return render_template('register.html')

@app.route('/index.html')
def serve_index():
    return render_template('index.html')

# NEW: Admin Page Route
@app.route('/admin.html')
def serve_admin():
    return render_template('admin.html')

# ==========================================
# API ROUTES: USER MANAGEMENT
# ==========================================
@app.route('/api/register', methods=['POST'])
def register():
    data = request.json
    db_path = os.path.join(base_dir, 'padane.db')
    try:
        conn = sqlite3.connect(db_path)
        c = conn.cursor()
        # FIXED: Using .get('contactperson', '') so it doesn't crash since register.html doesn't send it
        c.execute("INSERT INTO users (fullname, address, contactperson, contactnumber, username, password) VALUES (?, ?, ?, ?, ?, ?)",
                  (data.get('fullname'), data.get('address'), data.get('contactperson', ''), data.get('contactnumber'), data.get('username'), data.get('password')))
        conn.commit()
        return jsonify({"message": "Registration successful"}), 201
    except sqlite3.IntegrityError:
        return jsonify({"error": "Username already exists"}), 400
    finally:
        conn.close()

@app.route('/api/login', methods=['POST'])
def login():
    data = request.json
    db_path = os.path.join(base_dir, 'padane.db')
    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    c.execute("SELECT id, fullname, contactnumber FROM users WHERE username=? AND password=?", (data['username'], data['password']))
    user = c.fetchone()
    conn.close()
    if user:
        return jsonify({"message": "Login successful", "user_id": user[0], "name": user[1], "emergency_contact": user[2]}), 200
    return jsonify({"error": "Invalid credentials"}), 401

# NEW: Fetch all users for Admin panel
@app.route('/api/get-users', methods=['GET'])
def get_users():
    db_path = os.path.join(base_dir, 'padane.db')
    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    c.execute("SELECT id, fullname, username, contactnumber FROM users")
    users = [{"id": row[0], "fullname": row[1], "username": row[2], "contactnumber": row[3]} for row in c.fetchall()]
    conn.close()
    return jsonify(users)

# NEW: Delete user from Admin panel
@app.route('/api/delete-user/<int:user_id>', methods=['DELETE'])
def delete_user(user_id):
    db_path = os.path.join(base_dir, 'padane.db')
    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    c.execute("DELETE FROM users WHERE id=?", (user_id,))
    conn.commit()
    conn.close()
    return jsonify({"message": f"User deleted successfully"}), 200

# ==========================================
# API ROUTES: EMERGENCIES & ALERTS
# ==========================================

# UPDATED: Now saves the alert to the database!
@app.route('/api/alert', methods=['POST'])
def receive_alert():
    data = request.json
    latitude = data.get('latitude')
    longitude = data.get('longitude')
    username = data.get('username', 'Unknown Device')
    
    db_path = os.path.join(base_dir, 'padane.db')
    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    c.execute("INSERT INTO alerts (username, latitude, longitude) VALUES (?, ?, ?)", (username, latitude, longitude))
    conn.commit()
    conn.close()

    print(f"🚨 EMERGENCY LOGGED! User: {username} | Lat: {latitude}, Lon: {longitude}")
    return jsonify({"message": "Alert logged successfully"}), 200

# NEW: Admin dashboard fetches active alerts
@app.route('/api/get-alerts', methods=['GET'])
def get_alerts():
    db_path = os.path.join(base_dir, 'padane.db')
    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    c.execute("SELECT id, username, latitude, longitude, timestamp FROM alerts WHERE status='active'")
    alerts = [{"id": row[0], "username": row[1], "latitude": row[2], "longitude": row[3], "time": row[4]} for row in c.fetchall()]
    conn.close()
    return jsonify(alerts)

# NEW: Admin dashboard resolves alerts
@app.route('/api/resolve-alert/<int:alert_id>', methods=['POST'])
def resolve_alert(alert_id):
    db_path = os.path.join(base_dir, 'padane.db')
    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    c.execute("UPDATE alerts SET status='resolved' WHERE id=?", (alert_id,))
    conn.commit()
    conn.close()
    return jsonify({"message": "Alert resolved!"}), 200

@app.route('/api/send-sms', methods=['POST'])
def send_sms():
    data = request.json
    print(f"📲 SMS Sent to {data['phone']}:\n{data['message']}")
    return jsonify({"message": "SMS Dispatched"}), 200

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)