from datetime import datetime, date, time
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

class User(UserMixin, db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    role = db.Column(db.String(20), nullable=False)
    phone = db.Column(db.String(20), nullable=True)
    department = db.Column(db.String(100), nullable=True)
    roll_number = db.Column(db.String(50), nullable=True)
    status = db.Column(db.String(20), default='active')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    slots_created = db.relationship('ExaminationSlot', backref='examiner', lazy=True, cascade='all, delete-orphan')
    bookings = db.relationship('Booking', backref='student', lazy=True, cascade='all, delete-orphan')
    evaluations_given = db.relationship('Evaluation', foreign_keys='Evaluation.examiner_id', backref='examiner', lazy=True)
    evaluations_received = db.relationship('Evaluation', foreign_keys='Evaluation.student_id', backref='student', lazy=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def is_approved(self):
        if self.role == 'examiner':
            return self.status == 'approved'
        return self.status == 'active'

    def is_admin(self):
        return self.role == 'admin'

    def is_examiner(self):
        return self.role == 'examiner'

    def is_student(self):
        return self.role == 'student'

    def __repr__(self):
        return f'<User {self.email}>'


class Course(db.Model):
    __tablename__ = 'courses'

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), unique=True, nullable=False)
    name = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(20), default='Active')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    examinations = db.relationship('Examination', backref='course', lazy=True, cascade='all, delete-orphan')

    def __repr__(self):
        return f'<Course {self.code}>'


class Examination(db.Model):
    __tablename__ = 'examinations'

    id = db.Column(db.Integer, primary_key=True)
    course_id = db.Column(db.Integer, db.ForeignKey('courses.id'), nullable=False)
    name = db.Column(db.String(150), nullable=False)
    exam_type = db.Column(db.String(50), default='Viva')
    duration_minutes = db.Column(db.Integer, default=30)
    maximum_marks = db.Column(db.Integer, default=100)
    slot_creation_start = db.Column(db.Date, nullable=False)
    slot_creation_end = db.Column(db.Date, nullable=False)
    booking_start = db.Column(db.Date, nullable=False)
    booking_end = db.Column(db.Date, nullable=False)
    status = db.Column(db.String(30), default='Draft')
    instructions = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    rubrics = db.relationship('Rubric', backref='examination', lazy=True, cascade='all, delete-orphan')
    slots = db.relationship('ExaminationSlot', backref='examination', lazy=True, cascade='all, delete-orphan')
    bookings = db.relationship('Booking', backref='examination', lazy=True, cascade='all, delete-orphan')
    evaluations = db.relationship('Evaluation', backref='examination', lazy=True, cascade='all, delete-orphan')

    def is_slot_creation_allowed(self):
        today = date.today()
        if self.status == 'Slot Creation':
            return True
        if self.status in ['Draft', 'Closed', 'Completed']:
            return False
        return self.slot_creation_start <= today <= self.slot_creation_end

    def is_booking_allowed(self):
        today = date.today()
        if self.status == 'Booking Open':
            return True
        if self.status in ['Draft', 'Closed', 'Completed']:
            return False
        return self.booking_start <= today <= self.booking_end

    def __repr__(self):
        return f'<Examination {self.name}>'


class Rubric(db.Model):
    __tablename__ = 'rubrics'

    id = db.Column(db.Integer, primary_key=True)
    examination_id = db.Column(db.Integer, db.ForeignKey('examinations.id'), nullable=False)
    criterion_name = db.Column(db.String(150), nullable=False)
    max_marks = db.Column(db.Integer, nullable=False)
    weightage = db.Column(db.Integer, default=0)
    description = db.Column(db.Text, nullable=True)

    scores = db.relationship('EvaluationRubricScore', backref='rubric', lazy=True, cascade='all, delete-orphan')

    def __repr__(self):
        return f'<Rubric {self.criterion_name}>'


class ExaminationSlot(db.Model):
    __tablename__ = 'examination_slots'

    id = db.Column(db.Integer, primary_key=True)
    examination_id = db.Column(db.Integer, db.ForeignKey('examinations.id'), nullable=False)
    examiner_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    slot_date = db.Column(db.Date, nullable=False)
    start_time = db.Column(db.Time, nullable=False)
    end_time = db.Column(db.Time, nullable=False)
    max_capacity = db.Column(db.Integer, default=1)
    available_seats = db.Column(db.Integer, default=1)
    status = db.Column(db.String(20), default='Available')
    venue = db.Column(db.String(200), default='Online Meeting Link')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    bookings = db.relationship('Booking', backref='slot', lazy=True, cascade='all, delete-orphan')

    def book_seat(self):
        if self.available_seats > 0:
            self.available_seats -= 1
            if self.available_seats == 0:
                self.status = 'Full'
            return True
        return False

    def release_seat(self):
        self.available_seats += 1
        if self.available_seats > 0 and self.status == 'Full':
            self.status = 'Available'

    def __repr__(self):
        return f'<Slot {self.id}>'


class Booking(db.Model):
    __tablename__ = 'bookings'

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    slot_id = db.Column(db.Integer, db.ForeignKey('examination_slots.id'), nullable=False)
    examination_id = db.Column(db.Integer, db.ForeignKey('examinations.id'), nullable=False)
    booking_date = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(20), default='Booked')
    notes = db.Column(db.Text, nullable=True)

    evaluation = db.relationship('Evaluation', backref='booking', uselist=False, cascade='all, delete-orphan')

    def __repr__(self):
        return f'<Booking {self.id}>'


class Evaluation(db.Model):
    __tablename__ = 'evaluations'

    id = db.Column(db.Integer, primary_key=True)
    booking_id = db.Column(db.Integer, db.ForeignKey('bookings.id'), unique=True, nullable=False)
    examiner_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    student_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    examination_id = db.Column(db.Integer, db.ForeignKey('examinations.id'), nullable=False)
    total_marks_obtained = db.Column(db.Float, nullable=False)
    maximum_marks = db.Column(db.Float, nullable=False)
    remarks = db.Column(db.Text, nullable=True)
    evaluated_at = db.Column(db.DateTime, default=datetime.utcnow)

    rubric_scores = db.relationship('EvaluationRubricScore', backref='evaluation', lazy=True, cascade='all, delete-orphan')

    @property
    def percentage(self):
        if self.maximum_marks and self.maximum_marks > 0:
            return round((self.total_marks_obtained / self.maximum_marks) * 100, 2)
        return 0.0

    def __repr__(self):
        return f'<Evaluation {self.id}>'


class EvaluationRubricScore(db.Model):
    __tablename__ = 'evaluation_rubric_scores'

    id = db.Column(db.Integer, primary_key=True)
    evaluation_id = db.Column(db.Integer, db.ForeignKey('evaluations.id'), nullable=False)
    rubric_id = db.Column(db.Integer, db.ForeignKey('rubrics.id'), nullable=False)
    marks_obtained = db.Column(db.Float, nullable=False)
    comments = db.Column(db.String(255), nullable=True)

    def __repr__(self):
        return f'<RubricScore {self.rubric_id}>'
