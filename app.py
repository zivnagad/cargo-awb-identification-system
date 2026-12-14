from flask import Flask, render_template, request, redirect, url_for, session, jsonify
from werkzeug.security import check_password_hash
import mysql.connector
from dotenv import load_dotenv

import os
import re
import secrets
from dataclasses import dataclass
from datetime import date, datetime
from enum import Enum
from typing import Optional

# ==========================================================
# Configuration – read from environment variables / .env file
# (copy .env.example to .env and fill in your own values)
# ==========================================================
load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY") or secrets.token_hex(32)

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "3306")),
    "user": os.getenv("DB_USER", "root"),
    "password": os.getenv("DB_PASSWORD", ""),
    "database": os.getenv("DB_NAME", "awb_system"),
    # Hebrew status values and templates need an explicit UTF-8 connection
    "charset": "utf8mb4",
    "collation": "utf8mb4_unicode_ci",
}

# ==========================================================
# AWB validation: 3 digits + '-' + 8 digits
# Example: 123-12345678
# ==========================================================
AWB_PATTERN = re.compile(r"^\d{3}-\d{8}$")

# ==========================================================
# מחלקות לפי תרשים המחלקות (בתוך app.py)
# ==========================================================
class ServiceType(str, Enum):
    EMAIL = "email"
    WHATSAPP = "whatsapp"


class MessageStatus(str, Enum):
    PENDING = "pending"
    SENT = "sent"
    FAILED = "failed"


@dataclass
class Employee:
    name: str
    employee_id: str
    phone_number: str
    email: str
    work_hours: str


@dataclass
class CargoStationAgent(Employee):
    def open_case(self):
        return "פתיחת תיק"

    def update_status(self):
        return "עדכון סטטוס"


@dataclass
class CargoStationManager(Employee):
    def approve_exception(self):
        return "אישור חריגים"


@dataclass
class Customer:
    name: Optional[str]
    id_number: Optional[str]
    email: Optional[str]
    delivery_company: Optional[str]
    phone_number: Optional[str]

    def update_contact_details(self, email: Optional[str] = None, phone: Optional[str] = None) -> None:
        if email is not None:
            self.email = email
        if phone is not None:
            self.phone_number = phone


@dataclass
class AirWaybill:
    awb_number: str
    status: str
    arrival_date: date
    weight: float

    def send_documents(self) -> str:
        return "שליחת מסמכים"

    def validate_awb_number(self) -> bool:
        return bool(self.awb_number) and AWB_PATTERN.match(self.awb_number) is not None


@dataclass
class CargoCase:
    case_id: int
    opened_date: date
    case_status: str

    def create_case(self) -> str:
        return "יצירת תיק"

    def assign_to_customer(self) -> str:
        return "שייך ללקוח"

    def update_case_status(self, new_status: str) -> None:
        self.case_status = new_status


@dataclass
class ReleaseStoragePayment:
    payment_id: int
    amount: float
    payment_method: str
    payment_date: date

    def execute_payment(self) -> str:
        return "ביצוע תשלום"


@dataclass
class Invoice:
    invoice_status: str
    amount_to_pay: float
    invoice_number: str

    def calculate_amount(self) -> float:
        return self.amount_to_pay

    def mark_as_paid(self) -> None:
        self.invoice_status = "שולם"


@dataclass
class ContactCreation:
    def log_send_status(self) -> str:
        return "תיעוד סטטוס שליחה"

    def create_message(self) -> str:
        return "יצירת הודעה"

    def trigger_send(self) -> str:
        return "הפעלת שליחה"


@dataclass
class MessageSending:
    service_type: ServiceType
    service_status: MessageStatus

    def send_messages(self) -> str:
        self.service_status = MessageStatus.SENT
        return "שליחת הודעות"

    def get_send_status(self) -> MessageStatus:
        return self.service_status


# ==========================================================
# Helpers (DB)
# ==========================================================
# סטטוסים – לפי הדרישה:
# בטיפול, 45+ יום, טופל
ALLOWED_STATUSES = ["בטיפול", "45+ יום", "טופל"]

# בדשבורד: ברירת מחדל לא מציגים טופל, אבל בפילטר אפשר לבחור גם "טופל"

# סטטוס ברירת מחדל לשטר חדש
DEFAULT_STATUS = "בטיפול"


def get_conn():
    return mysql.connector.connect(**DB_CONFIG)


def fetch_one(sql, params=()):
    conn = get_conn()
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute(sql, params)
        return cur.fetchone()
    finally:
        cur.close()
        conn.close()


def fetch_all(sql, params=()):
    conn = get_conn()
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute(sql, params)
        return cur.fetchall()
    finally:
        cur.close()
        conn.close()


