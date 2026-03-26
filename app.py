import os
import uuid
import requests
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, send_file, flash
from flask_mysqldb import MySQL
from fpdf import FPDF
from math import cos, sin, radians
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "nacos-secret-key-change-in-production")

# MySQL Configuration
app.config["MYSQL_HOST"] = os.getenv("MYSQL_HOST", "localhost")
app.config["MYSQL_USER"] = os.getenv("MYSQL_USER", "root")
app.config["MYSQL_PASSWORD"] = os.getenv("MYSQL_PASSWORD", "")
app.config["MYSQL_DB"] = os.getenv("MYSQL_DB", "nacos_dues")
app.config["MYSQL_CURSORCLASS"] = "DictCursor"

mysql = MySQL(app)

PAYSTACK_SECRET_KEY = os.getenv("PAYSTACK_SECRET_KEY", "")
NACOS_AMOUNT = 300000
BASE_URL = os.getenv("BASE_URL", "http://localhost:5000")

RECEIPTS_DIR = os.path.join(os.path.dirname(__file__), "receipts")
os.makedirs(RECEIPTS_DIR, exist_ok=True)


# ================= HOME =================
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/search", methods=["POST"])
def search():
    matric_number = request.form.get("matric_number", "").strip().upper()

    if not matric_number:
        flash("Please enter a matriculation number.", "error")
        return redirect(url_for("index"))

    return redirect(url_for("student", matric_number=matric_number))


# ================= STUDENT =================
@app.route("/student/<path:matric_number>")
def student(matric_number):
    cur = mysql.connection.cursor()

    cur.execute("SELECT * FROM students WHERE matric_number = %s", (matric_number,))
    student = cur.fetchone()

    if not student:
        return render_template("error.html", message=f"No student found with matric number {matric_number}")

    cur.execute("SELECT * FROM payments WHERE matric_number = %s", (matric_number,))
    payment = cur.fetchone()

    cur.close()

    return render_template("student.html", student=student, payment=payment)


# ================= INITIATE PAYMENT =================
@app.route("/pay/<path:matric_number>", methods=["POST"])
def pay(matric_number):
    email = request.form.get("email", "").strip()

    if not email:
        flash("Please provide your email address.", "error")
        return redirect(url_for("student", matric_number=matric_number))

    cur = mysql.connection.cursor()

    cur.execute("SELECT * FROM payments WHERE matric_number = %s", (matric_number,))
    existing = cur.fetchone()

    cur.close()

    if existing:
        flash("You have already paid.", "info")
        return redirect(url_for("student", matric_number=matric_number))

    headers = {
        "Authorization": f"Bearer {PAYSTACK_SECRET_KEY}",
        "Content-Type": "application/json",
    }

    payload = {
        "email": email,
        "amount": NACOS_AMOUNT,
        "callback_url": f"{BASE_URL}/verify-payment",
        "metadata": {
            "matric_number": matric_number,
            "email": email,
        },
    }

    response = requests.post(
        "https://api.paystack.co/transaction/initialize",
        json=payload,
        headers=headers,
    )

    data = response.json()

    if not data.get("status"):
        return render_template("error.html", message="Payment initialization failed.")

    return redirect(data["data"]["authorization_url"])


# ================= VERIFY PAYMENT =================
@app.route("/verify-payment")
def verify_payment():
    reference = request.args.get("reference", "")

    if not reference:
        return render_template("error.html", message="No reference provided.")

    cur = mysql.connection.cursor()

    # If already verified
    cur.execute("SELECT * FROM payments WHERE reference = %s", (reference,))
    existing = cur.fetchone()

    if existing:
        cur.close()
        return redirect(url_for("receipt_page", reference=reference))

    # Verify with Paystack
    headers = {"Authorization": f"Bearer {PAYSTACK_SECRET_KEY}"}
    response = requests.get(
        f"https://api.paystack.co/transaction/verify/{reference}",
        headers=headers,
    )

    data = response.json()

    if not data.get("status") or data["data"]["status"] != "success":
        return render_template("error.html", message="Payment failed.")

    transaction = data["data"]
    matric_number = transaction.get("metadata", {}).get("matric_number")

    # Fetch student
    cur.execute("SELECT * FROM students WHERE matric_number = %s", (matric_number,))
    student = cur.fetchone()

    if not student:
        return render_template("error.html", message="Student not found.")

    receipt_number = f"NACOS-{datetime.now().year}-{uuid.uuid4().hex[:6].upper()}"

    # Save payment
    cur.execute(
        """INSERT INTO payments 
        (matric_number, name, department, amount, reference, receipt_number, payment_date)
        VALUES (%s,%s,%s,%s,%s,%s,%s)""",
        (
            matric_number,
            student["name"],
            student["department"],
            transaction["amount"],
            reference,
            receipt_number,
            datetime.now(),
        ),
    )

    mysql.connection.commit()
    cur.close()

    # 🔥 FIX: use reference (NOT matric number)
    return redirect(url_for("receipt_page", reference=reference))


