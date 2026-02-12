# FitTrack 🏋️‍♂️

A comprehensive fitness tracking web application built with Flask that helps users monitor their weight loss journey, track daily calorie intake, log exercises, and visualize progress over time.

![FitTrack](https://img.shields.io/badge/Flask-2.3.0-green)
![MySQL](https://img.shields.io/badge/MySQL-8.0-blue)
![Bootstrap](https://img.shields.io/badge/Bootstrap-5.3.0-purple)
![License](https://img.shields.io/badge/license-MIT-orange)

## ✨ Features

### 🎯 Core Features
- **User Authentication**: Secure registration and login system with password hashing
- **Profile Management**: Set up personal information, fitness goals, and activity levels
- **Calorie Calculator**: Automatic BMR and TDEE calculation based on user profile
- **Daily Calorie Logging**: Track daily calorie intake and expenditure
- **Exercise Tracker**: Log various exercises with automatic calorie burn calculation
- **Weekly Progress Tracking**: Monitor weight, waist, and chest measurements
- **Interactive Dashboard**: Visual representation of fitness progress and goals

### 📊 Advanced Features
- **MET-based Calorie Calculation**: Accurate exercise calorie burn using MET values
- **Goal-based Recommendations**: Personalized calorie targets (deficit/maintenance/surplus)
- **Real-time Calculations**: Dynamic calorie status updates
- **Weekly Summaries**: Average calorie intake, deficit days, and progress metrics
- **Recent Activity Feed**: Track your latest logs and achievements

## 🚀 Technologies Used

- **Backend**: Flask (Python)
- **Database**: MySQL
- **Frontend**: Bootstrap 5, HTML5, CSS3, JavaScript/jQuery
- **Security**: bcrypt for password hashing
- **Icons**: Bootstrap Icons

## 📋 Prerequisites

Before running this application, make sure you have the following installed:

- Python 3.8+
- MySQL Server 8.0+
- pip (Python package manager)

## 🔧 Installation

1. **Clone the repository**
```bash
git clone https://github.com/yourusername/fittrack.git
cd fittrack
```

2. **Create a virtual environment**
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. **Install required packages**
```bash
pip install flask mysql-python bcrypt
```

4. **Set up the database**

Create a MySQL database and run the following SQL schema:

```sql
CREATE DATABASE fittrack;
USE fittrack;

-- Users table
CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- User profiles table
CREATE TABLE user_profiles (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    name VARCHAR(100) NOT NULL,
    age INT NOT NULL,
    gender ENUM('male', 'female') NOT NULL,
    height DECIMAL(5,2) NOT NULL,
    current_weight DECIMAL(5,2) NOT NULL,
    goal_weight DECIMAL(5,2) NOT NULL,
    activity_level ENUM('sedentary', 'light', 'moderate', 'active', 'very_active') NOT NULL,
    goal_type ENUM('deficit', 'maintenance', 'surplus') NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    UNIQUE KEY unique_user (user_id)
);

-- Weekly progress table
CREATE TABLE weekly_progress (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    week_number INT NOT NULL,
    weight DECIMAL(5,2) NOT NULL,
    waist_circumference DECIMAL(5,2) NOT NULL,
    chest_circumference DECIMAL(5,2) NOT NULL,
    daily_calorie_goal_met BOOLEAN DEFAULT FALSE,
    exercise_routine_done BOOLEAN DEFAULT FALSE,
    notes TEXT,
    date_recorded DATE NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    UNIQUE KEY unique_week (user_id, week_number)
);

-- Exercise MET values table
CREATE TABLE exercise_met_values (
    id INT AUTO_INCREMENT PRIMARY KEY,
    exercise_type VARCHAR(100) UNIQUE NOT NULL,
    met_value DECIMAL(4,2) NOT NULL
);

-- Insert common exercises with MET values
INSERT INTO exercise_met_values (exercise_type, met_value) VALUES
('Walking (slow)', 3.0),
('Walking (moderate)', 4.0),
('Walking (brisk)', 5.0),
('Running (6 mph)', 9.8),
('Running (8 mph)', 11.8),
('Cycling (moderate)', 6.8),
('Cycling (vigorous)', 10.0),
('Swimming (moderate)', 5.8),
('Swimming (vigorous)', 9.8),
('Weight Training', 6.0),
('Yoga', 3.0),
('Pilates', 4.0),
('Dancing', 4.8),
('Jumping Rope', 12.3),
('Elliptical', 5.0),
('Rowing', 7.0),
('Basketball', 6.5),
('Football', 8.0),
('Tennis', 7.3),
('Hiking', 6.0);

-- Exercise log table
CREATE TABLE exercise_log (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    week_number INT NOT NULL,
    exercise_type VARCHAR(100) NOT NULL,
    duration_minutes INT NOT NULL,
    distance_km DECIMAL(5,2),
    calories_burned INT NOT NULL,
    notes TEXT,
    date_recorded DATE NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- Daily log table
CREATE TABLE daily_log (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    log_date DATE NOT NULL,
    total_calories_consumed INT NOT NULL,
    total_calories_burned_exercise INT NOT NULL,
    net_calories INT NOT NULL,
    calorie_goal INT NOT NULL,
    calorie_status ENUM('deficit', 'surplus', 'maintenance') NOT NULL,
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    UNIQUE KEY unique_daily_log (user_id, log_date)
);
```

5. **Configure the application**

Create a `config.py` file in the root directory:

```python
class Config:
    SECRET_KEY = 'your-secret-key-here'  # Change this to a random secret key
    MYSQL_HOST = 'localhost'
    MYSQL_USER = 'your-mysql-username'
    MYSQL_PASSWORD = 'your-mysql-password'
    MYSQL_DB = 'fittrack'
```

6. **Run the application**
```bash
python app.py
```

The application will be available at `http://localhost:5000`

## 📱 Usage

1. **Register an Account**: Create a new account with username, email, and password
2. **Set Up Profile**: Enter your personal information, current weight, and fitness goals
3. **Get Recommendations**: View your personalized BMR, TDEE, and daily calorie targets
4. **Log Daily Calories**: Track your daily food intake and exercise
5. **Record Exercises**: Log your workouts with automatic calorie burn calculation
6. **Track Progress**: Monitor weekly measurements and see your progress over time
7. **View Dashboard**: Check your overall fitness statistics and recent activities

## 🔐 Security Features

- Password hashing using bcrypt
- Session-based authentication
- CSRF protection
- SQL injection prevention through parameterized queries

## 📊 Calorie Calculations

### BMR (Basal Metabolic Rate)
Uses the Mifflin-St Jeor equation:
- **Men**: BMR = (10 × weight in kg) + (6.25 × height in cm) - (5 × age) + 5
- **Women**: BMR = (10 × weight in kg) + (6.25 × height in cm) - (5 × age) - 161

### TDEE (Total Daily Energy Expenditure)
BMR multiplied by activity level factor:
- Sedentary: BMR × 1.2
- Light Activity: BMR × 1.375
- Moderate Activity: BMR × 1.55
- Active: BMR × 1.725
- Very Active: BMR × 1.9

### Exercise Calories
Calories burned = (MET value × weight in kg × duration in minutes) / 60

## 👨‍💻 Author

M Malik Hakim Argadiredja

## 🙏 Acknowledgments

- Bootstrap for the responsive UI framework
- Flask community for excellent documentation
- MET values based on the Compendium of Physical Activities

## 📞 Support

For support, email malikhakim030505@gmail.com.

## 🔮 Future Enhancements

- [ ] Mobile app version
- [ ] Food database integration
- [ ] Barcode scanner for nutrition facts
- [ ] Social features (friend connections, challenges)
- [ ] Advanced data visualization with charts
- [ ] Export data to CSV/PDF
- [ ] Meal planning features
- [ ] Workout routine templates
- [ ] Integration with fitness wearables
- [ ] Multi-language support

---

**Note**: This application is for educational and personal use. Always consult with healthcare professionals before starting any fitness or diet program.
