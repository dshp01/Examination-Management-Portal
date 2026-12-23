from datetime import datetime, date
from functools import wraps
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from models import db, User, Course, Examination, Rubric, ExaminationSlot, Booking, Evaluation

student_bp = Blueprint('student', __name__)

def student_required(f):
    @wraps(f)
    @login_required
    def decorated_function(*args, **kwargs):
        if not current_user.is_student():
            flash('Access restricted to Students only.', 'danger')
            return redirect(url_for('auth.index'))
        return f(*args, **kwargs)
    return decorated_function

@student_bp.route('/dashboard')
@student_required
def dashboard():
    today = date.today()
    available_exams = [e for e in Examination.query.all() if e.is_booking_allowed()]
    active_bookings = Booking.query.filter_by(student_id=current_user.id, status='Booked').all()
    evaluations = Evaluation.query.filter_by(student_id=current_user.id).order_by(Evaluation.evaluated_at.desc()).all()

    return render_template('student/dashboard.html',
                           available_exams=available_exams,
                           active_bookings=active_bookings,
                           evaluations=evaluations)

@student_bp.route('/exams')
@student_required
def exams():
    search = request.args.get('search', '').strip()
    course_filter = request.args.get('course_id', type=int)

    query = Examination.query.join(Course)
    if search:
        query = query.filter((Examination.name.ilike(f'%{search}%')) | (Course.name.ilike(f'%{search}%')) | (Course.code.ilike(f'%{search}%')))
    if course_filter:
        query = query.filter(Examination.course_id == course_filter)

    all_exams = query.order_by(Examination.booking_start).all()
    courses = Course.query.filter_by(status='Active').all()

    my_active_bookings = {b.examination_id: b for b in Booking.query.filter_by(student_id=current_user.id, status='Booked').all()}

    return render_template('student/available_exams.html',
                           exams=all_exams,
                           courses=courses,
                           search=search,
                           course_filter=course_filter,
                           my_bookings=my_active_bookings)

@student_bp.route('/exams/<int:id>/slots')
@student_required
def exam_slots(id):
    exam = Examination.query.get_or_404(id)

    existing_booking = Booking.query.filter_by(
        student_id=current_user.id,
        examination_id=exam.id,
        status='Booked'
    ).first()

    slots = ExaminationSlot.query.filter_by(examination_id=exam.id).order_by(
        ExaminationSlot.slot_date, ExaminationSlot.start_time
    ).all()

    return render_template('student/book_slot.html',
                           exam=exam,
                           slots=slots,
                           existing_booking=existing_booking)

@student_bp.route('/book-slot/<int:slot_id>', methods=['POST'])
@student_required
def book_slot(slot_id):
    slot = ExaminationSlot.query.get_or_404(slot_id)
    exam = slot.examination

    if not exam.is_booking_allowed():
        flash('Booking period is not currently active for this examination.', 'danger')
        return redirect(url_for('student.exam_slots', id=exam.id))

    # check if student already has a booking for this exam
    existing_booking = Booking.query.filter_by(
        student_id=current_user.id,
        examination_id=exam.id,
        status='Booked'
    ).first()
    if existing_booking:
        flash(f'You have already booked a slot for "{exam.name}".', 'warning')
        return redirect(url_for('student.exam_slots', id=exam.id))

    if slot.available_seats <= 0:
        flash('Sorry, this slot is already fully booked. Please select another slot.', 'danger')
        return redirect(url_for('student.exam_slots', id=exam.id))

    slot.book_seat()

    booking = Booking(
        student_id=current_user.id,
        slot_id=slot.id,
        examination_id=exam.id,
        status='Booked',
        notes='Booked by student'
    )
    db.session.add(booking)
    db.session.commit()

    flash(f'Slot booked successfully for {exam.name} on {slot.slot_date} at {slot.start_time}!', 'success')
    return redirect(url_for('student.my_bookings'))

@student_bp.route('/my-bookings')
@student_required
def my_bookings():
    bookings = Booking.query.filter_by(student_id=current_user.id).order_by(Booking.booking_date.desc()).all()
    today = date.today()
    return render_template('student/my_bookings.html', bookings=bookings, today=today)

@student_bp.route('/cancel-booking/<int:booking_id>', methods=['POST'])
@student_required
def cancel_booking(booking_id):
    booking = Booking.query.filter_by(id=booking_id, student_id=current_user.id).first_or_404()

    if booking.status != 'Booked':
        flash('Only active bookings can be cancelled.', 'warning')
        return redirect(url_for('student.my_bookings'))

    # check if deadline passed
    if date.today() > booking.examination.booking_end:
        flash('Cannot cancel booking: The booking deadline has passed.', 'danger')
        return redirect(url_for('student.my_bookings'))

    booking.slot.release_seat()
    booking.status = 'Cancelled'
    db.session.commit()

    flash('Your examination booking has been cancelled.', 'info')
    return redirect(url_for('student.my_bookings'))

@student_bp.route('/results')
@student_required
def results():
    evaluations = Evaluation.query.filter_by(student_id=current_user.id).order_by(Evaluation.evaluated_at.desc()).all()
    return render_template('student/results.html', evaluations=evaluations)

@student_bp.route('/scorecard/<int:evaluation_id>')
@student_required
def scorecard(evaluation_id):
    evaluation = Evaluation.query.filter_by(id=evaluation_id, student_id=current_user.id).first_or_404()
    return render_template('student/scorecard.html', evaluation=evaluation)

@student_bp.route('/profile', methods=['GET', 'POST'])
@student_required
def profile():
    if request.method == 'POST':
        current_user.name = request.form.get('name', current_user.name).strip()
        current_user.phone = request.form.get('phone', current_user.phone).strip()
        current_user.department = request.form.get('department', current_user.department).strip()
        db.session.commit()
        flash('Profile updated successfully.', 'success')
        return redirect(url_for('student.profile'))

    return render_template('student/profile.html')
