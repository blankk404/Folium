from flask import Blueprint, render_template, redirect, url_for, request, flash, session,jsonify
from werkzeug.utils import secure_filename
import os
from datetime import datetime
from app import db
from app.models.models import Book,User,Book_Review,ReadStatus
import uuid
from app.utils.douban_cover import crawl_cover  # ❶ 导入爬虫函数

# 定义允许的文件扩展名
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

# 检查文件扩展名是否允许
def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

books_bp = Blueprint('books', __name__)

@books_bp.route('/get_books', methods=['GET'])
def get_books():
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': '请先登录'}), 401
    
    # 新增：获取当前用户及收藏的书籍ID列表
    user = User.query.get(session['user_id'])
    favorite_book_ids = [book.id for book in user.favorites_book]  # 收藏的书籍ID列表
    
    # 查询用户的书籍及关联的评论
    books = Book.query.filter_by(user_id=session['user_id']).all()
    books_data = []
    
    for book in books:
        # 获取书籍对应的评论（如果存在）
        review = Book_Review.query.filter_by(book_id=book.id, user_id=session['user_id']).first()
        
        books_data.append({
            'id': book.id,
            'title': book.title,
            'author': book.author,
            'start_time': book.start_time.isoformat(),
            'finish_time': book.finish_time.isoformat() if book.finish_time else None,
            'front_cover': book.front_cover,
            'status': book.status.value,
            'rating': review.rating if review else None,
            'comment': review.comment if review else None,
            'note': book.note,
            # 新增：判断当前书籍是否在用户的收藏列表中
            'is_favorite': book.id in favorite_book_ids  
        })
    
    return jsonify({'books': books_data})

