# SmartBank - AI Loan Agent

A complete AI-powered bank loan processing system built with
Python Flask, MySQL, and Groq AI. The system includes user
login, personal dashboard, AI chatbot, forgot password with
OTP email, and permanent MySQL database memory.

---

## What This Project Does

SmartBank is not a simple chatbot. It is an AI Agent that
thinks step by step like a real bank officer.

The customer logs in and opens the chatbot. The chatbot
collects their details one by one. The AI agent then checks
eligibility rules, calculates EMI using the standard banking
formula, and sends everything to Llama AI which gives a
decision like a real senior banker.

All data is saved in MySQL. When the customer comes back,
the system remembers them by their email and shows their
complete history.

---

## Features

- User registration and login with password hashing
- Forgot password with OTP sent to email (Gmail SMTP)
- Personal dashboard showing profile, loan history, account
- AI chatbot that remembers returning customers
- Asks returning customers if their details have changed
- Updates changed details in MySQL automatically
- Loan approval or rejection by AI (Llama 3.3 via Groq)
- EMI calculation using standard banking formula
- Bank account creation for approved loans
- Checks if customer already has an account before creating
- Data stored permanently in MySQL database
- Session based authentication (login stays active)
- Password hashing with SHA256 for security
- Plain password also stored for demo visibility in Workbench

---

## Tech Stack

```txt
Frontend  : HTML, CSS, JavaScript
Backend   : Python, Flask
Database  : MySQL (accessed via pymysql library)
AI Model  : Llama 3.3 70B (Groq API - completely free)
Email     : Gmail SMTP (for OTP delivery)
Security  : SHA256 password hashing, Flask session cookies
```

---

## AI Concepts Used

### AI Agent

A chatbot takes input and gives output directly.
An AI agent uses tools step by step before answering.

This project uses 3 tools before giving any decision:

- Tool 1: Check eligibility rules (age, credit score, salary)
- Tool 2: Calculate EMI using banking formula
- Tool 3: Send all results to Llama AI for final decision

### Prompt Engineering

The message sent to AI is carefully written to tell the AI
to act as a senior bank officer, follow specific rules,
and reply only in JSON format. This is called prompt engineering.

### RAG (Retrieval Augmented Generation)

When a bank policy PDF is uploaded, the system reads all
pages, splits into chunks, and searches relevant sections
using FAISS. The AI uses the actual bank document to make
decisions instead of just its training data.

---

## Project Structure

```txt
smartbank/
|
|-- app.py              (main Flask backend - all routes here)
|-- database.py         (all MySQL database functions)
|-- requirements.txt    (all Python libraries needed)
|-- .env                (API key - NOT uploaded to GitHub)
|-- .env.example        (template showing what .env needs)
|-- .gitignore          (tells Git what files to ignore)
|-- README.md           (this file)
|
|-- static/
    |-- bank.html       (main bank website with chat button)
    |-- login.html      (login and register page)
    |-- dashboard.html  (user dashboard after login)
    |-- forgot.html     (forgot password - 3 step OTP flow)
```

---

## Database Tables

```txt
users table:
  id             - unique number for each user
  email          - user email address (unique)
  plain_password - actual password (visible in Workbench for demo)
  password_hash  - SHA256 hashed password (used for security)
  created_at     - date and time of registration

otps table:
  id         - unique number
  email      - whose OTP this is
  otp        - 6 digit OTP code
  expires_at - when OTP becomes invalid (10 minutes)
  used       - 0 means fresh, 1 means already used
  created_at - when OTP was generated

customers table:
  id             - unique customer number
  name           - full name
  age            - age in years
  address        - home address
  email          - same email as users table
  phone          - phone number
  credit_score   - credit score 300 to 900
  monthly_income - monthly salary in rupees
  employment     - Salaried / Self-employed etc
  created_at     - when profile was created

applications table:
  id              - unique application number
  customer_id     - links to customers table
  loan_type       - Home / Personal / Car / Education
  loan_amount     - amount requested in rupees
  tenure          - repayment years
  purpose         - reason for loan
  decision        - APPROVED or REJECTED
  approved_amount - amount approved by AI
  interest_rate   - rate given by AI
  monthly_emi     - monthly payment amount
  officer_words   - AI explanation in human language
  applied_at      - date of application

accounts table:
  id             - unique account number
  customer_id    - links to customers table
  application_id - links to applications table
  account_number - bank account like SB12345678
  loan_amount    - approved loan amount
  interest_rate  - interest rate
  monthly_emi    - monthly payment
  tenure         - repayment period
  status         - ACTIVE or CLOSED
  created_at     - when account was created
```

