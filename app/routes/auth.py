from flask import Blueprint, render_template, redirect, url_for, request, flash, session
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import sys
import os
import uuid

# 从app包导入db
from app import db
from app.models.models import User

# 定义允许的文件扩展名
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

# 检查文件扩展名是否允许
def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

auth_bp = Blueprint('auth', __name__)


from flask import render_template, request, redirect, url_for, flash, session
from app.models.models import User
from werkzeug.security import check_password_hash

#####注册
@auth_bp.route('/register', methods=['GET', 'POST'])
def register():

        # 如果是GET请求，先清除可能的旧消息
    if request.method == 'GET':
        session.pop('_flashes', None)  # 清除所有flash消息
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        
        # 验证表单
        error = None
        if not username:
            error = '用户名不能为空'
        elif not email:
            error = '邮箱不能为空'
        elif not password:
            error = '密码不能为空'
        elif password != confirm_password:
            error = '两次输入的密码不一致'
        
        # 检查用户名和邮箱是否已存在
        if User.query.filter_by(username=username).first():
            error = '用户名已存在'
        elif User.query.filter_by(email=email).first():
            error = '该邮箱已被注册'
            
        if error is None:
            # 创建用户
            new_user = User(username=username, email=email)
            new_user.set_password(password)
            db.session.add(new_user)
            db.session.commit()

            flash('注册成功，即将跳转至登录...', 'success')
            return render_template('auth/register.html', 
                                    redirect_url=url_for('login'),
                                    redirect_delay=3)
        
        flash(error, 'danger')
        
    return render_template('auth/register.html')


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    # 如果是GET请求，先清除可能的旧消息
    if request.method == 'GET':
        session.pop('_flashes', None)  # 清除所有flash消息
    
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        error = None
        if not username:
            error = '用户名不能为空'
        elif not password:
            error = '密码不能为空'
            
        if error is None:
            user = User.query.filter_by(username=username).first()
            if user and user.check_password(password):
                session.clear()
                session['user_id'] = user.id
                session['username'] = user.username
                
                # 将重定向改为渲染模板，确保消息显示
                flash('登录成功，即将跳转...', 'success')
                return render_template('auth/login.html', 
                                     redirect_url=url_for('books'),
                                     redirect_delay=3)
            
            error = '用户名或密码错误'
        
        flash(error, 'danger')
    
    return render_template('auth/login.html')

#####个人主页
@auth_bp.route('/logout')
def logout():
    session.clear()
    flash('已退出登录', 'info')
    return redirect(url_for('auth.login'))

@auth_bp.route('/profile')
def profile():
    user = User.query.get(session['user_id'])
    if not user:
        session.clear()
        flash('用户不存在', 'danger')
        return redirect(url_for('auth.login'))
    
    return render_template('auth/profile.html', user=user)


@auth_bp.route('/update-profile', methods=['POST'])
def update_profile():
    if 'user_id' not in session:
        flash('请先登录', 'warning')
        return redirect(url_for('auth.login'))
    
    user = User.query.get(session['user_id'])
    if not user:
        session.clear()
        flash('用户不存在', 'danger')
        return redirect(url_for('auth.login'))
    
    # 获取表单数据
    email = request.form.get('email')
    phone = request.form.get('phone')
    current_password = request.form.get('current_password')
    new_password = request.form.get('new_password')
    confirm_password = request.form.get('confirm_password')
    
    # 更新基本信息
    if email:
        # 检查邮箱是否已被其他用户使用
        email_exists = User.query.filter(User.email == email, User.id != user.id).first()
        if email_exists:
            flash('该邮箱已被其他用户注册', 'danger')
            return redirect(url_for('auth.profile'))
        user.email = email
    
    if phone:
        user.phone = phone
    
    # 处理头像上传
    if 'avatar_file' in request.files:
        file = request.files['avatar_file']
        if file and file.filename and allowed_file(file.filename):
            # 生成安全的文件名（使用原始扩展名）
            filename = secure_filename(file.filename)
            # 添加唯一标识符，避免文件名冲突
            file_ext = os.path.splitext(filename)[1]
            unique_filename = f"avatar_{user.id}_{uuid.uuid4().hex}{file_ext}"
            
            # 确保目录存在
            upload_folder = os.path.join('app', 'static', 'images', 'avatars')
            os.makedirs(upload_folder, exist_ok=True)
            
            # 保存文件
            file_path = os.path.join(upload_folder, unique_filename)
            file.save(file_path)
            
            # 更新用户头像
            user.avatar = f'avatars/{unique_filename}'
    
    # 处理密码修改
    if current_password and new_password and confirm_password:
        if not user.check_password(current_password):
            flash('当前密码不正确', 'danger')
            return redirect(url_for('auth.profile'))
        
        if new_password != confirm_password:
            flash('两次输入的新密码不一致', 'danger')
            return redirect(url_for('auth.profile'))
        
        # 更新密码
        user.set_password(new_password)
        flash('密码已成功更新', 'success')
    
    try:
        db.session.commit()
        flash('个人资料已更新', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'更新失败: {str(e)}', 'danger')
    
    return redirect(url_for('auth.profile'))