@books_bp.route('/add_book', methods=['GET','POST'])
def add_book():
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': '请先登录'}), 401
    
    user = User.query.get(session['user_id'])
    if not user:
        return jsonify({'success': False, 'message': '用户不存在'}), 404
    
    ####
    front_cover = None

    # ❸ 先获取表单数据（必须提前拿书名，供爬虫使用）
    title = request.form.get('title')
    author = request.form.get('author')
    start_time_str = request.form.get('start_time')
    
    # 处理封面上传
    if 'cover' in request.files:
        file = request.files['cover']
        if file and file.filename and allowed_file(file.filename):
            # 生成安全的文件名（使用原始扩展名）
            filename = secure_filename(file.filename)
            # 添加唯一标识符，避免文件名冲突
            file_ext = os.path.splitext(filename)[1]
            unique_filename = f"cover_{user.id}_{uuid.uuid4().hex}{file_ext}"
            
            # 确保目录存在
            upload_folder = os.path.join('app', 'static', 'images', 'book_covers')
            os.makedirs(upload_folder, exist_ok=True)
            
            # 保存文件
            file_path = os.path.join(upload_folder, unique_filename)
            file.save(file_path)
            
            # 设置封面路径 - 这里只存储文件名，不包含路径
            front_cover = unique_filename
        # ❺ 若用户未上传，调用爬虫（用表单书名作为关键词）

    #### 
    if not front_cover and title:  # 书名存在才爬取
        crawled_filename = crawl_cover(title)
        if crawled_filename:
            front_cover = crawled_filename  # 记录爬虫获取的文件名

    # 获取表单数据
    title = request.form.get('title')
    author = request.form.get('author')
    start_time_str = request.form.get('start_time')
    
    if not all([title, author, start_time_str]):
        return jsonify({'success': False, 'message': '缺少必要字段'}), 400
    
    try:
        start_time = datetime.strptime(start_time_str, '%Y-%m-%d')
    except ValueError:
        return jsonify({'success': False, 'message': '日期格式不正确'}), 400

    # 创建新书
    new_book = Book(
        title=title,
        author=author,
        start_time=start_time,
        front_cover=front_cover,  # 存储文件名
        user_id=session['user_id']
    )
    
    try:
        db.session.add(new_book)
        db.session.commit()
        return jsonify({'success': True, 'message': '添加成功'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': f'添加失败: {str(e)}'}), 500
    
####
@books_bp.route('/update_book_status/<int:book_id>', methods=['POST'])
def update_book_status(book_id):
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': '请先登录'}), 401
    
    book = Book.query.filter_by(id=book_id, user_id=session['user_id']).first()
    if not book:
        return jsonify({'success': False, 'message': '书籍不存在'}), 404
    
    status = request.json.get('status')
    if not status in [s.value for s in ReadStatus]:
        return jsonify({'success': False, 'message': '无效的状态'}), 400
    
    # 修改状态处理部分
    book.status = ReadStatus(status)
    
    if status == ReadStatus.FINISHED.value:
        # 处理完成时间
        finish_time_str = request.json.get('finish_time')
        if finish_time_str:
            try:
                book.finish_time = datetime.strptime(finish_time_str, '%Y-%m-%d')
            except ValueError:
                return jsonify({'success': False, 'message': '完成时间格式不正确'}), 400
        else:
            book.finish_time = datetime.utcnow()  # 默认使用当前时间
        
        # 处理评分和评论 - 修复部分
        rating = request.json.get('rating')
        comment = request.json.get('comment', '')  # 确保获取不到时默认为空字符串而非undefined
        
        if rating:
            # 检查是否已有评论
            review = Book_Review.query.filter_by(book_id=book_id, user_id=session['user_id']).first()
            if review:
                review.rating = rating
                # 只有当提交了新评论时才更新，否则保持原有评论
                if comment is not None and comment != '':
                    review.comment = comment
            else:
                new_review = Book_Review(
                    book_id=book_id,
                    user_id=session['user_id'],
                    rating=rating,
                    comment=comment
                )
                db.session.add(new_review)
    
    try:
        db.session.commit()
        return jsonify({'success': True, 'message': '状态更新成功'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': f'更新失败: {str(e)}'}), 500



# 修改书籍信息路由
@books_bp.route('/update_book/<int:book_id>', methods=['POST'])
def update_book(book_id):
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': '请先登录'}), 401
    
    book = Book.query.filter_by(id=book_id, user_id=session['user_id']).first()
    if not book:
        return jsonify({'success': False, 'message': '书籍不存在'}), 404
    
    # 获取表单数据
    author = request.form.get('author')
    start_time_str = request.form.get('start_time')
    
    if not all([author, start_time_str]):
        return jsonify({'success': False, 'message': '缺少必要字段'}), 400
    
    try:
        start_time = datetime.strptime(start_time_str, '%Y-%m-%d')
    except ValueError:
        return jsonify({'success': False, 'message': '日期格式不正确'}), 400
    
    # 更新书籍信息
    book.author = author
    book.start_time = start_time
    
    try:
        db.session.commit()
        return jsonify({'success': True, 'message': '书籍信息更新成功'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': f'更新失败: {str(e)}'}), 500

# 删除书籍路由
# 替换原有的delete_book路由
@books_bp.route('/delete_book/<int:book_id>', methods=['DELETE'])
def delete_book(book_id):
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': '请先登录'}), 401
    
    try:
        # 查找用户的书籍
        book = Book.query.filter_by(id=book_id, user_id=session['user_id']).first()
        if not book:
            return jsonify({'success': False, 'message': '书籍不存在或无权删除'}), 404
        
        # 如果有封面图片，尝试删除
        if book.front_cover:
            cover_path = os.path.join('app', 'static', 'images', 'book_covers', book.front_cover)
            if os.path.exists(cover_path):
                try:
                    os.remove(cover_path)
                except Exception as e:
                    # 记录日志但不阻止删除操作
                    print(f"删除封面图片失败: {str(e)}")
        
        # 删除关联的评论
        reviews = Book_Review.query.filter_by(book_id=book_id, user_id=session['user_id']).all()
        for review in reviews:
            db.session.delete(review)
        
        # 删除书籍
        db.session.delete(book)
        db.session.commit()
        return jsonify({'success': True, 'message': '书籍删除成功'})
    except Exception as e:
        db.session.rollback()
        # 提供更详细的错误信息用于调试
        return jsonify({'success': False, 'message': f'删除失败: {str(e)}'}), 500
    
# app/routes/books.py 中添加新路由
@books_bp.route('/save_book_note/<int:book_id>', methods=['POST'])
def save_book_note(book_id):
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': '请先登录'}), 401
    
    book = Book.query.filter_by(id=book_id, user_id=session['user_id']).first()
    if not book:
        return jsonify({'success': False, 'message': '书籍不存在'}), 404
    
    note_content = request.json.get('note', '')
    
    book.note = note_content
    
    try:
        db.session.commit()
        return jsonify({'success': True, 'message': '笔记保存成功'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': f'保存失败: {str(e)}'}), 500

@books_bp.route('/get_book_note/<int:book_id>', methods=['GET'])
def get_book_note(book_id):
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': '请先登录'}), 401
    
    # 查询当前用户的指定书籍
    book = Book.query.filter_by(id=book_id, user_id=session['user_id']).first()
    if not book:
        return jsonify({'success': False, 'message': '书籍不存在'}), 404
    
    # 返回笔记内容（如果不存在则返回空字符串）
    return jsonify({
        'success': True,
        'note': book.note or ''  # 若note为None，返回空字符串
    })

@books_bp.route('/toggle_book_favorite/<int:book_id>', methods=['POST'])
def toggle_book_favorite(book_id):
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': '请先登录'}), 401
    
    user = User.query.get(session['user_id'])
    book = Book.query.filter_by(id=book_id).first()
    
    if not book:
        return jsonify({'success': False, 'message': '书籍不存在'}), 404
    
    # 切换收藏状态
    if book in user.favorites_book:
        user.favorites_book.remove(book)
        action = "取消收藏"
    else:
        user.favorites_book.append(book)
        action = "收藏"
    
    try:
        db.session.commit()
        return jsonify({'success': True, 'message': f'{action}成功'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': f'操作失败: {str(e)}'}), 500