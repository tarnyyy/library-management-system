from flask import Blueprint, render_template, request, redirect, url_for, flash, session, current_app

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    """User login."""
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        if not username or not password:
            flash('Please enter both username and password.', 'error')
            return render_template('auth/login.html')
        
        user, error = current_app.auth_service.authenticate(username, password)
        
        if user:
            session['user_id'] = user['id']
            session['user_type'] = user['user_type']
            session['username'] = user['username']
            session['first_name'] = user['first_name']
            session['last_name'] = user['last_name']
            flash(f'Welcome back, {user["first_name"]}!', 'success')
            
            # Redirect based on user type
            if user['user_type'] == 'admin':
                return redirect(url_for('admin.dashboard'))
            elif user['user_type'] == 'librarian':
                return redirect(url_for('admin.dashboard'))
            else:
                return redirect(url_for('index'))
        else:
            flash(error or 'Invalid username or password.', 'error')
    
    return render_template('auth/login.html')

@auth_bp.route('/logout')
def logout():
    """User logout."""
    username = session.get('username', 'User')
    session.clear()
    flash(f'Goodbye, {username}!', 'info')
    return redirect(url_for('auth.login'))

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    """User registration."""
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        first_name = request.form.get('first_name')
        last_name = request.form.get('last_name')
        phone = request.form.get('phone')
        address = request.form.get('address')
        
        # Validation
        if not all([username, email, password, first_name, last_name]):
            flash('Please fill in all required fields.', 'error')
            return render_template('auth/register.html')
        
        if password != confirm_password:
            flash('Passwords do not match.', 'error')
            return render_template('auth/register.html')
        
        # Validate password
        is_valid, message = current_app.auth_service.validate_password(password)
        if not is_valid:
            flash(message, 'error')
            return render_template('auth/register.html')
        
        # Register user
        user, error = current_app.auth_service.register_user(
            username=username,
            email=email,
            password=password,
            first_name=first_name,
            last_name=last_name,
            phone=phone,
            address=address
        )
        
        if user:
            flash('Registration successful! Please log in.', 'success')
            return redirect(url_for('auth.login'))
        else:
            flash(error or 'Failed to register user.', 'error')
    
    return render_template('auth/register.html')

@auth_bp.route('/change-password', methods=['GET', 'POST'])
def change_password():
    """Change user password."""
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
    
    if request.method == 'POST':
        current_password = request.form.get('current_password')
        new_password = request.form.get('new_password')
        confirm_password = request.form.get('confirm_password')
        
        if not all([current_password, new_password, confirm_password]):
            flash('Please fill in all fields.', 'error')
            return render_template('auth/change_password.html')
        
        if new_password != confirm_password:
            flash('New passwords do not match.', 'error')
            return render_template('auth/change_password.html')
        
        # Validate new password
        is_valid, message = current_app.auth_service.validate_password(new_password)
        if not is_valid:
            flash(message, 'error')
            return render_template('auth/change_password.html')
        
        # Change password
        success, message = current_app.auth_service.change_password(
            session['user_id'], current_password, new_password
        )
        
        if success:
            flash(message, 'success')
            return redirect(url_for('users.profile'))
        else:
            flash(message, 'error')
    
    return render_template('auth/change_password.html')
