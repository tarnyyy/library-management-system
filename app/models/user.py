from datetime import datetime, date
from werkzeug.security import generate_password_hash, check_password_hash

class User:
    """User model for library patrons, librarians, and administrators."""
    
    def __init__(self, db):
        self.db = db
    
    def create(self, username, email, password, first_name, last_name, 
               user_type='basic', phone=None, address=None, membership_expires=None):
        """Create a new user."""
        password_hash = generate_password_hash(password)
        
        query = '''
            INSERT INTO users (username, email, password_hash, first_name, last_name, 
                             phone, address, user_type, membership_expires)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        '''
        
        # Use direct connection to get the lastrowid properly
        import sqlite3
        conn = sqlite3.connect(self.db.db_path)
        cursor = conn.cursor()
        try:
            cursor.execute(query, (username, email, password_hash, first_name, 
                                 last_name, phone, address, user_type, membership_expires))
            user_id = cursor.lastrowid
            conn.commit()
            return user_id
        finally:
            conn.close()
    
    def get_by_id(self, user_id):
        """Get user by ID."""
        query = 'SELECT * FROM users WHERE id = ? AND is_active = 1'
        return self.db.execute_single(query, (user_id,))
    
    def get_by_username(self, username):
        """Get user by username."""
        query = 'SELECT * FROM users WHERE username = ? AND is_active = 1'
        return self.db.execute_single(query, (username,))
    
    def get_by_email(self, email):
        """Get user by email."""
        query = 'SELECT * FROM users WHERE email = ? AND is_active = 1'
        return self.db.execute_single(query, (email,))
    
    def authenticate(self, username, password):
        """Authenticate user with username and password."""
        user = self.get_by_username(username)
        if user and check_password_hash(user['password_hash'], password):
            return user
        return None
    
    def update(self, user_id, **kwargs):
        """Update user information."""
        allowed_fields = ['email', 'first_name', 'last_name', 'phone', 'address', 
                         'user_type', 'membership_expires', 'is_active']
        
        updates = []
        values = []
        
        for field, value in kwargs.items():
            if field in allowed_fields:
                updates.append(f'{field} = ?')
                values.append(value)
        
        if not updates:
            return False
        
        values.append(user_id)
        query = f"UPDATE users SET {', '.join(updates)} WHERE id = ?"
        
        self.db.execute_query(query, values)
        return True
    
    def change_password(self, user_id, new_password):
        """Change user password."""
        password_hash = generate_password_hash(new_password)
        query = 'UPDATE users SET password_hash = ? WHERE id = ?'
        self.db.execute_query(query, (password_hash, user_id))
        return True
    
    def get_all(self, user_type=None, limit=None, offset=None):
        """Get all users with optional filtering."""
        query = 'SELECT * FROM users WHERE is_active = 1'
        params = []
        
        if user_type:
            query += ' AND user_type = ?'
            params.append(user_type)
        
        query += ' ORDER BY last_name, first_name'
        
        if limit:
            query += ' LIMIT ?'
            params.append(limit)
            
        if offset:
            query += ' OFFSET ?'
            params.append(offset)
        
        return self.db.execute_query(query, params)
    
    def search(self, search_term):
        """Search users by name, username, or email."""
        query = '''
            SELECT * FROM users 
            WHERE is_active = 1 AND (
                first_name LIKE ? OR last_name LIKE ? OR 
                username LIKE ? OR email LIKE ?
            )
            ORDER BY last_name, first_name
        '''
        
        term = f'%{search_term}%'
        return self.db.execute_query(query, (term, term, term, term))
    
    def deactivate(self, user_id):
        """Deactivate user account."""
        query = 'UPDATE users SET is_active = 0 WHERE id = ?'
        self.db.execute_query(query, (user_id,))
        return True
    
    def get_user_stats(self, user_id):
        """Get user borrowing statistics."""
        queries = {
            'total_loans': 'SELECT COUNT(*) as count FROM loans WHERE user_id = ?',
            'active_loans': 'SELECT COUNT(*) as count FROM loans WHERE user_id = ? AND status = "active"',
            'overdue_loans': 'SELECT COUNT(*) as count FROM loans WHERE user_id = ? AND status = "overdue"',
            'total_fines': 'SELECT COALESCE(SUM(amount), 0) as total FROM fines WHERE user_id = ? AND status = "unpaid"'
        }
        
        stats = {}
        for key, query in queries.items():
            result = self.db.execute_single(query, (user_id,))
            if result:
                if key == 'total_fines':
                    stats[key] = float(result['total'] if result['total'] is not None else 0)
                else:
                    stats[key] = int(result['count'] if result['count'] is not None else 0)
            else:
                stats[key] = 0
        
        return stats
    
    def get_membership_expiry(self, user_id):
        """Check if user membership is expired."""
        user = self.get_by_id(user_id)
        if not user or not user['membership_expires']:
            return False
        
        expiry_date = datetime.strptime(user['membership_expires'], '%Y-%m-%d').date()
        return expiry_date < date.today()
    
    def extend_membership(self, user_id, days=365):
        """Extend user membership."""
        user = self.get_by_id(user_id)
        if not user:
            return False
        
        current_expiry = user['membership_expires']
        if current_expiry:
            current_date = datetime.strptime(current_expiry, '%Y-%m-%d').date()
            if current_date > date.today():
                new_expiry = current_date + timedelta(days=days)
            else:
                new_expiry = date.today() + timedelta(days=days)
        else:
            new_expiry = date.today() + timedelta(days=days)
        
        self.update(user_id, membership_expires=new_expiry.isoformat())
        return True
