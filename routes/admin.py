from datetime import datetime, date
from functools import wraps
from flask import Blueprint, render_template, redirect, url_for, flash, request, abort
from flask_login import login_required, current_user
from models import db, User, Course, Examination, Rubric, ExaminationSlot, Booking, Evaluation

admin_bp = Blueprint('admin', __name__)

def admin_required(f):
    @wraps(f)
    @login_required
    def decorated_function(*args, **kwargs):
        if not current_user.is_admin():
            flash('Access restricted. Administrator privileges required.', 'danger')
            return redirect(url_for('auth.index'))
        return f(*args, **kwargs)
    return decorated_function

@admin_bp.route('/dashboard')
@admin_required
def dashboard():
    stats = {
        'total_courses': Course.query.count(),
        'total_exams': Examination.query.count(),
        'total_examiners': User.query.filter_by(role='examiner').count(),
        'pending_examiners': User.query.filter_by(role='examiner', status='pending').count(),
        'total_students': User.query.filter_by(role='student').count(),
        'total_slots': ExaminationSlot.query.count(),
        'total_bookings': Booking.query.count(),
        'completed_evaluations': Evaluation.query.count()
    }
    recent_bookings = Booking.query.order_by(Booking.booking_date.desc()).limit(6).all()
    pending_approvals = User.query.filter_by(role='examiner', status='pending').all()
    upcoming_exams = Examination.query.order_by(Examination.slot_creation_start.desc()).limit(5).all()

    return render_template('admin/dashboard.html',
                           stats=stats,
                           recent_bookings=recent_bookings,
                           pending_approvals=pending_approvals,
                           upcoming_exams=upcoming_exams)

# Course management
@admin_bp.route('/courses')
@admin_required
def courses():
    search = request.args.get('search', '').strip()
    if search:
        course_list = Course.query.filter(
            (Course.code.ilike(f'%{search}%')) | (Course.name.ilike(f'%{search}%'))
        ).all()
    else:
        course_list = Course.query.order_by(Course.code).all()
    return render_template('admin/courses.html', courses=course_list, search=search)

@admin_bp.route('/courses/new', methods=['GET', 'POST'])
@admin_required
def course_new():
    if request.method == 'POST':
        code = request.form.get('code', '').strip().upper()
        name = request.form.get('name', '').strip()
        description = request.form.get('description', '').strip()
        status = request.form.get('status', 'Active')

        if not code or not name:
            flash('Course Code and Course Name are required.', 'danger')
            return render_template('admin/course_form.html', course=None)

        if Course.query.filter_by(code=code).first():
            flash(f'Course code "{code}" already exists.', 'danger')
            return render_template('admin/course_form.html', course=None)

        course = Course(code=code, name=name, description=description, status=status)
        db.session.add(course)
        db.session.commit()
        flash(f'Course "{name}" created successfully.', 'success')
        return redirect(url_for('admin.courses'))

    return render_template('admin/course_form.html', course=None)

@admin_bp.route('/courses/<int:id>/edit', methods=['GET', 'POST'])
@admin_required
def course_edit(id):
    course = Course.query.get_or_404(id)
    if request.method == 'POST':
        code = request.form.get('code', '').strip().upper()
        name = request.form.get('name', '').strip()
        description = request.form.get('description', '').strip()
        status = request.form.get('status', 'Active')

        if not code or not name:
            flash('Course Code and Course Name are required.', 'danger')
            return render_template('admin/course_form.html', course=course)

        existing = Course.query.filter_by(code=code).first()
        if existing and existing.id != course.id:
            flash(f'Course code "{code}" is taken by another course.', 'danger')
            return render_template('admin/course_form.html', course=course)

        course.code = code
        course.name = name
        course.description = description
        course.status = status
        db.session.commit()
        flash(f'Course "{course.name}" updated successfully.', 'success')
        return redirect(url_for('admin.courses'))

    return render_template('admin/course_form.html', course=course)

@admin_bp.route('/courses/<int:id>/delete', methods=['POST'])
@admin_required
def course_delete(id):
    course = Course.query.get_or_404(id)
    db.session.delete(course)
    db.session.commit()
    flash(f'Course "{course.name}" deleted.', 'info')
    return redirect(url_for('admin.courses'))

# Examination management
@admin_bp.route('/exams')
@admin_required
def exams():
    search = request.args.get('search', '').strip()
    status_filter = request.args.get('status', '').strip()

    query = Examination.query.join(Course)
    if search:
        query = query.filter((Examination.name.ilike(f'%{search}%')) | (Course.name.ilike(f'%{search}%')) | (Course.code.ilike(f'%{search}%')))
    if status_filter:
        query = query.filter(Examination.status == status_filter)

    exam_list = query.order_by(Examination.created_at.desc()).all()
    return render_template('admin/exams.html', exams=exam_list, search=search, status_filter=status_filter)

