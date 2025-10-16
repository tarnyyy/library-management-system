from models.book import Book
from models.user import User

class BookService:
    """Service for managing book operations and inventory."""
    
    def __init__(self, db):
        self.db = db
        self.book_model = Book(db)
        self.user_model = User(db)
    
    def add_book(self, title, isbn=None, authors=None, publisher_name=None, **kwargs):
        """Add a new book to the library inventory."""
        try:
            # Check if ISBN already exists
            if isbn and self.book_model.get_by_isbn(isbn):
                return None, "A book with this ISBN already exists."
            
            # Handle publisher
            publisher_id = None
            if publisher_name:
                publisher_id = self._get_or_create_publisher(publisher_name.strip())
                kwargs['publisher_id'] = publisher_id
            
            # Create the book
            book_id = self.book_model.create(title=title, isbn=isbn, **kwargs)
            
            # Handle authors
            if authors:
                author_names = [name.strip() for name in authors if name.strip()]
                for author_name in author_names:
                    author_id = self._get_or_create_author(author_name)
                    self.book_model.add_author(book_id, author_id)
            
            book = self.book_model.get_by_id(book_id)
            return book, None
            
        except Exception as e:
            return None, f"Failed to add book: {str(e)}"
    
    def update_book(self, book_id, authors=None, publisher_name=None, **kwargs):
        """Update book information."""
        try:
            # Handle publisher
            if publisher_name:
                publisher_id = self._get_or_create_publisher(publisher_name.strip())
                kwargs['publisher_id'] = publisher_id
            
            # Update book details
            success = self.book_model.update(book_id, **kwargs)
            if not success:
                return None, "Failed to update book."
            
            # Update authors if provided
            if authors is not None:
                # Remove existing authors
                current_authors = self.book_model.get_authors(book_id)
                for author in current_authors:
                    self.book_model.remove_author(book_id, author['id'])
                
                # Add new authors
                author_names = [name.strip() for name in authors if name.strip()]
                for author_name in author_names:
                    author_id = self._get_or_create_author(author_name)
                    self.book_model.add_author(book_id, author_id)
            
            book = self.book_model.get_by_id(book_id)
            return book, None
            
        except Exception as e:
            return None, f"Failed to update book: {str(e)}"
    
    def delete_book(self, book_id):
        """Soft delete a book."""
        try:
            # Check if book has active loans
            active_loans = self.db.execute_query(
                "SELECT COUNT(*) as count FROM loans WHERE book_id = ? AND status = 'active'",
                (book_id,)
            )
            
            if active_loans and active_loans[0]['count'] > 0:
                return False, "Cannot delete book with active loans."
            
            success = self.book_model.delete(book_id)
            return success, None if success else "Failed to delete book."
            
        except Exception as e:
            return False, f"Failed to delete book: {str(e)}"
    
    def search_books(self, search_term, category_id=None, available_only=False, limit=50):
        """Search books by title, author, or ISBN."""
        try:
            if available_only:
                # Custom query for available books only
                query = '''
                    SELECT DISTINCT b.*, c.name as category_name, p.name as publisher_name,
                           GROUP_CONCAT(a.first_name || ' ' || a.last_name, ', ') as authors
                    FROM books b
                    LEFT JOIN categories c ON b.category_id = c.id
                    LEFT JOIN publishers p ON b.publisher_id = p.id
                    LEFT JOIN book_authors ba ON b.id = ba.book_id
                    LEFT JOIN authors a ON ba.author_id = a.id
                    WHERE b.is_active = 1 AND b.available_copies > 0 AND (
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
                
                books = self.db.execute_query(query, params)
            else:
                books = self.book_model.search(search_term, category_id, limit)
            
            return books, None
            
        except Exception as e:
            return [], f"Search failed: {str(e)}"
    
    def get_book_details(self, book_id):
        """Get detailed book information including availability and loan history."""
        try:
            book = self.book_model.get_by_id(book_id)
            if not book:
                return None, "Book not found."
            
            # Get current loans
            current_loans = self.db.execute_query('''
                SELECT l.*, u.first_name, u.last_name, u.email
                FROM loans l
                JOIN users u ON l.user_id = u.id
                WHERE l.book_id = ? AND l.status = 'active'
                ORDER BY l.due_date
            ''', (book_id,))
            
            # Get reservation count
            reservations = self.db.execute_single('''
                SELECT COUNT(*) as count FROM reservations 
                WHERE book_id = ? AND status = 'active'
            ''', (book_id,))
            
            book_details = {
                'book': dict(book),
                'current_loans': [dict(loan) for loan in current_loans],
                'active_reservations': reservations['count'] if reservations else 0,
                'is_available': book['available_copies'] > 0
            }
            
            return book_details, None
            
        except Exception as e:
            return None, f"Failed to get book details: {str(e)}"
    
    def get_popular_books(self, limit=10):
        """Get most popular books based on loan frequency."""
        try:
            books = self.book_model.get_popular_books(limit)
            return books, None
        except Exception as e:
            return [], f"Failed to get popular books: {str(e)}"
    
    def get_all_books(self, category_id=None, available_only=False, limit=20, offset=0):
        """Get all books with optional filtering."""
        try:
            query = '''
                SELECT DISTINCT b.*, c.name as category_name, p.name as publisher_name,
                       GROUP_CONCAT(a.first_name || ' ' || a.last_name, ', ') as authors
                FROM books b
                LEFT JOIN categories c ON b.category_id = c.id
                LEFT JOIN publishers p ON b.publisher_id = p.id
                LEFT JOIN book_authors ba ON b.id = ba.book_id
                LEFT JOIN authors a ON ba.author_id = a.id
                WHERE b.is_active = 1
            '''
            params = []
            
            if available_only:
                query += ' AND b.available_copies > 0'
            
            if category_id:
                query += ' AND b.category_id = ?'
                params.append(category_id)
            
            query += ' GROUP BY b.id ORDER BY b.title LIMIT ? OFFSET ?'
            params.extend([limit, offset])
            
            books = self.db.execute_query(query, params)
            return books, None
            
        except Exception as e:
            return [], f"Failed to get books: {str(e)}"
    
    def get_recent_books(self, limit=10):
        """Get recently added books."""
        try:
            books = self.book_model.get_recent_books(limit)
            return books, None
        except Exception as e:
            return [], f"Failed to get recent books: {str(e)}"
    
    def get_overdue_books(self):
        """Get books that are overdue."""
        try:
            books = self.book_model.get_overdue_books()
            return books, None
        except Exception as e:
            return [], f"Failed to get overdue books: {str(e)}"
    
    def update_inventory(self, book_id, total_copies, available_copies=None):
        """Update book inventory counts."""
        try:
            book = self.book_model.get_by_id(book_id)
            if not book:
                return False, "Book not found."
            
            # Calculate available copies if not provided
            if available_copies is None:
                current_borrowed = book['total_copies'] - book['available_copies']
                available_copies = max(0, total_copies - current_borrowed)
            
            # Validate that available copies don't exceed total copies
            if available_copies > total_copies:
                available_copies = total_copies
            
            success = self.book_model.update_copies(book_id, total_copies, available_copies)
            return success, None if success else "Failed to update inventory."
            
        except Exception as e:
            return False, f"Failed to update inventory: {str(e)}"
    
    def get_inventory_report(self):
        """Get comprehensive inventory statistics."""
        try:
            # Basic inventory stats
            inventory = self.book_model.get_inventory_report()
            
            # Category breakdown
            category_stats = self.db.execute_query('''
                SELECT c.name, COUNT(b.id) as book_count, 
                       SUM(b.total_copies) as total_copies,
                       SUM(b.available_copies) as available_copies
                FROM categories c
                LEFT JOIN books b ON c.id = b.category_id AND b.is_active = 1
                GROUP BY c.id, c.name
                ORDER BY book_count DESC
            ''')
            
            # Most borrowed books this month
            popular_this_month = self.db.execute_query('''
                SELECT b.title, b.isbn, COUNT(l.id) as loan_count
                FROM books b
                JOIN loans l ON b.id = l.book_id
                WHERE l.loan_date >= date('now', 'start of month')
                GROUP BY b.id
                ORDER BY loan_count DESC
                LIMIT 10
            ''')
            
            report = {
                'inventory': dict(inventory) if inventory else {},
                'by_category': [dict(row) for row in category_stats],
                'popular_this_month': [dict(row) for row in popular_this_month]
            }
            
            return report, None
            
        except Exception as e:
            return {}, f"Failed to generate inventory report: {str(e)}"
    
    def check_availability(self, book_id, user_id=None):
        """Check if book is available for borrowing."""
        try:
            book = self.book_model.get_by_id(book_id)
            if not book:
                return False, "Book not found."
            
            if book['available_copies'] <= 0:
                # Check if there are reservations
                reservations = self.db.execute_single('''
                    SELECT COUNT(*) as count FROM reservations 
                    WHERE book_id = ? AND status = 'active'
                ''', (book_id,))
                
                reservation_count = reservations['count'] if reservations else 0
                
                if reservation_count > 0:
                    if user_id:
                        # Check if user has a reservation
                        user_reservation = self.db.execute_single('''
                            SELECT id FROM reservations 
                            WHERE book_id = ? AND user_id = ? AND status = 'active'
                            ORDER BY reservation_date LIMIT 1
                        ''', (book_id, user_id))
                        
                        if user_reservation:
                            return True, "Available due to your reservation."
                    
                    return False, f"Not available. {reservation_count} reservations ahead."
                else:
                    return False, "Not available. All copies are currently borrowed."
            
            return True, "Available for borrowing."
            
        except Exception as e:
            return False, f"Failed to check availability: {str(e)}"
    
    def get_book_recommendations(self, user_id, limit=5):
        """Get book recommendations based on user's borrowing history."""
        try:
            # Get user's borrowing categories
            user_categories = self.db.execute_query('''
                SELECT b.category_id, COUNT(*) as frequency
                FROM loans l
                JOIN books b ON l.book_id = b.id
                WHERE l.user_id = ?
                GROUP BY b.category_id
                ORDER BY frequency DESC
                LIMIT 3
            ''', (user_id,))
            
            if not user_categories:
                # Return popular books if user has no history
                return self.get_popular_books(limit)
            
            # Get recommendations from user's preferred categories
            category_ids = [str(cat['category_id']) for cat in user_categories if cat['category_id']]
            
            if not category_ids:
                return self.get_popular_books(limit)
            
            query = f'''
                SELECT b.*, c.name as category_name, p.name as publisher_name,
                       GROUP_CONCAT(a.first_name || ' ' || a.last_name, ', ') as authors,
                       COUNT(l.id) as popularity
                FROM books b
                LEFT JOIN categories c ON b.category_id = c.id
                LEFT JOIN publishers p ON b.publisher_id = p.id
                LEFT JOIN book_authors ba ON b.id = ba.book_id
                LEFT JOIN authors a ON ba.author_id = a.id
                LEFT JOIN loans l ON b.id = l.book_id
                WHERE b.is_active = 1 AND b.available_copies > 0 
                AND b.category_id IN ({','.join(['?'] * len(category_ids))})
                AND b.id NOT IN (
                    SELECT book_id FROM loans WHERE user_id = ?
                )
                GROUP BY b.id
                ORDER BY popularity DESC, b.date_added DESC
                LIMIT ?
            '''
            
            params = category_ids + [user_id, limit]
            recommendations = self.db.execute_query(query, params)
            
            return recommendations, None
            
        except Exception as e:
            return [], f"Failed to get recommendations: {str(e)}"
    
    def _get_or_create_author(self, author_name):
        """Get existing author or create new one."""
        try:
            # Try to parse first and last name
            name_parts = author_name.strip().split(' ', 1)
            if len(name_parts) == 1:
                first_name = name_parts[0]
                last_name = ''
            else:
                first_name = name_parts[0]
                last_name = name_parts[1]
            
            # Check if author already exists
            existing = self.db.execute_single('''
                SELECT id FROM authors 
                WHERE first_name = ? AND last_name = ?
            ''', (first_name, last_name))
            
            if existing:
                return existing['id']
            
            # Create new author with direct connection handling
            import sqlite3
            conn = sqlite3.connect(self.db.db_path)
            cursor = conn.cursor()
            try:
                cursor.execute('''
                    INSERT INTO authors (first_name, last_name) 
                    VALUES (?, ?)
                ''', (first_name, last_name))
                author_id = cursor.lastrowid
                conn.commit()
                return author_id
            finally:
                conn.close()
            
        except Exception as e:
            # Return None if author creation fails
            return None
    
    def _get_or_create_publisher(self, publisher_name):
        """Get existing publisher or create new one."""
        try:
            # Check if publisher already exists
            existing = self.db.execute_single('''
                SELECT id FROM publishers WHERE name = ?
            ''', (publisher_name,))
            
            if existing:
                return existing['id']
            
            # Create new publisher with direct connection handling
            import sqlite3
            conn = sqlite3.connect(self.db.db_path)
            cursor = conn.cursor()
            try:
                cursor.execute('''
                    INSERT INTO publishers (name) VALUES (?)
                ''', (publisher_name,))
                publisher_id = cursor.lastrowid
                conn.commit()
                return publisher_id
            finally:
                conn.close()
            
        except Exception as e:
            # Return None if publisher creation fails
            return None
