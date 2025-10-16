from datetime import datetime, timedelta
from werkzeug.security import check_password_hash
from models.user import User

class AuthService:
    """Authentication service for handling user login, logout, and session management."""
    
    def __init__(self, db):
        self.db = db
        self.user_model = User(db)
    
    def authenticate(self, username, password):
        """Authenticate user with username and password."""
        user = self.user_model.authenticate(username, password)
        if user:
            # Check if membership is expired for basic users
            if user['user_type'] == 'basic' and self.user_model.get_membership_expiry(user['id']):
                return None, "Membership expired. Please contact the library to renew."
            
            return user, None
        return None, "Invalid username or password."
    
    def register_user(self, username, email, password, first_name, last_name, 
                     phone=None, address=None, user_type='basic'):
        """Register a new user."""
        # Check if username already exists
        if self.user_model.get_by_username(username):
            return None, "Username already exists."
        
        # Check if email already exists
        if self.user_model.get_by_email(email):
            return None, "Email already exists."
        
        # Set membership expiry for new basic users (1 year from now)
        membership_expires = None
        if user_type == 'basic':
            membership_expires = (datetime.now() + timedelta(days=365)).date().isoformat()
        
        try:
            user_id = self.user_model.create(
                username=username,
                email=email,
                password=password,
                first_name=first_name,
                last_name=last_name,
                phone=phone,
                address=address,
                user_type=user_type,
                membership_expires=membership_expires
            )
            
            user = self.user_model.get_by_id(user_id)
            return user, None
            
        except Exception as e:
            return None, f"Registration failed: {str(e)}"
    
    def change_password(self, user_id, current_password, new_password):
        """Change user password after verifying current password."""
        user = self.user_model.get_by_id(user_id)
        if not user:
            return False, "User not found."
        
        if not check_password_hash(user['password_hash'], current_password):
            return False, "Current password is incorrect."
        
        try:
            self.user_model.change_password(user_id, new_password)
            return True, "Password changed successfully."
        except Exception as e:
            return False, f"Password change failed: {str(e)}"
    
    def get_user_permissions(self, user):
        """Get user permissions based on user type."""
        if not user:
            return []
        
        permissions = ['view_books', 'search_books', 'view_profile']
        
        if user['user_type'] == 'basic':
            permissions.extend([
                'borrow_books',
                'reserve_books',
                'renew_loans',
                'view_loan_history'
            ])
        
        elif user['user_type'] == 'librarian':
            permissions.extend([
                'borrow_books',
                'reserve_books',
                'renew_loans',
                'view_loan_history',
                'manage_books',
                'manage_loans',
                'manage_patrons',
                'issue_books',
                'return_books',
                'calculate_fines',
                'view_reports'
            ])
        
        elif user['user_type'] == 'admin':
            permissions.extend([
                'borrow_books',
                'reserve_books',
                'renew_loans',
                'view_loan_history',
                'manage_books',
                'manage_loans',
                'manage_patrons',
                'issue_books',
                'return_books',
                'calculate_fines',
                'view_reports',
                'manage_librarians',
                'manage_system_settings',
                'manage_categories',
                'manage_publishers',
                'manage_authors',
                'view_admin_reports'
            ])
        
        return permissions
    
    def has_permission(self, user, permission):
        """Check if user has specific permission."""
        user_permissions = self.get_user_permissions(user)
        return permission in user_permissions
    
    def require_permission(self, user, permission):
        """Decorator function to check permissions."""
        def decorator(func):
            def wrapper(*args, **kwargs):
                if not self.has_permission(user, permission):
                    raise PermissionError(f"User does not have {permission} permission")
                return func(*args, **kwargs)
            return wrapper
        return decorator
    
    def is_admin(self, user):
        """Check if user is an admin."""
        return user and user['user_type'] == 'admin'
    
    def is_librarian_or_admin(self, user):
        """Check if user is a librarian or admin."""
        return user and user['user_type'] in ['librarian', 'admin']
    
    def update_last_login(self, user_id):
        """Update user's last login time."""
        # This would require adding a last_login field to the users table
        # For now, we'll implement this as a placeholder
        pass
    
    def validate_session(self, session_data):
        """Validate user session data."""
        if not session_data or 'user_id' not in session_data:
            return None
        
        user = self.user_model.get_by_id(session_data['user_id'])
        if not user or not user['is_active']:
            return None
        
        # Check if basic user membership is expired
        if user['user_type'] == 'basic' and self.user_model.get_membership_expiry(user['id']):
            return None
        
        return user
    
    def get_password_requirements(self):
        """Get password complexity requirements."""
        return {
            'min_length': 8,
            'require_uppercase': False,
            'require_lowercase': False,
            'require_numbers': False,
            'require_symbols': False,
            'message': 'Password must be at least 8 characters long.'
        }
    
    def validate_password(self, password):
        """Validate password against requirements."""
        requirements = self.get_password_requirements()
        
        if len(password) < requirements['min_length']:
            return False, f"Password must be at least {requirements['min_length']} characters long."
        
        return True, "Password is valid."