@admin_bp.route('/exams/new', methods=['GET', 'POST'])
@admin_required
def exam_new():
    courses = Course.query.filter_by(status='Active').all()
    if request.method == 'POST':
        course_id = request.form.get('course_id', type=int)
        name = request.form.get('name', '').strip()
        exam_type = request.form.get('exam_type', 'Viva')
        duration = request.form.get('duration_minutes', 30, type=int)
        max_marks = request.form.get('maximum_marks', 100, type=int)
        slot_start_str = request.form.get('slot_creation_start')
        slot_end_str = request.form.get('slot_creation_end')
        booking_start_str = request.form.get('booking_start')
        booking_end_str = request.form.get('booking_end')
        status = request.form.get('status', 'Draft')
        instructions = request.form.get('instructions', '').strip()

        try:
            slot_start = datetime.strptime(slot_start_str, '%Y-%m-%d').date()
            slot_end = datetime.strptime(slot_end_str, '%Y-%m-%d').date()
            booking_start = datetime.strptime(booking_start_str, '%Y-%m-%d').date()
            booking_end = datetime.strptime(booking_end_str, '%Y-%m-%d').date()
        except (ValueError, TypeError):
            flash('Invalid date format.', 'danger')
            return render_template('admin/exam_form.html', exam=None, courses=courses)

        exam = Examination(
            course_id=course_id,
            name=name,
            exam_type=exam_type,
            duration_minutes=duration,
            maximum_marks=max_marks,
            slot_creation_start=slot_start,
            slot_creation_end=slot_end,
            booking_start=booking_start,
            booking_end=booking_end,
            status=status,
            instructions=instructions
        )
        db.session.add(exam)
        db.session.commit()
        flash(f'Examination "{name}" created successfully.', 'success')
        return redirect(url_for('admin.exams'))

    return render_template('admin/exam_form.html', exam=None, courses=courses)

@admin_bp.route('/exams/<int:id>/edit', methods=['GET', 'POST'])
@admin_required
def exam_edit(id):
    exam = Examination.query.get_or_404(id)
    courses = Course.query.filter_by(status='Active').all()

    if request.method == 'POST':
        exam.course_id = request.form.get('course_id', type=int)
        exam.name = request.form.get('name', '').strip()
        exam.exam_type = request.form.get('exam_type', 'Viva')
        exam.duration_minutes = request.form.get('duration_minutes', 30, type=int)
        exam.maximum_marks = request.form.get('maximum_marks', 100, type=int)
        exam.status = request.form.get('status', 'Draft')
        exam.instructions = request.form.get('instructions', '').strip()

        try:
            exam.slot_creation_start = datetime.strptime(request.form.get('slot_creation_start'), '%Y-%m-%d').date()
            exam.slot_creation_end = datetime.strptime(request.form.get('slot_creation_end'), '%Y-%m-%d').date()
            exam.booking_start = datetime.strptime(request.form.get('booking_start'), '%Y-%m-%d').date()
            exam.booking_end = datetime.strptime(request.form.get('booking_end'), '%Y-%m-%d').date()
        except (ValueError, TypeError):
            flash('Invalid date format.', 'danger')
            return render_template('admin/exam_form.html', exam=exam, courses=courses)

        db.session.commit()
        flash(f'Examination "{exam.name}" updated.', 'success')
        return redirect(url_for('admin.exams'))

    return render_template('admin/exam_form.html', exam=exam, courses=courses)

@admin_bp.route('/exams/<int:id>/set-status/<status>', methods=['POST'])
@admin_required
def exam_set_status(id, status):
    exam = Examination.query.get_or_404(id)
    allowed = ['Draft', 'Slot Creation', 'Booking Open', 'Closed', 'Completed']
    if status in allowed:
        exam.status = status
        db.session.commit()
        flash(f'Status changed to "{status}".', 'success')
    return redirect(url_for('admin.exams'))

@admin_bp.route('/exams/<int:id>/delete', methods=['POST'])
@admin_required
def exam_delete(id):
    exam = Examination.query.get_or_404(id)
    db.session.delete(exam)
    db.session.commit()
    flash(f'Examination "{exam.name}" deleted.', 'info')
    return redirect(url_for('admin.exams'))

# Rubrics
@admin_bp.route('/exams/<int:id>/rubrics')
@admin_required
def exam_rubrics(id):
    exam = Examination.query.get_or_404(id)
    rubrics = Rubric.query.filter_by(examination_id=exam.id).all()
    total_rubric_marks = sum(r.max_marks for r in rubrics)
    return render_template('admin/rubrics.html', exam=exam, rubrics=rubrics, total_rubric_marks=total_rubric_marks)