---

## How to Run This Project

### Step 1 - Create MySQL Database

Open MySQL Workbench and run:

```sql
CREATE DATABASE smartbank;
```

### Step 2 - Configure database.py

Open database.py and change these values:

```python
DB_CONFIG = {
    "password": "your_mysql_password_here",
}

GMAIL_USER = "your_gmail@gmail.com"
GMAIL_PASS = "your_gmail_app_password_here"
```

### Step 3 - Create .env File

Create a file called `.env` in the project folder:

```env
GROQ_KEY=your_groq_api_key_here
```

Get free Groq API key from:

```txt
https://console.groq.com
```

### Step 4 - Install Libraries

```bash
pip install flask flask-cors groq python-dotenv pymysql
```

### Step 5 - Run the App

```bash
python app.py
```

You should see:

```txt
MySQL tables ready
SmartBank AI Loan Agent starting...
Open: http://localhost:5000
```

### Step 6 - Open in Browser

```txt
http://localhost:5000
```

---

## Gmail Setup for OTP Emails

The forgot password feature sends OTP to user email via Gmail.
You need a Gmail App Password (not your regular password).

Steps:

```txt
1. Go to myaccount.google.com
2. Click Security on the left side
3. Enable 2-Step Verification
4. Search for App Passwords
5. Click App Passwords
6. Under Select App choose Mail
7. Under Select Device choose Windows Computer
8. Click Generate
9. Copy the 16 character password shown
10. Paste it in database.py as GMAIL_PASS
```

Important:

```txt
App Password Example:
abcd efgh ijkl mnop

Remove spaces:
abcdefghijklmnop
```

---

## How Password Security Works

```txt
REGISTRATION:
User types password  : hello123
SHA256 converts it   : hello123 → 2ef7bde608ce5404e97d5f042f95f89f

Saved in MySQL:
plain_password = hello123
password_hash  = 2ef7bde608ce5404...

LOGIN:
User types password  : hello123
SHA256 converts it   : hello123 → 2ef7bde608ce5404...

Compare:
2ef7bde608... == 2ef7bde608...

LOGIN SUCCESS

WRONG PASSWORD:
wrongpass → 9f86d081884c7d659a2f

Compare:
9f86d081... != 2ef7bde608...

LOGIN FAILED

IF DATABASE IS STOLEN:
Hacker sees:
2ef7bde608ce5404e97d5f042f95f89f

SHA256 cannot be reversed back to hello123
```

---

## How Forgot Password Works

```txt
Step 1: User clicks Forgot Password
Step 2: User enters email
Step 3: System generates OTP
Step 4: OTP saved in MySQL
Step 5: OTP sent via Gmail SMTP
Step 6: User enters OTP
Step 7: System checks OTP validity
Step 8: User sets new password
Step 9: Password updated in database
Step 10: User logs in again
```

---

## How Session Works

```txt
Session = temporary memory stored in browser cookie

LOGIN:
session["user_email"] = "test@gmail.com"

Browser stores encrypted cookie

Each request:
Browser sends cookie automatically
Flask identifies logged in user

LOGOUT:
session.clear()

Cookie deleted
```

