from datetime import datetime, timedelta
from models.database import Database

class OverdueService:
    """Service for handling overdue loans and automatic fine calculation."""
    
    def __init__(self, db):
        self.db = db
        
    def process_overdue_loans(self):
        """Process all overdue loans and create fines automatically."""
        try:
            # Get all active loans that are past due date but not yet marked overdue
            overdue_loans = self.db.execute_query('''
                SELECT l.*, u.first_name, u.last_name, u.email, u.user_type, b.title
                FROM loans l
                JOIN users u ON l.user_id = u.id
                JOIN books b ON l.book_id = b.id
                WHERE l.status = 'active' 
                AND l.due_date < datetime('now')
                AND l.user_id NOT IN (
                    SELECT user_id FROM users WHERE user_type IN ('admin', 'librarian')
                )
            ''')
            
            processed_count = 0
            total_fines = 0.0
            
            for loan in overdue_loans:
                # Calculate days overdue
                due_date = datetime.fromisoformat(loan['due_date'])
                current_date = datetime.now()
                days_overdue = (current_date - due_date).days
                
                if days_overdue > 0:
                    # Get fine per day from settings
                    fine_per_day = self.get_fine_per_day()
                    fine_amount = days_overdue * fine_per_day
                    
                    # Update loan status to overdue
                    self.db.execute_query('''
                        UPDATE loans SET status = 'overdue', fine_amount = ?
                        WHERE id = ?
                    ''', (fine_amount, loan['id']))
                    
                    # Check if fine record already exists
                    existing_fine = self.db.execute_single('''
                        SELECT id FROM fines 
                        WHERE loan_id = ? AND status = 'unpaid'
                    ''', (loan['id'],))
                    
                    if not existing_fine:
                        # Create fine record
                        self.db.execute_query('''
                            INSERT INTO fines (user_id, loan_id, amount, reason)
                            VALUES (?, ?, ?, ?)
                        ''', (
                            loan['user_id'], 
                            loan['id'], 
                            fine_amount,
                            f"Overdue book: {loan['title']} - {days_overdue} days late"
                        ))
                        
                        processed_count += 1
                        total_fines += fine_amount
                    else:
                        # Update existing fine amount
                        self.db.execute_query('''
                            UPDATE fines SET amount = ?, reason = ?
                            WHERE loan_id = ? AND status = 'unpaid'
                        ''', (
                            fine_amount,
                            f"Overdue book: {loan['title']} - {days_overdue} days late",
                            loan['id']
                        ))
            
            return {
                'processed_count': processed_count,
                'total_fines': total_fines,
                'overdue_loans': len(overdue_loans)
            }
            
        except Exception as e:
            print(f"Error processing overdue loans: {str(e)}")
            return {'error': str(e)}
    
    def get_user_overdue_summary(self, user_id):
        """Get overdue summary for a specific user."""
        try:
            # Get overdue loans
            overdue_loans = self.db.execute_query('''
                SELECT l.*, b.title, b.isbn
                FROM loans l
                JOIN books b ON l.book_id = b.id
                WHERE l.user_id = ? AND l.status = 'overdue'
                ORDER BY l.due_date
            ''', (user_id,))
            
            # Get unpaid fines
            unpaid_fines = self.db.execute_single('''
                SELECT SUM(amount) as total FROM fines 
                WHERE user_id = ? AND status = 'unpaid'
            ''', (user_id,))
            
            total_fine_amount = unpaid_fines['total'] if unpaid_fines and unpaid_fines['total'] else 0.0
            
            return {
                'overdue_loans': overdue_loans,
                'overdue_count': len(overdue_loans),
                'total_fine_amount': total_fine_amount,
                'can_borrow': total_fine_amount == 0
            }
            
        except Exception as e:
            print(f"Error getting user overdue summary: {str(e)}")
            return {
                'overdue_loans': [],
                'overdue_count': 0,
                'total_fine_amount': 0.0,
                'can_borrow': True,
                'error': str(e)
            }
    
    def get_loans_due_soon(self, days=3):
        """Get loans that are due within the specified number of days."""
        try:
            due_soon_loans = self.db.execute_query('''
                SELECT l.*, b.title, b.isbn, u.first_name, u.last_name, u.email
                FROM loans l
                JOIN books b ON l.book_id = b.id
                JOIN users u ON l.user_id = u.id
                WHERE l.status = 'active' 
                AND l.due_date BETWEEN datetime('now') AND datetime('now', '+{} days')
                ORDER BY l.due_date
            '''.format(days))
            
            return due_soon_loans
            
        except Exception as e:
            print(f"Error getting loans due soon: {str(e)}")
            return []
    
    def get_fine_per_day(self):
        """Get fine amount per day from settings."""
        setting = self.db.execute_single('''
            SELECT setting_value FROM system_settings 
            WHERE setting_key = 'fine_per_day'
        ''')
        return float(setting['setting_value']) if setting else 0.50
    
    def get_overdue_notification_data(self, user_id):
        """Get notification data for overdue books."""
        try:
            overdue_summary = self.get_user_overdue_summary(user_id)
            
            # Get loans due soon
            due_soon = self.db.execute_query('''
                SELECT l.*, b.title, b.isbn
                FROM loans l
                JOIN books b ON l.book_id = b.id
                WHERE l.user_id = ? AND l.status = 'active'
                AND l.due_date BETWEEN datetime('now') AND datetime('now', '+3 days')
                ORDER BY l.due_date
            ''', (user_id,))
            
            return {
                'overdue_loans': overdue_summary['overdue_loans'],
                'overdue_count': overdue_summary['overdue_count'],
                'total_fine_amount': overdue_summary['total_fine_amount'],
                'due_soon_loans': due_soon,
                'due_soon_count': len(due_soon),
                'can_borrow': overdue_summary['can_borrow']
            }
            
        except Exception as e:
            print(f"Error getting overdue notification data: {str(e)}")
            return {
                'overdue_loans': [],
                'overdue_count': 0,
                'total_fine_amount': 0.0,
                'due_soon_loans': [],
                'due_soon_count': 0,
                'can_borrow': True,
                'error': str(e)
            }
    
    def calculate_days_overdue(self, due_date_str):
        """Calculate how many days a loan is overdue."""
        try:
            due_date = datetime.fromisoformat(due_date_str)
            current_date = datetime.now()
            if current_date > due_date:
                return (current_date - due_date).days
            return 0
        except:
            return 0
    
    def calculate_days_until_due(self, due_date_str):
        """Calculate how many days until a loan is due."""
        try:
            due_date = datetime.fromisoformat(due_date_str)
            current_date = datetime.now()
            if due_date > current_date:
                return (due_date - current_date).days
            return 0
        except:
            return 0
