from app import create_app, db
from app.models.models import User
from datetime import datetime
import os
import uuid
import pymysql
from werkzeug.security import generate_password_hash
from dotenv import load_dotenv

#######已完成！！！

# 加载.env文件
load_dotenv()

app = create_app()

def create_database():
    """创建MySQL数据库"""
    try:
        # 从.env获取数据库连接信息
        db_user = os.getenv('DB_USER', 'root')
        db_password = os.getenv('DB_PASSWORD', 'password')
        db_host = os.getenv('DB_HOST', 'localhost')
        db_name = os.getenv('DB_NAME', 'Folium')
        
        # 连接MySQL服务器
        connection = pymysql.connect(
            host=db_host,
            user=db_user,
            password=db_password
        )
        
        with connection.cursor() as cursor:
            # 创建数据库
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS {db_name} DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
            print(f"数据库 '{db_name}' 创建成功或已存在")
        
        connection.close()
        return True
    except Exception as e:
        print(f"创建数据库时出错: {e}")
        return False
    

if __name__=='__main__':
  #创建数据库
  db_created=create_database()

  if not db_created:
    print("警告: 数据库创建失败，但尝试继续运行应用")

  #初始化数据库表和数据
  with app.app_context():
    #创建所有在当前上下文中定义的模型对应的表。
    db.create_all()


    if User.query.count() == 0:
        #添加示例用户
        # 普通用户
        user = User(
            username="test",
            email="user@example.com",
        )
        #set_password 方法（通常用于安全地哈希存储密码），而不是直接通过构造函数传递明文密码
        user.set_password("2431Abc")
        
        db.session.add_all([user])

    # 提交会话(最终写入数据库表，生成记录)
    db.session.commit()
    print("初始数据已成功添加到数据库")

  # 从.env获取调试模式设置
  debug_mode =os.getenv('DEBUG', 'False').lower() == 'true'
  # 启动flask应用
  app.run(debug=debug_mode)