---

## How the AI Decision Works

```txt
1. Customer fills loan details
2. System checks:
   - Age between 21 and 60
   - Credit score above 650
   - Salary eligibility
   - Debt ratio below 50%

3. EMI calculated using formula

4. Results sent to Llama 3.3 via Groq API

5. AI decides:
   APPROVED or REJECTED

6. AI returns JSON:
   - decision
   - approved amount
   - interest rate
   - EMI
   - explanation

7. Results shown to customer

8. Everything stored in MySQL
```

---

## EMI Formula Explained

:contentReference[oaicite:0]{index=0}

```txt
P = Principal amount
R = Monthly interest rate
N = Total number of months

Example:
Loan Amount   = Rs.3,00,000
Interest Rate = 15%
Tenure        = 3 years

R = 15 / 100 / 12 = 0.0125
N = 36 months

EMI ≈ Rs.10,400 per month
```

---

## Credit Score Guide

```txt
800 to 900 = EXCELLENT
750 to 799 = VERY GOOD
700 to 749 = GOOD
650 to 699 = AVERAGE
Below 650  = POOR
```

---

## Loan Types and Rules

```txt
HOME LOAN:
  Minimum salary  : Rs.30,000
  Interest rate   : 8.5% to 10.5%
  Tenure          : 5 to 30 years
  Min credit score: 700

PERSONAL LOAN:
  Minimum salary  : Rs.20,000
  Interest rate   : 12% to 18%
  Tenure          : 1 to 5 years
  Min credit score: 680

CAR LOAN:
  Minimum salary  : Rs.20,000
  Interest rate   : 9% to 12%
  Tenure          : 1 to 7 years
  Min credit score: 680

EDUCATION LOAN:
  Minimum salary  : Rs.15,000
  Interest rate   : 10% to 12%
  Tenure          : 5 to 15 years
  Min credit score: 650
```

---

## Demo Values to Test

### APPROVED Result

```txt
Name           : Ravi Kumar
Age            : 32
Monthly Salary : Rs.75,000
Employment     : Salaried
Credit Score   : 760
Loan Type      : Personal Loan
Amount         : Rs.3,00,000
Tenure         : 3 years
Purpose        : Home renovation
```

### REJECTED Result

```txt
Age            : 35
Monthly Salary : Rs.20,000
Credit Score   : 620
Loan Type      : Home Loan
Amount         : Rs.50,00,000
```

---

## View Data in MySQL Workbench

```txt
1. Open MySQL Workbench
2. Connect to localhost
3. Click smartbank
4. Click Tables
5. Right click any table
6. Select "Select Rows - Limit 1000"
```

Or run SQL directly:

```sql
USE smartbank;

SELECT * FROM users;
SELECT * FROM customers;
SELECT * FROM applications;
SELECT * FROM accounts;
SELECT * FROM otps;
```

---

## What I Would Add in Production

```txt
1. bcrypt instead of SHA256
2. HTTPS with SSL certificate
3. Rate limiting
4. Two factor authentication
5. MySQL connection pooling
6. FAISS vector database for RAG
7. SendGrid instead of Gmail SMTP
8. AWS or Azure deployment
9. Load balancing
10. Audit logs
```

---

## requirements.txt

```txt
flask
flask-cors
groq
python-dotenv
pymysql
```

---

## .env.example

```env
GROQ_KEY=your_groq_api_key_here
```

---

## .gitignore

```txt
.env
__pycache__/
*.pyc
*.db
```

---

## Author

```txt
Name     : Rakghitha S M R
Degree   : B.Tech - Artificial Intelligence and Data Science
College  : Muthayammal Engineering College, Rasipuram
Email    : smrrakghitha@gmail.com
GitHub   : github.com/RAKGHITHA
LinkedIn : linkedin.com/in/smrrakghitha
```

---

## License

```txt
This project is built for educational and demo purposes.
```
