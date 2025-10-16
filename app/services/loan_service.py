from datetime import datetime, timedelta
from models.book import Book
from models.user import User

class LoanService:
    """Service for managing book loans, returns, and renewals."""
    
    def __init__(self, db):
        self.db = db
        self.book_model = Book(db)
        self.user_model = User(db)
    
    def borrow_book(self, user_id, book_id, librarian_id=None, loan_days=None):
        """Process book borrowing."""
        try:
            # Validate user
            user = self.user_model.get_by_id(user_id)
            if not user:
                return None, "User not found."
            
            if not user['is_active']:
                return None, "User account is inactive."
            
            # Check membership expiry for patrons
            if user['user_type'] == 'patron' and self.user_model.get_membership_expiry(user_id):
                return None, "Membership has expired. Please renew to borrow books."
            
            # Check user borrowing limit (skip for admin users)
            if user['user_type'] not in ['admin', 'librarian']:
                active_loans = self.get_user_active_loans_count(user_id)
                max_books = self.get_max_books_per_user()
                
                if active_loans >= max_books:
                    return None, f"Borrowing limit reached. Maximum {max_books} books allowed."
            
            # Check for unpaid fines (skip for admin users)
            if user['user_type'] not in ['admin', 'librarian']:
                unpaid_fines = self.get_user_unpaid_fines(user_id)
                if unpaid_fines > 0:
                    return None, f"Please pay outstanding fines (${unpaid_fines:.2f}) before borrowing."
            
            # Validate book
            book = self.book_model.get_by_id(book_id)
            if not book:
                return None, "Book not found."
            
            if not book['is_active']:
                return None, "Book is not available for borrowing."
            
            if book['available_copies'] <= 0:
                return None, "No copies available for borrowing."
            
            # Check for existing active loan
            existing_loan = self.db.execute_single('''
                SELECT id FROM loans 
                WHERE user_id = ? AND book_id = ? AND status = 'active'
            ''', (user_id, book_id))
            
            if existing_loan:
                return None, "You already have this book borrowed."
            
            # Determine loan duration based on user type and user selection
            if loan_days is None:
                if user['user_type'] in ['admin', 'librarian']:
                    # Admin and librarians get flexible loan periods (30 days default)
                    loan_days = 30
                else:
                    # Basic users (patrons) get the system default (7 days) if not specified
                    loan_days = self.get_loan_days()
            else:
                # User-specified loan duration (validate for basic users)
                if user['user_type'] not in ['admin', 'librarian']:
                    # Enforce 1-7 day limit for basic users
                    if loan_days < 1 or loan_days > 7:
                        return None, "Loan duration must be between 1-7 days for basic users."
                # Admin/librarian can specify any duration
            
            # Calculate due date
            loan_date = datetime.now()
            due_date = loan_date + timedelta(days=loan_days)
            
            # Create loan record
            query = '''
                INSERT INTO loans (user_id, book_id, loan_date, due_date, librarian_id)
                VALUES (?, ?, ?, ?, ?)
            '''
            
            # Use direct connection to get the lastrowid properly
            import sqlite3
            conn = sqlite3.connect(self.db.db_path)
            cursor = conn.cursor()
            try:
                cursor.execute(query, (user_id, book_id, loan_date, due_date, librarian_id))
                loan_id = cursor.lastrowid
                conn.commit()
            finally:
                conn.close()
            
            # Update book availability
            self.book_model.checkout(book_id)
            
            # Get the created loan
            loan = self.get_loan_by_id(loan_id)
            return loan, None
            
        except Exception as e:
            return None, f"Failed to borrow book: {str(e)}"
    
    def return_book(self, loan_id, librarian_id=None, notes=None):
        """Process book return."""
        try:
            # Get loan details
            loan = self.get_loan_by_id(loan_id)
            if not loan:
                return None, "Loan not found."
            
            if loan['status'] != 'active':
                return None, "Book has already been returned."
            
            return_date = datetime.now()
            
            # Calculate fine if overdue
            due_date = datetime.fromisoformat(loan['due_date'])
            fine_amount = 0.0
            
            if return_date > due_date:
                days_overdue = (return_date - due_date).days
                fine_per_day = self.get_fine_per_day()
                fine_amount = days_overdue * fine_per_day
            
            # Update loan record
            update_query = '''
                UPDATE loans 
                SET return_date = ?, fine_amount = ?, status = 'returned', notes = ?
                WHERE id = ?
            '''
            
            self.db.execute_query(update_query, (return_date, fine_amount, notes, loan_id))
            
            # Update book availability
            self.book_model.return_book(loan['book_id'])
            
            # Create fine record if applicable
            if fine_amount > 0:
                self.create_fine(loan['user_id'], loan_id, fine_amount, 
                               f"Overdue return - {(return_date - due_date).days} days late")
            
            # Get updated loan
            updated_loan = self.get_loan_by_id(loan_id)
            return updated_loan, None
            
        except Exception as e:
            return None, f"Failed to return book: {str(e)}"
    
    def renew_loan(self, loan_id, user_id=None, renewal_days=None):
        """Renew a book loan with user-specified duration."""
        try:
            # Get loan details
            loan = self.get_loan_by_id(loan_id)
            if not loan:
                return None, "Loan not found."
            
            if loan['status'] != 'active':
                return None, "Cannot renew returned book."
            
            # Verify user ownership if user_id provided
            if user_id and loan['user_id'] != user_id:
                return None, "You can only renew your own loans."
            
            # Get user information to check user type
            user = self.user_model.get_by_id(loan['user_id'])
            
            # Check renewal limit (skip for admin users)
            if user and user['user_type'] not in ['admin', 'librarian']:
                max_renewals = self.get_max_renewals()
                if loan['renewals_count'] >= max_renewals:
                    return None, f"Maximum {max_renewals} renewals allowed."
            
            # Check if book is reserved by someone else
            reservations = self.db.execute_query('''
                SELECT COUNT(*) as count FROM reservations 
                WHERE book_id = ? AND status = 'active' AND user_id != ?
            ''', (loan['book_id'], loan['user_id']))
            
            if reservations and reservations[0]['count'] > 0:
                return None, "Cannot renew. Book is reserved by another user."
            
            # Check for overdue status (skip for admin users)
            if user and user['user_type'] not in ['admin', 'librarian']:
                if datetime.now() > datetime.fromisoformat(loan['due_date']):
                    return None, "Cannot renew overdue book. Please pay fines first."
            
            # Determine renewal duration based on user input and user type
            if renewal_days is None:
                # Default renewal duration based on user type
                if user and user['user_type'] in ['admin', 'librarian']:
                    # Admin and librarians get flexible renewal periods (30 days default)
                    renewal_days = 30
                else:
                    # Basic users get the system default renewal period (7 days)
                    renewal_days = self.get_loan_days()
            else:
                # User-specified renewal duration (validate for basic users)
                if user and user['user_type'] not in ['admin', 'librarian']:
                    # Enforce 1-7 day limit for basic users
                    if renewal_days < 1 or renewal_days > 7:
                        return None, "Renewal duration must be between 1-7 days for basic users."
                else:
                    # Admin/librarian can specify any reasonable duration
                    if renewal_days < 1 or renewal_days > 365:
                        return None, "Renewal duration must be between 1-365 days."
            
            # Calculate new due date from current due date
            current_due = datetime.fromisoformat(loan['due_date'])
            new_due_date = current_due + timedelta(days=renewal_days)
            
            # Update loan
            update_query = '''
                UPDATE loans 
                SET due_date = ?, renewals_count = renewals_count + 1
                WHERE id = ?
            '''
            
            self.db.execute_query(update_query, (new_due_date, loan_id))
            
            # Get updated loan
            updated_loan = self.get_loan_by_id(loan_id)
            return updated_loan, None
            
        except Exception as e:
            return None, f"Failed to renew loan: {str(e)}"
    
    def get_loan_by_id(self, loan_id):
        """Get loan details with related information."""
        query = '''
            SELECT l.*, b.title, b.isbn, u.first_name, u.last_name, u.email
            FROM loans l
            JOIN books b ON l.book_id = b.id
            JOIN users u ON l.user_id = u.id
            WHERE l.id = ?
        '''
        return self.db.execute_single(query, (loan_id,))
    
    def get_user_loans(self, user_id, status=None, limit=None):
        """Get user's loan history."""
        query = '''
            SELECT l.*, b.title, b.isbn, b.cover_image
            FROM loans l
            JOIN books b ON l.book_id = b.id
            WHERE l.user_id = ?
        '''
        params = [user_id]
        
        if status:
            query += ' AND l.status = ?'
            params.append(status)
        
        query += ' ORDER BY l.loan_date DESC'
        
        if limit:
            query += ' LIMIT ?'
            params.append(limit)
        
        return self.db.execute_query(query, params)
    
    def get_user_active_loans_count(self, user_id):
        """Get count of user's active loans."""
        result = self.db.execute_single('''
            SELECT COUNT(*) as count FROM loans 
            WHERE user_id = ? AND status = 'active'
        ''', (user_id,))
        return result['count'] if result else 0
    
    def get_overdue_loans(self):
        """Get all overdue loans."""
        query = '''
            SELECT l.*, b.title, b.isbn, u.first_name, u.last_name, u.email, u.phone
            FROM loans l
            JOIN books b ON l.book_id = b.id
            JOIN users u ON l.user_id = u.id
            WHERE l.status = 'active' AND l.due_date < datetime('now')
            ORDER BY l.due_date
        '''
        
        # Update status for overdue loans
        self.db.execute_query('''
            UPDATE loans SET status = 'overdue' 
            WHERE status = 'active' AND due_date < datetime('now')
        ''')
        
        return self.db.execute_query(query)
    
    def get_loans_due_soon(self, days=3):
        """Get loans due within specified days."""
        query = '''
            SELECT l.*, b.title, b.isbn, u.first_name, u.last_name, u.email
            FROM loans l
            JOIN books b ON l.book_id = b.id
            JOIN users u ON l.user_id = u.id
            WHERE l.status = 'active' 
            AND l.due_date BETWEEN datetime('now') AND datetime('now', '+{} days')
            ORDER BY l.due_date
        '''.format(days)
        
        return self.db.execute_query(query)
    
    def create_fine(self, user_id, loan_id, amount, reason):
        """Create a fine record."""
        query = '''
            INSERT INTO fines (user_id, loan_id, amount, reason)
            VALUES (?, ?, ?, ?)
        '''
        # Use direct connection to get the lastrowid properly
        import sqlite3
        conn = sqlite3.connect(self.db.db_path)
        cursor = conn.cursor()
        try:
            cursor.execute(query, (user_id, loan_id, amount, reason))
            fine_id = cursor.lastrowid
            conn.commit()
            return fine_id
        finally:
            conn.close()
    
    def get_user_unpaid_fines(self, user_id):
        """Get total unpaid fines for user."""
        result = self.db.execute_single('''
            SELECT SUM(amount) as total FROM fines 
            WHERE user_id = ? AND status = 'unpaid'
        ''', (user_id,))
        return result['total'] if result and result['total'] else 0.0
    
    def pay_fine(self, fine_id, amount_paid=None):
        """Process fine payment."""
        try:
            fine = self.db.execute_single('SELECT * FROM fines WHERE id = ?', (fine_id,))
            if not fine:
                return False, "Fine not found."
            
            if fine['status'] == 'paid':
                return False, "Fine already paid."
            
            payment_amount = amount_paid if amount_paid else fine['amount']
            
            self.db.execute_query('''
                UPDATE fines SET status = 'paid', date_paid = datetime('now')
                WHERE id = ?
            ''', (fine_id,))
            
            return True, "Fine paid successfully."
            
        except Exception as e:
            return False, f"Failed to process payment: {str(e)}"
    
    def get_loan_statistics(self, start_date=None, end_date=None):
        """Get loan statistics for reporting."""
        try:
            base_query = "FROM loans l JOIN books b ON l.book_id = b.id"
            where_clause = "WHERE 1=1"
            params = []
            
            if start_date:
                where_clause += " AND l.loan_date >= ?"
                params.append(start_date)
            
            if end_date:
                where_clause += " AND l.loan_date <= ?"
                params.append(end_date)
            
            # Total loans
            total_loans = self.db.execute_single(f'''
                SELECT COUNT(*) as count {base_query} {where_clause}
            ''', params)
            
            # Active loans
            active_loans = self.db.execute_single(f'''
                SELECT COUNT(*) as count {base_query} {where_clause} AND l.status = 'active'
            ''', params)
            
            # Overdue loans
            overdue_loans = self.db.execute_single(f'''
                SELECT COUNT(*) as count {base_query} {where_clause} AND l.status = 'overdue'
            ''', params)
            
            # Total fines
            total_fines = self.db.execute_single(f'''
                SELECT SUM(f.amount) as total FROM fines f 
                JOIN loans l ON f.loan_id = l.id {where_clause.replace('l.loan_date', 'f.date_issued')}
            ''', params)
            
            return {
                'total_loans': total_loans['count'] if total_loans else 0,
                'active_loans': active_loans['count'] if active_loans else 0,
                'overdue_loans': overdue_loans['count'] if overdue_loans else 0,
                'total_fines': total_fines['total'] if total_fines and total_fines['total'] else 0.0
            }, None
            
        except Exception as e:
            return {}, f"Failed to get statistics: {str(e)}"
    
    # Configuration methods
    def get_loan_days(self):
        """Get default loan period in days."""
        setting = self.db.execute_single('''
            SELECT setting_value FROM system_settings WHERE setting_key = 'max_loan_days'
        ''')
        return int(setting['setting_value']) if setting else 7
    
    def get_max_renewals(self):
        """Get maximum renewals allowed."""
        setting = self.db.execute_single('''
            SELECT setting_value FROM system_settings WHERE setting_key = 'max_renewals'
        ''')
        return int(setting['setting_value']) if setting else 2
    
    def get_fine_per_day(self):
        """Get fine amount per day."""
        setting = self.db.execute_single('''
            SELECT setting_value FROM system_settings WHERE setting_key = 'fine_per_day'
        ''')
        return float(setting['setting_value']) if setting else 0.50
    
    def get_max_books_per_user(self):
        """Get maximum books per user."""
        setting = self.db.execute_single('''
            SELECT setting_value FROM system_settings WHERE setting_key = 'max_books_per_user'
        ''')
        return int(setting['setting_value']) if setting else 5
