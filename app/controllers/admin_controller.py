from flask import Blueprint, render_template, request, redirect, url_for, flash, session, current_app, jsonify

admin_bp = Blueprint('admin', __name__)

@admin_bp.before_request
def require_admin():
    """Require admin or librarian access."""
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
    
    if session.get('user_type') not in ['admin', 'librarian']:
        flash('Access denied. Admin privileges required.', 'error')
        return redirect(url_for('index'))

@admin_bp.route('/dashboard')
def dashboard():
    """Admin dashboard."""
    # Get pagination parameters with error handling
    try:
        page = int(request.args.get('page', 1))
        if page < 1:
            page = 1
    except (ValueError, TypeError):
        page = 1
    
    per_page = 10  # Show 10 loans per page
    offset = (page - 1) * per_page
    
    # Get overview statistics
    stats = {}
    
    # Get database service
    from models.database import Database
    db = Database()
    
    try:
        # Total books
        total_books = db.execute_single('SELECT COUNT(*) as count FROM books WHERE is_active = 1')
        stats['total_books'] = total_books['count'] if total_books else 0
        
        # Total users
        total_users = db.execute_single('SELECT COUNT(*) as count FROM users WHERE is_active = 1')
        stats['total_users'] = total_users['count'] if total_users else 0
        
        # Active loans
        active_loans = db.execute_single('SELECT COUNT(*) as count FROM loans WHERE status = "active"')
        stats['active_loans'] = active_loans['count'] if active_loans else 0
        
        # Overdue loans
        overdue_loans = db.execute_single('SELECT COUNT(*) as count FROM loans WHERE status = "overdue"')
        stats['overdue_loans'] = overdue_loans['count'] if overdue_loans else 0
        
        # Get total count of loans for pagination
        total_loans_result = db.execute_single('SELECT COUNT(*) as count FROM loans')
        total_loans = total_loans_result['count'] if total_loans_result else 0
        
        # Recent loans with pagination
        recent_loans = db.execute_query('''
            SELECT l.*, b.title, u.first_name, u.last_name
            FROM loans l
            JOIN books b ON l.book_id = b.id
            JOIN users u ON l.user_id = u.id
            ORDER BY l.loan_date DESC
            LIMIT ? OFFSET ?
        ''', (per_page, offset))
        
        if not recent_loans:
            recent_loans = []
            
    except Exception as e:
        flash(f'Error loading dashboard data: {str(e)}', 'error')
        stats = {'total_books': 0, 'total_users': 0, 'active_loans': 0, 'overdue_loans': 0}
        recent_loans = []
        total_loans = 0
    
    # Calculate pagination info
    total_pages = max(1, (total_loans + per_page - 1) // per_page) if total_loans > 0 else 1
    
    # Ensure page doesn't exceed total pages
    if page > total_pages:
        page = total_pages
    
    has_prev = page > 1
    has_next = page < total_pages and total_loans > 0
    prev_page = page - 1 if has_prev else None
    next_page = page + 1 if has_next else None
    
    pagination = {
        'page': page,
        'per_page': per_page,
        'total': total_loans,
        'total_pages': total_pages,
        'has_prev': has_prev,
        'has_next': has_next,
        'prev_page': prev_page,
        'next_page': next_page
    }
    
    return render_template('admin/dashboard.html', 
                         stats=stats, 
                         recent_loans=recent_loans, 
                         pagination=pagination)

@admin_bp.route('/manage-users')
def manage_users():
    """User management page."""
    # Get search and filter parameters
    search = request.args.get('search', '')
    user_type = request.args.get('user_type', '')
    status = request.args.get('status', 'active')  # active, blocked, on_hold, all
    page = int(request.args.get('page', 1))
    per_page = 20
    offset = (page - 1) * per_page
    
    try:
        if search:
            users, error = current_app.user_service.search_users(search, user_type if user_type != 'all' else None)
        else:
            users, error = current_app.user_service.get_all_users(user_type if user_type != 'all' else None, per_page, offset)
        
        if error:
            flash(error, 'error')
            users = []
        
        # Filter by status if specified
        if status != 'all':
            if status == 'active':
                users = [u for u in users if u.get('is_active', 1) == 1 and not u.get('is_blocked', 0) and not u.get('is_on_hold', 0)]
            elif status == 'blocked':
                users = [u for u in users if u.get('is_blocked', 0) == 1]
            elif status == 'on_hold':
                users = [u for u in users if u.get('is_on_hold', 0) == 1]
        
        # Add active loans count for each user
        if users:
            from models.database import Database
            db = Database()
            for user in users:
                try:
                    active_loans = db.execute_single('''
                        SELECT COUNT(*) as count FROM loans 
                        WHERE user_id = ? AND status IN ('active', 'overdue')
                    ''', (user['id'],))
                    count = active_loans['count'] if active_loans else 0
                    user['active_loans_count'] = count
                except Exception as e:
                    user['active_loans_count'] = 0
        
        # Get total user counts for statistics
        total_users_result = current_app.user_service.get_all_users()
        all_users = total_users_result[0] if total_users_result[0] else []
        
        stats = {
            'total_users': len([u for u in all_users if u.get('is_active', 1) == 1]),
            'blocked_users': len([u for u in all_users if u.get('is_blocked', 0) == 1]),
            'on_hold_users': len([u for u in all_users if u.get('is_on_hold', 0) == 1]),
        }
        
        return render_template('admin/manage_users.html', 
                             users=users, 
                             stats=stats,
                             search=search,
                             user_type=user_type,
                             status=status,
                             page=page)
    
    except Exception as e:
        flash(f'Error loading users: {str(e)}', 'error')
        return render_template('admin/manage_users.html', users=[], stats={'total_users': 0, 'blocked_users': 0, 'on_hold_users': 0})

@admin_bp.route('/user-details/<int:user_id>')
def user_details(user_id):
    """View detailed information about a user."""
    try:
        # Get user profile
        profile, error = current_app.user_service.get_user_profile(user_id)
        if error or not profile:
            flash(error or 'User not found', 'error')
            return redirect(url_for('admin.manage_users'))
        
        # Get user activity log
        activities, act_error = current_app.user_service.get_user_activity_log(user_id, limit=50)
        if act_error:
            flash(f'Could not load activity log: {act_error}', 'warning')
            activities = []
        
        # Get user statistics report
        stats_report, stats_error = current_app.user_service.get_user_statistics_report(user_id)
        if stats_error:
            flash(f'Could not load statistics: {stats_error}', 'warning')
            stats_report = {}
        
        return render_template('admin/user_details.html', 
                             profile=profile, 
                             activities=activities,
                             stats_report=stats_report)
    
    except Exception as e:
        flash(f'Error loading user details: {str(e)}', 'error')
        return redirect(url_for('admin.manage_users'))

@admin_bp.route('/edit-user/<int:user_id>', methods=['GET', 'POST'])
def edit_user(user_id):
    """Edit user account details."""
    if request.method == 'POST':
        try:
            # Get form data
            first_name = request.form.get('first_name')
            last_name = request.form.get('last_name')
            email = request.form.get('email')
            phone = request.form.get('phone')
            address = request.form.get('address')
            user_type = request.form.get('user_type')
            
            # Basic validation
            if not all([first_name, last_name, email]):
                flash('First name, last name, and email are required.', 'error')
                return redirect(url_for('admin.edit_user', user_id=user_id))
            
            # Update user profile
            success, message = current_app.user_service.update_user_profile(
                user_id, first_name, last_name, email, phone, address
            )
            
            if success:
                # Update user type if changed
                if user_type:
                    from models.database import Database
                    db = Database()
                    db.execute_query('UPDATE users SET user_type = ? WHERE id = ?', (user_type, user_id))
                
                flash('User updated successfully!', 'success')
                return redirect(url_for('admin.user_details', user_id=user_id))
            else:
                flash(message or 'Failed to update user.', 'error')
        
        except Exception as e:
            flash(f'Error updating user: {str(e)}', 'error')
    
    # Get current user data for the form
    try:
        profile, error = current_app.user_service.get_user_profile(user_id)
        if error or not profile:
            flash(error or 'User not found', 'error')
            return redirect(url_for('admin.manage_users'))
        
        return render_template('admin/edit_user.html', profile=profile)
    
    except Exception as e:
        flash(f'Error loading user data: {str(e)}', 'error')
        return redirect(url_for('admin.manage_users'))

@admin_bp.route('/block-user/<int:user_id>', methods=['POST'])
def block_user(user_id):
    """Block a user account."""
    try:
        reason = request.form.get('reason', '').strip()
        admin_user_id = session['user_id']
        
        # Block the user
        success, message = current_app.user_service.block_user(user_id, admin_user_id, reason)
        
        if success:
            flash(message, 'success')
        else:
            flash(message, 'error')
    
    except Exception as e:
        flash(f'Error blocking user: {str(e)}', 'error')
    
    # Check if we came from blocked users page
    referrer = request.headers.get('Referer', '')
    if 'blocked-users' in referrer:
        return redirect(url_for('admin.blocked_users'))
    
    return redirect(url_for('admin.manage_users'))

@admin_bp.route('/unblock-user/<int:user_id>', methods=['POST'])
def unblock_user(user_id):
    """Unblock a user account."""
    try:
        admin_user_id = session['user_id']
        
        # Unblock the user
        success, message = current_app.user_service.unblock_user(user_id, admin_user_id)
        
        if success:
            flash(message, 'success')
        else:
            flash(message, 'error')
    
    except Exception as e:
        flash(f'Error unblocking user: {str(e)}', 'error')
    
    # Check if we came from blocked users page
    referrer = request.headers.get('Referer', '')
    if 'blocked-users' in referrer:
        return redirect(url_for('admin.blocked_users'))
    
    return redirect(url_for('admin.manage_users'))

@admin_bp.route('/hold-user/<int:user_id>', methods=['POST'])
def hold_user(user_id):
    """Put a user account on hold."""
    try:
        reason = request.form.get('reason', '').strip()
        admin_user_id = session['user_id']
        
        # Hold the user account
        success, message = current_app.user_service.hold_user_account(user_id, admin_user_id, reason)
        
        if success:
            flash(message, 'success')
        else:
            flash(message, 'error')
    
    except Exception as e:
        flash(f'Error putting user on hold: {str(e)}', 'error')
    
    return redirect(url_for('admin.manage_users'))

@admin_bp.route('/remove-hold/<int:user_id>', methods=['POST'])
def remove_hold(user_id):
    """Remove hold from a user account."""
    try:
        admin_user_id = session['user_id']
        
        # Remove hold from user account
        success, message = current_app.user_service.remove_hold(user_id, admin_user_id)
        
        if success:
            flash(message, 'success')
        else:
            flash(message, 'error')
    
    except Exception as e:
        flash(f'Error removing hold: {str(e)}', 'error')
    
    # Check if we came from blocked users page
    referrer = request.headers.get('Referer', '')
    if 'blocked-users' in referrer:
        return redirect(url_for('admin.blocked_users'))
    
    return redirect(url_for('admin.manage_users'))

@admin_bp.route('/delete-user/<int:user_id>', methods=['POST'])
def delete_user(user_id):
    """Delete a user account (soft delete)."""
    try:
        admin_user_id = session['user_id']
        force = request.form.get('force') == 'true'
        
        # Delete the user
        success, message = current_app.user_service.delete_user(user_id, admin_user_id, force)
        
        if success:
            flash(message, 'success')
            return redirect(url_for('admin.manage_users'))
        else:
            flash(message, 'error')
    
    except Exception as e:
        flash(f'Error deleting user: {str(e)}', 'error')
    
    return redirect(url_for('admin.user_details', user_id=user_id))

@admin_bp.route('/blocked-users')
def blocked_users():
    """View and manage blocked and held users."""
    try:
        # Get all blocked users
        blocked_users_data, blocked_error = current_app.user_service.get_all_users()
        if blocked_error:
            flash(blocked_error, 'error')
            blocked_users_data = []
        
        blocked_users = [user for user in blocked_users_data if user.get('is_blocked', 0) == 1]
        
        # Get all users on hold
        held_users_data, held_error = current_app.user_service.get_all_users()
        if held_error:
            flash(held_error, 'error')
            held_users_data = []
        
        held_users = [user for user in held_users_data if user.get('is_on_hold', 0) == 1]
        
        # Add active loans count for each user
        from models.database import Database
        db = Database()
        
        for user in blocked_users + held_users:
            try:
                active_loans = db.execute_single('''
                    SELECT COUNT(*) as count FROM loans 
                    WHERE user_id = ? AND status IN ('active', 'overdue')
                ''', (user['id'],))
                user['active_loans_count'] = active_loans['count'] if active_loans else 0
            except Exception as e:
                user['active_loans_count'] = 0
        
        # Statistics
        stats = {
            'total_blocked': len(blocked_users),
            'total_held': len(held_users),
            'total_restricted': len(blocked_users) + len(held_users)
        }
        
        return render_template('admin/blocked_users.html',
                             blocked_users=blocked_users,
                             held_users=held_users,
                             stats=stats)
    
    except Exception as e:
        flash(f'Error loading restricted users: {str(e)}', 'error')
        return render_template('admin/blocked_users.html',
                             blocked_users=[],
                             held_users=[],
                             stats={'total_blocked': 0, 'total_held': 0, 'total_restricted': 0})
