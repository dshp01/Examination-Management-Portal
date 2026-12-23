from datetime import datetime
from flask import Blueprint, jsonify, request
from models import db, User, Course, Examination, Rubric, ExaminationSlot, Booking, Evaluation

api_bp = Blueprint('api', __name__)

# --- COURSES API ---
@api_bp.route('/courses', methods=['GET', 'POST'])
def api_courses():
    if request.method == 'GET':
        courses = Course.query.all()
        return jsonify([{
            'id': c.id,
            'code': c.code,
            'name': c.name,
            'description': c.description,
            'status': c.status,
            'created_at': c.created_at.isoformat() if c.created_at else None
        } for c in courses]), 200

    if request.method == 'POST':
        data = request.get_json() or {}
        code = data.get('code', '').strip().upper()
        name = data.get('name', '').strip()
        description = data.get('description', '').strip()
        status = data.get('status', 'Active')

        if not code or not name:
            return jsonify({'error': 'Course code and name are required'}), 400

        if Course.query.filter_by(code=code).first():
            return jsonify({'error': f'Course with code {code} already exists'}), 409

        course = Course(code=code, name=name, description=description, status=status)
        db.session.add(course)
        db.session.commit()
        return jsonify({
            'message': 'Course created successfully',
            'id': course.id,
            'code': course.code,
            'name': course.name
        }), 201

@api_bp.route('/courses/<int:id>', methods=['GET'])
def api_course_detail(id):
    course = Course.query.get_or_404(id)
    return jsonify({
        'id': course.id,
        'code': course.code,
        'name': course.name,
        'description': course.description,
        'status': course.status,
        'examinations': [{
            'id': e.id,
            'name': e.name,
            'exam_type': e.exam_type,
            'status': e.status
        } for e in course.examinations]
    }), 200

# --- EXAMINATIONS API ---
@api_bp.route('/examinations', methods=['GET', 'POST'])
def api_examinations():
    if request.method == 'GET':
        course_id = request.args.get('course_id', type=int)
        status = request.args.get('status')

        query = Examination.query
        if course_id:
            query = query.filter_by(course_id=course_id)
        if status:
            query = query.filter_by(status=status)

        exams = query.all()
        return jsonify([{
            'id': e.id,
            'course_id': e.course_id,
            'course_code': e.course.code if e.course else None,
            'name': e.name,
            'exam_type': e.exam_type,
            'duration_minutes': e.duration_minutes,
            'maximum_marks': e.maximum_marks,
            'slot_creation_start': e.slot_creation_start.isoformat(),
            'slot_creation_end': e.slot_creation_end.isoformat(),
            'booking_start': e.booking_start.isoformat(),
            'booking_end': e.booking_end.isoformat(),
            'status': e.status
        } for e in exams]), 200

    if request.method == 'POST':
        data = request.get_json() or {}
        try:
            exam = Examination(
                course_id=data['course_id'],
                name=data['name'],
                exam_type=data.get('exam_type', 'Viva'),
                duration_minutes=data.get('duration_minutes', 30),
                maximum_marks=data.get('maximum_marks', 100),
                slot_creation_start=datetime.strptime(data['slot_creation_start'], '%Y-%m-%d').date(),
                slot_creation_end=datetime.strptime(data['slot_creation_end'], '%Y-%m-%d').date(),
                booking_start=datetime.strptime(data['booking_start'], '%Y-%m-%d').date(),
                booking_end=datetime.strptime(data['booking_end'], '%Y-%m-%d').date(),
                status=data.get('status', 'Draft'),
                instructions=data.get('instructions', '')
            )
            db.session.add(exam)
            db.session.commit()
            return jsonify({'message': 'Examination created successfully', 'id': exam.id}), 201
        except Exception as err:
            return jsonify({'error': str(err)}), 400

