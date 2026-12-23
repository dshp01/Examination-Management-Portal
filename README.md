# Examination Management Portal (EMP)
A web application for educational institutions to manage courses, examination schedules, examiner availability, slot bookings, student evaluations, and rubric-based scorecards.

---

## 1. Project Overview
The **Examination Management Portal (EMP)** coordinates academic examinations across three user roles:
- **Admin (Superuser):** Manages courses, examinations, rubric criteria, examiners (approval & deactivation), slots, and student bookings, with capabilities to reschedule bookings and reassign examiners.
- **Examiner (Faculty):** Registers and (upon Admin approval) accesses the faculty dashboard to create examination availability slots during slot creation windows, view booked students, and evaluate submissions using predefined rubrics with marks and remarks.
- **Student:** Registers, browses upcoming examinations with search and filters, books available slots (with capacity limits and duplicate booking prevention), monitors booking status/history, cancels bookings before deadlines, and accesses published results and printable scorecards.

---

## 2. Technology Stack

| Layer | Framework / Technology | Purpose |
| :--- | :--- | :--- |
| **Backend Framework** | **Flask (Python 3.10+)** | Core web framework, routing, request handling, blueprints |
| **Database & ORM** | **SQLite + Flask-SQLAlchemy** | Relational persistence, constraints, programmatic initialization |
| **Authentication** | **Flask-Login + Werkzeug** | Session management, password hashing with PBKDF2/SHA256 |
| **Frontend Templates** | **Jinja2 (HTML5)** | Server-side rendering, role-aware navigation, templates |
| **Styling & UI** | **Bootstrap 5 + Bootstrap Icons** | Responsive layout, modern cards, alert banners, print CSS |
| **API Specification**| **OpenAPI 3.0 (`api.yaml`)** | Standardized RESTful API contract documentation |

Notes:
- The database is created and seeded programmatically on first launch (`db.create_all()` in `app.py`).
- All core user interactions and forms run through standard HTTP GET/POST with Jinja2 templates without relying on client-side JavaScript.

---

## 3. Directory Structure

```text
examination_management_portal/
│
├── app.py                     # Flask application factory, error handlers, DB initialization
├── config.py                  # Secret key, SQLite DB URI, configuration parameters
├── models.py                  # SQLAlchemy ORM models (User, Course, Exam, Rubric, Slot, Booking, Eval)
├── seed_data.py               # Database populator with initial demo data
├── requirements.txt           # Python dependencies (Flask, SQLAlchemy, Flask-Login, etc.)
├── api.yaml                   # OpenAPI 3.0 REST API specification
├── README.md                  # Project documentation and viva preparation guide
├── run.bat                    # One-click Windows runner script
│
├── routes/                    # Modular Flask Blueprints
│   ├── __init__.py            # Blueprint registry
│   ├── auth.py                # Login, registration (student/examiner), logout
│   ├── admin.py               # Admin dashboard, CRUD courses, exams, rubrics, examiners, slots, reschedule
│   ├── examiner.py            # Examiner dashboard, slot management, student evaluations
│   ├── student.py             # Student dashboard, exam booking, cancellation, scorecard
│   └── api.py                 # RESTful JSON API endpoints
│
├── static/
│   └── css/
│       └── style.css          # Clean layout enhancements and printable scorecard styling
│
└── templates/                 # Jinja2 HTML Templates
    ├── base.html              # Base layout with navbar, role-aware menus, flash alerts, footer
    ├── auth/                  # Authentication pages (login, student & examiner registration)
    ├── admin/                 # Administrator pages (courses, exams, rubrics, examiners, slots, bookings)
    ├── examiner/              # Faculty examiner pages (dashboard, slots, booked students, evaluation)
    └── student/               # Student pages (dashboard, exams, booking, history, scorecard, profile)
```

---

## 4. Setup and Execution

### Windows (Quick Method)
1. Double-click `run.bat` in the project folder.
2. The script will automatically create the virtual environment, install requirements, seed initial data, and open `http://127.0.0.1:5000` in your browser.

### Manual Setup (Command Line)
```bash
# 1. Navigate to the project directory
cd examination_management_portal

# 2. Create virtual environment
python -m venv venv

# 3. Activate virtual environment
# Windows:
venv\Scripts\activate
# Linux/macOS:
source venv/bin/activate

# 4. Install dependencies
pip install -r requirements.txt

# 5. Run the application
python app.py
```

Open `http://127.0.0.1:5000` in your web browser.

---

## 5. Default Accounts

The database comes pre-seeded with sample accounts for testing:

