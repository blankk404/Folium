from flask import Blueprint, render_template, redirect, url_for, request, flash, session,jsonify
from werkzeug.utils import secure_filename
import os
from datetime import datetime
from app import db
from app.models.models import Movie,User,Movie_Review
import uuid
from app.utils.movie_cover import crawl_cover  # ❶ 导入爬虫函数

# 定义允许的文件扩展名
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

# 检查文件扩展名是否允许
def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

movies_bp = Blueprint('movies', __name__)

@movies_bp.route('/get_movies', methods=['GET'])
def get_movies():
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': '请先登录'}), 401
    
    # 新增：获取当前用户及收藏的电影ID列表
    user = User.query.get(session['user_id'])
    favorite_movie_ids = [movie.id for movie in user.favorites_movie]  # 收藏的电影ID列表
    
    # 查询用户的电影及关联的评论
    movies = Movie.query.filter_by(user_id=session['user_id']).all()
    movies_data = []
    
    for movie in movies:
        # 获取电影对应的评论（如果存在）
        review = Movie_Review.query.filter_by(movie_id=movie.id, user_id=session['user_id']).first()
        
        movies_data.append({
            'id': movie.id,
            'title': movie.title,
            'director': movie.director,
            'start_time': movie.start_time.isoformat(),
            'front_cover': movie.front_cover,
            'rating': review.rating if review else None,
            'comment': review.comment if review else None,
            'note': movie.note,
            # 新增：判断当前电影是否在用户的收藏列表中
            'is_favorite': movie.id in favorite_movie_ids  
        })
    
    return jsonify({'movies': movies_data})

