# app.py
# SmartBank AI Loan Agent
# Login + Dashboard + Chatbot + Forgot Password

from flask import Flask, request, jsonify, send_from_directory, session, redirect
from flask_cors import CORS
from groq import Groq
from dotenv import load_dotenv
from database import (
    create_tables, register_user, login_user,
    save_otp, check_otp, update_password,
    generate_otp, send_otp_email,
    is_first_time_user, save_customer,
    save_application, create_account,
    get_customer_by_email, get_customer_history,
    get_customer_account, check_account_number_in_db
)
import os
import json
import re
import uuid

load_dotenv()

app = Flask(__name__, static_folder="static")
app.secret_key = "smartbank_secret_key_2024"
CORS(app)

GROQ_KEY = os.getenv("GROQ_KEY")
if not GROQ_KEY:
    print("ERROR: GROQ_KEY not found in .env file")
    exit()

ai = Groq(api_key=GROQ_KEY)
create_tables()

chat_sessions = {}

bank_rules = """
HOME LOAN:
minimum salary Rs.30000, interest 8.5% to 10.5%, years 5 to 30, credit score minimum 700

PERSONAL LOAN:
minimum salary Rs.20000, maximum Rs.10 lakhs, interest 12% to 18%, years 1 to 5, credit score minimum 680

CAR LOAN:
minimum salary Rs.20000, interest 9% to 12%, years 1 to 7, credit score minimum 680

EDUCATION LOAN:
minimum salary Rs.15000, maximum Rs.20 lakhs, interest 10% to 12%, years 5 to 15, credit score minimum 650

RULES:
age must be 21 to 60
total emi should not cross 50% of salary
credit score below 650 means reject
"""

QUESTIONS = [
    {"key": "name", "ask": "What is your full name?"},
    {"key": "age", "ask": "How old are you?"},
    {"key": "address", "ask": "What is your current address?"},
    {"key": "phone", "ask": "What is your phone number?"},
    {"key": "income", "ask": "What is your monthly income in rupees?\n(example: 50000)"},
    {"key": "employment", "ask": "What is your employment type?\n\nType one:\nSalaried\nSelf-employed\nBusiness Owner\nGovernment Employee"},
    {"key": "credit_score", "ask": "What is your credit score? (300 to 900)"},
    {"key": "loan_type", "ask": "What type of loan do you need?\n\nType one:\nHome Loan\nPersonal Loan\nCar Loan\nEducation Loan"},
    {"key": "loan_amount", "ask": "How much loan do you need in rupees?\n(example: 500000)"},
    {"key": "tenure", "ask": "How many years to repay?\n(example: 3)"},
    {"key": "purpose", "ask": "What is the purpose of this loan?"}
]

UPDATE_QUESTIONS = [
    {"key": "phone", "ask": "What is your new phone number?"},
    {"key": "address", "ask": "What is your new address?"},
    {"key": "income", "ask": "What is your current monthly income in rupees?"},
    {"key": "employment", "ask": "What is your current employment type?\n\nSalaried / Self-employed / Business Owner / Government Employee"},
    {"key": "credit_score", "ask": "What is your latest credit score? (300 to 900)"}
]


def calc_emi(amount, rate, years):
    try:
        p = float(amount)
        r = float(rate) / 100 / 12
        n = int(years) * 12
        if r == 0:
            emi = p / n
        else:
            emi = (p * r * (1 + r) ** n) / ((1 + r) ** n - 1)
        return {"emi": round(emi), "total": round(emi * n), "interest": round(emi * n - p)}
    except:
        return {"emi": 0, "total": 0, "interest": 0}