@admin_bp.route('/exams/<int:id>/rubrics/new', methods=['GET', 'POST'])
@admin_required
def rubric_new(id):
    exam = Examination.query.get_or_404(id)
    if request.method == 'POST':
        criterion_name = request.form.get('criterion_name', '').strip()
        max_marks = request.form.get('max_marks', type=int)
        weightage = request.form.get('weightage', 0, type=int)
        description = request.form.get('description', '').strip()

        if not criterion_name or max_marks is None or max_marks <= 0:
            flash('Valid criterion name and maximum marks are required.', 'danger')
            return render_template('admin/rubric_form.html', exam=exam, rubric=None)

        rubric = Rubric(
            examination_id=exam.id,
            criterion_name=criterion_name,
            max_marks=max_marks,
            weightage=weightage,
            description=description
        )
        db.session.add(rubric)
        db.session.commit()
        flash('Rubric criterion added successfully.', 'success')
        return redirect(url_for('admin.exam_rubrics', id=exam.id))

    return render_template('admin/rubric_form.html', exam=exam, rubric=None)

@admin_bp.route('/rubrics/<int:id>/edit', methods=['GET', 'POST'])
@admin_required
def rubric_edit(id):
    rubric = Rubric.query.get_or_404(id)
    exam = rubric.examination
    if request.method == 'POST':
        rubric.criterion_name = request.form.get('criterion_name', '').strip()
        rubric.max_marks = request.form.get('max_marks', type=int)
        rubric.weightage = request.form.get('weightage', 0, type=int)
        rubric.description = request.form.get('description', '').strip()
        db.session.commit()
        flash('Rubric criterion updated.', 'success')
        return redirect(url_for('admin.exam_rubrics', id=exam.id))

    return render_template('admin/rubric_form.html', exam=exam, rubric=rubric)

@admin_bp.route('/rubrics/<int:id>/delete', methods=['POST'])
@admin_required
def rubric_delete(id):
    rubric = Rubric.query.get_or_404(id)
    exam_id = rubric.examination_id
    db.session.delete(rubric)
    db.session.commit()
    flash('Rubric criterion deleted.', 'info')
    return redirect(url_for('admin.exam_rubrics', id=exam_id))

# Examiners
@admin_bp.route('/examiners')
@admin_required
def examiners():
    status_filter = request.args.get('status', '')
    query = User.query.filter_by(role='examiner')
    if status_filter:
        query = query.filter_by(status=status_filter)
    examiner_list = query.order_by(User.name).all()
    return render_template('admin/examiners.html', examiners=examiner_list, status_filter=status_filter)

@admin_bp.route('/examiners/<int:id>/set-status/<status>', methods=['POST'])
@admin_required
def examiner_set_status(id, status):
    examiner = User.query.filter_by(id=id, role='examiner').first_or_404()
    if status in ['approved', 'rejected', 'deactivated', 'pending']:
        examiner.status = status
        db.session.commit()
        flash(f'Examiner {examiner.name} status updated to "{status.capitalize()}".', 'success')
    return redirect(url_for('admin.examiners'))

# Students
@admin_bp.route('/students')
@admin_required
def students():
    search = request.args.get('search', '').strip()
    query = User.query.filter_by(role='student')
    if search:
        query = query.filter(
            (User.name.ilike(f'%{search}%')) |
            (User.email.ilike(f'%{search}%')) |
            (User.roll_number.ilike(f'%{search}%')) |
            (User.id == search if search.isdigit() else False)
        )
    student_list = query.order_by(User.name).all()
    return render_template('admin/students.html', students=student_list, search=search)

# Slots
@admin_bp.route('/slots')
@admin_required
def slots():
    exam_filter = request.args.get('exam_id', type=int)
    examiner_filter = request.args.get('examiner_id', type=int)

    query = ExaminationSlot.query
    if exam_filter:
        query = query.filter_by(examination_id=exam_filter)
    if examiner_filter:
        query = query.filter_by(examiner_id=examiner_filter)

    slots_list = query.order_by(ExaminationSlot.slot_date.desc(), ExaminationSlot.start_time).all()
    exams = Examination.query.all()
    examiners = User.query.filter_by(role='examiner', status='approved').all()

    return render_template('admin/slots.html',
                           slots=slots_list,
                           exams=exams,
                           examiners=examiners,
                           exam_filter=exam_filter,
                           examiner_filter=examiner_filter)