# ================= RECEIPT PAGE =================
@app.route("/receipt/<reference>")
def receipt_page(reference):
    cur = mysql.connection.cursor()

    cur.execute(
        """SELECT p.*, s.level
        FROM payments p
        JOIN students s ON s.matric_number = p.matric_number
        WHERE p.reference = %s""",
        (reference,),
    )

    payment = cur.fetchone()
    cur.close()

    if not payment:
        return render_template("error.html", message="Receipt not found.")

    return render_template("receipt.html", payment=payment)


# ================= DOWNLOAD PDF =================
@app.route("/download-receipt/<reference>")
def download_receipt(reference):
    cur = mysql.connection.cursor()

    cur.execute(
        """SELECT p.*, s.level
        FROM payments p
        JOIN students s ON s.matric_number = p.matric_number
        WHERE p.reference = %s""",
        (reference,),
    )

    payment = cur.fetchone()
    cur.close()

    if not payment:
        return render_template("error.html", message="Receipt not found.")

    pdf_path = generate_pdf_receipt(payment)

    return send_file(
        pdf_path,
        as_attachment=True,
        download_name=f"NACOS_Receipt_{payment['receipt_number']}.pdf",
        mimetype="application/pdf",
    )


# ================= PDF CLASS =================
class PDF(FPDF):
    def rotate(self, angle, x=None, y=None):
        if x is None:
            x = self.x
        if y is None:
            y = self.y
        self._out(f"q {cos(radians(angle))} {sin(radians(angle))} {-sin(radians(angle))} {cos(radians(angle))} {x} {y} cm")

    def _endpage(self):
        self._out("Q")
        super()._endpage()


# ================= GENERATE PDF =================
def generate_pdf_receipt(payment):
    pdf_path = os.path.join(RECEIPTS_DIR, f"{payment['reference']}.pdf")

    pdf = PDF()
    pdf.add_page()

    # ===== SAFE WATERMARK (NO ROTATION) =====
    pdf.set_text_color(240, 240, 240)
    pdf.set_font("Helvetica", "B", 60)
    pdf.set_xy(30, 140)
    pdf.cell(0, 10, "NACOS")

    # ===== HEADER =====
    pdf.set_fill_color(0, 102, 51)
    pdf.rect(0, 0, 210, 35, "F")

    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 16)
    pdf.set_xy(15, 10)
    pdf.cell(0, 8, "NACOS PAYMENT RECEIPT")

    pdf.set_font("Helvetica", "", 9)
    pdf.set_xy(15, 18)
    pdf.cell(0, 6, "Nigerian Association of Computer Science Students")

    # ===== LOGO =====
    logo_path = "static/images/nacos_logo.png"
    if os.path.exists(logo_path):
        pdf.image(logo_path, x=165, y=5, w=30)

    # ===== STATUS BADGE =====
    pdf.set_xy(150, 25)
    pdf.set_fill_color(0, 153, 0)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(40, 8, "CONFIRMED", border=0, align="C", fill=True)

    pdf.ln(45)

    # ===== CARD BOX =====
    start_y = pdf.get_y()
    pdf.set_draw_color(220, 220, 220)
    pdf.set_line_width(0.5)
    pdf.rect(10, start_y, 190, 95)

    pdf.ln(5)

    # ===== TITLE =====
    pdf.set_font("Helvetica", "B", 13)
    pdf.set_text_color(0, 0, 0)
    pdf.set_x(15)
    pdf.cell(0, 8, "Transaction Details", ln=True)

    pdf.ln(3)

    # ===== TABLE SETTINGS =====
    label_width = 65
    value_width = 110
    row_height = 9

    def row(label, value, fill=False, bold=False, color=(0, 0, 0)):
        pdf.set_x(15)

        # ✅ FIXED fill color logic
        if fill:
            pdf.set_fill_color(245, 245, 245)
        else:
            pdf.set_fill_color(255, 255, 255)

        pdf.set_text_color(0, 0, 0)
        pdf.set_font("Helvetica", "B" if bold else "", 11)

        value = str(value) if value else "N/A"

        pdf.cell(label_width, row_height, label, border=0, fill=fill)

        pdf.set_text_color(*color)
        pdf.cell(value_width, row_height, value, border=0, ln=True)

    # ===== DATA FORMATTING =====
    amount_naira = int(payment.get("amount", 0)) / 100

    payment_date = payment.get("payment_date")
    if isinstance(payment_date, datetime):
        payment_date = payment_date.strftime("%Y-%m-%d %H:%M:%S")
    else:
        payment_date = str(payment_date or "N/A")

    # ===== TABLE CONTENT =====
    row("Receipt Number", payment.get("receipt_number"), True, True)
    row("Student Name", payment.get("name"))
    row("Matric Number", payment.get("matric_number"), True)
    row("Department", payment.get("department"))
    row("Level", payment.get("level"), True)

    row("Amount Paid", f"NGN {amount_naira:,.2f}", True, True, (0, 128, 0))
    row("Payment Reference", payment.get("reference"))
    row("Payment Date", payment_date, True)

    # ===== FOOTER =====
    pdf.ln(25)
    pdf.set_font("Helvetica", "I", 8)
    pdf.set_text_color(120, 120, 120)
    pdf.cell(
        0,
        10,
        "This is an electronically generated receipt. No signature required.",
        0,
        1,
        "C",
    )

    pdf.output(pdf_path)

    return pdf_path

# ================= RUN =================
if __name__ == "__main__":
    app.run(debug=True)