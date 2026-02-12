from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
import MySQLdb
import bcrypt
from config import Config
from datetime import datetime, timedelta
import math
from decimal import Decimal

app = Flask(__name__)
app.config.from_object(Config)

# Database connection
def get_db():
    return MySQLdb.connect(
        host=app.config['MYSQL_HOST'],
        user=app.config['MYSQL_USER'],
        passwd=app.config['MYSQL_PASSWORD'],
        db=app.config['MYSQL_DB']
    )

# Helper function to convert Decimal to float
def decimal_to_float(value):
    """Convert Decimal to float, handle None values"""
    if value is None:
        return 0.0
    if isinstance(value, Decimal):
        return float(value)
    return float(value)

# Helper Functions
def calculate_bmr(weight, height, age, gender):
    """Hitung BMR menggunakan rumus Mifflin-St Jeor"""
    weight = decimal_to_float(weight)
    height = decimal_to_float(height)
    age = int(age)
    
    if gender == 'male':
        return (10 * weight) + (6.25 * height) - (5 * age) + 5
    else:
        return (10 * weight) + (6.25 * height) - (5 * age) - 161

def calculate_tdee(bmr, activity_level):
    """Hitung TDEE berdasarkan BMR dan level aktivitas"""
    multipliers = {
        'sedentary': 1.2,
        'light': 1.375,
        'moderate': 1.55,
        'active': 1.725,
        'very_active': 1.9
    }
    return bmr * multipliers.get(activity_level, 1.2)

def calculate_calorie_recommendation(tdee, goal_type):
    """Hitung rekomendasi kalori berdasarkan tujuan"""
    if goal_type == 'deficit':
        return tdee - 500  # deficit 500 kalori untuk turun 0.5kg/minggu
    elif goal_type == 'surplus':
        return tdee + 300  # surplus 300 kalori untuk naik berat
    else:
        return tdee  # maintenance

def calculate_exercise_calories(weight, met_value, duration_minutes):
    """Hitung kalori terbakar dari olahraga"""
    weight = decimal_to_float(weight)
    met_value = decimal_to_float(met_value)
    return int((met_value * weight * duration_minutes) / 60)

# Routes
@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        
        # Hash password
        password_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
        
        db = get_db()
        cursor = db.cursor()
        
        try:
            cursor.execute(
                "INSERT INTO users (username, email, password_hash) VALUES (%s, %s, %s)",
                (username, email, password_hash)
            )
            db.commit()
            flash('Registrasi berhasil! Silakan login.', 'success')
            return redirect(url_for('login'))
        except MySQLdb.IntegrityError:
            flash('Username atau email sudah digunakan!', 'error')
        finally:
            cursor.close()
            db.close()
    
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        db = get_db()
        cursor = db.cursor()
        cursor.execute("SELECT id, password_hash FROM users WHERE username = %s", (username,))
        user = cursor.fetchone()
        cursor.close()
        db.close()
        
        if user and bcrypt.checkpw(password.encode('utf-8'), user[1].encode('utf-8')):
            session['user_id'] = user[0]
            session['username'] = username
            return redirect(url_for('dashboard'))
        else:
            flash('Username atau password salah!', 'error')
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('Berhasil logout!', 'success')
    return redirect(url_for('login'))

