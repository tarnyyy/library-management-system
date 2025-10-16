from datetime import datetime, timedelta
from models.user import User

class UserService:
    """Service for managing user accounts and profiles."""
    
    def __init__(self, db):
        self.db = db
        self.user_model = User(db)
    
    def get_user_profile(self, user_id):
        """Get complete user profile with statistics."""
        try:
            user = self.user_model.get_by_id(user_id)
            if not user:
                return None, "User not found."
            
            # Get user statistics
            stats = self.user_model.get_user_stats(user_id)
            
            # Get recent loans
            recent_loans = self.db.execute_query('''
                SELECT l.*, b.title, b.isbn
                FROM loans l
                JOIN books b ON l.book_id = b.id
                WHERE l.user_id = ?
                ORDER BY l.loan_date DESC
                LIMIT 5
            ''', (user_id,))
            
            # Get active reservations
            reservations = self.db.execute_query('''
                SELECT r.*, b.title, b.isbn
                FROM reservations r
                JOIN books b ON r.book_id = b.id
                WHERE r.user_id = ? AND r.status = 'active'
                ORDER BY r.reservation_date
            ''', (user_id,))
            
            # Get unpaid fines
            fines = self.db.execute_query('''
                SELECT f.*, b.title
                FROM fines f
                LEFT JOIN loans l ON f.loan_id = l.id
                LEFT JOIN books b ON l.book_id = b.id
                WHERE f.user_id = ? AND f.status = 'unpaid'
                ORDER BY f.date_issued DESC
            ''', (user_id,))
            
            profile = {
                'user': dict(user),
                'statistics': stats,
                'recent_loans': [dict(loan) for loan in recent_loans],
                'active_reservations': [dict(res) for res in reservations],
                'unpaid_fines': [dict(fine) for fine in fines],
                'membership_expired': self.user_model.get_membership_expiry(user_id)
            }
            
            return profile, None
            
        except Exception as e:
            return None, f"Failed to get user profile: {str(e)}"
    
    def update_user_profile(self, user_id, first_name, last_name, email, phone=None, address=None):
        """Update user profile information."""
        try:
            # Check if email is already taken by another user
            existing_user = self.user_model.get_by_email(email)
            if existing_user and existing_user['id'] != user_id:
                return False, "Email is already in use by another account."
            
            # Update the user profile
            success = self.user_model.update(user_id, 
                                           first_name=first_name,
                                           last_name=last_name,
                                           email=email,
                                           phone=phone,
                                           address=address)
            if success:
                return True, "Profile updated successfully."
            else:
                return False, "Failed to update profile."
                
        except Exception as e:
            return False, f"Failed to update profile: {str(e)}"
    
    def search_users(self, search_term, user_type=None):
        """Search users by name, username, or email."""
        try:
            users = self.user_model.search(search_term)
            
            if user_type:
                users = [user for user in users if user['user_type'] == user_type]
            
            # Remove sensitive information
            clean_users = []
            for user in users:
                clean_user = dict(user)
                clean_user.pop('password_hash', None)
                clean_users.append(clean_user)
            
            return clean_users, None
            
        except Exception as e:
            return [], f"Search failed: {str(e)}"
    
    def get_all_users(self, user_type=None, limit=None, offset=None):
        """Get all users with pagination."""
        try:
            users = self.user_model.get_all(user_type, limit, offset)
            
            # Remove sensitive information
            clean_users = []
            for user in users:
                clean_user = dict(user)
                clean_user.pop('password_hash', None)
                clean_users.append(clean_user)
            
            return clean_users, None
            
        except Exception as e:
            return [], f"Failed to get users: {str(e)}"
    
    def deactivate_user(self, user_id, admin_user_id):
        """Deactivate a user account."""
        try:
            # Check if user has active loans
            active_loans = self.db.execute_single('''
                SELECT COUNT(*) as count FROM loans 
                WHERE user_id = ? AND status IN ('active', 'overdue')
            ''', (user_id,))
            
            if active_loans and active_loans['count'] > 0:
                return False, "Cannot deactivate user with active loans."
            
            # Check for unpaid fines
            unpaid_fines = self.db.execute_single('''
                SELECT SUM(amount) as total FROM fines 
                WHERE user_id = ? AND status = 'unpaid'
            ''', (user_id,))
            
            if unpaid_fines and unpaid_fines['total'] and unpaid_fines['total'] > 0:
                return False, f"Cannot deactivate user with unpaid fines (${unpaid_fines['total']:.2f})."
            
            # Deactivate user
            success = self.user_model.deactivate(user_id)
            return success, None if success else "Failed to deactivate user."
            
        except Exception as e:
            return False, f"Failed to deactivate user: {str(e)}"
    
    def extend_membership(self, user_id, days=365):
        """Extend user membership."""
        try:
            success = self.user_model.extend_membership(user_id, days)
            if success:
                user = self.user_model.get_by_id(user_id)
                return user, None
            else:
                return None, "Failed to extend membership."
                
        except Exception as e:
            return None, f"Failed to extend membership: {str(e)}"
    
    def get_user_dashboard_data(self, user_id):
        """Get dashboard data for user."""
        try:
            # Active loans
            active_loans = self.db.execute_query('''
                SELECT l.*, b.title, b.isbn, b.cover_image,
                       CASE 
                           WHEN l.due_date < datetime('now') THEN 'overdue'
                           WHEN l.due_date < datetime('now', '+3 days') THEN 'due_soon'
                           ELSE 'active'
                       END as loan_status
                FROM loans l
                JOIN books b ON l.book_id = b.id
                WHERE l.user_id = ? AND l.status IN ('active', 'overdue')
                ORDER BY l.due_date
            ''', (user_id,))
            
            # Active reservations
            reservations = self.db.execute_query('''
                SELECT r.*, b.title, b.isbn, b.available_copies,
                       (SELECT COUNT(*) FROM reservations r2 
                        WHERE r2.book_id = r.book_id AND r2.status = 'active' 
                        AND r2.reservation_date < r.reservation_date) + 1 as queue_position
                FROM reservations r
                JOIN books b ON r.book_id = b.id
                WHERE r.user_id = ? AND r.status = 'active'
                ORDER BY r.reservation_date
            ''', (user_id,))
            
            # Recent activity
            recent_activity = self.db.execute_query('''
                SELECT 'loan' as type, l.loan_date as date, b.title, l.status
                FROM loans l
                JOIN books b ON l.book_id = b.id
                WHERE l.user_id = ?
                UNION ALL
                SELECT 'reservation' as type, r.reservation_date as date, b.title, r.status
                FROM reservations r
                JOIN books b ON r.book_id = b.id
                WHERE r.user_id = ?
                ORDER BY date DESC
                LIMIT 10
            ''', (user_id, user_id))
            
            # Unpaid fines
            fines = self.db.execute_query('''
                SELECT f.*, l.book_id, b.title
                FROM fines f
                LEFT JOIN loans l ON f.loan_id = l.id
                LEFT JOIN books b ON l.book_id = b.id
                WHERE f.user_id = ? AND f.status = 'unpaid'
                ORDER BY f.date_issued DESC
            ''', (user_id,))
            
            total_fines = sum(fine['amount'] for fine in fines)
            
            dashboard_data = {
                'active_loans': [dict(loan) for loan in active_loans],
                'reservations': [dict(res) for res in reservations],
                'recent_activity': [dict(activity) for activity in recent_activity],
                'unpaid_fines': [dict(fine) for fine in fines],
                'total_fines': total_fines,
                'overdue_count': len([loan for loan in active_loans if loan['loan_status'] == 'overdue']),
                'due_soon_count': len([loan for loan in active_loans if loan['loan_status'] == 'due_soon'])
            }
            
            return dashboard_data, None
            
        except Exception as e:
            return {}, f"Failed to get dashboard data: {str(e)}"
    
    def get_user_borrowing_history(self, user_id, limit=50, offset=0):
        """Get complete borrowing history for user."""
        try:
            loans = self.db.execute_query('''
                SELECT l.*, b.title, b.isbn, b.cover_image,
                       c.name as category_name,
                       GROUP_CONCAT(a.first_name || ' ' || a.last_name, ', ') as authors
                FROM loans l
                JOIN books b ON l.book_id = b.id
                LEFT JOIN categories c ON b.category_id = c.id
                LEFT JOIN book_authors ba ON b.id = ba.book_id
                LEFT JOIN authors a ON ba.author_id = a.id
                WHERE l.user_id = ?
                GROUP BY l.id
                ORDER BY l.loan_date DESC
                LIMIT ? OFFSET ?
            ''', (user_id, limit, offset))
            
            return [dict(loan) for loan in loans], None
            
        except Exception as e:
            return [], f"Failed to get borrowing history: {str(e)}"
    
    def get_user_recommendations(self, user_id, limit=10):
        """Get book recommendations for user based on their history."""
        try:
            # Get user's favorite categories
            categories = self.db.execute_query('''
                SELECT b.category_id, c.name, COUNT(*) as frequency
                FROM loans l
                JOIN books b ON l.book_id = b.id
                JOIN categories c ON b.category_id = c.id
                WHERE l.user_id = ?
                GROUP BY b.category_id
                ORDER BY frequency DESC
                LIMIT 3
            ''', (user_id,))
            
            if not categories:
                # Return popular books if no history
                return self.db.execute_query('''
                    SELECT b.*, c.name as category_name,
                           GROUP_CONCAT(a.first_name || ' ' || a.last_name, ', ') as authors,
                           COUNT(l.id) as popularity
                    FROM books b
                    LEFT JOIN categories c ON b.category_id = c.id
                    LEFT JOIN book_authors ba ON b.id = ba.book_id
                    LEFT JOIN authors a ON ba.author_id = a.id
                    LEFT JOIN loans l ON b.id = l.book_id
                    WHERE b.is_active = 1 AND b.available_copies > 0
                    GROUP BY b.id
                    ORDER BY popularity DESC, b.date_added DESC
                    LIMIT ?
                ''', (limit,)), None
            
            # Get recommendations from favorite categories
            category_ids = [str(cat['category_id']) for cat in categories]
            placeholders = ','.join(['?'] * len(category_ids))
            
            recommendations = self.db.execute_query(f'''
                SELECT b.*, c.name as category_name,
                       GROUP_CONCAT(a.first_name || ' ' || a.last_name, ', ') as authors,
                       COUNT(l.id) as popularity
                FROM books b
                LEFT JOIN categories c ON b.category_id = c.id
                LEFT JOIN book_authors ba ON b.id = ba.book_id
                LEFT JOIN authors a ON ba.author_id = a.id
                LEFT JOIN loans l ON b.id = l.book_id
                WHERE b.is_active = 1 AND b.available_copies > 0
                AND b.category_id IN ({placeholders})
                AND b.id NOT IN (
                    SELECT book_id FROM loans WHERE user_id = ?
                )
                GROUP BY b.id
                ORDER BY popularity DESC, b.date_added DESC
                LIMIT ?
            ''', category_ids + [user_id, limit])
            
            return [dict(rec) for rec in recommendations], None
            
        except Exception as e:
            return [], f"Failed to get recommendations: {str(e)}"
    
    def get_user_statistics_report(self, user_id):
        """Get detailed statistics for a user."""
        try:
            # Basic stats
            basic_stats = self.user_model.get_user_stats(user_id)
            
            # Monthly borrowing pattern
            monthly_pattern = self.db.execute_query('''
                SELECT strftime('%Y-%m', loan_date) as month,
                       COUNT(*) as loan_count
                FROM loans
                WHERE user_id = ?
                GROUP BY month
                ORDER BY month DESC
                LIMIT 12
            ''', (user_id,))
            
            # Favorite categories
            favorite_categories = self.db.execute_query('''
                SELECT c.name, COUNT(*) as count
                FROM loans l
                JOIN books b ON l.book_id = b.id
                JOIN categories c ON b.category_id = c.id
                WHERE l.user_id = ?
                GROUP BY c.id
                ORDER BY count DESC
                LIMIT 5
            ''', (user_id,))
            
            # Average loan duration
            avg_duration = self.db.execute_single('''
                SELECT AVG(julianday(return_date) - julianday(loan_date)) as avg_days
                FROM loans
                WHERE user_id = ? AND return_date IS NOT NULL
            ''', (user_id,))
            
            stats_report = {
                'basic_stats': basic_stats,
                'monthly_pattern': [dict(row) for row in monthly_pattern],
                'favorite_categories': [dict(row) for row in favorite_categories],
                'avg_loan_duration': round(avg_duration['avg_days'], 1) if avg_duration and avg_duration['avg_days'] else 0
            }
            
            return stats_report, None
            
        except Exception as e:
            return {}, f"Failed to generate statistics: {str(e)}"
    
    def block_user(self, user_id, admin_user_id, reason=""):
        """Block a user account."""
        try:
            # Update user status to blocked
            result = self.db.execute_query('''
                UPDATE users 
                SET is_blocked = 1, blocked_date = datetime('now'), blocked_reason = ?, blocked_by = ?
                WHERE id = ?
            ''', (reason, admin_user_id, user_id))
            
            # Log the action
            self.db.execute_query('''
                INSERT INTO user_actions (user_id, admin_id, action, reason, date_created)
                VALUES (?, ?, 'blocked', ?, datetime('now'))
            ''', (user_id, admin_user_id, reason))
            
            return True, "User blocked successfully."
                
        except Exception as e:
            return False, f"Failed to block user: {str(e)}"
    
    def unblock_user(self, user_id, admin_user_id):
        """Unblock a user account."""
        try:
            # Update user status to unblocked
            self.db.execute_query('''
                UPDATE users 
                SET is_blocked = 0, blocked_date = NULL, blocked_reason = NULL, blocked_by = NULL
                WHERE id = ?
            ''', (user_id,))
            
            # Log the action
            self.db.execute_query('''
                INSERT INTO user_actions (user_id, admin_id, action, reason, date_created)
                VALUES (?, ?, 'unblocked', 'Account unblocked by admin', datetime('now'))
            ''', (user_id, admin_user_id))
            
            return True, "User unblocked successfully."
                
        except Exception as e:
            return False, f"Failed to unblock user: {str(e)}"
    
    def hold_user_account(self, user_id, admin_user_id, reason=""):
        """Put user account on hold."""
        try:
            # Update user status to on hold
            self.db.execute_query('''
                UPDATE users 
                SET is_on_hold = 1, hold_date = datetime('now'), hold_reason = ?, hold_by = ?
                WHERE id = ?
            ''', (reason, admin_user_id, user_id))
            
            # Log the action
            self.db.execute_query('''
                INSERT INTO user_actions (user_id, admin_id, action, reason, date_created)
                VALUES (?, ?, 'put_on_hold', ?, datetime('now'))
            ''', (user_id, admin_user_id, reason))
            
            return True, "User account put on hold successfully."
                
        except Exception as e:
            return False, f"Failed to put user account on hold: {str(e)}"
    
    def remove_hold(self, user_id, admin_user_id):
        """Remove hold from user account."""
        try:
            # Update user status to remove hold
            self.db.execute_query('''
                UPDATE users 
                SET is_on_hold = 0, hold_date = NULL, hold_reason = NULL, hold_by = NULL
                WHERE id = ?
            ''', (user_id,))
            
            # Log the action
            self.db.execute_query('''
                INSERT INTO user_actions (user_id, admin_id, action, reason, date_created)
                VALUES (?, ?, 'hold_removed', 'Hold removed by admin', datetime('now'))
            ''', (user_id, admin_user_id))
            
            return True, "Hold removed from user account successfully."
                
        except Exception as e:
            return False, f"Failed to remove hold from user account: {str(e)}"
    
    def get_user_activity_log(self, user_id, limit=50, offset=0):
        """Get comprehensive activity log for a user."""
        try:
            # Get all user activities including loans, returns, fines, admin actions
            activities = self.db.execute_query('''
                SELECT 'loan' as type, l.loan_date as date, b.title as description, 
                       'Borrowed book: ' || b.title as activity, l.status
                FROM loans l
                JOIN books b ON l.book_id = b.id
                WHERE l.user_id = ?
                
                UNION ALL
                
                SELECT 'return' as type, l.return_date as date, b.title as description,
                       'Returned book: ' || b.title as activity, 
                       CASE WHEN l.return_date > l.due_date THEN 'late' ELSE 'on_time' END as status
                FROM loans l
                JOIN books b ON l.book_id = b.id
                WHERE l.user_id = ? AND l.return_date IS NOT NULL
                
                UNION ALL
                
                SELECT 'fine' as type, f.date_issued as date, 
                       'Fine: $' || f.amount || ' - ' || f.reason as description,
                       'Fine issued: $' || f.amount || ' for ' || f.reason as activity,
                       f.status
                FROM fines f
                WHERE f.user_id = ?
                
                UNION ALL
                
                SELECT 'admin_action' as type, ua.date_created as date,
                       ua.action || ': ' || COALESCE(ua.reason, 'No reason provided') as description,
                       'Admin action: ' || ua.action || ' - ' || COALESCE(ua.reason, 'No reason') as activity,
                       'completed' as status
                FROM user_actions ua
                WHERE ua.user_id = ?
                
                ORDER BY date DESC
                LIMIT ? OFFSET ?
            ''', (user_id, user_id, user_id, user_id, limit, offset))
            
            return [dict(activity) for activity in activities], None
            
        except Exception as e:
            return [], f"Failed to get user activity log: {str(e)}"
    
    def delete_user(self, user_id, admin_user_id, force=False):
        """Delete a user account (soft delete unless forced)."""
        try:
            if not force:
                # Check if user has active loans
                active_loans = self.db.execute_single('''
                    SELECT COUNT(*) as count FROM loans 
                    WHERE user_id = ? AND status IN ('active', 'overdue')
                ''', (user_id,))
                
                if active_loans and active_loans['count'] > 0:
                    return False, "Cannot delete user with active loans. Return all books first."
                
                # Check for unpaid fines
                unpaid_fines = self.db.execute_single('''
                    SELECT SUM(amount) as total FROM fines 
                    WHERE user_id = ? AND status = 'unpaid'
                ''', (user_id,))
                
                if unpaid_fines and unpaid_fines['total'] and unpaid_fines['total'] > 0:
                    return False, f"Cannot delete user with unpaid fines (${unpaid_fines['total']:.2f}). Clear all fines first."
            
            # Soft delete - deactivate user
            self.db.execute_query('''
                UPDATE users 
                SET is_active = 0, deleted_date = datetime('now'), deleted_by = ?
                WHERE id = ?
            ''', (admin_user_id, user_id))
            
            # Log the action
            self.db.execute_query('''
                INSERT INTO user_actions (user_id, admin_id, action, reason, date_created)
                VALUES (?, ?, 'deleted', 'Account deleted by admin', datetime('now'))
            ''', (user_id, admin_user_id))
            
            return True, "User account deleted successfully."
                
        except Exception as e:
            return False, f"Failed to delete user: {str(e)}"
