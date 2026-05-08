# database.py
# handles all database operations
# uses pymysql to fix authentication error

import pymysql
import pymysql.cursors
import random
import string
import hashlib
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timedelta

# your MySQL connection details
DB_CONFIG = {
    "host": "127.0.0.1",
    "port": 3306,
    "user": "root",
    "password": "Your_password",
    "database": "smartbank",
    "charset": "utf8mb4",
    "cursorclass": pymysql.cursors.DictCursor
}

# your gmail details for sending OTP
# step 1: enable 2fa on your gmail account
# step 2: go to google account > security > app passwords
# step 3: create app password and paste here
GMAIL_USER = "your_mail@gmail.com"
GMAIL_PASS = "your_app_password"


def get_connection():
    # creates connection to MySQL
    try:
        conn = pymysql.connect(**DB_CONFIG)
        return conn
    except Exception as e:
        print("MySQL Error:", e)
        raise e


def hash_password(password):
    # converts password to SHA256 hash
    # this is one way - cannot be reversed
    # hello123 → 2ef7bde608ce5404e97d5f042f95f89f1c232871
    return hashlib.sha256(password.encode()).hexdigest()


def generate_otp():
    # generates 6 digit random OTP
    # example: 847293
    return "".join(random.choices(string.digits, k=6))


def send_otp_email(email, otp):
    # sends OTP to user email via Gmail SMTP
    try:
        msg = MIMEMultipart()
        msg["From"] = GMAIL_USER
        msg["To"] = email
        msg["Subject"] = "SmartBank - Password Reset OTP"

        body = (
            "Hello!\n\n"
            "You requested a password reset for your SmartBank account.\n\n"
            "Your OTP is: " + otp + "\n\n"
            "This OTP is valid for 10 minutes only.\n\n"
            "If you did not request this, please ignore this email.\n\n"
            "SmartBank Team"
        )

        msg.attach(MIMEText(body, "plain"))

        # connect to gmail smtp server
        server = smtplib.SMTP("smtp.gmail.com", 587)
        server.starttls()
        server.login(GMAIL_USER, GMAIL_PASS)
        server.sendmail(GMAIL_USER, email, msg.as_string())
        server.quit()

        print("OTP email sent to:", email)
        return True

    except Exception as e:
        print("Email Error:", e)
        return False


