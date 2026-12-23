from datetime import datetime, date, time, timedelta
from models import db, User, Course, Examination, Rubric, ExaminationSlot, Booking, Evaluation, EvaluationRubricScore

def seed_database():
    if User.query.filter_by(role='admin').first():
        return

    # admin user
    admin = User(
        email='admin@portal.com',
        name='System Administrator',
        role='admin',
        phone='9876543210',
        department='Academic Administration',
        status='active'
    )
    admin.set_password('admin123')
    db.session.add(admin)

    # examiners
    examiner1 = User(
        email='rajesh@portal.com',
        name='Dr. Rajesh Sharma',
        role='examiner',
        phone='9876543211',
        department='Computer Science',
        status='approved'
    )
    examiner1.set_password('examiner123')
    db.session.add(examiner1)

    examiner2 = User(
        email='ananya@portal.com',
        name='Prof. Ananya Iyer',
        role='examiner',
        phone='9876543212',
        department='Data Science',
        status='approved'
    )
    examiner2.set_password('examiner123')
    db.session.add(examiner2)

    examiner3 = User(
        email='vikram@portal.com',
        name='Dr. Vikram Patel',
        role='examiner',
        phone='9876543213',
        department='Artificial Intelligence',
        status='pending'
    )
    examiner3.set_password('examiner123')
    db.session.add(examiner3)

    # students
    student1 = User(
        email='harsh@student.portal.com',
        name='Harsh Vardhan',
        role='student',
        phone='9876543220',
        department='Data Science',
        roll_number='24F1001234',
        status='active'
    )
    student1.set_password('student123')
    db.session.add(student1)

    student2 = User(
        email='priya@student.portal.com',
        name='Priya Singh',
        role='student',
        phone='9876543221',
        department='Computer Science',
        roll_number='24F1005678',
        status='active'
    )
    student2.set_password('student123')
    db.session.add(student2)

    student3 = User(
        email='rahul@student.portal.com',
        name='Rahul Verma',
        role='student',
        phone='9876543222',
        department='Application Development',
        roll_number='24F1009012',
        status='active'
    )
    student3.set_password('student123')
    db.session.add(student3)

    db.session.commit()

    # courses
    course1 = Course(
        code='CS101',
        name='Modern Application Development I',
        description='Web application development with Flask, Jinja2 and SQLite.',
        status='Active'
    )
    course2 = Course(
        code='CS102',
        name='Database Management Systems',
        description='Relational databases, SQL queries and normalization.',
        status='Active'
    )
    course3 = Course(
        code='CS103',
        name='Programming, Data Structures & Algorithms in Python',
        description='Python data structures, algorithms and complexity.',
        status='Active'
    )
    db.session.add_all([course1, course2, course3])
    db.session.commit()

    # examinations
    today = date.today()
    exam1 = Examination(
        course_id=course1.id,
        name='MAD 1 Project Viva & Demo',
        exam_type='Viva',
        duration_minutes=30,
        maximum_marks=100,
        slot_creation_start=today - timedelta(days=5),
        slot_creation_end=today + timedelta(days=15),
        booking_start=today - timedelta(days=2),
        booking_end=today + timedelta(days=20),
        status='Booking Open',
        instructions='Present your project architecture, models, routes and demo features.'
    )

    exam2 = Examination(
        course_id=course2.id,
        name='DBMS End-Term Practical Exam',
        exam_type='Practical',
        duration_minutes=60,
        maximum_marks=50,
        slot_creation_start=today - timedelta(days=2),
        slot_creation_end=today + timedelta(days=7),
        booking_start=today + timedelta(days=3),
        booking_end=today + timedelta(days=14),
        status='Slot Creation',
        instructions='SQL query writing and schema design.'
    )

    exam3 = Examination(
        course_id=course3.id,
        name='PDSA Coding Assessment',
        exam_type='Assessment',
        duration_minutes=45,
        maximum_marks=100,
        slot_creation_start=today - timedelta(days=10),
        slot_creation_end=today + timedelta(days=10),
        booking_start=today - timedelta(days=1),
        booking_end=today + timedelta(days=12),
        status='Booking Open',
        instructions='Algorithmic problem solving.'
    )
    db.session.add_all([exam1, exam2, exam3])
    db.session.commit()

    # rubrics
    rubrics_exam1 = [
        Rubric(examination_id=exam1.id, criterion_name='Backend Architecture & SQLAlchemy Models', max_marks=30, weightage=30, description='Flask structure, database models, relationships, and queries.'),
        Rubric(examination_id=exam1.id, criterion_name='Frontend Templates & Responsive Bootstrap UI', max_marks=25, weightage=25, description='Clean Jinja2 templates, role-based navigation and responsive design.'),
        Rubric(examination_id=exam1.id, criterion_name='RESTful API Endpoints & api.yaml Specification', max_marks=20, weightage=20, description='REST API routes returning JSON, documented in api.yaml.'),
        Rubric(examination_id=exam1.id, criterion_name='Viva Defense & Code Understanding', max_marks=25, weightage=25, description='Student explanation of code flow and answers to questions.')
    ]

    rubrics_exam2 = [
        Rubric(examination_id=exam2.id, criterion_name='Schema Design & Normalization', max_marks=25, weightage=50, description='Table structure and key constraints.'),
        Rubric(examination_id=exam2.id, criterion_name='SQL Queries', max_marks=25, weightage=50, description='Query accuracy.')
    ]

    rubrics_exam3 = [
        Rubric(examination_id=exam3.id, criterion_name='Algorithm Correctness', max_marks=40, weightage=40, description='Implementation correctness.'),
        Rubric(examination_id=exam3.id, criterion_name='Time & Space Complexity', max_marks=30, weightage=30, description='Optimal complexity.'),
        Rubric(examination_id=exam3.id, criterion_name='Code Quality & Tests', max_marks=30, weightage=30, description='Clean code and test cases.')
    ]
    db.session.add_all(rubrics_exam1 + rubrics_exam2 + rubrics_exam3)
    db.session.commit()

    # slots
    slot1 = ExaminationSlot(
        examination_id=exam1.id,
        examiner_id=examiner1.id,
        slot_date=today + timedelta(days=1),
        start_time=time(10, 0),
        end_time=time(10, 30),
        max_capacity=1,
        available_seats=0,
        status='Full',
        venue='Google Meet Room A'
    )
    slot2 = ExaminationSlot(
        examination_id=exam1.id,
        examiner_id=examiner1.id,
        slot_date=today + timedelta(days=1),
        start_time=time(11, 0),
        end_time=time(11, 30),
        max_capacity=2,
        available_seats=2,
        status='Available',
        venue='Google Meet Room A'
    )
    slot3 = ExaminationSlot(
        examination_id=exam1.id,
        examiner_id=examiner2.id,
        slot_date=today + timedelta(days=2),
        start_time=time(14, 0),
        end_time=time(14, 30),
        max_capacity=2,
        available_seats=1,
        status='Available',
        venue='Google Meet Room B'
    )
    slot4 = ExaminationSlot(
        examination_id=exam3.id,
        examiner_id=examiner2.id,
        slot_date=today + timedelta(days=3),
        start_time=time(15, 0),
        end_time=time(15, 45),
        max_capacity=3,
        available_seats=3,
        status='Available',
        venue='Online Exam Hall'
    )
    db.session.add_all([slot1, slot2, slot3, slot4])
    db.session.commit()

    # sample bookings
    booking1 = Booking(
        student_id=student2.id,
        slot_id=slot1.id,
        examination_id=exam1.id,
        booking_date=datetime.utcnow() - timedelta(days=1),
        status='Completed',
        notes='All project deliverables submitted.'
    )
    booking2 = Booking(
        student_id=student1.id,
        slot_id=slot3.id,
        examination_id=exam1.id,
        booking_date=datetime.utcnow(),
        status='Booked',
        notes='Slot booked for project viva.'
    )
    db.session.add_all([booking1, booking2])
    db.session.commit()

    evaluation1 = Evaluation(
        booking_id=booking1.id,
        examiner_id=examiner1.id,
        student_id=student2.id,
        examination_id=exam1.id,
        total_marks_obtained=92.0,
        maximum_marks=100.0,
        remarks='Good understanding of project structure and database relationships. Clean live demo.',
        evaluated_at=datetime.utcnow() - timedelta(hours=3)
    )
    db.session.add(evaluation1)
    db.session.commit()

    scores = [
        EvaluationRubricScore(evaluation_id=evaluation1.id, rubric_id=rubrics_exam1[0].id, marks_obtained=28.0, comments='Good models and relations.'),
        EvaluationRubricScore(evaluation_id=evaluation1.id, rubric_id=rubrics_exam1[1].id, marks_obtained=24.0, comments='Clean responsive layout.'),
        EvaluationRubricScore(evaluation_id=evaluation1.id, rubric_id=rubrics_exam1[2].id, marks_obtained=18.0, comments='Clear API endpoints.'),
        EvaluationRubricScore(evaluation_id=evaluation1.id, rubric_id=rubrics_exam1[3].id, marks_obtained=22.0, comments='Answered viva questions well.')
    ]
    db.session.add_all(scores)
    db.session.commit()
