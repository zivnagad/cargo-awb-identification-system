# Unidentified AWB Management System

A web system for the import cargo station of an air cargo terminal. Its job: **track air waybills (AWBs) whose customer couldn't be identified, contact the customer or the airline, and log every step**, in place of today's manual process of paper on a shelf, Excel files and scattered emails.

**Team:** Ziv Nagad & Doron Shalmiav · Industrial Information Systems Analysis course, Ariel University

**Stack:** Python · Flask · MySQL · HTML/CSS · JavaScript

📄 [Full project report (Hebrew, PDF)](docs/report.pdf): business analysis, interviews, BPMN, requirements, use cases, class & sequence diagrams.

---

## The problem

When an import shipment lands, every AWB must be matched to the customer who will collect it. If the name on the paperwork doesn't match any known customs broker, agents search Excel files, try phone numbers and emails from the paperwork, and park the paper on an "unidentified customers" shelf. Nothing records who was contacted, when, or what happened next, so shipments sit in storage and the work is repeated across shifts.

## What the system does

| Screen | What it does |
|---|---|
| **Login** | Employee ID + password (hashed with Werkzeug) |
| **Dashboard** | Open AWBs with KPIs ("in progress", "45+ days"), search by AWB number, and filters by status and by whether contact details exist |
| **New AWB** | Adds an unidentified AWB, with validation: `123-12345678` format, no duplicates, positive numbers |
| **Case** | AWB details. **With** contact details it offers Hebrew customer templates; **without** them, English templates to ask the airline for the consignee's details |
| **Send message** | Fills the template with the AWB number and arrival date, and logs the message (channel, recipient, agent, time) |
| **History / Status** | Full contact log per AWB. Marking an AWB "handled" removes it from the dashboard |

![Dashboard](docs/screenshots/dashboard.png)
![Case screen](docs/screenshots/case.png)

*(All data shown is fictional.)*

## Data model

```
users ──< message_log >── unidentified_awb
                │
       message_templates
```

- `unidentified_awb`: AWB number, flight, arrival date, packages, weight, contact details, status
- `message_templates`: reusable messages per audience (customer / airline) and language
- `message_log`: every message sent, linked to the AWB, the agent and the template
- `users`: agents and managers

The domain classes from the project's class diagram (`AirWaybill`, `CargoCase`, `ContactCreation`, `MessageSending`, …) are implemented in `app.py`.

## Running it locally

Requires Python 3.10+ and MySQL 8 (or MariaDB 10.6+).

```bash
pip install -r requirements.txt

# 1. Create the database and load the sample data
mysql -u root -p < database/schema.sql
mysql -u root -p < database/seed.sql

# 2. Configure the connection
cp .env.example .env        # then edit .env with your MySQL password

# 3. Create a user and start the app
python create_user.py
python app.py               # open http://127.0.0.1:5000
```

## Project structure

```
├── app.py              # Flask app: routes, DB access, domain classes
├── create_user.py      # CLI for creating users
├── database/
│   ├── schema.sql      # tables
│   └── seed.sql        # sample templates and AWBs
├── templates/          # Jinja2 pages (RTL Hebrew UI)
├── static/             # CSS + template-loading script
└── docs/               # report (PDF) and screenshots
```

> The project is based on the real workflow of an import cargo station. Company-specific details were removed from this public version.
