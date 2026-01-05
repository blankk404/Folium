from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
import enum
import sys
import os

#####完成！！！

# 从app包导入db
from app import db

# 阅读状态枚举
class ReadStatus(enum.Enum):
    STARTED = "已开始"
    READING = "正在阅读"
    FINISHED = "已完成"
    ABANDONED = "已弃读"

# 书籍收藏表
favorites_book= db.Table('favorites_book',
    db.Column('user_id', db.Integer, db.ForeignKey('user.id'), primary_key=True),
    db.Column('book_id', db.Integer, db.ForeignKey('book.id'), primary_key=True),
)

# 电影收藏表
favorites_movie= db.Table('favorites_movie',
    db.Column('user_id', db.Integer, db.ForeignKey('user.id'), primary_key=True),
    db.Column('movie_id', db.Integer, db.ForeignKey('movie.id'), primary_key=True),
)

# 用户模型
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(512), nullable=False)
    avatar = db.Column(db.String(120), default='default.jpg')

    # 关系
    book_reviews = db.relationship('Book_Review', backref='user', lazy=True)
    movie_reviews = db.relationship('Movie_Review', backref='user', lazy=True)


    # 收藏关系
    favorites_book = db.relationship('Book', secondary=favorites_book, 
                               lazy='subquery', backref=db.backref('favorited_by', lazy=True))
    favorites_movie = db.relationship('Movie', secondary=favorites_movie, 
                            lazy='subquery', backref=db.backref('favorited_by', lazy=True))
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
        
    #验证用户输入的密码是否正确
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    #返回User类的字符串表示，便于调试和日志输出。
    def __repr__(self):
        return f'<User {self.username}>'



# 书籍模型
class Book(db.Model):
    __tablename__ = 'book'
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100),nullable=False)
    author = db.Column(db.String(50),nullable=False)
    status = db.Column(db.Enum(ReadStatus), default=ReadStatus.STARTED)
    start_time = db.Column(db.DateTime, default=datetime.utcnow)
    finish_time = db.Column(db.DateTime)
    front_cover = db.Column(db.String(120), default='default.jpg')
    note = db.Column(db.Text)  # 添加笔记字段

    # 外键
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)    
    # 关系
    review = db.relationship('Book_Review', backref='book', lazy=True, uselist=False)
    
    def __repr__(self):
        return f'<Book {self.title}>'
    

#电影模型
class Movie(db.Model):
    __tablename__ = 'movie'
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100),nullable=False)
    director = db.Column(db.String(50),nullable=False)
    start_time = db.Column(db.DateTime, default=datetime.utcnow)
    front_cover = db.Column(db.String(120), default='default.jpg')
    note = db.Column(db.Text)  # 添加笔记字段
    # 外键
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)    
    # 关系
    review = db.relationship('Movie_Review', backref='movie', lazy=True, uselist=False)
    
    
    def __repr__(self):
        return f'<Movie {self.title}>'


# 书籍评价模型
class Book_Review(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    rating = db.Column(db.Integer, nullable=False)  # 1-5星评价
    comment = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # 外键
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    book_id = db.Column(db.Integer, db.ForeignKey('book.id'), nullable=False)

    def __repr__(self):
        return f'<Book_Review {self.id}>' 
    

# 电影评价模型
class Movie_Review(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    rating = db.Column(db.Integer, nullable=False)  # 1-5星评价
    comment = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # 外键
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    movie_id = db.Column(db.Integer, db.ForeignKey('movie.id'), nullable=False)

    def __repr__(self):
        return f'<Movie_Review {self.id}>' 