def execute(sql, params=()):
    conn = get_conn()
    cur = conn.cursor()
    try:
        cur.execute(sql, params)
        conn.commit()
        return cur.lastrowid
    finally:
        cur.close()
        conn.close()


def require_login():
    return "employee_id" in session


def render_placeholders(text: Optional[str], awb_row: dict) -> Optional[str]:
    if text is None:
        return None
    out = text
    out = out.replace("{awb_number}", str(awb_row.get("awb_number", "")))
    out = out.replace("{arrival_date}", str(awb_row.get("arrival_date", "")))
    return out


def parse_date_yyyy_mm_dd(s: str) -> Optional[date]:
    try:
        return datetime.strptime(s, "%Y-%m-%d").date()
    except Exception:
        return None


# ==========================================================
# Routes
# ==========================================================
@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        employee_id = request.form.get("employee_id", "").strip()
        password = request.form.get("password", "").strip()

        user = fetch_one("SELECT * FROM users WHERE employee_id=%s", (employee_id,))
        if user and check_password_hash(user["password_hash"], password):
            session["employee_id"] = user["employee_id"]
            session["full_name"] = user["full_name"]
            session["role"] = user["role"]
            return redirect(url_for("dashboard"))

        return render_template("login.html", error="פרטי התחברות לא נכונים")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/dashboard")
def dashboard():
    if not require_login():
        return redirect(url_for("login"))

    q = request.args.get("q", "").strip()
    status = request.args.get("status", "").strip()   # ""/בטיפול/45+ יום/טופל
    contact = request.args.get("contact", "").strip()  # all / has / none

    # אם הגיע סטטוס לא חוקי בפילטר - מנטרלים
    if status and status not in ALLOWED_STATUSES:
        status = ""

    sql = """
    SELECT
      id, awb_number, arrival_date, status,
      flight_number, packages, weight,
      customer_email, customer_phone,
      CASE
        WHEN (customer_email IS NOT NULL AND customer_email <> '')
          OR (customer_phone IS NOT NULL AND customer_phone <> '')
        THEN 1 ELSE 0
      END AS has_contact
    FROM unidentified_awb
    WHERE 1=1
    """
    params = []

    if q:
        sql += " AND awb_number LIKE %s"
        params.append(f"%{q}%")

    # ✅ ברירת מחדל: לא מציגים טופל
    # ✅ אם בוחרים סטטוס מסוים (כולל טופל) – מציגים רק אותו
    if not status:
        sql += " AND status <> 'טופל'"
    else:
        sql += " AND status = %s"
        params.append(status)

    if contact == "has":
        sql += " AND ((customer_email IS NOT NULL AND customer_email <> '') OR (customer_phone IS NOT NULL AND customer_phone <> ''))"
    elif contact == "none":
        sql += " AND ((customer_email IS NULL OR customer_email='') AND (customer_phone IS NULL OR customer_phone=''))"

    sql += " ORDER BY arrival_date DESC"
    rows = fetch_all(sql, tuple(params))

    # KPI קטן למעלה (כולל טופל לבקרה)
    stats = fetch_one("""
        SELECT
          SUM(CASE WHEN status='בטיפול' THEN 1 ELSE 0 END) AS in_progress,
          SUM(CASE WHEN status='45+ יום' THEN 1 ELSE 0 END) AS over_45,
          SUM(CASE WHEN status='טופל' THEN 1 ELSE 0 END) AS done
        FROM unidentified_awb
    """)

    return render_template(
        "dashboard.html",
        user=session.get("full_name"),
        rows=rows,
        stats=stats or {"in_progress": 0, "over_45": 0, "done": 0},
        q=q, status=status, contact=contact,
        statuses=ALLOWED_STATUSES  # the template adds the "הכל" (all) option itself
    )