def get_ai_decision(customer_data):
    rates = {"Home Loan": 9.5, "Personal Loan": 15.0, "Car Loan": 10.5, "Education Loan": 11.0}
    rate = rates.get(customer_data.get("loan_type", ""), 14.0)
    emi = calc_emi(customer_data.get("loan_amount", 0), rate, customer_data.get("tenure", 3))

    prompt = """You are Arjun a senior loan officer at SmartBank.
Read the customer details and give decision like a real human banker.

BANK RULES:
""" + bank_rules + """

CUSTOMER:
Name: """ + str(customer_data.get("name", "")) + """
Age: """ + str(customer_data.get("age", "")) + """
Email: """ + str(customer_data.get("email", "")) + """
Phone: """ + str(customer_data.get("phone", "")) + """
Address: """ + str(customer_data.get("address", "")) + """
Monthly Income: Rs.""" + str(customer_data.get("income", "")) + """
Employment: """ + str(customer_data.get("employment", "")) + """
Credit Score: """ + str(customer_data.get("credit_score", "")) + """
Loan Type: """ + str(customer_data.get("loan_type", "")) + """
Loan Amount: Rs.""" + str(customer_data.get("loan_amount", "")) + """
Tenure: """ + str(customer_data.get("tenure", "")) + """ years
Purpose: """ + str(customer_data.get("purpose", "")) + """
Monthly EMI: Rs.""" + str(emi["emi"]) + """

Reply ONLY in JSON starting with { ending with }:
{
  "decision": "APPROVED or REJECTED",
  "approved_amount": 0,
  "interest_rate": 0,
  "tenure_years": 0,
  "monthly_emi": 0,
  "officer_words": "3 to 4 sentences like real banker. warm and professional.",
  "reasons": ["reason 1", "reason 2"],
  "suggestion": "what to do if rejected",
  "chance": 0,
  "next_steps": ["step 1", "step 2"]
}"""

    response = ai.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.1, max_tokens=800
    )

    raw = response.choices[0].message.content.strip()
    raw = re.sub(r'```json', '', raw)
    raw = re.sub(r'```', '', raw)
    raw = raw.strip()
    start = raw.find('{')
    end = raw.rfind('}')
    if start != -1 and end != -1:
        raw = raw[start:end + 1]
    return json.loads(raw)


# ─────────────────────────────────────────────
# PAGE ROUTES
# ─────────────────────────────────────────────

@app.route("/")
def home():
    return send_from_directory("static", "bank.html")


@app.route("/login")
def login_page():
    return send_from_directory("static", "login.html")


@app.route("/dashboard")
def dashboard_page():
    if "user_email" not in session:
        return redirect("/login")
    return send_from_directory("static", "dashboard.html")


@app.route("/forgot")
def forgot_page():
    return send_from_directory("static", "forgot.html")


# ─────────────────────────────────────────────
# AUTH ROUTES
# ─────────────────────────────────────────────

@app.route("/api/register", methods=["POST"])
def register():
    body = request.json
    email = body.get("email", "").strip()
    password = body.get("password", "").strip()

    if not email or not password:
        return jsonify({"ok": False, "msg": "Email and password are required"})

    if len(password) < 6:
        return jsonify({"ok": False, "msg": "Password must be at least 6 characters"})

    user_id = register_user(email, password)

    if user_id:
        return jsonify({"ok": True, "msg": "Account created! Please login."})
    else:
        return jsonify({"ok": False, "msg": "Email already registered. Please login."})


@app.route("/api/login", methods=["POST"])
def login():
    body = request.json
    email = body.get("email", "").strip()
    password = body.get("password", "").strip()

    if not email or not password:
        return jsonify({"ok": False, "msg": "Email and password are required"})

    user = login_user(email, password)

    if user:
        session["user_email"] = email
        session["user_id"] = user["id"]
        return jsonify({"ok": True, "msg": "Login successful"})
    else:
        return jsonify({"ok": False, "msg": "Wrong email or password"})


@app.route("/api/logout", methods=["POST"])
def logout():
    session.clear()
    return jsonify({"ok": True})


@app.route("/api/forgot-password", methods=["POST"])
def forgot_password():
    email = request.json.get("email", "").strip()

    if not email:
        return jsonify({"ok": False, "msg": "Please enter your email"})

    # check if email exists in users table
    from database import get_connection
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM users WHERE email = %s", (email,))
    user = cursor.fetchone()
    cursor.close()
    conn.close()

    if not user:
        return jsonify({"ok": False, "msg": "Email not found. Please register first."})

    # generate and send OTP
    otp = generate_otp()
    save_otp(email, otp)
    sent = send_otp_email(email, otp)

    if sent:
        return jsonify({"ok": True, "msg": "OTP sent to " + email})
    else:
        return jsonify({"ok": False, "msg": "Could not send email. Check Gmail settings in database.py"})