@movies_bp.route('/add_movie', methods=['GET','POST'])
def add_movie():
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': '请先登录'}), 401
    
    user = User.query.get(session['user_id'])
    if not user:
        return jsonify({'success': False, 'message': '用户不存在'}), 404
    
    ####
    front_cover = None

    # ❸ 先获取表单数据（必须提前拿书名，供爬虫使用）
    title = request.form.get('title')
    director = request.form.get('director')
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
            upload_folder = os.path.join('app', 'static', 'images', 'movie_covers')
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
    director = request.form.get('director')
    start_time_str = request.form.get('start_time')
    
    if not all([title, director, start_time_str]):
        return jsonify({'success': False, 'message': '缺少必要字段'}), 400
    
    try:
        start_time = datetime.strptime(start_time_str, '%Y-%m-%d')
    except ValueError:
        return jsonify({'success': False, 'message': '日期格式不正确'}), 400

    # 创建新书
    new_movie = Movie(
        title=title,
        director=director,
        start_time=start_time,
        front_cover=front_cover,  # 存储文件名
        user_id=session['user_id']
    )
    
    try:
        db.session.add(new_movie)
        db.session.commit()
        return jsonify({'success': True, 'message': '添加成功'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': f'添加失败: {str(e)}'}), 500
    
####大改过！
@movies_bp.route('/update_movie_status/<int:movie_id>', methods=['POST'])
def update_movie_status(movie_id):
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': '请先登录'}), 401
    
    movie = Movie.query.filter_by(id=movie_id, user_id=session['user_id']).first()
    if not movie:
        return jsonify({'success': False, 'message': '电影不存在'}), 404
    
    # 处理评分和评论
    rating = request.json.get('rating')
    comment = request.json.get('comment', '')
    
    if rating:
        # 检查是否已有评论
        review = Movie_Review.query.filter_by(movie_id=movie_id, user_id=session['user_id']).first()
        if review:
            review.rating = rating
            review.comment = comment
        else:
            new_review = Movie_Review(
                movie_id=movie_id,
                user_id=session['user_id'],
                rating=rating,
                comment=comment
            )
            db.session.add(new_review)
    
    try:
        db.session.commit()
        return jsonify({'success': True, 'message': '评分更新成功'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': f'更新失败: {str(e)}'}), 500


# 修改电影信息路由
@movies_bp.route('/update_movie/<int:movie_id>', methods=['POST'])
def update_movie(movie_id):
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': '请先登录'}), 401
    
    movie = Movie.query.filter_by(id=movie_id, user_id=session['user_id']).first()
    if not movie:
        return jsonify({'success': False, 'message': '电影不存在'}), 404
    
    # 获取表单数据
    director = request.form.get('director')
    start_time_str = request.form.get('start_time')
    
    if not all([director, start_time_str]):
        return jsonify({'success': False, 'message': '缺少必要字段'}), 400
    
    try:
        start_time = datetime.strptime(start_time_str, '%Y-%m-%d')
    except ValueError:
        return jsonify({'success': False, 'message': '日期格式不正确'}), 400
    
    # 更新电影信息
    movie.director = director
    movie.start_time = start_time
    
    try:
        db.session.commit()
        return jsonify({'success': True, 'message': '电影信息更新成功'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': f'更新失败: {str(e)}'}), 500

# 删除电影路由
# 替换原有的delete_movie路由
@movies_bp.route('/delete_movie/<int:movie_id>', methods=['DELETE'])
def delete_movie(movie_id):
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': '请先登录'}), 401
    
    try:
        # 查找用户的电影
        movie = Movie.query.filter_by(id=movie_id, user_id=session['user_id']).first()
        if not movie:
            return jsonify({'success': False, 'message': '电影不存在或无权删除'}), 404
        
        # 如果有封面图片，尝试删除
        if movie.front_cover:
            cover_path = os.path.join('app', 'static', 'images', 'movie_covers', movie.front_cover)
            if os.path.exists(cover_path):
                try:
                    os.remove(cover_path)
                except Exception as e:
                    # 记录日志但不阻止删除操作
                    print(f"删除封面图片失败: {str(e)}")
        
        # 删除关联的评论
        reviews = Movie_Review.query.filter_by(movie_id=movie_id, user_id=session['user_id']).all()
        for review in reviews:
            db.session.delete(review)
        
        # 删除电影
        db.session.delete(movie)
        db.session.commit()
        return jsonify({'success': True, 'message': '电影删除成功'})
    except Exception as e:
        db.session.rollback()
        # 提供更详细的错误信息用于调试
        return jsonify({'success': False, 'message': f'删除失败: {str(e)}'}), 500
    
# app/routes/movies.py 中添加新路由
@movies_bp.route('/save_movie_note/<int:movie_id>', methods=['POST'])
def save_movie_note(movie_id):
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': '请先登录'}), 401
    
    movie = Movie.query.filter_by(id=movie_id, user_id=session['user_id']).first()
    if not movie:
        return jsonify({'success': False, 'message': '电影不存在'}), 404
    
    note_content = request.json.get('note', '')
    
    movie.note = note_content
    
    try:
        db.session.commit()
        return jsonify({'success': True, 'message': '笔记保存成功'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': f'保存失败: {str(e)}'}), 500

@movies_bp.route('/get_movie_note/<int:movie_id>', methods=['GET'])
def get_movie_note(movie_id):
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': '请先登录'}), 401
    
    # 查询当前用户的指定电影
    movie = Movie.query.filter_by(id=movie_id, user_id=session['user_id']).first()
    if not movie:
        return jsonify({'success': False, 'message': '电影不存在'}), 404
    
    # 返回笔记内容（如果不存在则返回空字符串）
    return jsonify({
        'success': True,
        'note': movie.note or ''  # 若note为None，返回空字符串
    })

@movies_bp.route('/toggle_movie_favorite/<int:movie_id>', methods=['POST'])
def toggle_movie_favorite(movie_id):
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': '请先登录'}), 401
    
    user = User.query.get(session['user_id'])
    movie = Movie.query.filter_by(id=movie_id).first()
    
    if not movie:
        return jsonify({'success': False, 'message': '电影不存在'}), 404
    
    # 切换收藏状态
    if movie in user.favorites_movie:
        user.favorites_movie.remove(movie)
        action = "取消收藏"
    else:
        user.favorites_movie.append(movie)
        action = "收藏"
    
    try:
        db.session.commit()
        return jsonify({'success': True, 'message': f'{action}成功'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': f'操作失败: {str(e)}'}), 500