@api_bp.route('/examinations/<int:id>', methods=['GET'])
def api_examination_detail(id):
    exam = Examination.query.get_or_404(id)
    return jsonify({
        'id': exam.id,
        'course': {'id': exam.course.id, 'code': exam.course.code, 'name': exam.course.name},
        'name': exam.name,
        'exam_type': exam.exam_type,
        'duration_minutes': exam.duration_minutes,
        'maximum_marks': exam.maximum_marks,
        'slot_creation_start': exam.slot_creation_start.isoformat(),
        'slot_creation_end': exam.slot_creation_end.isoformat(),
        'booking_start': exam.booking_start.isoformat(),
        'booking_end': exam.booking_end.isoformat(),
        'status': exam.status,
        'instructions': exam.instructions,
        'rubrics': [{
            'id': r.id,
            'criterion_name': r.criterion_name,
            'max_marks': r.max_marks,
            'weightage': r.weightage,
            'description': r.description
        } for r in exam.rubrics]
    }), 200

# --- RUBRICS API ---
@api_bp.route('/examinations/<int:id>/rubrics', methods=['GET', 'POST'])
def api_rubrics(id):
    exam = Examination.query.get_or_404(id)
    if request.method == 'GET':
        return jsonify([{
            'id': r.id,
            'criterion_name': r.criterion_name,
            'max_marks': r.max_marks,
            'weightage': r.weightage,
            'description': r.description
        } for r in exam.rubrics]), 200

    if request.method == 'POST':
        data = request.get_json() or {}
        rubric = Rubric(
            examination_id=exam.id,
            criterion_name=data['criterion_name'],
            max_marks=data['max_marks'],
            weightage=data.get('weightage', 0),
            description=data.get('description', '')
        )
        db.session.add(rubric)
        db.session.commit()
        return jsonify({'message': 'Rubric criterion added', 'id': rubric.id}), 201

# --- SLOTS API ---
@api_bp.route('/slots', methods=['GET', 'POST'])
def api_slots():
    if request.method == 'GET':
        exam_id = request.args.get('exam_id', type=int)
        examiner_id = request.args.get('examiner_id', type=int)
        status = request.args.get('status')

        query = ExaminationSlot.query
        if exam_id:
            query = query.filter_by(examination_id=exam_id)
        if examiner_id:
            query = query.filter_by(examiner_id=examiner_id)
        if status:
            query = query.filter_by(status=status)

        slots = query.all()
        return jsonify([{
            'id': s.id,
            'examination_id': s.examination_id,
            'examination_name': s.examination.name,
            'examiner_id': s.examiner_id,
            'examiner_name': s.examiner.name,
            'slot_date': s.slot_date.isoformat(),
            'start_time': s.start_time.strftime('%H:%M'),
            'end_time': s.end_time.strftime('%H:%M'),
            'max_capacity': s.max_capacity,
            'available_seats': s.available_seats,
            'status': s.status,
            'venue': s.venue
        } for s in slots]), 200

    if request.method == 'POST':
        data = request.get_json() or {}
        try:
            slot = ExaminationSlot(
                examination_id=data['examination_id'],
                examiner_id=data['examiner_id'],
                slot_date=datetime.strptime(data['slot_date'], '%Y-%m-%d').date(),
                start_time=datetime.strptime(data['start_time'], '%H:%M').time(),
                end_time=datetime.strptime(data['end_time'], '%H:%M').time(),
                max_capacity=data.get('max_capacity', 1),
                available_seats=data.get('max_capacity', 1),
                status='Available',
                venue=data.get('venue', 'Online Meeting Link')
            )
            db.session.add(slot)
            db.session.commit()
            return jsonify({'message': 'Slot created', 'id': slot.id}), 201
        except Exception as err:
            return jsonify({'error': str(err)}), 400

@api_bp.route('/slots/<int:id>', methods=['GET'])
def api_slot_detail(id):
    slot = ExaminationSlot.query.get_or_404(id)
    return jsonify({
        'id': slot.id,
        'examination_id': slot.examination_id,
        'examination_name': slot.examination.name,
        'examiner_name': slot.examiner.name,
        'slot_date': slot.slot_date.isoformat(),
        'start_time': slot.start_time.strftime('%H:%M'),
        'end_time': slot.end_time.strftime('%H:%M'),
        'max_capacity': slot.max_capacity,
        'available_seats': slot.available_seats,
        'status': slot.status,
        'venue': slot.venue
    }), 200