@app.route("/api/verify-otp", methods=["POST"])
def verify_otp():
    email = request.json.get("email", "").strip()
    otp = request.json.get("otp", "").strip()

    if not email or not otp:
        return jsonify({"ok": False, "msg": "Email and OTP are required"})

    valid = check_otp(email, otp)

    if valid:
        # save email in session so user can reset password
        session["reset_email"] = email
        return jsonify({"ok": True, "msg": "OTP verified! Please set new password."})
    else:
        return jsonify({"ok": False, "msg": "Wrong OTP or OTP has expired. Please try again."})


@app.route("/api/reset-password", methods=["POST"])
def reset_password():
    email = session.get("reset_email")

    if not email:
        return jsonify({"ok": False, "msg": "Session expired. Please start again."})

    new_password = request.json.get("password", "").strip()

    if not new_password:
        return jsonify({"ok": False, "msg": "Please enter new password"})

    if len(new_password) < 6:
        return jsonify({"ok": False, "msg": "Password must be at least 6 characters"})

    update_password(email, new_password)
    session.pop("reset_email", None)

    return jsonify({"ok": True, "msg": "Password updated! Please login with new password."})


@app.route("/api/me", methods=["GET"])
def get_me():
    if "user_email" not in session:
        return jsonify({"ok": False, "msg": "Not logged in"})

    email = session["user_email"]
    customer = get_customer_by_email(email)

    if customer:
        history = get_customer_history(customer["id"])
        account = get_customer_account(customer["id"])
        approved_count = sum(1 for h in history if h["decision"] == "APPROVED")
        rejected_count = sum(1 for h in history if h["decision"] == "REJECTED")

        return jsonify({
            "ok": True,
            "email": email,
            "customer": customer,
            "history": history,
            "account": account,
            "approved_count": approved_count,
            "rejected_count": rejected_count,
            "total_applications": len(history)
        })
    else:
        return jsonify({
            "ok": True,
            "email": email,
            "customer": None,
            "history": [],
            "account": None,
            "approved_count": 0,
            "rejected_count": 0,
            "total_applications": 0
        })


# ─────────────────────────────────────────────
# CHAT ROUTES
# ─────────────────────────────────────────────

@app.route("/api/chat/start", methods=["POST"])
def chat_start():
    if "user_email" not in session:
        return jsonify({"ok": False, "msg": "Please login first"})

    email = session["user_email"]
    customer = get_customer_by_email(email)
    session_id = str(uuid.uuid4())

    chat_sessions[session_id] = {
        "step": 0,
        "data": {"email": email},
        "state": "asking_questions",
        "update_step": 0,
        "email": email
    }

    if customer:
        chat_sessions[session_id]["data"] = {
            "email": email,
            "name": customer.get("name", ""),
            "age": str(customer.get("age", "")),
            "address": customer.get("address", "") or "",
            "phone": customer.get("phone", "") or "",
            "income": str(customer.get("monthly_income", "")),
            "employment": customer.get("employment", "") or "",
            "credit_score": str(customer.get("credit_score", ""))
        }
        chat_sessions[session_id]["state"] = "asking_update"

        first_msg = (
            "Hello " + customer["name"] + "! Welcome back to SmartBank.\n\n"
            "I already have your details on file.\n\n"
            "Have any of your details changed?\n"
            "(salary / phone / credit score / address)\n\n"
            "Type yes or no"
        )
    else:
        first_msg = (
            "Hello! Welcome to SmartBank.\n\n"
            "I am your AI Loan Assistant.\n"
            "I will guide you step by step.\n\n"
            + QUESTIONS[0]["ask"]
        )

    return jsonify({
        "session_id": session_id,
        "message": first_msg,
        "step": 0,
        "total_steps": len(QUESTIONS)
    })