@app.route('/calculator', methods=['GET', 'POST'])
def calculator():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        # Save/update user profile
        data = {
            'name': request.form['name'],
            'age': int(request.form['age']),
            'gender': request.form['gender'],
            'height': float(request.form['height']),
            'current_weight': float(request.form['current_weight']),
            'goal_weight': float(request.form['goal_weight']),
            'activity_level': request.form['activity_level'],
            'goal_type': request.form['goal_type']
        }
        
        db = get_db()
        cursor = db.cursor()
        
        # Check if profile exists
        cursor.execute("SELECT id FROM user_profiles WHERE user_id = %s", (session['user_id'],))
        profile_exists = cursor.fetchone()
        
        if profile_exists:
            cursor.execute("""
                UPDATE user_profiles SET 
                name=%s, age=%s, gender=%s, height=%s, current_weight=%s, 
                goal_weight=%s, activity_level=%s, goal_type=%s, updated_at=NOW()
                WHERE user_id = %s
            """, (data['name'], data['age'], data['gender'], data['height'], 
                  data['current_weight'], data['goal_weight'], data['activity_level'], 
                  data['goal_type'], session['user_id']))
        else:
            cursor.execute("""
                INSERT INTO user_profiles 
                (user_id, name, age, gender, height, current_weight, goal_weight, activity_level, goal_type)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (session['user_id'], data['name'], data['age'], data['gender'], 
                  data['height'], data['current_weight'], data['goal_weight'], 
                  data['activity_level'], data['goal_type']))
        
        db.commit()
        cursor.close()
        db.close()
        
        # Calculate values
        bmr = calculate_bmr(data['current_weight'], data['height'], data['age'], data['gender'])
        tdee = calculate_tdee(bmr, data['activity_level'])
        recommended_calories = calculate_calorie_recommendation(tdee, data['goal_type'])
        
        return render_template('calculator.html', 
                             profile=data, 
                             bmr=int(bmr), 
                             tdee=int(tdee), 
                             recommended_calories=int(recommended_calories),
                             calculated=True)
    
    # GET request - load existing profile if any
    db = get_db()
    cursor = db.cursor()
    cursor.execute("SELECT * FROM user_profiles WHERE user_id = %s", (session['user_id'],))
    profile = cursor.fetchone()
    cursor.close()
    db.close()
    
    return render_template('calculator.html', profile=profile)

@app.route('/tracker', methods=['GET', 'POST'])
def tracker():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        data = {
            'week_number': int(request.form['week_number']),
            'weight': float(request.form['weight']),
            'waist_circumference': float(request.form['waist_circumference']),
            'chest_circumference': float(request.form['chest_circumference']),
            'daily_calorie_goal_met': 'daily_calorie_goal_met' in request.form,
            'exercise_routine_done': 'exercise_routine_done' in request.form,
            'notes': request.form['notes']
        }
        
        db = get_db()
        cursor = db.cursor()
        
        try:
            cursor.execute("""
                INSERT INTO weekly_progress 
                (user_id, week_number, weight, waist_circumference, chest_circumference,
                 daily_calorie_goal_met, exercise_routine_done, notes, date_recorded)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                weight=%s, waist_circumference=%s, chest_circumference=%s,
                daily_calorie_goal_met=%s, exercise_routine_done=%s, notes=%s, date_recorded=%s
            """, (session['user_id'], data['week_number'], data['weight'], 
                  data['waist_circumference'], data['chest_circumference'],
                  data['daily_calorie_goal_met'], data['exercise_routine_done'], 
                  data['notes'], datetime.now().date(),
                  data['weight'], data['waist_circumference'], data['chest_circumference'],
                  data['daily_calorie_goal_met'], data['exercise_routine_done'], 
                  data['notes'], datetime.now().date()))
            db.commit()
            flash('Data berhasil disimpan!', 'success')
        except Exception as e:
            flash('Terjadi kesalahan saat menyimpan data!', 'error')
        finally:
            cursor.close()
            db.close()
    
    # Get all progress data
    db = get_db()
    cursor = db.cursor()
    cursor.execute("""
        SELECT week_number, weight, waist_circumference, chest_circumference,
               daily_calorie_goal_met, exercise_routine_done, notes, date_recorded
        FROM weekly_progress 
        WHERE user_id = %s 
        ORDER BY week_number ASC
    """, (session['user_id'],))
    progress_data = cursor.fetchall()
    cursor.close()
    db.close()
    
    return render_template('tracker.html', progress_data=progress_data)

@app.route('/exercise', methods=['GET', 'POST'])
def exercise():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        # Get user weight for calorie calculation
        db = get_db()
        cursor = db.cursor()
        cursor.execute("SELECT current_weight FROM user_profiles WHERE user_id = %s", (session['user_id'],))
        weight_data = cursor.fetchone()
        user_weight = decimal_to_float(weight_data[0]) if weight_data else 70.0  # default 70kg
        
        # Get MET value for exercise
        exercise_type = request.form['exercise_type']
        cursor.execute("SELECT met_value FROM exercise_met_values WHERE exercise_type = %s", (exercise_type,))
        met_data = cursor.fetchone()
        met_value = decimal_to_float(met_data[0]) if met_data else 5.0  # default MET value
        
        duration = int(request.form['duration_minutes'])
        distance = float(request.form['distance_km']) if request.form['distance_km'] else 0
        calories_burned = calculate_exercise_calories(user_weight, met_value, duration)
        
        # Save exercise data
        try:
            cursor.execute("""
                INSERT INTO exercise_log 
                (user_id, week_number, exercise_type, duration_minutes, distance_km, calories_burned, notes, date_recorded)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """, (session['user_id'], int(request.form['week_number']), exercise_type,
                  duration, distance, calories_burned, request.form['notes'], datetime.now().date()))
            db.commit()
            flash(f'Data olahraga berhasil disimpan! Kalori terbakar: {calories_burned}', 'success')
        except Exception as e:
            flash('Terjadi kesalahan saat menyimpan data!', 'error')
        finally:
            cursor.close()
            db.close()
    
    # Get exercise data
    db = get_db()
    cursor = db.cursor()
    cursor.execute("""
        SELECT week_number, exercise_type, duration_minutes, distance_km, calories_burned, notes, date_recorded
        FROM exercise_log 
        WHERE user_id = %s 
        ORDER BY week_number ASC, date_recorded DESC
    """, (session['user_id'],))
    exercise_data = cursor.fetchall()
    
    # Get available exercise types
    cursor.execute("SELECT exercise_type FROM exercise_met_values ORDER BY exercise_type")
    exercise_types = [row[0] for row in cursor.fetchall()]
    
    cursor.close()
    db.close()
    
    return render_template('exercise.html', exercise_data=exercise_data, exercise_types=exercise_types)

def get_user_calorie_goal(user_id):
    """Ambil target kalori harian user berdasarkan profil"""
    db = get_db()
    cursor = db.cursor()
    cursor.execute("""
        SELECT current_weight, height, age, gender, activity_level, goal_type 
        FROM user_profiles WHERE user_id = %s
    """, (user_id,))
    profile = cursor.fetchone()
    cursor.close()
    db.close()
    
    if not profile:
        return 2000  # default

    weight, height, age, gender, activity_level, goal_type = profile

    # Convert Decimal to float
    weight = decimal_to_float(weight)
    height = decimal_to_float(height)
    age = int(age)

    bmr = calculate_bmr(weight, height, age, gender)
    tdee = calculate_tdee(bmr, activity_level)
    return int(calculate_calorie_recommendation(tdee, goal_type))

def calculate_calorie_status(consumed, goal):
    """Tentukan status kalori (deficit/surplus/maintenance)"""
    difference = consumed - goal
    if difference < -100:
        return 'deficit'
    elif difference > 100:
        return 'surplus'
    else:
        return 'maintenance'

@app.route('/daily_log', methods=['GET', 'POST'])
def daily_log():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        log_date = request.form['log_date']
        total_calories_consumed = int(request.form.get('total_calories_consumed', 0) or 0)
        total_calories_burned = int(request.form.get('total_calories_burned', 0) or 0)
        notes = request.form.get('notes', '')
        
        # Ambil target kalori user
        calorie_goal = get_user_calorie_goal(session['user_id'])
        
        # Hitung net calories dan status
        net_calories = total_calories_consumed - total_calories_burned
        calorie_status = calculate_calorie_status(net_calories, calorie_goal)
        
        db = get_db()
        cursor = db.cursor()
        try:
            cursor.execute("""
                INSERT INTO daily_log 
                (user_id, log_date, total_calories_consumed, total_calories_burned_exercise, 
                 net_calories, calorie_goal, calorie_status, notes)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                total_calories_consumed=%s, total_calories_burned_exercise=%s,
                net_calories=%s, calorie_goal=%s, calorie_status=%s, notes=%s
            """, (
                session['user_id'], log_date, total_calories_consumed, total_calories_burned,
                net_calories, calorie_goal, calorie_status, notes,
                total_calories_consumed, total_calories_burned, net_calories,
                calorie_goal, calorie_status, notes
            ))
            db.commit()
            flash('Catatan harian berhasil disimpan!', 'success')
        except Exception as e:
            flash('Terjadi kesalahan saat menyimpan data!', 'error')
        finally:
            cursor.close()
            db.close()
    
    # Ambil data catatan harian (7 hari terakhir)
    db = get_db()
    cursor = db.cursor()
    cursor.execute("""
        SELECT log_date, total_calories_consumed, total_calories_burned_exercise,
               net_calories, calorie_goal, calorie_status, notes
        FROM daily_log 
        WHERE user_id = %s 
        ORDER BY log_date DESC 
        LIMIT 7
    """, (session['user_id'],))
    daily_logs = cursor.fetchall()
    
    # Ambil ringkasan minggu ini
    cursor.execute("""
        SELECT 
            AVG(total_calories_consumed) as avg_consumed,
            AVG(total_calories_burned_exercise) as avg_burned,
            AVG(net_calories) as avg_net,
            SUM(CASE WHEN calorie_status = 'deficit' THEN 1 ELSE 0 END) as deficit_days,
            SUM(CASE WHEN calorie_status = 'surplus' THEN 1 ELSE 0 END) as surplus_days,
            COUNT(*) as total_days
        FROM daily_log 
        WHERE user_id = %s 
        AND log_date >= DATE_SUB(CURDATE(), INTERVAL 7 DAY)
    """, (session['user_id'],))
    weekly_summary = cursor.fetchone()
    
    cursor.close()
    db.close()
    
    # Ambil target kalori hari ini
    today_goal = get_user_calorie_goal(session['user_id'])
    
    return render_template('daily_log.html', 
                         daily_logs=daily_logs, 
                         weekly_summary=weekly_summary,
                         today_goal=today_goal,
                         today_date=datetime.now().strftime('%Y-%m-%d'))

@app.route('/api/exercise_calories/<date>')
def get_exercise_calories(date):
    """API endpoint untuk mendapatkan total kalori terbakar pada tanggal tertentu"""
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    db = get_db()
    cursor = db.cursor()
    cursor.execute("""
        SELECT COALESCE(SUM(calories_burned), 0) 
        FROM exercise_log 
        WHERE user_id = %s AND date_recorded = %s
    """, (session['user_id'], date))
    total_burned = cursor.fetchone()[0]
    cursor.close()
    db.close()
    
    return jsonify({'total_calories_burned': int(total_burned or 0)})

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    db = get_db()
    cursor = db.cursor()

    # Get user profile
    cursor.execute("SELECT * FROM user_profiles WHERE user_id = %s", (session['user_id'],))
    profile = cursor.fetchone()
    
    # Convert profile decimal values to float for calculations
    if profile:
        profile = list(profile)
        # Convert decimal fields: height, weight, goal_weight (indices 5, 6, 7)
        for i in [5, 6, 7]:
            if profile[i] is not None:
                profile[i] = decimal_to_float(profile[i])

    # Get recent progress
    cursor.execute("""
        SELECT week_number, weight, waist_circumference, chest_circumference, 
               daily_calorie_goal_met, exercise_routine_done, date_recorded
        FROM weekly_progress 
        WHERE user_id = %s 
        ORDER BY week_number DESC 
        LIMIT 5
    """, (session['user_id'],))
    recent_progress = cursor.fetchall()
    
    # Convert decimal values in recent_progress
    if recent_progress:
        recent_progress = [
            (
                row[0],  # week_number
                decimal_to_float(row[1]),  # weight
                decimal_to_float(row[2]),  # waist
                decimal_to_float(row[3]),  # chest
                row[4],  # goal_met
                row[5],  # exercise_done
                row[6]   # date
            ) for row in recent_progress
        ]

    # Get today's log
    cursor.execute("""
        SELECT total_calories_consumed, total_calories_burned_exercise, 
               net_calories, calorie_goal, calorie_status
        FROM daily_log 
        WHERE user_id = %s AND log_date = CURDATE()
    """, (session['user_id'],))
    today_log = cursor.fetchone()

    # Get this week's summary
    cursor.execute("""
        SELECT 
            AVG(net_calories) as avg_net_calories,
            COUNT(CASE WHEN calorie_status = 'deficit' THEN 1 END) as deficit_days,
            COUNT(*) as total_logged_days
        FROM daily_log 
        WHERE user_id = %s 
        AND log_date >= DATE_SUB(CURDATE(), INTERVAL 7 DAY)
    """, (session['user_id'],))
    week_summary = cursor.fetchone()
    
    # Convert decimal values in week_summary
    if week_summary and week_summary[0] is not None:
        week_summary = (
            decimal_to_float(week_summary[0]),  # avg_net_calories
            week_summary[1],  # deficit_days
            week_summary[2]   # total_logged_days
        )

    cursor.close()
    db.close()

    return render_template('dashboard.html', 
                          profile=profile if profile else [], 
                          recent_progress=recent_progress if recent_progress else [], 
                          today_log=today_log if today_log else [], 
                          week_summary=week_summary if week_summary else [])

if __name__ == '__main__':
    app.run(debug=True)