from flask import Blueprint, render_template
from app import db
from app.models.models import Book, Movie, ReadStatus

stat_bp = Blueprint('stat', __name__)

@stat_bp.route('/stat')
def statistics():
    # 统计状态为"已完成"的书籍数量
    completed_books_count = Book.query.filter(
        Book.status == ReadStatus.FINISHED
    ).count()
    
    # 统计所有电影条目数量（无状态筛选）
    total_movies_count = Movie.query.count()
    
    # 传递 active_page 变量
    return render_template('stat.html', 
                           completed_books=completed_books_count,
                           total_movies=total_movies_count,
                           active_page='stat')  # 确保传递 active_page