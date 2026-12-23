from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from models import db, User

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/')
def index():
    if current_user.is_authenticated:
        if current_user.role == 'admin':
            return redirect(url_for('admin.dashboard'))
        elif current_user.role == 'examiner':
            return redirect(url_for('examiner.dashboard'))
        elif current_user.role == 'student':
            return redirect(url_for('student.dashboard'))
    return redirect(url_for('auth.login'))

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('auth.index'))

    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        remember = True if request.form.get('remember') else False

        user = User.query.filter_by(email=email).first()

        if not user or not user.check_password(password):
            flash('Invalid email address or password. Please try again.', 'danger')
            return render_template('auth/login.html')

        # Check examiner approval status
        if user.role == 'examiner':
            if user.status == 'pending':
                flash('Your account is currently PENDING approval by an Administrator. Please wait for approval before logging in.', 'warning')
                return render_template('auth/login.html')
            elif user.status in ['rejected', 'deactivated']:
                flash('Your examiner account has been deactivated or rejected by the Administrator.', 'danger')
                return render_template('auth/login.html')

        login_user(user, remember=remember)
        flash(f'Welcome back, {user.name}!', 'success')

        # Redirect according to role
        if user.role == 'admin':
            return redirect(url_for('admin.dashboard'))
        elif user.role == 'examiner':
            return redirect(url_for('examiner.dashboard'))
        elif user.role == 'student':
            return redirect(url_for('student.dashboard'))

    return render_template('auth/login.html')

@auth_bp.route('/register/examiner', methods=['GET', 'POST'])
def register_examiner():
    if current_user.is_authenticated:
        return redirect(url_for('auth.index'))

    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip().lower()
        phone = request.form.get('phone', '').strip()
        department = request.form.get('department', '').strip()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')

        if not name or not email or not password or not department:
            flash('Please fill in all required fields.', 'danger')
            return render_template('auth/register_examiner.html')

        if password != confirm_password:
            flash('Passwords do not match.', 'danger')
            return render_template('auth/register_examiner.html')

        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            flash('An account with this email already exists.', 'danger')
            return render_template('auth/register_examiner.html')

        new_examiner = User(
            name=name,
            email=email,
            phone=phone,
            department=department,
            role='examiner',
            status='pending'  # Admin must approve!
        )
        new_examiner.set_password(password)
        db.session.add(new_examiner)
        db.session.commit()

        flash('Registration submitted successfully! Your account is pending Admin approval. You can log in once approved.', 'info')
        return redirect(url_for('auth.login'))

    return render_template('auth/register_examiner.html')

@auth_bp.route('/register/student', methods=['GET', 'POST'])
def register_student():
    if current_user.is_authenticated:
        return redirect(url_for('auth.index'))

    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip().lower()
        phone = request.form.get('phone', '').strip()
        roll_number = request.form.get('roll_number', '').strip()
        department = request.form.get('department', '').strip()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')

        if not name or not email or not password or not roll_number:
            flash('Please fill in all required fields.', 'danger')
            return render_template('auth/register_student.html')

        if password != confirm_password:
            flash('Passwords do not match.', 'danger')
            return render_template('auth/register_student.html')

        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            flash('An account with this email already exists.', 'danger')
            return render_template('auth/register_student.html')

        new_student = User(
            name=name,
            email=email,
            phone=phone,
            roll_number=roll_number,
            department=department,
            role='student',
            status='active'
        )
        new_student.set_password(password)
        db.session.add(new_student)
        db.session.commit()

        flash('Student registration successful! You can now log in.', 'success')
        return redirect(url_for('auth.login'))

    return render_template('auth/register_student.html')

@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been safely logged out.', 'info')
    return redirect(url_for('auth.login'))
