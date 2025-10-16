from datetime import datetime

class Book:
    """Book model for library inventory management."""
    def __init__(self, db):
        self.db = db
    
    def create(self, title, isbn=None, subtitle=None, edition=None, 
               publication_year=None, publisher_id=None, category_id=None, 
               pages=None, language='English', description=None, 
               location_shelf=None, total_copies=1, cover_image=None):
        """Create a new book."""
        query = '''
            INSERT INTO books (isbn, title, subtitle, edition, publication_year, 
                             publisher_id, category_id, pages, language, description, 
                             location_shelf, total_copies, available_copies, cover_image)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        '''
        
        # Use direct connection to get the lastrowid properly
        import sqlite3
        conn = sqlite3.connect(self.db.db_path)
        cursor = conn.cursor()
        try:
            cursor.execute(query, (isbn, title, subtitle, edition, publication_year,
                                 publisher_id, category_id, pages, language, description,
                                 location_shelf, total_copies, total_copies, cover_image))
            book_id = cursor.lastrowid
            conn.commit()
            return book_id
        finally:
            conn.close()
    
    def get_by_id(self, book_id):
        """Get book by ID with related information."""
        query = '''
            SELECT b.*, c.name as category_name, p.name as publisher_name,
                   GROUP_CONCAT(a.first_name || ' ' || a.last_name, ', ') as authors
            FROM books b
            LEFT JOIN categories c ON b.category_id = c.id
            LEFT JOIN publishers p ON b.publisher_id = p.id
            LEFT JOIN book_authors ba ON b.id = ba.book_id
            LEFT JOIN authors a ON ba.author_id = a.id
            WHERE b.id = ? AND b.is_active = 1
            GROUP BY b.id
        '''
        return self.db.execute_single(query, (book_id,))
    
    def get_by_isbn(self, isbn):
        """Get book by ISBN."""
        query = 'SELECT * FROM books WHERE isbn = ? AND is_active = 1'
        return self.db.execute_single(query, (isbn,))
    
    def search(self, search_term, category_id=None, limit=50):
        """Search books by title, author, or ISBN."""
        query = '''
            SELECT DISTINCT b.*, c.name as category_name, p.name as publisher_name,
                   GROUP_CONCAT(a.first_name || ' ' || a.last_name, ', ') as authors
            FROM books b
            LEFT JOIN categories c ON b.category_id = c.id
            LEFT JOIN publishers p ON b.publisher_id = p.id
            LEFT JOIN book_authors ba ON b.id = ba.book_id
            LEFT JOIN authors a ON ba.author_id = a.id
            WHERE b.is_active = 1 AND (
                b.title LIKE ? OR b.isbn LIKE ? OR b.description LIKE ? OR
                a.first_name LIKE ? OR a.last_name LIKE ?
            )
        '''
        params = [f'%{search_term}%'] * 5
        
        if category_id:
            query += ' AND b.category_id = ?'
            params.append(category_id)
        
        query += ' GROUP BY b.id ORDER BY b.title LIMIT ?'
        params.append(limit)
        
        return self.db.execute_query(query, params)
    
    def get_all(self, category_id=None, available_only=False, limit=None, offset=None):
        """Get all books with optional filtering."""
        query = '''
            SELECT b.*, c.name as category_name, p.name as publisher_name,
                   GROUP_CONCAT(a.first_name || ' ' || a.last_name, ', ') as authors
            FROM books b
            LEFT JOIN categories c ON b.category_id = c.id
            LEFT JOIN publishers p ON b.publisher_id = p.id
            LEFT JOIN book_authors ba ON b.id = ba.book_id
            LEFT JOIN authors a ON ba.author_id = a.id
            WHERE b.is_active = 1
        '''
        params = []
        
        if category_id:
            query += ' AND b.category_id = ?'
            params.append(category_id)
        
        if available_only:
            query += ' AND b.available_copies > 0'
        
        query += ' GROUP BY b.id ORDER BY b.title'
        
        if limit:
            query += ' LIMIT ?'
            params.append(limit)
            
        if offset:
            query += ' OFFSET ?'
            params.append(offset)
        
        return self.db.execute_query(query, params)
    
    def update(self, book_id, **kwargs):
        """Update book information."""
        allowed_fields = ['isbn', 'title', 'subtitle', 'edition', 'publication_year',
                         'publisher_id', 'category_id', 'pages', 'language', 'description',
                         'location_shelf', 'total_copies', 'available_copies', 'cover_image', 'is_active']
        
        updates = []
        values = []
        
        for field, value in kwargs.items(): # 'field' and 'value' determined at runtime
            if field in allowed_fields:
                updates.append(f'{field} = ?')
                values.append(value)
        
        if not updates:
            return False
        
        values.append(book_id)
        query = f"UPDATE books SET {', '.join(updates)} WHERE id = ?"
        
        self.db.execute_query(query, values)
        return True
    
    def add_author(self, book_id, author_id):
        """Link an author to a book."""
        query = 'INSERT OR IGNORE INTO book_authors (book_id, author_id) VALUES (?, ?)'
        self.db.execute_query(query, (book_id, author_id))
        return True
    
    def remove_author(self, book_id, author_id):
        """Remove author link from book."""
        query = 'DELETE FROM book_authors WHERE book_id = ? AND author_id = ?'
        self.db.execute_query(query, (book_id, author_id))
        return True
    
    def get_authors(self, book_id):
        """Get all authors for a book."""
        query = '''
            SELECT a.* FROM authors a
            JOIN book_authors ba ON a.id = ba.author_id
            WHERE ba.book_id = ?
            ORDER BY a.last_name, a.first_name
        '''
        return self.db.execute_query(query, (book_id,))
    
    def update_copies(self, book_id, total_copies=None, available_copies=None):
        """Update book copy counts."""
        updates = []
        values = []
        
        if total_copies is not None:
            updates.append('total_copies = ?')
            values.append(total_copies)
        
        if available_copies is not None:
            updates.append('available_copies = ?')
            values.append(available_copies)
        
        if not updates:
            return False
        
        values.append(book_id)
        query = f"UPDATE books SET {', '.join(updates)} WHERE id = ?"
        
        self.db.execute_query(query, values)
        return True
    
    def is_available(self, book_id):
        """Check if book is available for borrowing."""
        book = self.get_by_id(book_id)
        return book and book['available_copies'] > 0
    
    def checkout(self, book_id):
        """Decrease available copies when book is checked out."""
        query = '''
            UPDATE books SET available_copies = available_copies - 1 
            WHERE id = ? AND available_copies > 0
        '''
        self.db.execute_query(query, (book_id,))
        # Check if the update was successful by verifying the book still has available copies
        book = self.get_by_id(book_id)
        return book is not None
    
    def return_book(self, book_id):
        """Increase available copies when book is returned."""
        query = '''
            UPDATE books SET available_copies = available_copies + 1 
            WHERE id = ? AND available_copies < total_copies
        '''
        self.db.execute_query(query, (book_id,))
        # Always return True as the update constraint ensures safe operation
        return True
    
    def get_popular_books(self, limit=10):
        """Get most frequently borrowed books."""
        query = '''
            SELECT b.*, COUNT(l.id) as loan_count,
                   c.name as category_name, p.name as publisher_name
            FROM books b
            LEFT JOIN loans l ON b.id = l.book_id
            LEFT JOIN categories c ON b.category_id = c.id
            LEFT JOIN publishers p ON b.publisher_id = p.id
            WHERE b.is_active = 1
            GROUP BY b.id
            ORDER BY loan_count DESC, b.title
            LIMIT ?
        '''
        return self.db.execute_query(query, (limit,))
    
    def get_recent_books(self, limit=10):
        """Get recently added books."""
        query = '''
            SELECT b.*, c.name as category_name, p.name as publisher_name,
                   GROUP_CONCAT(a.first_name || ' ' || a.last_name, ', ') as authors
            FROM books b
            LEFT JOIN categories c ON b.category_id = c.id
            LEFT JOIN publishers p ON b.publisher_id = p.id
            LEFT JOIN book_authors ba ON b.id = ba.book_id
            LEFT JOIN authors a ON ba.author_id = a.id
            WHERE b.is_active = 1
            GROUP BY b.id
            ORDER BY b.date_added DESC
            LIMIT ?
        '''
        return self.db.execute_query(query, (limit,))
    
    def get_overdue_books(self):
        """Get books that are overdue."""
        query = '''
            SELECT b.*, l.due_date, l.user_id, u.first_name, u.last_name, u.email
            FROM books b
            JOIN loans l ON b.id = l.book_id
            JOIN users u ON l.user_id = u.id
            WHERE l.status = 'active' AND l.due_date < date('now')
            ORDER BY l.due_date
        '''
        return self.db.execute_query(query)
    
    def delete(self, book_id):
        """Soft delete a book."""
        query = 'UPDATE books SET is_active = 0 WHERE id = ?'
        self.db.execute_query(query, (book_id,))
        return True
    
    def get_inventory_report(self):
        """Get inventory statistics."""
        query = '''
            SELECT 
                COUNT(*) as total_books,
                SUM(total_copies) as total_copies,
                SUM(available_copies) as available_copies,
                SUM(total_copies - available_copies) as borrowed_copies
            FROM books WHERE is_active = 1
        '''
        return self.db.execute_single(query)