@admin_bp.route('/slots/<int:id>/change-examiner', methods=['GET', 'POST'])
@admin_required
def slot_change_examiner(id):
    slot = ExaminationSlot.query.get_or_404(id)
    approved_examiners = User.query.filter_by(role='examiner', status='approved').all()

    if request.method == 'POST':
        new_examiner_id = request.form.get('examiner_id', type=int)
        new_examiner = User.query.filter_by(id=new_examiner_id, role='examiner', status='approved').first()
        if not new_examiner:
            flash('Invalid examiner selected.', 'danger')
            return redirect(url_for('admin.slots'))

        slot.examiner_id = new_examiner.id
        db.session.commit()
        flash(f'Slot #{slot.id} reassigned to {new_examiner.name}.', 'success')
        return redirect(url_for('admin.slots'))

    return render_template('admin/change_examiner.html', slot=slot, examiners=approved_examiners)

# Bookings & Rescheduling
@admin_bp.route('/bookings')
@admin_required
def bookings():
    search = request.args.get('search', '').strip()
    status_filter = request.args.get('status', '').strip()

    query = Booking.query.join(User, Booking.student_id == User.id).join(Examination, Booking.examination_id == Examination.id)
    if search:
        query = query.filter(
            (User.name.ilike(f'%{search}%')) |
            (User.roll_number.ilike(f'%{search}%')) |
            (Examination.name.ilike(f'%{search}%')) |
            (Booking.id == search if search.isdigit() else False)
        )
    if status_filter:
        query = query.filter(Booking.status == status_filter)

    bookings_list = query.order_by(Booking.booking_date.desc()).all()
    return render_template('admin/bookings.html', bookings=bookings_list, search=search, status_filter=status_filter)

@admin_bp.route('/bookings/<int:id>/reschedule', methods=['GET', 'POST'])
@admin_required
def booking_reschedule(id):
    booking = Booking.query.get_or_404(id)
    available_slots = ExaminationSlot.query.filter(
        ExaminationSlot.examination_id == booking.examination_id,
        ExaminationSlot.id != booking.slot_id,
        ExaminationSlot.available_seats > 0,
        ExaminationSlot.status == 'Available'
    ).order_by(ExaminationSlot.slot_date, ExaminationSlot.start_time).all()

    if request.method == 'POST':
        new_slot_id = request.form.get('slot_id', type=int)
        new_slot = ExaminationSlot.query.get_or_404(new_slot_id)

        if new_slot.examination_id != booking.examination_id:
            flash('Slot belongs to a different examination.', 'danger')
            return redirect(url_for('admin.bookings'))

        if new_slot.available_seats <= 0:
            flash('Selected slot is full.', 'danger')
            return redirect(url_for('admin.booking_reschedule', id=id))

        booking.slot.release_seat()
        new_slot.book_seat()
        booking.slot_id = new_slot.id
        db.session.commit()

        flash(f'Booking #{booking.id} rescheduled to {new_slot.slot_date}.', 'success')
        return redirect(url_for('admin.bookings'))

    return render_template('admin/reschedule.html', booking=booking, available_slots=available_slots)

@admin_bp.route('/bookings/<int:id>/cancel', methods=['POST'])
@admin_required
def booking_cancel(id):
    booking = Booking.query.get_or_404(id)
    if booking.status == 'Booked':
        booking.slot.release_seat()
        booking.status = 'Cancelled'
        db.session.commit()
        flash(f'Booking #{booking.id} cancelled.', 'info')
    return redirect(url_for('admin.bookings'))

# Search
@admin_bp.route('/search')
@admin_required
def global_search():
    q = request.args.get('q', '').strip()
    if not q:
        return redirect(url_for('admin.dashboard'))

    students = User.query.filter_by(role='student').filter(
        (User.name.ilike(f'%{q}%')) | (User.roll_number.ilike(f'%{q}%')) | (User.email.ilike(f'%{q}%'))
    ).all()

    examiners = User.query.filter_by(role='examiner').filter(
        (User.name.ilike(f'%{q}%')) | (User.department.ilike(f'%{q}%')) | (User.email.ilike(f'%{q}%'))
    ).all()

    exams = Examination.query.filter(
        (Examination.name.ilike(f'%{q}%')) | (Examination.exam_type.ilike(f'%{q}%'))
    ).all()

    courses = Course.query.filter(
        (Course.name.ilike(f'%{q}%')) | (Course.code.ilike(f'%{q}%'))
    ).all()

    bookings = Booking.query.filter(
        (Booking.id == q if q.isdigit() else False)
    ).all()

    return render_template('admin/search_results.html',
                           q=q,
                           students=students,
                           examiners=examiners,
                           exams=exams,
                           courses=courses,
                           bookings=bookings)
