# NACOS Dues Payment Portal — Python Flask

A full-stack web application for university students to pay their NACOS
(Nigerian Association of Computer Science Students) annual dues of ₦50
using Paystack.

---

## Quick Start

### 1. Set up MySQL

```bash
mysql -u root -p < database.sql
```

### 2. Configure environment

```bash
cp .env.example .env
# Edit .env with your MySQL credentials and Paystack keys
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Run the app

```bash
python app.py
```

Open **http://localhost:5000** in your browser.

---

## Import Students from Excel

Prepare an Excel file with columns: `name`, `matric_number`, `department`, `level`

```bash
python import_students.py students.xlsx
```

---

## Project Structure

```
nacos_dues_payment/
├── app.py               # Main Flask app & all routes
├── config.py            # Configuration class
├── database.sql         # MySQL schema + sample data
├── import_students.py   # Excel → MySQL importer
├── requirements.txt     # Python dependencies
├── .env.example         # Environment variable template
├── receipts/            # Generated PDF receipts (auto-created)
├── static/
│   ├── css/style.css    # Full responsive stylesheet
│   ├── js/script.js     # Form validation & UX
│   └── images/          # Place nacos_logo.png here
└── templates/
    ├── index.html       # Homepage — matric number search
    ├── student.html     # Student detail + pay button
    ├── receipt.html     # Payment success + receipt
    └── error.html       # Error page
```

---

## Routes

| Route                          | Description                        |
|--------------------------------|------------------------------------|
| `GET  /`                       | Homepage — matric number search    |
| `POST /search`                 | Redirect to student page           |
| `GET  /student/<matric>`       | Student detail + payment form      |
| `POST /pay/<matric>`           | Initialize Paystack transaction    |
| `GET  /verify-payment`         | Paystack callback — verify & save  |
| `GET  /receipt/<matric>`       | View receipt page                  |
| `GET  /download-receipt/<matric>` | Download PDF receipt            |

---

## Environment Variables

| Variable              | Description                            |
|-----------------------|----------------------------------------|
| `SECRET_KEY`          | Flask session secret key               |
| `MYSQL_HOST`          | MySQL host (default: localhost)        |
| `MYSQL_USER`          | MySQL username                         |
| `MYSQL_PASSWORD`      | MySQL password                         |
| `MYSQL_DB`            | Database name (default: nacos_dues)    |
| `PAYSTACK_SECRET_KEY` | Paystack secret key (sk_test_...)      |
| `PAYSTACK_PUBLIC_KEY` | Paystack public key (pk_test_...)      |
| `BASE_URL`            | Your app's public URL for callbacks    |

---

## Test Matric Numbers (after running database.sql)

- `CSC/2021/001` — Adaeze Okonkwo
- `CSC/2021/002` — Emeka Nwosu
- `ENG/2022/010` — Fatima Aliyu
- `MTH/2020/005` — Chidera Eze
