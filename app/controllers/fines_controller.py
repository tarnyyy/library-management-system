from flask import Blueprint, render_template, request, redirect, url_for, flash, session, current_app
from functools import wraps

fines_bp = Blueprint('fines', __name__)

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated_function

@fines_bp.route('/')
@login_required
def index():
    """Display user's fines."""
    try:
        user_id = session['user_id']
        db = current_app.auth_service.db
        
        # Get user's fines
        fines = db.execute_query('''
            SELECT f.*, l.loan_date, l.due_date, l.return_date, b.title, b.isbn
            FROM fines f
            LEFT JOIN loans l ON f.loan_id = l.id
            LEFT JOIN books b ON l.book_id = b.id
            WHERE f.user_id = ?
            ORDER BY f.date_issued DESC
        ''', (user_id,))
        
        # Calculate totals
        total_unpaid = sum(fine['amount'] for fine in fines if fine['status'] == 'unpaid')
        total_paid = sum(fine['amount'] for fine in fines if fine['status'] == 'paid')
        
        return render_template('fines/index.html', 
                             fines=fines,
                             total_unpaid=total_unpaid,
                             total_paid=total_paid)
                             
    except Exception as e:
        flash(f'Error loading fines: {str(e)}', 'error')
        return redirect(url_for('index'))

@fines_bp.route('/pay/<int:fine_id>', methods=['POST'])
@login_required
def pay_fine(fine_id):
    """Process fine payment (placeholder for actual payment integration)."""
    try:
        user_id = session['user_id']
        db = current_app.auth_service.db
        
        # Verify fine belongs to current user
        fine = db.execute_single('''
            SELECT * FROM fines WHERE id = ? AND user_id = ?
        ''', (fine_id, user_id))
        
        if not fine:
            flash('Fine not found.', 'error')
            return redirect(url_for('fines.index'))
        
        if fine['status'] == 'paid':
            flash('Fine already paid.', 'info')
            return redirect(url_for('fines.index'))
        
        # Mark as paid (in a real system, this would integrate with payment processor)
        db.execute_query('''
            UPDATE fines SET status = 'paid', date_paid = datetime('now')
            WHERE id = ?
        ''', (fine_id,))
        
        flash(f'Fine of ${fine["amount"]:.2f} has been marked as paid.', 'success')
        return redirect(url_for('fines.index'))
        
    except Exception as e:
        flash(f'Error processing payment: {str(e)}', 'error')
        return redirect(url_for('fines.index'))