def create_tables():
    # creates all tables when app starts
    conn = get_connection()
    cursor = conn.cursor()

    # users table - for login
    # stores both plain password (for demo) and hash (for security)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INT AUTO_INCREMENT PRIMARY KEY,
            email VARCHAR(100) UNIQUE NOT NULL,
            plain_password VARCHAR(255),
            password_hash VARCHAR(255) NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # otps table - for forgot password
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS otps (
            id INT AUTO_INCREMENT PRIMARY KEY,
            email VARCHAR(100) NOT NULL,
            otp VARCHAR(10) NOT NULL,
            expires_at DATETIME NOT NULL,
            used TINYINT DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # customers table - personal details
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS customers (
            id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(100),
            age INT,
            address TEXT,
            email VARCHAR(100) UNIQUE,
            phone VARCHAR(20),
            credit_score INT,
            monthly_income INT,
            employment VARCHAR(50),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # applications table - loan applications
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS applications (
            id INT AUTO_INCREMENT PRIMARY KEY,
            customer_id INT,
            loan_type VARCHAR(50),
            loan_amount INT,
            tenure INT,
            purpose TEXT,
            decision VARCHAR(30),
            approved_amount INT,
            interest_rate DECIMAL(5,2),
            monthly_emi INT,
            officer_words TEXT,
            applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # accounts table - bank accounts for approved loans
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS accounts (
            id INT AUTO_INCREMENT PRIMARY KEY,
            customer_id INT,
            application_id INT,
            account_number VARCHAR(20) UNIQUE,
            loan_amount INT,
            interest_rate DECIMAL(5,2),
            monthly_emi INT,
            tenure INT,
            status VARCHAR(20) DEFAULT 'ACTIVE',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # ensure legacy users schema contains required password columns
    ensure_user_schema()

    conn.commit()
    cursor.close()
    conn.close()
    print("MySQL tables ready")


def column_exists(table, column):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT 1 FROM information_schema.columns WHERE table_schema = %s AND table_name = %s AND column_name = %s",
        (DB_CONFIG["database"], table, column)
    )
    exists = cursor.fetchone() is not None
    cursor.close()
    conn.close()
    return exists


def ensure_user_schema():
    # ensure legacy users table columns are present for password reset and registration
    conn = get_connection()
    cursor = conn.cursor()

    if not column_exists("users", "plain_password"):
        cursor.execute("ALTER TABLE users ADD COLUMN plain_password VARCHAR(255)")

    if not column_exists("users", "password_hash"):
        cursor.execute("ALTER TABLE users ADD COLUMN password_hash VARCHAR(255) NOT NULL")

    conn.commit()
    cursor.close()
    conn.close()


def register_user(email, password):
    # saves new user with both plain and hashed password
    # returns user id or None if email exists
    conn = get_connection()
    cursor = conn.cursor()

    try:
        if column_exists("users", "plain_password"):
            cursor.execute(
                "INSERT INTO users (email, plain_password, password_hash) VALUES (%s, %s, %s)",
                (email, password, hash_password(password))
            )
        else:
            cursor.execute(
                "INSERT INTO users (email, password_hash) VALUES (%s, %s)",
                (email, hash_password(password))
            )

        user_id = cursor.lastrowid
        conn.commit()
        cursor.close()
        conn.close()
        return user_id

    except pymysql.err.IntegrityError:
        cursor.close()
        conn.close()
        return None


def login_user(email, password):
    # checks email and password
    # returns user dict or None
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT * FROM users WHERE email = %s AND password_hash = %s",
        (email, hash_password(password))
    )
    user = cursor.fetchone()
    cursor.close()
    conn.close()
    return user


def save_otp(email, otp):
    # saves OTP to database with 10 minute expiry
    conn = get_connection()
    cursor = conn.cursor()

    # delete old OTPs for this email first
    cursor.execute(
        "DELETE FROM otps WHERE email = %s",
        (email,)
    )

    # calculate expiry time - 10 minutes from now
    expires_at = datetime.now() + timedelta(minutes=10)

    cursor.execute(
        "INSERT INTO otps (email, otp, expires_at) VALUES (%s, %s, %s)",
        (email, otp, expires_at)
    )

    conn.commit()
    cursor.close()
    conn.close()
    print("OTP saved for:", email)


def check_otp(email, otp):
    # checks if OTP is correct and not expired
    # returns True if valid, False if invalid or expired
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT * FROM otps
        WHERE email = %s
        AND otp = %s
        AND expires_at > NOW()
        AND used = 0
    """, (email, otp))

    result = cursor.fetchone()

    if result:
        # mark OTP as used so it cannot be used again
        cursor.execute(
            "UPDATE otps SET used = 1 WHERE id = %s",
            (result["id"],)
        )
        conn.commit()

    cursor.close()
    conn.close()
    return result is not None


def update_password(email, new_password):
    # updates password for user and preserves compatibility with legacy schemas
    conn = get_connection()
    cursor = conn.cursor()

    if column_exists("users", "plain_password"):
        cursor.execute("""
            UPDATE users SET
                plain_password = %s,
                password_hash = %s
            WHERE email = %s
        """, (new_password, hash_password(new_password), email))
    else:
        cursor.execute(
            "UPDATE users SET password_hash = %s WHERE email = %s",
            (hash_password(new_password), email)
        )

    conn.commit()
    cursor.close()
    conn.close()
    print("Password updated for:", email)


def is_first_time_user(email):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM customers WHERE email = %s", (email,))
    result = cursor.fetchone()
    cursor.close()
    conn.close()
    return result is None


def save_customer(data):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT id FROM customers WHERE email = %s",
        (data.get("email"),)
    )
    existing = cursor.fetchone()

    if existing:
        cursor.execute("""
            UPDATE customers SET
                name = %s, age = %s, address = %s,
                phone = %s, credit_score = %s,
                monthly_income = %s, employment = %s
            WHERE email = %s
        """, (
            data.get("name"), data.get("age"),
            data.get("address"), data.get("phone"),
            data.get("credit_score"), data.get("income"),
            data.get("employment"), data.get("email")
        ))
        customer_id = existing["id"]
    else:
        cursor.execute("""
            INSERT INTO customers
                (name, age, address, email, phone,
                 credit_score, monthly_income, employment)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            data.get("name"), data.get("age"),
            data.get("address"), data.get("email"),
            data.get("phone"), data.get("credit_score"),
            data.get("income"), data.get("employment")
        ))
        customer_id = cursor.lastrowid

    conn.commit()
    cursor.close()
    conn.close()
    return customer_id


def save_application(customer_id, loan_data, decision):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO applications
            (customer_id, loan_type, loan_amount, tenure,
             purpose, decision, approved_amount,
             interest_rate, monthly_emi, officer_words)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """, (
        customer_id,
        loan_data.get("loan_type"),
        loan_data.get("loan_amount"),
        loan_data.get("tenure"),
        loan_data.get("purpose"),
        decision.get("decision"),
        decision.get("approved_amount", 0),
        decision.get("interest_rate", 0),
        decision.get("monthly_emi", 0),
        decision.get("officer_words", "")
    ))

    application_id = cursor.lastrowid
    conn.commit()
    cursor.close()
    conn.close()
    return application_id


def create_account(customer_id, application_id, decision):
    conn = get_connection()
    cursor = conn.cursor()

    account_number = "SB" + "".join(random.choices(string.digits, k=8))

    cursor.execute("""
        INSERT INTO accounts
            (customer_id, application_id, account_number,
             loan_amount, interest_rate, monthly_emi, tenure)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
    """, (
        customer_id, application_id, account_number,
        decision.get("approved_amount", 0),
        decision.get("interest_rate", 0),
        decision.get("monthly_emi", 0),
        decision.get("tenure_years", 0)
    ))

    conn.commit()
    cursor.close()
    conn.close()
    return account_number


def get_customer_by_email(email):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM customers WHERE email = %s", (email,))
    customer = cursor.fetchone()
    cursor.close()
    conn.close()
    return customer


def get_customer_history(customer_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT * FROM applications
        WHERE customer_id = %s
        ORDER BY applied_at DESC
    """, (customer_id,))
    apps = cursor.fetchall()
    cursor.close()
    conn.close()
    return apps


def get_customer_account(customer_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT * FROM accounts
        WHERE customer_id = %s
        ORDER BY created_at DESC LIMIT 1
    """, (customer_id,))
    account = cursor.fetchone()
    cursor.close()
    conn.close()
    return account


def check_account_number_in_db(account_number):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id FROM accounts WHERE account_number = %s",
        (account_number.strip(),)
    )
    result = cursor.fetchone()
    cursor.close()
    conn.close()
    return result is not None