| Role | Email | Password | Details |
| :--- | :--- | :--- | :--- |
| **Admin** | `admin@portal.com` | `admin123` | System Administrator with full control |
| **Examiner 1** | `rajesh@portal.com` | `examiner123` | Approved Faculty (Dr. Rajesh Sharma, CS Dept) |
| **Examiner 2** | `ananya@portal.com` | `examiner123` | Approved Faculty (Prof. Ananya Iyer, Data Science) |
| **Examiner 3** | `vikram@portal.com` | `examiner123` | Pending Approval (Dr. Vikram Patel - for approval testing) |
| **Student 1** | `harsh@student.portal.com` | `student123` | Student (Harsh Vardhan, Roll: `24F1001234`) |
| **Student 2** | `priya@student.portal.com` | `student123` | Student (Priya Singh, Roll: `24F1005678` - graded demo) |
| **Student 3** | `rahul@student.portal.com` | `student123` | Student (Rahul Verma, Roll: `24F1009012`) |

---

## 6. Features & Workflows

1. **Authentication:**
   - Unified login directing users to their role-specific dashboard.
   - Examiner registration places accounts in `pending` status until approved by Admin.
   - Admin account is pre-seeded in the database.
2. **Admin Functionalities:**
   - Real-time counters for courses, exams, examiners, students, slots, and bookings.
   - Full CRUD for courses and examinations with start/end dates for slot creation and booking.
   - Timeline controls to open/close slot creation and booking periods.
   - Rubrics management for examinations with criterion weights and max marks.
   - Reschedule student bookings to alternative available slots.
   - Reassign examiners for slots in exceptional situations.
   - Global search across students, examiners, exams, courses, and booking IDs.
3. **Examiner Functionalities:**
   - Create availability slots during the slot creation window.
   - Update or delete slots only before students have booked.
   - View list of booked students.
   - Grade students criterion-by-criterion with marks and remarks; automatic total calculation.
4. **Student Functionalities:**
   - Browse and filter examinations by course or keyword.
   - Book available slots with automatic capacity decrement and overbooking protection.
   - Duplicate booking prevention for the same examination.
   - Cancel bookings before the booking deadline (restores slot seat).
   - View evaluation results and printable official scorecards.

---

## 7. RESTful API Endpoints (`api.yaml`)

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/courses` | List all academic courses |
| `POST` | `/api/courses` | Create a new course |
| `GET` | `/api/courses/<id>` | Retrieve single course with exam list |
| `GET` | `/api/examinations` | List examinations |
| `POST` | `/api/examinations` | Create new examination |
| `GET` | `/api/examinations/<id>` | Retrieve examination details and rubrics |
| `GET` | `/api/examinations/<id>/rubrics` | Retrieve rubrics for an examination |
| `POST` | `/api/examinations/<id>/rubrics` | Add rubric criterion to examination |
| `GET` | `/api/slots` | List examination slots |
| `POST` | `/api/slots` | Create examination slot |
| `GET` | `/api/slots/<id>` | Retrieve single slot details |
| `GET` | `/api/bookings` | List bookings |
| `POST` | `/api/bookings` | Create student booking |
| `GET` | `/api/bookings/<id>` | Retrieve single booking details |
| `DELETE`| `/api/bookings/<id>` | Cancel booking and release seat |
| `GET` | `/api/examiners` | List all approved faculty examiners |
| `GET` | `/api/students` | List all registered students |
| `GET` | `/api/stats` | System overview metrics |

---

## 8. Database Relationships

- `User` 1 &rarr; N `ExaminationSlot` (Examiner creates slots)
- `User` 1 &rarr; N `Booking` (Student books slots)
- `Course` 1 &rarr; N `Examination`
- `Examination` 1 &rarr; N `Rubric`
- `Examination` 1 &rarr; N `ExaminationSlot`
- `ExaminationSlot` 1 &rarr; N `Booking`
- `Booking` 1 &rarr; 1 `Evaluation`
- `Evaluation` 1 &rarr; N `EvaluationRubricScore`
- `Rubric` 1 &rarr; N `EvaluationRubricScore`

---

## 9. Viva Questions & Key Answers

- **Database Initialization:** The database is created programmatically using `db.create_all()` in `app.py`. Initial dummy records are loaded via `seed_data.py`.
- **Virtual Environment:** Stored in `venv/`. Activated using `venv\Scripts\activate` on Windows or `source venv/bin/activate` on Linux/macOS.
- **Overbooking Prevention:** Each slot has an `available_seats` counter. When a student books, the seat count decrements; when it reaches 0, the slot status changes to `Full`.
- **Duplicate Booking Prevention:** The booking route queries `Booking.query.filter_by(student_id=..., examination_id=..., status='Booked')` before confirming a reservation.
- **Password Security:** Passwords are hashed using Werkzeug's `generate_password_hash` and verified with `check_password_hash`.
