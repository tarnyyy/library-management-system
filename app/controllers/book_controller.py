from flask import Blueprint, render_template, request, redirect, url_for, flash, session, current_app, jsonify

book_bp = Blueprint('books', __name__)

@book_bp.route('/')
def index():
    """List all books with pagination."""
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
    
    page = request.args.get('page', 1, type=int)
    per_page = 12  # Show 12 books per page for better grid layout
    search = request.args.get('search', '')
    category_id = request.args.get('category', type=int)
    available_only = request.args.get('available_only', False, type=bool)
    
    if search:
        books, error = current_app.book_service.search_books(
            search, category_id, available_only, limit=per_page * 10  # Allow more results for search
        )
        # For search, we don't implement pagination to keep it simple
        total_books = len(books) if books else 0
        total_pages = 1
        current_page = 1
    else:
        # Get total count for pagination
        from models.database import Database
        db = Database()
        
        # Build count query
        count_query = 'SELECT COUNT(*) as count FROM books b WHERE b.is_active = 1'
        count_params = []
        
        if available_only:
            count_query += ' AND b.available_copies > 0'
        
        if category_id:
            count_query += ' AND b.category_id = ?'
            count_params.append(category_id)
        
        total_result = db.execute_single(count_query, count_params)
        total_books = total_result['count'] if total_result else 0
        total_pages = max(1, (total_books + per_page - 1) // per_page)  # Ceiling division
        current_page = min(page, total_pages)  # Ensure current page is valid
        
        # Get books for current page
        books, error = current_app.book_service.get_all_books(
            category_id, available_only, limit=per_page, offset=(current_page-1)*per_page
        )
    
    if error:
        flash(error or 'Failed to load books.', 'error')
        books = []
    
    # Get categories for filter
    from models.database import Database
    db = Database()
    categories = db.execute_query('SELECT * FROM categories ORDER BY name')
    
    # Pagination info
    has_prev = current_page > 1
    has_next = current_page < total_pages
    prev_num = current_page - 1 if has_prev else None
    next_num = current_page + 1 if has_next else None
    
    # Page range for pagination display (show 5 pages around current)
    page_start = max(1, current_page - 2)
    page_end = min(total_pages + 1, current_page + 3)
    page_range = list(range(page_start, page_end))
    
    pagination = {
        'total': total_books,
        'pages': total_pages,
        'page': current_page,
        'per_page': per_page,
        'has_prev': has_prev,
        'has_next': has_next,
        'prev_num': prev_num,
        'next_num': next_num,
        'page_range': page_range
    }
    
    return render_template('books/index.html', 
                         books=books, 
                         categories=categories,
                         search=search, 
                         selected_category=category_id, 
                         available_only=available_only,
                         pagination=pagination)

@book_bp.route('/<int:book_id>')
def detail(book_id):
    """Book detail page."""
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
    
    book_details, error = current_app.book_service.get_book_details(book_id)
    
    if error:
        flash(error or 'Failed to load book details.', 'error')
        return redirect(url_for('books.index'))
    
    # Check availability for current user
    is_available, availability_msg = current_app.book_service.check_availability(
        book_id, session['user_id']
    )
    
    return render_template('books/detail.html', 
                         book_details=book_details,
                         is_available=is_available,
                         availability_msg=availability_msg)

@book_bp.route('/search')
def search():
    """Search books."""
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
    
    return render_template('books/search.html')

@book_bp.route('/api/search')
def api_search():
    """API endpoint for book search."""
    if 'user_id' not in session:
        return jsonify({'error': 'Authentication required'}), 401
    
    search_term = request.args.get('q', '')
    category_id = request.args.get('category', type=int)
    available_only = request.args.get('available_only', False, type=bool)
    
    if not search_term:
        return jsonify({'books': []})
    
    books, error = current_app.book_service.search_books(
        search_term, category_id, available_only, limit=10
    )
    
    if error:
        return jsonify({'error': error}), 400
    
    return jsonify({'books': [dict(book) for book in books]})

@book_bp.route('/borrow/<int:book_id>', methods=['POST'])
def borrow(book_id):
    """Borrow a book."""
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
    
    user_id = session['user_id']
    librarian_id = session.get('user_id') if session.get('user_type') in ['librarian', 'admin'] else None
    
    # Get loan duration from form (for basic users) or use None for admin/librarian
    loan_days = None
    if session.get('user_type') not in ['admin', 'librarian']:
        loan_days = request.form.get('loan_days', type=int)
        # Validate loan duration for basic users (1-7 days)
        if loan_days is not None and (loan_days < 1 or loan_days > 7):
            flash('Invalid loan duration. Please select between 1-7 days.', 'error')
            return redirect(url_for('books.detail', book_id=book_id))
    
    loan, error = current_app.loan_service.borrow_book(user_id, book_id, librarian_id, loan_days)
    
    if loan:
        flash('Book borrowed successfully!', 'success')
    else:
        flash(error or 'Failed to borrow book.', 'error')
    
    return redirect(url_for('books.detail', book_id=book_id))

@book_bp.route('/add', methods=['GET', 'POST'])
def add_book():
    """Add a new book (Admin/Librarian only)."""
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
    
    if session.get('user_type') not in ['admin', 'librarian']:
        flash('Access denied. Admin or Librarian privileges required.', 'error')
        return redirect(url_for('books.index'))
    
    if request.method == 'POST':
        # Get form data
        title = request.form.get('title')
        isbn = request.form.get('isbn')
        subtitle = request.form.get('subtitle')
        author_names = request.form.get('authors', '').split(',')
        category_id = request.form.get('category_id', type=int)
        publisher_name = request.form.get('publisher')
        publication_year = request.form.get('publication_year', type=int)
        pages = request.form.get('pages', type=int)
        language = request.form.get('language', 'English')
        description = request.form.get('description')
        location_shelf = request.form.get('location_shelf')
        total_copies = request.form.get('total_copies', 1, type=int)
        
        if not title:
            flash('Title is required.', 'error')
            return render_template('books/add.html', 
                                 categories=get_categories(),
                                 publishers=get_publishers())
        
        # Use book service to add the book
        book, error = current_app.book_service.add_book(
            title=title,
            isbn=isbn,
            subtitle=subtitle,
            authors=author_names,
            category_id=category_id,
            publisher_name=publisher_name,
            publication_year=publication_year,
            pages=pages,
            language=language,
            description=description,
            location_shelf=location_shelf,
            total_copies=total_copies
        )
        
        if book:
            flash(f'Book "{title}" added successfully!', 'success')
            return redirect(url_for('books.detail', book_id=book['id']))
        else:
            flash(error or 'Failed to add book.', 'error')
    
    return render_template('books/add.html', 
                         categories=get_categories(),
                         publishers=get_publishers())

@book_bp.route('/edit/<int:book_id>', methods=['GET', 'POST'])
def edit_book(book_id):
    """Edit a book (Admin/Librarian only)."""
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
    
    if session.get('user_type') not in ['admin', 'librarian']:
        flash('Access denied. Admin or Librarian privileges required.', 'error')
        return redirect(url_for('books.detail', book_id=book_id))
    
    # Get existing book details
    book_details, error = current_app.book_service.get_book_details(book_id)
    if error or not book_details:
        flash('Book not found.', 'error')
        return redirect(url_for('books.index'))
    
    if request.method == 'POST':
        # Get form data
        title = request.form.get('title')
        isbn = request.form.get('isbn')
        subtitle = request.form.get('subtitle')
        author_names = request.form.get('authors', '').split(',')
        category_id = request.form.get('category_id', type=int)
        publisher_name = request.form.get('publisher')
        publication_year = request.form.get('publication_year', type=int)
        pages = request.form.get('pages', type=int)
        language = request.form.get('language', 'English')
        description = request.form.get('description')
        location_shelf = request.form.get('location_shelf')
        total_copies = request.form.get('total_copies', type=int)
        
        if not title:
            flash('Title is required.', 'error')
            return render_template('books/edit.html', 
                                 book=book_details['book'],
                                 categories=get_categories(),
                                 publishers=get_publishers())
        
        # Use book service to update the book
        updated_book, error = current_app.book_service.update_book(
            book_id=book_id,
            title=title,
            isbn=isbn,
            subtitle=subtitle,
            authors=author_names,
            category_id=category_id,
            publisher_name=publisher_name,
            publication_year=publication_year,
            pages=pages,
            language=language,
            description=description,
            location_shelf=location_shelf,
            total_copies=total_copies
        )
        
        if updated_book:
            flash(f'Book "{title}" updated successfully!', 'success')
            return redirect(url_for('books.detail', book_id=book_id))
        else:
            flash(error or 'Failed to update book.', 'error')
    
    return render_template('books/edit.html', 
                         book=book_details['book'],
                         categories=get_categories(),
                         publishers=get_publishers())

@book_bp.route('/delete/<int:book_id>', methods=['POST'])
def delete_book(book_id):
    """Delete a book (Admin only)."""
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
    
    if session.get('user_type') != 'admin':
        flash('Access denied. Admin privileges required.', 'error')
        return redirect(url_for('books.detail', book_id=book_id))
    
    success, error = current_app.book_service.delete_book(book_id)
    
    if success:
        flash('Book deleted successfully.', 'success')
        return redirect(url_for('books.index'))
    else:
        flash(error or 'Failed to delete book.', 'error')
        return redirect(url_for('books.detail', book_id=book_id))

@book_bp.route('/manage')
def manage():
    """Book management dashboard (Admin/Librarian only)."""
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
    
    if session.get('user_type') not in ['admin', 'librarian']:
        flash('Access denied. Admin or Librarian privileges required.', 'error')
        return redirect(url_for('books.index'))
    
    # Get books with filters
    search = request.args.get('search', '')
    category_id = request.args.get('category', type=int)
    status = request.args.get('status', 'all')  # all, available, borrowed, low_stock
    
    # Apply filters based on status
    if status == 'available':
        books, error = current_app.book_service.get_all_books(
            category_id=category_id, available_only=True, limit=50
        )
    elif status == 'low_stock':
        # Get books with less than 2 available copies
        from models.database import Database
        db = Database()
        books = db.execute_query('''
            SELECT b.*, c.name as category_name, p.name as publisher_name
            FROM books b
            LEFT JOIN categories c ON b.category_id = c.id
            LEFT JOIN publishers p ON b.publisher_id = p.id
            WHERE b.is_active = 1 AND b.available_copies < 2
            ORDER BY b.available_copies, b.title
        ''')
        error = None
    else:
        books, error = current_app.book_service.get_all_books(
            category_id=category_id, limit=50
        )
    
    if search and books:
        # Filter books by search term
        books = [book for book in books if 
                search.lower() in book['title'].lower() or 
                (book.get('authors') and search.lower() in book['authors'].lower()) or
                (book.get('isbn') and search in book['isbn'])]
    
    if error:
        flash(error or 'Failed to load books for management.', 'error')
        books = []
    
    return render_template('books/manage.html', 
                         books=books, 
                         categories=get_categories(),
                         search=search,
                         selected_category=category_id,
                         selected_status=status)

def get_categories():
    """Helper function to get all categories."""
    from models.database import Database
    db = Database()
    return db.execute_query('SELECT * FROM categories ORDER BY name')

def get_publishers():
    """Helper function to get all publishers."""
    from models.database import Database
    db = Database()
    return db.execute_query('SELECT * FROM publishers ORDER BY name')
