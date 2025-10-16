from flask import Blueprint, render_template, request, redirect, url_for, flash, session, current_app

user_bp = Blueprint('users', __name__)

@user_bp.route('/profile')
def profile():
    """User profile page."""
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
    
    profile_data, error = current_app.user_service.get_user_profile(session['user_id'])
    
    if error:
        flash(error or 'Failed to load profile.', 'error')
        return redirect(url_for('index'))
    
    return render_template('users/profile.html', profile=profile_data)

@user_bp.route('/dashboard')
def dashboard():
    """User dashboard."""
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
    
    dashboard_data, error = current_app.user_service.get_user_dashboard_data(session['user_id'])
    
    if error:
        flash(error or 'Failed to load dashboard.', 'error')
        dashboard_data = {}
    
    return render_template('users/dashboard.html', dashboard=dashboard_data)

@user_bp.route('/edit-profile', methods=['GET', 'POST'])
def edit_profile():
    """Edit user profile."""
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
    
    user_id = session['user_id']
    
    if request.method == 'POST':
        # Get form data
        first_name = request.form.get('first_name')
        last_name = request.form.get('last_name')
        email = request.form.get('email')
        phone = request.form.get('phone')
        address = request.form.get('address')
        
        # Basic validation
        if not all([first_name, last_name, email]):
            flash('First name, last name, and email are required.', 'error')
            return redirect(url_for('users.edit_profile'))
        
        # Update user profile
        success, message = current_app.user_service.update_user_profile(
            user_id, first_name, last_name, email, phone, address
        )
        
        if success:
            flash('Profile updated successfully!', 'success')
            # Update session data if needed
            session['first_name'] = first_name
            session['last_name'] = last_name
            return redirect(url_for('users.profile'))
        else:
            flash(message or 'Failed to update profile.', 'error')
    
    # Get current user data for the form
    profile_data, error = current_app.user_service.get_user_profile(user_id)
    
    if error:
        flash(error or 'Failed to load profile.', 'error')
        return redirect(url_for('users.profile'))
    
    return render_template('users/edit_profile.html', profile=profile_data)