@app.route("/api/chat/message", methods=["POST"])
def chat_message():
    if "user_email" not in session:
        return jsonify({"message": "Please login first.", "error": True})

    body = request.json
    session_id = body.get("session_id")
    user_message = body.get("message", "").strip()

    if session_id not in chat_sessions:
        return jsonify({"message": "Session expired. Please refresh.", "error": True})

    s = chat_sessions[session_id]
    state = s.get("state")
    data = s["data"]

    if state == "verifying_account_number":
        found = check_account_number_in_db(user_message)
        if found:
            s["state"] = "ask_restart"
            return jsonify({
                "session_id": session_id,
                "message": (
                    "Account " + user_message + " verified!\n\n"
                    "Your loan will be credited within 3 working days.\n\n"
                    "Would you like to apply for another loan? (yes / no)"
                )
            })
        else:
            s["state"] = "asking_account"
            return jsonify({
                "session_id": session_id,
                "message": (
                    "Account " + user_message + " not found.\n\n"
                    "Would you like me to create a new account? (yes / no)"
                )
            })

    if state == "asking_account":
        answer = user_message.lower()
        if answer in ["yes", "y", "yeah", "ok", "okay", "sure", "haan"]:
            try:
                acc_num = create_account(s["customer_id"], s["application_id"], s["decision"])
                s["state"] = "ask_restart"
                return jsonify({
                    "session_id": session_id,
                    "message": (
                        "Account created!\n\n"
                        "Account Number: " + acc_num + "\n\n"
                        "Save this carefully.\n"
                        "Loan credited within 3 working days.\n\n"
                        "Would you like to apply for another loan? (yes / no)"
                    ),
                    "account_created": True,
                    "account_number": acc_num,
                    "decision": s["decision"]
                })
            except Exception as e:
                return jsonify({"session_id": session_id, "message": "Error: " + str(e), "error": True})
        else:
            s["state"] = "ask_restart"
            return jsonify({
                "session_id": session_id,
                "message": "Visit any SmartBank branch to open account.\n\nWould you like to apply for another loan? (yes / no)"
            })

    if state == "asking_use_existing_account":
        answer = user_message.lower()
        if answer in ["yes", "y", "yeah", "ok", "okay", "sure", "haan"]:
            acc_num = s.get("existing_account_number", "")
            s["state"] = "ask_restart"
            return jsonify({
                "session_id": session_id,
                "message": (
                    "Loan will be credited to account " + acc_num + "\n\n"
                    "Amount credited within 3 working days.\n\n"
                    "Would you like to apply for another loan? (yes / no)"
                )
            })
        else:
            s["state"] = "asking_account"
            return jsonify({
                "session_id": session_id,
                "message": "Would you like me to create a new account? (yes / no)"
            })

    if state == "asking_has_account":
        answer = user_message.lower()
        if answer in ["yes", "y", "yeah", "ok", "okay", "sure", "haan"]:
            s["state"] = "verifying_account_number"
            return jsonify({
                "session_id": session_id,
                "message": "Please provide your SmartBank account number."
            })
        else:
            s["state"] = "asking_account"
            return jsonify({
                "session_id": session_id,
                "message": "Would you like me to create a new bank account? (yes / no)"
            })

    if state == "ask_restart":
        answer = user_message.lower()
        if answer in ["yes", "y", "yeah", "ok", "okay", "sure", "haan"]:
            s["step"] = 0
            s["data"] = {"email": s["email"]}
            s["state"] = "asking_questions"
            s["update_step"] = 0
            return jsonify({
                "session_id": session_id,
                "message": QUESTIONS[0]["ask"],
                "step": 0,
                "restarted": True
            })
        else:
            s["state"] = "completed"
            return jsonify({
                "session_id": session_id,
                "message": "Thank you for choosing SmartBank! Have a great day!",
                "completed": True
            })

    if state == "collecting_update":
        update_step = s.get("update_step", 0)
        current_q = UPDATE_QUESTIONS[update_step]
        data[current_q["key"]] = user_message
        next_step = update_step + 1
        s["update_step"] = next_step

        if next_step >= len(UPDATE_QUESTIONS):
            save_customer(data)
            s["state"] = "asking_new_loan"
            return jsonify({
                "session_id": session_id,
                "message": (
                    "Details updated!\n\n"
                    "Phone        : " + str(data.get("phone", "")) + "\n"
                    "Income       : Rs." + str(data.get("income", "")) + "\n"
                    "Credit Score : " + str(data.get("credit_score", "")) + "\n\n"
                    "Would you like to apply for a loan? (yes / no)"
                ),
                "updated": True
            })
        else:
            return jsonify({
                "session_id": session_id,
                "message": UPDATE_QUESTIONS[next_step]["ask"]
            })

    if state == "asking_update":
        answer = user_message.lower()
        if answer in ["yes", "y", "yeah", "ok", "okay", "sure", "haan"]:
            s["state"] = "collecting_update"
            s["update_step"] = 0
            return jsonify({
                "session_id": session_id,
                "message": "Let me update your details.\n\n" + UPDATE_QUESTIONS[0]["ask"]
            })
        else:
            s["state"] = "asking_new_loan"
            return jsonify({
                "session_id": session_id,
                "message": "Details unchanged.\n\nWould you like to apply for a loan? (yes / no)"
            })

    if state == "asking_new_loan":
        answer = user_message.lower()
        if answer in ["yes", "y", "yeah", "ok", "okay", "sure", "haan"]:
            s["step"] = 7
            s["state"] = "asking_questions"
            return jsonify({
                "session_id": session_id,
                "message": "I have your personal details.\nLet me ask about your loan.\n\n" + QUESTIONS[7]["ask"],
                "step": 7
            })
        else:
            s["state"] = "ask_restart"
            return jsonify({
                "session_id": session_id,
                "message": "Would you like to start a new application? (yes / no)"
            })

    if state == "asking_questions":
        step = s["step"]
        current_q = QUESTIONS[step]
        data[current_q["key"]] = user_message
        next_step = step + 1
        s["step"] = next_step

        if next_step >= len(QUESTIONS):
            try:
                decision = get_ai_decision(data)
                customer_id = save_customer(data)
                application_id = save_application(customer_id, data, decision)
                s["customer_id"] = customer_id
                s["application_id"] = application_id
                s["decision"] = decision

                if decision["decision"] == "APPROVED":
                    existing_account = get_customer_account(customer_id)
                    approved_msg = (
                        "GREAT NEWS " + str(data.get("name", "")) + "! Loan approved!\n\n"
                        + decision.get("officer_words", "") + "\n\n"
                        "Approved Amount : Rs." + str(decision.get("approved_amount", 0)) + "\n"
                        "Interest Rate   : " + str(decision.get("interest_rate", 0)) + "% per year\n"
                        "Monthly EMI     : Rs." + str(decision.get("monthly_emi", 0)) + "\n"
                        "Loan Period     : " + str(decision.get("tenure_years", 0)) + " years\n\n"
                    )

                    if existing_account:
                        s["state"] = "asking_use_existing_account"
                        s["existing_account_number"] = existing_account["account_number"]
                        approved_msg += (
                            "You have existing account: " + existing_account["account_number"] + "\n\n"
                            "Use this account? (yes / no)"
                        )
                    else:
                        s["state"] = "asking_has_account"
                        approved_msg += "Do you have a SmartBank account? (yes / no)"

                    return jsonify({
                        "session_id": session_id,
                        "message": "Processing your application...",
                        "processing": True,
                        "next_message": approved_msg,
                        "decision": decision
                    })

                else:
                    s["state"] = "ask_restart"
                    rejected_msg = (
                        "Sorry " + str(data.get("name", "")) + ", loan not approved.\n\n"
                        + decision.get("officer_words", "") + "\n\n"
                        "What you can do:\n" + decision.get("suggestion", "") + "\n\n"
                        "Would you like to start a new application? (yes / no)"
                    )
                    return jsonify({
                        "session_id": session_id,
                        "message": "Processing your application...",
                        "processing": True,
                        "next_message": rejected_msg,
                        "decision": decision
                    })

            except Exception as e:
                return jsonify({"session_id": session_id, "message": "Error: " + str(e), "error": True})
        else:
            return jsonify({
                "session_id": session_id,
                "message": QUESTIONS[next_step]["ask"],
                "step": next_step,
                "total_steps": len(QUESTIONS)
            })

    return jsonify({"message": "Something went wrong. Please refresh.", "error": True})


if __name__ == "__main__":
    print("")
    print("SmartBank AI Loan Agent starting...")
    print("Open: http://localhost:5000")
    print("")
    app.run(debug=True, port=5000)