from datetime import datetime, date, time
from functools import wraps
from flask import Blueprint, render_template, redirect, url_for, flash, request, abort
from flask_login import login_required, current_user
from models import db, User, Course, Examination, Rubric, ExaminationSlot, Booking, Evaluation, EvaluationRubricScore

examiner_bp = Blueprint('examiner', __name__)

def examiner_required(f):
    @wraps(f)
    @login_required
    def decorated_function(*args, **kwargs):
        if not current_user.is_examiner():
            flash('Access restricted to Examiners only.', 'danger')
            return redirect(url_for('auth.index'))
        if not current_user.is_approved():
            flash('Your account is pending Admin approval.', 'warning')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated_function

@examiner_bp.route('/dashboard')
@examiner_required
def dashboard():
    my_slots = ExaminationSlot.query.filter_by(examiner_id=current_user.id).all()
    my_slot_ids = [s.id for s in my_slots]

    bookings = Booking.query.filter(Booking.slot_id.in_(my_slot_ids)).all() if my_slot_ids else []
    booked_count = len(bookings)
    pending_eval_count = len([b for b in bookings if b.status == 'Booked'])

    available_exams = Examination.query.filter(
        Examination.status.in_(['Slot Creation', 'Booking Open'])
    ).all()

    return render_template('examiner/dashboard.html',
                           my_slots=my_slots,
                           bookings=bookings,
                           booked_count=booked_count,
                           pending_eval_count=pending_eval_count,
                           available_exams=available_exams)

@examiner_bp.route('/slots')
@examiner_required
def slots():
    my_slots = ExaminationSlot.query.filter_by(examiner_id=current_user.id).order_by(
        ExaminationSlot.slot_date.desc(), ExaminationSlot.start_time
    ).all()
    return render_template('examiner/slots.html', slots=my_slots)

@examiner_bp.route('/slots/new', methods=['GET', 'POST'])
@examiner_required
def slot_new():
    exams = [e for e in Examination.query.all() if e.is_slot_creation_allowed()]

    if request.method == 'POST':
        exam_id = request.form.get('examination_id', type=int)
        slot_date_str = request.form.get('slot_date')
        start_time_str = request.form.get('start_time')
        end_time_str = request.form.get('end_time')
        capacity = request.form.get('max_capacity', 1, type=int)
        venue = request.form.get('venue', 'Online Meeting Link').strip()

        exam = Examination.query.get(exam_id)
        if not exam:
            flash('Invalid examination selected.', 'danger')
            return render_template('examiner/slot_form.html', slot=None, exams=exams)

        if not exam.is_slot_creation_allowed():
            flash('Slot creation period is not currently active for this examination.', 'danger')
            return render_template('examiner/slot_form.html', slot=None, exams=exams)

        try:
            slot_date = datetime.strptime(slot_date_str, '%Y-%m-%d').date()
            start_time = datetime.strptime(start_time_str, '%H:%M').time()
            end_time = datetime.strptime(end_time_str, '%H:%M').time()
        except (ValueError, TypeError):
            flash('Invalid date or time format.', 'danger')
            return render_template('examiner/slot_form.html', slot=None, exams=exams)

        if start_time >= end_time:
            flash('Start time must be before end time.', 'danger')
            return render_template('examiner/slot_form.html', slot=None, exams=exams)

        if capacity < 1:
            flash('Capacity must be at least 1 student.', 'danger')
            return render_template('examiner/slot_form.html', slot=None, exams=exams)

        new_slot = ExaminationSlot(
            examination_id=exam.id,
            examiner_id=current_user.id,
            slot_date=slot_date,
            start_time=start_time,
            end_time=end_time,
            max_capacity=capacity,
            available_seats=capacity,
            status='Available',
            venue=venue
        )
        db.session.add(new_slot)
        db.session.commit()
        flash('Examination slot created successfully!', 'success')
        return redirect(url_for('examiner.slots'))

    return render_template('examiner/slot_form.html', slot=None, exams=exams)

