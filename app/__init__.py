from flask import Flask, render_template, url_for
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFProtect
from flask_wtf.csrf import generate_csrf
import os
from datetime import datetime
from dotenv import load_dotenv
from sqlalchemy import event


from pathlib import Path  # 更现代的路径处理方式

# 加载.env文件
load_dotenv()

# 初始化SQLAlchemy
db = SQLAlchemy()
# 初始化CSRF保护
csrf = CSRFProtect()

def create_app():
    app = Flask(__name__)
    
    # 从.env文件获取配置
    app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'Folium_secret_key')
    
    # 从.env获取数据库配置
    db_user = os.getenv('DB_USER', 'root')
    db_password = os.getenv('DB_PASSWORD', 'password')
    db_host = os.getenv('DB_HOST', 'localhost')
    db_name = os.getenv('DB_NAME', 'Folium')
    
    # 配置MySQL数据库
    app.config['SQLALCHEMY_DATABASE_URI'] = f'mysql+pymysql://{db_user}:{db_password}@{db_host}/{db_name}'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    
    # 配置上传文件设置
    app.config['UPLOAD_FOLDER'] = os.getenv('UPLOAD_FOLDER', 'app/static/uploads')
    app.config['MAX_CONTENT_LENGTH'] = int(os.getenv('MAX_CONTENT_LENGTH', 16 * 1024 * 1024))

    
    # 设置调试模式
    app.config['DEBUG'] = os.getenv('DEBUG', 'False').lower() == 'true'
    
    # 初始化数据库
    db.init_app(app)
    # 初始化CSRF保护
    csrf.init_app(app)

    ####(del)添加SQLAlchemy事件监听器，防止Order对象的user_id被意外设置为None
    
    # 确保静态资源目录存在
    os.makedirs('app/static/css', exist_ok=True)
    os.makedirs('app/static/js', exist_ok=True)
    os.makedirs('app/static/images', exist_ok=True)
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    
    ####安全生成静态图片的URL，支持默认回退机制。
    def get_image_url(filename, folder=''):
        # 检查文件名是否已经包含文件夹前缀
        if filename and filename.startswith(folder):
            # 如果文件名已经包含了文件夹前缀，直接使用文件名
            if os.path.exists(os.path.join('app/static/images', filename)):
                return url_for('static', filename=f'images/{filename}')
        # 否则尝试使用常规方式查找
        elif filename and os.path.exists(os.path.join('app/static/images', folder, filename)):
            return url_for('static', filename=f'images/{folder}/{filename}')
        
        # 如果指定了文件夹，查找默认图片
        if folder:
            # 移除尾部斜杠以确保路径一致性
            folder_clean = folder.rstrip('/')
            default_image_path = f'images/{folder_clean}/default.jpg'
            if os.path.exists(os.path.join('app/static', default_image_path)):
                return url_for('static', filename=default_image_path)
        
        # 回退到全局默认图片
        return url_for('static', filename='images/default.jpg')
    
    # 向所有模板中注入全局变量,这些变量可在所有HTML模板中直接使用
    @app.context_processor
    def inject_globals():
        return {
            'now': datetime.now(),
            'get_image': get_image_url,
            'csrf_token': lambda: generate_csrf()
        }
    
    #### 导入蓝图
    from app.routes.auth import auth_bp
    from app.routes.books import books_bp
    from app.routes.movies import movies_bp
    from app.routes.stat import stat_bp
    from app.routes.ai import ai_bp

    
    #### 注册蓝图
    app.register_blueprint(auth_bp)
    app.register_blueprint(books_bp)
    app.register_blueprint(movies_bp)
    app.register_blueprint(stat_bp)
    app.register_blueprint(ai_bp)



    @app.route('/')
    def login():
        return render_template('auth/login.html')
    
    @app.route('/books')  
    def books():
        return render_template('books.html', active_page='books')
    
    @app.route('/movies')  
    def movies():
        return render_template('movies.html', active_page='movies')
    
    @app.route('/stat')  
    def stat():
        return render_template('stat.html', active_page='stat')
    
    @app.errorhandler(404)
    def page_not_found(e):
        return render_template('404.html'), 404
    
    return app 