# --- BOOKINGS API ---
@api_bp.route('/bookings', methods=['GET', 'POST'])
def api_bookings():
    if request.method == 'GET':
        student_id = request.args.get('student_id', type=int)
        exam_id = request.args.get('exam_id', type=int)
        status = request.args.get('status')

        query = Booking.query
        if student_id:
            query = query.filter_by(student_id=student_id)
        if exam_id:
            query = query.filter_by(examination_id=exam_id)
        if status:
            query = query.filter_by(status=status)

        bookings = query.all()
        return jsonify([{
            'id': b.id,
            'student_id': b.student_id,
            'student_name': b.student.name,
            'student_roll': b.student.roll_number,
            'examination_id': b.examination_id,
            'examination_name': b.examination.name,
            'slot_id': b.slot_id,
            'slot_date': b.slot.slot_date.isoformat(),
            'slot_time': f"{b.slot.start_time.strftime('%H:%M')} - {b.slot.end_time.strftime('%H:%M')}",
            'examiner_name': b.slot.examiner.name,
            'booking_date': b.booking_date.isoformat(),
            'status': b.status
        } for b in bookings]), 200

    if request.method == 'POST':
        data = request.get_json() or {}
        student_id = data.get('student_id')
        slot_id = data.get('slot_id')

        slot = ExaminationSlot.query.get(slot_id)
        student = User.query.filter_by(id=student_id, role='student').first()

        if not slot or not student:
            return jsonify({'error': 'Invalid slot_id or student_id'}), 400

        # Prevent duplicate booking
        existing = Booking.query.filter_by(
            student_id=student.id,
            examination_id=slot.examination_id,
            status='Booked'
        ).first()
        if existing:
            return jsonify({'error': 'Student already booked a slot for this examination'}), 409

        if slot.available_seats <= 0:
            return jsonify({'error': 'Slot capacity reached. Slot is full.'}), 400

        slot.book_seat()
        booking = Booking(
            student_id=student.id,
            slot_id=slot.id,
            examination_id=slot.examination_id,
            status='Booked',
            notes=data.get('notes', 'Booked via REST API')
        )
        db.session.add(booking)
        db.session.commit()
        return jsonify({'message': 'Booking confirmed', 'id': booking.id}), 201

@api_bp.route('/bookings/<int:id>', methods=['GET', 'DELETE'])
def api_booking_detail(id):
    booking = Booking.query.get_or_404(id)
    if request.method == 'GET':
        return jsonify({
            'id': booking.id,
            'student': {'id': booking.student.id, 'name': booking.student.name, 'roll': booking.student.roll_number},
            'examination': {'id': booking.examination.id, 'name': booking.examination.name},
            'slot': {
                'id': booking.slot.id,
                'date': booking.slot.slot_date.isoformat(),
                'time': f"{booking.slot.start_time.strftime('%H:%M')} - {booking.slot.end_time.strftime('%H:%M')}",
                'examiner': booking.slot.examiner.name
            },
            'booking_date': booking.booking_date.isoformat(),
            'status': booking.status
        }), 200

    if request.method == 'DELETE':
        if booking.status == 'Booked':
            booking.slot.release_seat()
            booking.status = 'Cancelled'
            db.session.commit()
            return jsonify({'message': 'Booking cancelled successfully'}), 200
        return jsonify({'error': 'Booking is not in active booked state'}), 400

# --- EXAMINERS & STUDENTS API ---
@api_bp.route('/examiners', methods=['GET'])
def api_examiners():
    examiners = User.query.filter_by(role='examiner', status='approved').all()
    return jsonify([{
        'id': ex.id,
        'name': ex.name,
        'email': ex.email,
        'department': ex.department,
        'phone': ex.phone
    } for ex in examiners]), 200

@api_bp.route('/students', methods=['GET'])
def api_students():
    students = User.query.filter_by(role='student').all()
    return jsonify([{
        'id': st.id,
        'name': st.name,
        'email': st.email,
        'roll_number': st.roll_number,
        'department': st.department,
        'phone': st.phone
    } for st in students]), 200

# --- OVERALL STATS API ---
@api_bp.route('/stats', methods=['GET'])
def api_stats():
    return jsonify({
        'courses_count': Course.query.count(),
        'examinations_count': Examination.query.count(),
        'examiners_count': User.query.filter_by(role='examiner').count(),
        'students_count': User.query.filter_by(role='student').count(),
        'slots_count': ExaminationSlot.query.count(),
        'bookings_count': Booking.query.count(),
        'evaluations_count': Evaluation.query.count()
    }), 200