# ----------------------------------------------------------
# ✅ הוספת שטר מטען חדש (כפתור + בדשבורד)
# ----------------------------------------------------------
@app.route("/awb/new", methods=["GET", "POST"])
def new_awb():
    if not require_login():
        return redirect(url_for("login"))

    if request.method == "POST":
        awb_number = request.form.get("awb_number", "").strip()
        arrival_date_str = request.form.get("arrival_date", "").strip()
        flight_number = (request.form.get("flight_number", "").strip() or None)
        packages = request.form.get("packages", "").strip()
        weight = request.form.get("weight", "").strip()
        customer_email = (request.form.get("customer_email", "").strip() or None)
        customer_phone = (request.form.get("customer_phone", "").strip() or None)

        # חובה: AWB + תאריך
        if not awb_number or not arrival_date_str:
            return render_template("new_awb.html", user=session.get("full_name"),
                                   error="חובה למלא מספר AWB ותאריך הגעה.")

        # ✅ ולידציית פורמט AWB: 3 ספרות - 8 ספרות
        if not AWB_PATTERN.match(awb_number):
            return render_template("new_awb.html", user=session.get("full_name"),
                                   error="מספר AWB חייב להיות בפורמט: 123-12345678 (3 ספרות, מקף, 8 ספרות).")

        # תאריך תקין
        arrival_date_val = parse_date_yyyy_mm_dd(arrival_date_str)
        if not arrival_date_val:
            return render_template("new_awb.html", user=session.get("full_name"),
                                   error="תאריך הגעה לא תקין. יש לבחור תאריך מהלוח.")

        # המרות (אופציונלי)
        try:
            packages_val = int(packages) if packages else None
            if packages_val is not None and packages_val < 0:
                return render_template("new_awb.html", user=session.get("full_name"),
                                       error="כמות חבילות חייבת להיות מספר חיובי.")
        except ValueError:
            return render_template("new_awb.html", user=session.get("full_name"),
                                   error="כמות חבילות חייבת להיות מספר.")

        try:
            weight_val = float(weight) if weight else None
            if weight_val is not None and weight_val < 0:
                return render_template("new_awb.html", user=session.get("full_name"),
                                       error="משקל חייב להיות מספר חיובי.")
        except ValueError:
            return render_template("new_awb.html", user=session.get("full_name"),
                                   error="משקל חייב להיות מספר.")

        # ✅ בדיקה שאין כפילות
        exists = fetch_one("SELECT id FROM unidentified_awb WHERE awb_number=%s", (awb_number,))
        if exists:
            return render_template("new_awb.html", user=session.get("full_name"),
                                   error="שטר מטען עם מספר זה כבר קיים במערכת. לא ניתן להוסיף כפול.")

        new_id = execute("""
            INSERT INTO unidentified_awb
              (awb_number, arrival_date, flight_number, packages, weight, customer_email, customer_phone, status)
            VALUES
              (%s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            awb_number,
            arrival_date_val,
            flight_number,
            packages_val,
            weight_val,
            customer_email,
            customer_phone,
            DEFAULT_STATUS
        ))

        return redirect(url_for("case_details", awb_id=new_id))

    return render_template("new_awb.html", user=session.get("full_name"))


@app.route("/case/<int:awb_id>")
def case_details(awb_id: int):
    if not require_login():
        return redirect(url_for("login"))

    awb = fetch_one("SELECT * FROM unidentified_awb WHERE id=%s", (awb_id,))
    if not awb:
        return "AWB not found", 404

    has_contact = bool((awb.get("customer_email") or "").strip() or (awb.get("customer_phone") or "").strip())

    # ===== שימוש במחלקות (OOP לקורס) =====
    awb_obj = AirWaybill(
        awb_number=awb["awb_number"],
        status=awb["status"],
        arrival_date=awb["arrival_date"],
        weight=float(awb["weight"]) if awb.get("weight") is not None else 0.0
    )
    case_obj = CargoCase(case_id=awb["id"], opened_date=awb["arrival_date"], case_status=awb["status"])
    _valid = awb_obj.validate_awb_number()
    case_obj.update_case_status(awb["status"])
    # ======================================

    # Templates לפי יש/אין פרטי קשר
    if has_contact:
        templates = fetch_all("""
            SELECT id, name, audience, language, channel, subject, body
            FROM message_templates
            WHERE is_active=1 AND audience='customer' AND language='he'
            ORDER BY id
        """)
    else:
        templates = fetch_all("""
            SELECT id, name, audience, language, channel, subject, body
            FROM message_templates
            WHERE is_active=1 AND audience='airline' AND language='en'
            ORDER BY id
        """)

    logs = fetch_all("""
        SELECT id, audience, channel, recipient, subject, message_status, created_at
        FROM message_log
        WHERE awb_id=%s
        ORDER BY created_at DESC
    """, (awb_id,))

    return render_template(
        "case.html",
        user=session.get("full_name"),
        awb=awb,
        has_contact=has_contact,
        templates=templates,
        logs=logs
    )


# ----------------------------------------------------------
# ✅ עדכון פרטי קשר בתוך תהליך טיפול
# ----------------------------------------------------------
@app.route("/case/<int:awb_id>/edit_contact", methods=["GET", "POST"])
def edit_contact(awb_id: int):
    if not require_login():
        return redirect(url_for("login"))

    awb = fetch_one("SELECT * FROM unidentified_awb WHERE id=%s", (awb_id,))
    if not awb:
        return "AWB not found", 404

    if request.method == "POST":
        customer_email = (request.form.get("customer_email", "").strip() or None)
        customer_phone = (request.form.get("customer_phone", "").strip() or None)

        execute("""
            UPDATE unidentified_awb
            SET customer_email=%s, customer_phone=%s
            WHERE id=%s
        """, (customer_email, customer_phone, awb_id))

        return redirect(url_for("case_details", awb_id=awb_id))

    return render_template("edit_contact.html", user=session.get("full_name"), awb=awb)


@app.route("/api/template/<int:template_id>")
def api_get_template(template_id: int):
    if not require_login():
        return jsonify({"error": "unauthorized"}), 401

    t = fetch_one("SELECT * FROM message_templates WHERE id=%s AND is_active=1", (template_id,))
    if not t:
        return jsonify({"error": "not found"}), 404
    return jsonify(t)


@app.route("/send_message", methods=["POST"])
def send_message():
    if not require_login():
        return redirect(url_for("login"))

    try:
        awb_id = int(request.form.get("awb_id", ""))
        template_id = int(request.form.get("template_id", ""))
    except ValueError:
        return "Bad request", 400
    channel = request.form.get("channel")  # values: Email / WhatsApp
    if channel not in ("Email", "WhatsApp"):
        return "Bad request", 400
    recipient = request.form.get("recipient", "").strip()
    subject = request.form.get("subject", "").strip() or None
    body = request.form.get("body", "").strip()

    awb = fetch_one("SELECT * FROM unidentified_awb WHERE id=%s", (awb_id,))
    tmpl = fetch_one("SELECT * FROM message_templates WHERE id=%s AND is_active=1", (template_id,))
    if not awb or not tmpl:
        return "Bad request", 400

    # ===== שימוש במחלקות (OOP) =====
    contact_flow = ContactCreation()
    contact_flow.create_message()
    contact_flow.trigger_send()

    sender = MessageSending(
        service_type=ServiceType.EMAIL if channel == "Email" else ServiceType.WHATSAPP,
        service_status=MessageStatus.PENDING
    )
    sender.send_messages()
    # =================================

    # The form is pre-filled with the raw template, so placeholders such as
    # {awb_number} are filled in here – whether or not the agent edited the text.
    final_subject = render_placeholders(subject or tmpl.get("subject"), awb)
    final_body = render_placeholders(body or tmpl["body"], awb)

    execute("""
        INSERT INTO message_log
          (awb_id, employee_id, template_id, audience, channel, recipient, subject, body, message_status)
        VALUES
          (%s, %s, %s, %s, %s, %s, %s, %s, 'נשלח')
    """, (
        awb_id,
        session["employee_id"],
        template_id,
        tmpl["audience"],
        channel,
        recipient,
        final_subject,
        final_body
    ))

    # אחרי שליחה נשארים ב-"בטיפול"
    execute("""
        UPDATE unidentified_awb
        SET status='בטיפול'
        WHERE id=%s AND status NOT IN ('45+ יום','טופל')
    """, (awb_id,))

    return redirect(url_for("case_details", awb_id=awb_id))


@app.route("/status/<int:awb_id>", methods=["GET", "POST"])
def status(awb_id: int):
    if not require_login():
        return redirect(url_for("login"))

    awb = fetch_one("SELECT * FROM unidentified_awb WHERE id=%s", (awb_id,))
    if not awb:
        return "AWB not found", 404

    if request.method == "POST":
        new_status = request.form.get("status", "").strip()
        if new_status not in ALLOWED_STATUSES:
            return "Invalid status", 400

        execute("UPDATE unidentified_awb SET status=%s WHERE id=%s", (new_status, awb_id))

        # אם טופל -> חוזרים למסך הבית
        if new_status == "טופל":
            return redirect(url_for("dashboard"))

        return redirect(url_for("case_details", awb_id=awb_id))

    return render_template("status.html", user=session.get("full_name"), awb=awb, statuses=ALLOWED_STATUSES)


@app.route("/history/<int:awb_id>")
def history(awb_id: int):
    if not require_login():
        return redirect(url_for("login"))

    awb = fetch_one("SELECT * FROM unidentified_awb WHERE id=%s", (awb_id,))
    if not awb:
        return "AWB not found", 404

    logs = fetch_all("""
        SELECT id, audience, channel, recipient, subject, message_status, created_at, body
        FROM message_log
        WHERE awb_id=%s
        ORDER BY created_at DESC
    """, (awb_id,))

    return render_template("history.html", user=session.get("full_name"), awb=awb, logs=logs)


# Users are created from the command line, not through the web app:
#   python create_user.py


if __name__ == "__main__":
    app.run(debug=os.getenv("FLASK_DEBUG", "0") == "1")
