#!/usr/bin/env python3
"""
Library Management System
A comprehensive library management application with web interface.
"""

from flask import Flask, render_template, request, redirect, url_for, flash, session
from werkzeug.security import generate_password_hash, check_password_hash
# Disable Flask-Limiter for deployment
LIMITER_AVAILABLE = False
print("Info: Rate limiting disabled for production deployment.")
import os
import sys
import secrets
from datetime import datetime, timedelta
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Determine environment
flask_env = os.getenv('FLASK_ENV', 'development')

# Add the app directory to the path
sys.path.append(os.path.join(os.path.dirname(__file__), 'app'))

from models.database import Database
from services.auth_service import AuthService
from services.book_service import BookService
from services.loan_service import LoanService
from services.user_service import UserService
from services.dashboard_service import DashboardService
from services.overdue_service import OverdueService

def create_app():
    """Create and configure the Flask application."""
    # Configure template and static directories
    template_dir = os.path.join(os.path.dirname(__file__), 'app', 'templates')
    static_dir = os.path.join(os.path.dirname(__file__), 'public')
    app = Flask(__name__, template_folder=template_dir, static_folder=static_dir)
    
    # Load configuration based on environment
    if flask_env == 'production':
        app.config.from_object('config.config.ProductionConfig')
    else:
        app.config.from_object('config.config.DevelopmentConfig')
    
    # Set secret key from environment or generate secure one
    secret_key = os.getenv('SECRET_KEY')
    if not secret_key:
        if flask_env == 'production':
            raise ValueError("SECRET_KEY environment variable must be set in production!")
        else:
            secret_key = secrets.token_urlsafe(32)
    app.config['SECRET_KEY'] = secret_key
    
    # Initialize rate limiting (if available)
    if LIMITER_AVAILABLE:
        limiter = Limiter(
            key_func=get_remote_address,
            default_limits=[os.getenv('RATELIMIT_DEFAULT', '100 per hour')]
        )
        limiter.init_app(app)
        app.limiter = limiter
    else:
        app.limiter = None
    
    # Initialize database
    db = Database()
    db.init_db()
    
    # Initialize services
    auth_service = AuthService(db)
    book_service = BookService(db)
    loan_service = LoanService(db)
    user_service = UserService(db)
    dashboard_service = DashboardService(db)
    overdue_service = OverdueService(db)
    
    # Store services in app context
    app.auth_service = auth_service
    app.book_service = book_service
    app.loan_service = loan_service
    app.user_service = user_service
    app.dashboard_service = dashboard_service
    app.overdue_service = overdue_service
    
    # Import and register blueprints
    from controllers.auth_controller import auth_bp
    from controllers.book_controller import book_bp
    from controllers.loan_controller import loan_bp
    from controllers.user_controller import user_bp
    from controllers.admin_controller import admin_bp
    from controllers.fines_controller import fines_bp
    
    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(book_bp, url_prefix='/books')
    app.register_blueprint(loan_bp, url_prefix='/loans')
    app.register_blueprint(user_bp, url_prefix='/users')
    app.register_blueprint(admin_bp, url_prefix='/admin')
    app.register_blueprint(fines_bp, url_prefix='/fines')
    
    # Process overdue loans before each request
    @app.before_request
    def process_overdue_loans():
        """Process overdue loans and create fines automatically."""
        # Only process if user is logged in and it's not a static file request
        if 'user_id' in session and not request.path.startswith('/public/'):
            try:
                overdue_service.process_overdue_loans()
            except Exception as e:
                print(f"Error processing overdue loans: {e}")
    
    # Add context processor to make overdue data available to all templates
    @app.context_processor
    def inject_overdue_data():
        """Inject overdue data into template context."""
        if 'user_id' in session and session.get('user_type') not in ['admin', 'librarian']:
            try:
                user_id = session['user_id']
                overdue_data = overdue_service.get_overdue_notification_data(user_id)
                return dict(user_overdue_data=overdue_data)
            except Exception as e:
                print(f"Error getting overdue data for context: {e}")
                return dict(user_overdue_data={})
        return dict(user_overdue_data={})
    
    @app.route('/')
    def index():
        """Enhanced dashboard with statistics and recommendations."""
        if 'user_id' not in session:
            return redirect(url_for('auth.login'))
        
        user_id = session['user_id']
        
        # Get comprehensive dashboard data
        recent_books = book_service.get_recent_books(limit=5)
        user_loans = loan_service.get_user_loans(user_id, limit=5)
        
        # Get user statistics
        user_stats, stats_error = dashboard_service.get_user_statistics(user_id)
        if stats_error:
            flash(f'Could not load statistics: {stats_error}', 'warning')
        
        # Get personalized recommendations
        recommendations, rec_error = dashboard_service.get_personalized_recommendations(user_id, limit=6)
        if rec_error:
            flash(f'Could not load recommendations: {rec_error}', 'warning')
        
        # Get popular books
        popular_books, pop_error = dashboard_service.get_popular_books(limit=5)
        if pop_error:
            flash(f'Could not load popular books: {pop_error}', 'warning')
        
        # Get reading goals progress
        reading_goals, goals_error = dashboard_service.get_reading_goals_progress(user_id)
        if goals_error:
            flash(f'Could not load reading goals: {goals_error}', 'warning')
        
        # Get quick actions
        quick_actions, actions_error = dashboard_service.get_quick_actions(user_id)
        if actions_error:
            flash(f'Could not load quick actions: {actions_error}', 'warning')
        
        return render_template('dashboard.html', 
                             recent_books=recent_books,
                             user_loans=user_loans,
                             user_stats=user_stats,
                             recommendations=recommendations,
                             popular_books=popular_books,
                             reading_goals=reading_goals,
                             quick_actions=quick_actions)
    
    @app.route('/style-guide')
    def style_guide():
        """Serve the style guide demo page."""
        try:
            with open(os.path.join(os.path.dirname(__file__), 'style-guide-demo.html'), 'r') as f:
                return f.read()
        except FileNotFoundError:
            return "Style guide demo page not found", 404
    
    
    @app.route('/css/library-flow.min.css')
    def serve_optimized_css():
        """Serve optimized production CSS"""
        css_file = os.path.join(app.static_folder, 'css', 'dist', 'library-flow.min.css')
        if os.path.exists(css_file):
            with open(css_file, 'r', encoding='utf-8') as f:
                response = make_response(f.read())
                response.headers['Content-Type'] = 'text/css'
                response.headers['Cache-Control'] = 'public, max-age=31536000'  # 1 year
                return response
        else:
            return "/* Optimized CSS not found */", 404

    @app.errorhandler(404)
    def not_found(error):
        return render_template('errors/404.html'), 404
    
    @app.errorhandler(500)
    def internal_error(error):
        return render_template('errors/500.html'), 500
    
    return app

if __name__ == '__main__':
    app = create_app()
    
    # Get configuration from environment
    debug = os.getenv('DEBUG', 'false').lower() == 'true'
    host = os.getenv('HOST', '0.0.0.0')
    port = int(os.getenv('PORT', 5000 if flask_env == 'production' else 5002))
    
    if flask_env == 'production':
        # In production, use gunicorn instead of development server
        print("Starting in production mode. Use gunicorn for better performance:")
        print(f"gunicorn --bind {host}:{port} --workers 4 app:app")
        app.run(debug=debug, host=host, port=port)
    else:
        app.run(debug=debug, host=host, port=port)
