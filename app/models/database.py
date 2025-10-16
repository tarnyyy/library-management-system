import sqlite3
import os
import threading
from datetime import datetime, timedelta

class Database:
    """Database connection and management class."""
    
    def __init__(self, db_path='library.db'):
        self.db_path = db_path
        self._local = threading.local()
    
    def connect(self):
        """Establish database connection (thread-safe)."""
        if not hasattr(self._local, 'connection') or self._local.connection is None:
            self._local.connection = sqlite3.connect(self.db_path)
            self._local.connection.row_factory = sqlite3.Row
        return self._local.connection
    
    def disconnect(self):
        """Close database connection."""
        if hasattr(self._local, 'connection') and self._local.connection:
            self._local.connection.close()
            self._local.connection = None
    
    def execute_query(self, query, params=None):
        """Execute a query and return results."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        try:
            if params:
                cursor.execute(query, params)
            else:
                cursor.execute(query)
            
            results = cursor.fetchall()
            conn.commit()
            return results
        finally:
            conn.close()
    
    def execute_single(self, query, params=None):
        """Execute a query and return single result."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        try:
            if params:
                cursor.execute(query, params)
            else:
                cursor.execute(query)
            
            result = cursor.fetchone()
            conn.commit()
            return result
        finally:
            conn.close()
    
    def get_last_insert_id(self):
        """Get the ID of the last inserted row."""
        # Note: This method should be called immediately after an insert operation
        # in the same connection/cursor context. For thread safety, we need to 
        # return the lastrowid from the same cursor that performed the insert.
        # This method is kept for compatibility but should be used carefully.
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        try:
            return cursor.lastrowid
        finally:
            conn.close()
    
    def init_db(self):
        """Initialize database with required tables."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        # Users table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username VARCHAR(50) UNIQUE NOT NULL,
                email VARCHAR(100) UNIQUE NOT NULL,
                password_hash VARCHAR(255) NOT NULL,
                first_name VARCHAR(50) NOT NULL,
                last_name VARCHAR(50) NOT NULL,
                phone VARCHAR(20),
                address TEXT,
                user_type TEXT DEFAULT 'patron' CHECK(user_type IN ('patron', 'librarian', 'admin')),
                registration_date DATETIME DEFAULT CURRENT_TIMESTAMP,
                is_active BOOLEAN DEFAULT 1,
                membership_expires DATE
            )
        ''')
        
        # Authors table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS authors (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                first_name VARCHAR(50) NOT NULL,
                last_name VARCHAR(50) NOT NULL,
                bio TEXT,
                birth_date DATE,
                nationality VARCHAR(50)
            )
        ''')
        
        # Categories table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS categories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name VARCHAR(100) UNIQUE NOT NULL,
                description TEXT
            )
        ''')
        
        # Publishers table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS publishers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name VARCHAR(100) UNIQUE NOT NULL,
                address TEXT,
                website VARCHAR(255)
            )
        ''')
        
        # Books table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS books (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                isbn VARCHAR(17) UNIQUE,
                title VARCHAR(255) NOT NULL,
                subtitle VARCHAR(255),
                edition VARCHAR(50),
                publication_year INTEGER,
                publisher_id INTEGER,
                category_id INTEGER,
                pages INTEGER,
                language VARCHAR(50) DEFAULT 'English',
                description TEXT,
                location_shelf VARCHAR(20),
                total_copies INTEGER DEFAULT 1,
                available_copies INTEGER DEFAULT 1,
                cover_image VARCHAR(255),
                date_added DATETIME DEFAULT CURRENT_TIMESTAMP,
                is_active BOOLEAN DEFAULT 1,
                FOREIGN KEY (publisher_id) REFERENCES publishers (id),
                FOREIGN KEY (category_id) REFERENCES categories (id)
            )
        ''')
        
        # Book authors junction table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS book_authors (
                book_id INTEGER,
                author_id INTEGER,
                PRIMARY KEY (book_id, author_id),
                FOREIGN KEY (book_id) REFERENCES books (id) ON DELETE CASCADE,
                FOREIGN KEY (author_id) REFERENCES authors (id) ON DELETE CASCADE
            )
        ''')
        
        # Loans table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS loans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                book_id INTEGER NOT NULL,
                loan_date DATETIME DEFAULT CURRENT_TIMESTAMP,
                due_date DATETIME NOT NULL,
                return_date DATETIME,
                renewals_count INTEGER DEFAULT 0,
                fine_amount DECIMAL(10,2) DEFAULT 0.00,
                fine_paid BOOLEAN DEFAULT 0,
                status TEXT DEFAULT 'active' CHECK(status IN ('active', 'returned', 'overdue')),
                librarian_id INTEGER,
                notes TEXT,
                FOREIGN KEY (user_id) REFERENCES users (id),
                FOREIGN KEY (book_id) REFERENCES books (id),
                FOREIGN KEY (librarian_id) REFERENCES users (id)
            )
        ''')
        
        # Reservations table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS reservations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                book_id INTEGER NOT NULL,
                reservation_date DATETIME DEFAULT CURRENT_TIMESTAMP,
                expiry_date DATETIME NOT NULL,
                status TEXT DEFAULT 'active' CHECK(status IN ('active', 'fulfilled', 'expired', 'cancelled')),
                notification_sent BOOLEAN DEFAULT 0,
                FOREIGN KEY (user_id) REFERENCES users (id),
                FOREIGN KEY (book_id) REFERENCES books (id)
            )
        ''')
        
        # Fines table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS fines (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                loan_id INTEGER,
                amount DECIMAL(10,2) NOT NULL,
                reason VARCHAR(255) NOT NULL,
                date_issued DATETIME DEFAULT CURRENT_TIMESTAMP,
                date_paid DATETIME,
                status TEXT DEFAULT 'unpaid' CHECK(status IN ('unpaid', 'paid', 'waived')),
                FOREIGN KEY (user_id) REFERENCES users (id),
                FOREIGN KEY (loan_id) REFERENCES loans (id)
            )
        ''')
        
        # System settings table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS system_settings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                setting_key VARCHAR(100) UNIQUE NOT NULL,
                setting_value TEXT,
                description TEXT,
                last_updated DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        conn.commit()
        conn.close()
        self._insert_default_data()
    
    def _insert_default_data(self):
        """Insert default system data."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        # Insert default admin user (password: admin123)
        cursor.execute('''
            INSERT OR IGNORE INTO users 
            (username, email, password_hash, first_name, last_name, user_type) 
            VALUES (?, ?, ?, ?, ?, ?)
        ''', ('admin', 'admin@library.com', 
              'pbkdf2:sha256:600000$IdYU3SYj2trzqkeU$8e5938ea555812d882099246fd848766313d2b213084e162c354e149f244edea',
              'Admin', 'User', 'admin'))
        
        # Insert default categories
        categories = [
            ('Fiction', 'Fiction books including novels, short stories'),
            ('Non-Fiction', 'Non-fiction books including biographies, essays'),
            ('Science', 'Science and technology books'),
            ('History', 'Historical books and documentaries'),
            ('Literature', 'Classic and contemporary literature'),
            ('Biography', 'Biographies and autobiographies'),
            ('Technology', 'Computer science and technology books'),
            ('Arts', 'Books about arts, music, and culture'),
            ('Education', 'Educational and academic books'),
            ('Children', 'Children and young adult books')
        ]
        
        for name, description in categories:
            cursor.execute('INSERT OR IGNORE INTO categories (name, description) VALUES (?, ?)', 
                         (name, description))
        
        # Insert default system settings
        settings = [
            ('max_loan_days', '7', 'Maximum number of days for a loan for basic users'),
            ('max_renewals', '2', 'Maximum number of renewals allowed'),
            ('fine_per_day', '0.50', 'Fine amount per day for overdue books'),
            ('max_books_per_user', '5', 'Maximum books a user can borrow at once'),
            ('library_name', 'Community Library', 'Name of the library'),
            ('library_address', '123 Main St, City, State 12345', 'Library address'),
            ('library_phone', '(555) 123-4567', 'Library contact phone'),
            ('library_email', 'info@library.com', 'Library contact email')
        ]
        
        for key, value, description in settings:
            cursor.execute('''
                INSERT OR IGNORE INTO system_settings (setting_key, setting_value, description) 
                VALUES (?, ?, ?)
            ''', (key, value, description))
        
        conn.commit()
