from flask import Blueprint, render_template, request, redirect, url_for, flash, session, current_app

loan_bp = Blueprint('loans', __name__)

@loan_bp.route('/')
def index():
    """List user's loans."""
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
    
    user_id = session['user_id']
    status = request.args.get('status', 'active')
    
    loans = current_app.loan_service.get_user_loans(user_id, status)
    
    # Get overdue data for the template
    overdue_data = current_app.overdue_service.get_overdue_notification_data(user_id)
    
    return render_template('loans/index.html', 
                         loans=loans, 
                         status=status,
                         overdue_data=overdue_data,
                         overdue_service=current_app.overdue_service)

@loan_bp.route('/renew/<int:loan_id>', methods=['POST'])
def renew(loan_id):
    """Renew a loan with user-selected duration."""
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
    
    user_id = session['user_id']
    user_type = session.get('user_type', 'patron')
    
    # Get renewal days from form
    renewal_days = request.form.get('renewal_days')
    
    if not renewal_days:
        flash('Please select a renewal duration.', 'error')
        return redirect(url_for('loans.index'))
    
    try:
        renewal_days = int(renewal_days)
    except ValueError:
        flash('Invalid renewal duration.', 'error')
        return redirect(url_for('loans.index'))
    
    # Validate renewal duration based on user type
    if user_type not in ['admin', 'librarian']:
        # Basic users limited to 1-7 days
        if renewal_days < 1 or renewal_days > 7:
            flash('Basic users can only renew for 1-7 days.', 'error')
            return redirect(url_for('loans.index'))
    else:
        # Admin/librarian can have flexible periods but reasonable limits
        if renewal_days < 1 or renewal_days > 365:
            flash('Renewal duration must be between 1-365 days.', 'error')
            return redirect(url_for('loans.index'))
    
    # Renew the loan with specified duration
    loan, error = current_app.loan_service.renew_loan(loan_id, user_id, renewal_days)
    
    if loan:
        flash(f'Loan renewed successfully for {renewal_days} days!', 'success')
    else:
        flash(error or 'Failed to renew loan.', 'error')
    
    return redirect(url_for('loans.index'))

@loan_bp.route('/return/<int:loan_id>', methods=['POST'])
def return_book(loan_id):
    """Return a borrowed book."""
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
    
    user_id = session['user_id']
    librarian_id = session.get('user_id') if session.get('user_type') in ['librarian', 'admin'] else None
    
    # Get the loan to verify ownership
    loan = current_app.loan_service.get_loan_by_id(loan_id)
    if not loan:
        flash('Loan not found.', 'error')
        return redirect(url_for('loans.index'))
    
    # Check if user owns this loan (unless they are admin/librarian)
    if session.get('user_type') not in ['admin', 'librarian'] and loan['user_id'] != user_id:
        flash('You can only return your own books.', 'error')
        return redirect(url_for('loans.index'))
    
    returned_loan, error = current_app.loan_service.return_book(loan_id, librarian_id)
    
    if returned_loan:
        flash('Book returned successfully!', 'success')
    else:
        flash(error or 'Failed to return book.', 'error')
    
    return redirect(url_for('loans.index'))
