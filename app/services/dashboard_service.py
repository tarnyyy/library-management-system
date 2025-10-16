#!/usr/bin/env python3
"""
Dashboard Service
Handles dashboard statistics, user analytics, and personalized recommendations.
"""

from datetime import datetime, timedelta
from collections import Counter
import random

class DashboardService:
    """Service for managing dashboard data and user analytics."""
    
    def __init__(self, db):
        self.db = db
    
    def get_user_statistics(self, user_id):
        """Get comprehensive user statistics for dashboard."""
        try:
            stats = {}
            
            # Total books borrowed (all time)
            total_borrowed = self.db.execute_single('''
                SELECT COUNT(*) as count FROM loans WHERE user_id = ?
            ''', (user_id,))
            stats['total_books_borrowed'] = total_borrowed['count'] if total_borrowed else 0
            
            # Currently active loans
            active_loans = self.db.execute_single('''
                SELECT COUNT(*) as count FROM loans 
                WHERE user_id = ? AND status = 'active'
            ''', (user_id,))
            stats['active_loans'] = active_loans['count'] if active_loans else 0
            
            # Books borrowed this month
            current_month = datetime.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            books_this_month = self.db.execute_single('''
                SELECT COUNT(*) as count FROM loans 
                WHERE user_id = ? AND loan_date >= ?
            ''', (user_id, current_month))
            stats['books_this_month'] = books_this_month['count'] if books_this_month else 0
            
            # Overdue books
            overdue_books = self.db.execute_single('''
                SELECT COUNT(*) as count FROM loans 
                WHERE user_id = ? AND status = 'overdue'
            ''', (user_id,))
            stats['overdue_books'] = overdue_books['count'] if overdue_books else 0
            
            # Reading streak (consecutive days with active loans)
            stats['reading_streak'] = self._calculate_reading_streak(user_id)
            
            # Favorite genre
            stats['favorite_genre'] = self._get_favorite_genre(user_id)
            
            # Total fines (unpaid)
            total_fines = self.db.execute_single('''
                SELECT SUM(f.amount) as total FROM fines f
                JOIN loans l ON f.loan_id = l.id
                WHERE l.user_id = ? AND f.status = 'unpaid'
            ''', (user_id,))
            stats['total_fines'] = float(total_fines['total']) if total_fines and total_fines['total'] else 0.0
            
            # Average reading time (days between loan and return)
            avg_reading_time = self.db.execute_single('''
                SELECT AVG(julianday(return_date) - julianday(loan_date)) as avg_days
                FROM loans 
                WHERE user_id = ? AND return_date IS NOT NULL
            ''', (user_id,))
            stats['avg_reading_time'] = int(avg_reading_time['avg_days']) if avg_reading_time and avg_reading_time['avg_days'] else 0
            
            return stats, None
            
        except Exception as e:
            return {}, f"Failed to get user statistics: {str(e)}"
    
    def get_personalized_recommendations(self, user_id, limit=6):
        """Get personalized book recommendations based on user history."""
        try:
            recommendations = []
            
            # Get user's borrowing history
            user_books = self.db.execute_query('''
                SELECT DISTINCT b.category_id, c.name as category_name
                FROM loans l
                JOIN books b ON l.book_id = b.id
                LEFT JOIN categories c ON b.category_id = c.id
                WHERE l.user_id = ? AND b.category_id IS NOT NULL
                ORDER BY l.loan_date DESC
                LIMIT 10
            ''', (user_id,))
            
            if user_books:
                # Get favorite categories
                favorite_categories = [book['category_id'] for book in user_books if book['category_id']]
                category_counter = Counter(favorite_categories)
                top_categories = [cat_id for cat_id, _ in category_counter.most_common(3)]
                
                # Find books in favorite categories that user hasn't borrowed
                for category_id in top_categories:
                    category_recommendations = self.db.execute_query('''
                        SELECT DISTINCT b.*, c.name as category_name
                        FROM books b
                        LEFT JOIN categories c ON b.category_id = c.id
                        WHERE b.category_id = ? 
                        AND b.available_copies > 0
                        AND b.id NOT IN (
                            SELECT DISTINCT book_id FROM loans WHERE user_id = ?
                        )
                        AND b.is_active = 1
                        ORDER BY b.date_added DESC
                        LIMIT ?
                    ''', (category_id, user_id, 2))
                    
                    recommendations.extend(category_recommendations)
            
            # If we don't have enough recommendations, add popular books
            if len(recommendations) < limit:
                popular_books = self.db.execute_query('''
                    SELECT b.*, c.name as category_name, 
                           COUNT(l.id) as borrow_count
                    FROM books b
                    LEFT JOIN categories c ON b.category_id = c.id
                    LEFT JOIN loans l ON b.id = l.book_id
                    WHERE b.available_copies > 0 
                    AND b.is_active = 1
                    AND b.id NOT IN (
                        SELECT DISTINCT book_id FROM loans WHERE user_id = ?
                    )
                    GROUP BY b.id
                    ORDER BY borrow_count DESC, b.date_added DESC
                    LIMIT ?
                ''', (user_id, limit - len(recommendations)))
                
                recommendations.extend(popular_books)
            
            # If still not enough, add newest books
            if len(recommendations) < limit:
                newest_books = self.db.execute_query('''
                    SELECT b.*, c.name as category_name
                    FROM books b
                    LEFT JOIN categories c ON b.category_id = c.id
                    WHERE b.available_copies > 0 
                    AND b.is_active = 1
                    AND b.id NOT IN (
                        SELECT DISTINCT book_id FROM loans WHERE user_id = ?
                    )
                    ORDER BY b.date_added DESC
                    LIMIT ?
                ''', (user_id, limit - len(recommendations)))
                
                recommendations.extend(newest_books)
            
            # Remove duplicates and limit results
            seen_ids = set()
            unique_recommendations = []
            for book in recommendations:
                if book['id'] not in seen_ids:
                    seen_ids.add(book['id'])
                    unique_recommendations.append(book)
                if len(unique_recommendations) >= limit:
                    break
            
            return unique_recommendations, None
            
        except Exception as e:
            return [], f"Failed to get recommendations: {str(e)}"
    
    def get_popular_books(self, limit=5):
        """Get most popular books based on borrowing frequency."""
        try:
            popular_books = self.db.execute_query('''
                SELECT b.*, c.name as category_name, 
                       COUNT(l.id) as borrow_count,
                       COUNT(l.id) as popularity_score
                FROM books b
                LEFT JOIN categories c ON b.category_id = c.id
                LEFT JOIN loans l ON b.id = l.book_id
                WHERE b.is_active = 1
                GROUP BY b.id
                ORDER BY borrow_count DESC, b.date_added DESC
                LIMIT ?
            ''', (limit,))
            
            return popular_books, None
            
        except Exception as e:
            return [], f"Failed to get popular books: {str(e)}"
    
    def get_reading_goals_progress(self, user_id):
        """Calculate reading goals progress."""
        try:
            # Default goal: 1 book per month
            current_year = datetime.now().year
            current_month = datetime.now().month
            
            # Books read this year
            books_this_year = self.db.execute_single('''
                SELECT COUNT(*) as count FROM loans 
                WHERE user_id = ? 
                AND strftime('%Y', loan_date) = ?
                AND return_date IS NOT NULL
            ''', (user_id, str(current_year)))
            
            books_read_this_year = books_this_year['count'] if books_this_year else 0
            
            # Books read this month
            current_month_start = datetime.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            books_this_month = self.db.execute_single('''
                SELECT COUNT(*) as count FROM loans 
                WHERE user_id = ? 
                AND loan_date >= ?
                AND return_date IS NOT NULL
            ''', (user_id, current_month_start))
            
            books_read_this_month = books_this_month['count'] if books_this_month else 0
            
            # Calculate progress
            yearly_goal = 12  # 12 books per year
            monthly_goal = 1   # 1 book per month
            
            yearly_progress = min(100, int((books_read_this_year / yearly_goal) * 100))
            monthly_progress = min(100, int((books_read_this_month / monthly_goal) * 100))
            
            return {
                'yearly_goal': yearly_goal,
                'books_read_this_year': books_read_this_year,
                'yearly_progress': yearly_progress,
                'monthly_goal': monthly_goal,
                'books_read_this_month': books_read_this_month,
                'monthly_progress': monthly_progress
            }, None
            
        except Exception as e:
            return {}, f"Failed to calculate reading goals: {str(e)}"
    
    def _calculate_reading_streak(self, user_id):
        """Calculate consecutive days with active loans."""
        try:
            # Get all loan dates for the user
            loans = self.db.execute_query('''
                SELECT DISTINCT DATE(loan_date) as loan_date
                FROM loans 
                WHERE user_id = ?
                ORDER BY loan_date DESC
                LIMIT 30
            ''', (user_id,))
            
            if not loans:
                return 0
            
            # Convert to dates and calculate streak
            loan_dates = [datetime.strptime(loan['loan_date'], '%Y-%m-%d').date() for loan in loans]
            
            streak = 0
            current_date = datetime.now().date()
            
            # Check consecutive days from today backwards
            for i in range(30):  # Check last 30 days
                check_date = current_date - timedelta(days=i)
                if check_date in loan_dates:
                    streak += 1
                else:
                    break
            
            return streak
            
        except Exception as e:
            return 0
    
    def _get_favorite_genre(self, user_id):
        """Get user's most borrowed genre/category."""
        try:
            favorite = self.db.execute_single('''
                SELECT c.name, COUNT(*) as count
                FROM loans l
                JOIN books b ON l.book_id = b.id
                JOIN categories c ON b.category_id = c.id
                WHERE l.user_id = ?
                GROUP BY c.id
                ORDER BY count DESC
                LIMIT 1
            ''', (user_id,))
            
            return favorite['name'] if favorite else 'Not determined'
            
        except Exception as e:
            return 'Unknown'
    
    def get_quick_actions(self, user_id):
        """Get personalized quick actions for the user."""
        try:
            actions = []
            
            # Check for overdue books
            overdue_count = self.db.execute_single('''
                SELECT COUNT(*) as count FROM loans 
                WHERE user_id = ? AND status = 'overdue'
            ''', (user_id,))
            
            if overdue_count and overdue_count['count'] > 0:
                actions.append({
                    'title': f'Return {overdue_count["count"]} Overdue Book(s)',
                    'icon': 'fas fa-exclamation-triangle',
                    'color': 'danger',
                    'url': '/loans/?status=overdue'
                })
            
            # Check for books due soon
            due_soon = self.db.execute_single('''
                SELECT COUNT(*) as count FROM loans 
                WHERE user_id = ? AND status = 'active'
                AND date(due_date) <= date('now', '+3 days')
            ''', (user_id,))
            
            if due_soon and due_soon['count'] > 0:
                actions.append({
                    'title': f'Renew {due_soon["count"]} Book(s) Due Soon',
                    'icon': 'fas fa-redo',
                    'color': 'warning',
                    'url': '/loans/'
                })
            
            # Check unpaid fines
            unpaid_fines = self.db.execute_single('''
                SELECT SUM(f.amount) as total FROM fines f
                JOIN loans l ON f.loan_id = l.id
                WHERE l.user_id = ? AND f.status = 'unpaid'
            ''', (user_id,))
            
            if unpaid_fines and unpaid_fines['total'] and unpaid_fines['total'] > 0:
                actions.append({
                    'title': f'Pay ${unpaid_fines["total"]:.2f} in Fines',
                    'icon': 'fas fa-dollar-sign',
                    'color': 'info',
                    'url': '/loans/'
                })
            
            # If no urgent actions, suggest browsing
            if not actions:
                actions.append({
                    'title': 'Discover New Books',
                    'icon': 'fas fa-search',
                    'color': 'primary',
                    'url': '/books/'
                })
            
            return actions, None
            
        except Exception as e:
            return [], f"Failed to get quick actions: {str(e)}"
