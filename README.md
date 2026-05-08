# SmartBank - AI Loan Agent

A complete AI-powered bank loan processing system with login,
dashboard, chatbot, and MySQL database memory.

---

## Features

- User registration and login with password hashing
- Forgot password with OTP sent to email
- Personal dashboard showing profile and loan history
- AI chatbot that remembers returning customers
- Loan approval or rejection by AI (Llama 3.3 via Groq)
- EMI calculation using standard banking formula
- Bank account creation for approved loans
- Data stored permanently in MySQL database

---

## Tech Stack

Backend   : Python, Flask
Database  : MySQL (via pymysql)
AI Model  : Llama 3.3 70B (Groq API - free)
Email     : Gmail SMTP
Security  : SHA256 password hashing, Flask sessions
Frontend  : HTML, CSS

---

## Project Structure

smartbank/
|-- app.py           (main Flask backend)
|-- database.py      (all database functions)
|-- requirements.txt
|-- .env
|-- .env.example
|-- .gitignore
|-- README.md
|-- static/
    |-- bank.html      (main bank website)
    |-- login.html     (login and register)
    |-- dashboard.html (user dashboard)
    |-- forgot.html    (forgot password)

---

## Database Tables

users        : email, password (plain for demo), password_hash
otps         : email, otp code, expiry time
customers    : name, age, address, income, credit score
applications : loan type, amount, decision, EMI
accounts     : account number, loan amount, status

---

## How to Run

Step 1 - Create MySQL database
  Open MySQL Workbench
  Run: CREATE DATABASE smartbank;

Step 2 - Edit database.py
  Change password to your MySQL password
  Change GMAIL_USER to your Gmail
  Change GMAIL_PASS to your Gmail App Password

Step 3 - Create .env file
  GROQ_KEY=your_groq_key_here

Step 4 - Install libraries
  pip install flask flask-cors groq python-dotenv pymysql

Step 5 - Run
  python app.py

Step 6 - Open browser
  http://localhost:5000

---

## Gmail Setup for OTP

1. Go to your Google Account
2. Click Security
3. Enable 2-Step Verification
4. Search for App Passwords
5. Create App Password for Mail
6. Copy the 16 digit password
7. Paste in database.py as GMAIL_PASS

---

## How Password Security Works

User types    : hello123
SHA256 formula: hello123 → 2ef7bde608ce5404e97d5f042f95f89f1c232871
Stored in DB  : 2ef7bde608ce5404e97d5f042f95f89f1c232871

When login:
User types    : hello123
SHA256 again  : hello123 → 2ef7bde608...
Compare with DB: match? → login success

The original password can never be recovered from the hash.

---

## Author

Name    : Rakghitha S M R
Course  : B.Tech AI and Data Science
College : Muthayammal Engineering College
Email   : smrrakghitha@gmail.com
