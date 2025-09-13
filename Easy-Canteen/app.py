from flask import Flask, request, jsonify, redirect, url_for, render_template, session
import mysql.connector
from datetime import datetime
from flask_cors import CORS

app = Flask(__name__)
CORS(app)
app.secret_key = 'your_secret_key_here'  # Replace with a secure key in production

# Database configuration
DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "saurabh@121",
    "database": "project"
}

def get_db_connection():
    return mysql.connector.connect(**DB_CONFIG)

# Home route
@app.route('/')
def home():
    return render_template('main.html')

@app.route('/order')
def order():
    return render_template('order.html')

@app.route('/payment')
def payment():
    return render_template('payment.html')

# Admin login route
@app.route('/adminlogin', methods=['GET', 'POST'])
def adminlogin():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM admin WHERE username = %s AND password = %s", (username, password))
        admin = cursor.fetchone()
        cursor.close()
        conn.close()

        if admin:
            session['admin_logged_in'] = True
            session['admin_username'] = username
            return redirect(url_for('admin'))
        else:
            return render_template('adminlogin.html', error="Invalid credentials")

    return render_template('adminlogin.html')

# Admin dashboard route
@app.route('/admin')
def admin():
    if not session.get('admin_logged_in'):
        return redirect(url_for('adminlogin'))
    return render_template('admin.html', username=session.get('admin_username'))

# Logout route
@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('adminlogin'))

# Store order history from frontend
@app.route('/store_order_history', methods=['POST'])
def store_order_history():
    orders = request.get_json(force=True)
    if not isinstance(orders, list):
        return jsonify({"error": "Expected a list of orders"}), 400

    errors = []
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        for idx, order in enumerate(orders):
            dish = order.get('dish')
            quantity = order.get('quantity')
            price = order.get('price')
            timestamp = order.get('timestamp')

            if not all([dish, quantity, price, timestamp]):
                errors.append({"order": idx + 1, "error": "Missing fields"})
                continue

            try:
                if isinstance(timestamp, str):
                    parsed_time = datetime.strptime(timestamp, '%m/%d/%Y, %I:%M:%S %p')
                else:
                    parsed_time = datetime.fromtimestamp(int(timestamp) / 1000)

                cursor.execute("""
                    INSERT INTO order_history (dish, quantity, price, order_Time)
                    VALUES (%s, %s, %s, %s)
                """, (dish, quantity, price, parsed_time))

            except Exception as e:
                errors.append({"order": idx + 1, "error": str(e)})
                continue

        conn.commit()
        cursor.close()
        conn.close()

    except mysql.connector.Error as db_err:
        return jsonify({"error": "Database error", "details": str(db_err)}), 500

    if errors:
        return jsonify({"message": "Some orders failed", "errors": errors}), 400

    return jsonify({"message": "All orders stored successfully"}), 200

# Run the app
if __name__ == '__main__':
    app.run(debug=True)