@examiner_bp.route('/slots/<int:id>/edit', methods=['GET', 'POST'])
@examiner_required
def slot_edit(id):
    slot = ExaminationSlot.query.filter_by(id=id, examiner_id=current_user.id).first_or_404()

    # don't allow edit if students have booked
    active_bookings = [b for b in slot.bookings if b.status != 'Cancelled']
    if len(active_bookings) > 0:
        flash('Cannot edit slot: Students have already booked this slot.', 'warning')
        return redirect(url_for('examiner.slots'))

    exams = [slot.examination]

    if request.method == 'POST':
        try:
            slot.slot_date = datetime.strptime(request.form.get('slot_date'), '%Y-%m-%d').date()
            slot.start_time = datetime.strptime(request.form.get('start_time'), '%H:%M').time()
            slot.end_time = datetime.strptime(request.form.get('end_time'), '%H:%M').time()
            capacity = request.form.get('max_capacity', slot.max_capacity, type=int)
            slot.venue = request.form.get('venue', slot.venue).strip()

            if slot.start_time >= slot.end_time:
                flash('Start time must be before end time.', 'danger')
                return render_template('examiner/slot_form.html', slot=slot, exams=exams)

            slot.max_capacity = capacity
            slot.available_seats = capacity
            db.session.commit()
            flash('Slot updated successfully.', 'success')
            return redirect(url_for('examiner.slots'))
        except (ValueError, TypeError):
            flash('Invalid date or time entered.', 'danger')

    return render_template('examiner/slot_form.html', slot=slot, exams=exams)

@examiner_bp.route('/slots/<int:id>/delete', methods=['POST'])
@examiner_required
def slot_delete(id):
    slot = ExaminationSlot.query.filter_by(id=id, examiner_id=current_user.id).first_or_404()

    active_bookings = [b for b in slot.bookings if b.status != 'Cancelled']
    if len(active_bookings) > 0:
        flash('Cannot delete slot: Students are booked in this slot.', 'danger')
        return redirect(url_for('examiner.slots'))

    db.session.delete(slot)
    db.session.commit()
    flash('Examination slot removed successfully.', 'info')
    return redirect(url_for('examiner.slots'))

@examiner_bp.route('/booked-students')
@examiner_required
def booked_students():
    my_slots = ExaminationSlot.query.filter_by(examiner_id=current_user.id).all()
    my_slot_ids = [s.id for s in my_slots]

    bookings = Booking.query.filter(
        Booking.slot_id.in_(my_slot_ids)
    ).order_by(Booking.booking_date.desc()).all() if my_slot_ids else []

    return render_template('examiner/booked_students.html', bookings=bookings)

@examiner_bp.route('/evaluate/<int:booking_id>', methods=['GET', 'POST'])
@examiner_required
def evaluate(booking_id):
    booking = Booking.query.get_or_404(booking_id)

    # make sure this slot belongs to logged-in examiner
    if booking.slot.examiner_id != current_user.id:
        flash('Permission denied. You can only evaluate students booked in your own slots.', 'danger')
        return redirect(url_for('examiner.booked_students'))

    exam = booking.examination
    rubrics = Rubric.query.filter_by(examination_id=exam.id).all()
    existing_eval = Evaluation.query.filter_by(booking_id=booking.id).first()

    if request.method == 'POST':
        remarks = request.form.get('remarks', '').strip()
        total_marks = 0.0
        scores_data = []

        for rubric in rubrics:
            field_name = f'rubric_{rubric.id}'
            score_val = request.form.get(field_name, type=float)
            comment_val = request.form.get(f'comment_{rubric.id}', '').strip()

            if score_val is None or score_val < 0 or score_val > rubric.max_marks:
                flash(f'Marks for "{rubric.criterion_name}" must be between 0 and {rubric.max_marks}.', 'danger')
                return render_template('examiner/evaluate.html', booking=booking, rubrics=rubrics, evaluation=existing_eval)

            total_marks += score_val
            scores_data.append((rubric.id, score_val, comment_val))

        if existing_eval:
            existing_eval.total_marks_obtained = total_marks
            existing_eval.remarks = remarks
            existing_eval.evaluated_at = datetime.utcnow()
            EvaluationRubricScore.query.filter_by(evaluation_id=existing_eval.id).delete()
            eval_record = existing_eval
        else:
            eval_record = Evaluation(
                booking_id=booking.id,
                examiner_id=current_user.id,
                student_id=booking.student_id,
                examination_id=exam.id,
                total_marks_obtained=total_marks,
                maximum_marks=exam.maximum_marks,
                remarks=remarks
            )
            db.session.add(eval_record)
            db.session.flush()

        for rubric_id, score_val, comment_val in scores_data:
            score_entry = EvaluationRubricScore(
                evaluation_id=eval_record.id,
                rubric_id=rubric_id,
                marks_obtained=score_val,
                comments=comment_val
            )
            db.session.add(score_entry)

        booking.status = 'Completed'
        db.session.commit()

        flash(f'Evaluation submitted successfully for {booking.student.name}! Total Score: {total_marks}/{exam.maximum_marks}', 'success')
        return redirect(url_for('examiner.booked_students'))

    return render_template('examiner/evaluate.html', booking=booking, rubrics=rubrics, evaluation=existing_eval)
