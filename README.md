# Folium（印迹）- 阅读/观影记录与推荐助手（Flask + MySQL）

## 项目简介

Folium（印迹）是一个基于 **Flask 工厂模式**构建的 Web 应用，用于**记录书籍阅读与电影观影**：支持添加条目、上传/爬取封面、更新阅读状态/评分短评、撰写笔记以及收藏；同时在统计页提供一个 **AI 推荐助手**入口。

> 本仓库入口为 `app.py`。应用启动时会读取 `.env` 配置，并尝试**自动创建 MySQL 数据库、创建表结构**，以及初始化一个示例用户。

## 功能特性

- **用户系统**
  - 注册 / 登录 / 退出
  - 个人主页资料更新
  - 头像上传（保存到 `app/static/images/avatars`）
- **书籍管理**
  - 书籍条目 CRUD
  - 阅读状态：已开始 / 正在阅读 / 已完成 / 已弃读
  - 已完成状态下可填写：完成时间 + 星级评分（1-5）+ 短评
  - 读书笔记（保存与回显）
  - 收藏（红心切换）
  - 封面：支持用户上传；未上传时可尝试从豆瓣搜索爬取封面
- **电影管理**
  - 电影条目 CRUD
  - 星级评分（1-5）+ 短评
  - 观影体会（笔记，保存与回显）
  - 收藏（红心切换）
  - 封面：支持用户上传；未上传时可尝试从豆瓣搜索爬取封面
- **统计页**
  - 已完成书籍数量、电影总数
  - 图表展示（Chart.js）
  - AI 推荐助手入口（调用后端接口）

## 技术栈

- **后端**：Flask、Flask-SQLAlchemy、Flask-WTF（CSRF）
- **数据库**：MySQL（通过 PyMySQL 连接）
- **前端**：Jinja2 模板 + Bootstrap 5 + Bootstrap Icons + Chart.js（CDN）
- **其他**：python-dotenv（读取 `.env`）、requests/BeautifulSoup4（封面爬虫）

## 目录结构

```text
.
├── app.py                    # 程序入口：建库/建表/初始化数据/启动服务
├── app/
│   ├── __init__.py            # create_app()，注册蓝图、DB/CSRF 初始化
│   ├── models/
│   │   └── models.py          # User/Book/Movie/Review 等模型
│   ├── routes/                # 业务路由（蓝图）
│   │   ├── auth.py            # 注册/登录/资料&头像
│   │   ├── books.py           # 书籍 CRUD/状态/评论/笔记/收藏
│   │   ├── movies.py          # 电影 CRUD/评论/笔记/收藏
│   │   ├── stat.py            # 统计页
│   │   └── ai.py              # AI 对话接口（豆包）
│   ├── templates/             # 页面模板
│   └── static/                # 静态资源（CSS/图片/上传文件）
└── debug_page.html            # 豆瓣搜索页面调试输出（爬虫写入）
```

## 快速开始

### 1) 环境要求

- **Python**：建议 3.10+（3.8+ 理论可用）
- **MySQL**：本地或远程均可（确保能用账号密码连接）

### 2) 创建虚拟环境并安装依赖

Windows PowerShell 示例：

```bash
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -U pip
pip install flask flask-sqlalchemy flask-wtf pymysql python-dotenv requests beautifulsoup4 werkzeug
```

> 若你使用的是 Conda / Poetry / uv，请按你的环境管理方式安装上述依赖。

### 3) 配置环境变量（.env）

在项目根目录创建 `.env`（与 `app.py` 同级）。示例：

```bash
# Flask
SECRET_KEY=replace_with_a_random_secret
DEBUG=True

# MySQL
DB_HOST=localhost
DB_USER=root
DB_PASSWORD=your_password
DB_NAME=Folium

# Upload
UPLOAD_FOLDER=app/static/uploads
MAX_CONTENT_LENGTH=16777216
```

说明：
- 未配置时会使用代码内的默认值（例如 `DB_NAME=Folium`、`DEBUG=False`）。
- 当前代码未支持数据库端口/SSL 等高级参数；若你需要，请在后续迭代中扩展配置（见“常见问题/排错”）。

### 4) 启动应用

```bash
python app.py
```

启动流程说明：
- `app.py` 会先尝试连接 MySQL 并执行 `CREATE DATABASE IF NOT EXISTS <DB_NAME>`；
- 进入 Flask `app_context()` 后执行 `db.create_all()` 创建表；
- 若 `User` 表为空，会插入一个示例用户。

浏览器访问：
- `http://127.0.0.1:5000/`（登录页）

### 5) 默认测试账号

当数据库中没有任何用户时，会自动创建：
- **用户名**：`test`
- **密码**：`2431Abc`

> 生产环境请务必删除这段初始化逻辑或修改为受控的管理脚本。

## 主要页面与接口（概览）

### 页面路由（模板渲染）

- `/`：登录页（模板 `app/templates/auth/login.html`）
- `/books`：书籍页（模板 `app/templates/books.html`）
- `/movies`：电影页（模板 `app/templates/movies.html`）
- `/stat`：统计页（模板 `app/templates/stat.html`）

### JSON 接口（前端 fetch 调用）

- **书籍**
  - `GET /get_books`
  - `POST /add_book`（`multipart/form-data`，可上传封面）
  - `POST /update_book/<book_id>`（修改作者、开始时间）
  - `POST /update_book_status/<book_id>`（更新状态 + 评分评论 + 完成时间）
  - `DELETE /delete_book/<book_id>`
  - `POST /save_book_note/<book_id>` / `GET /get_book_note/<book_id>`
  - `POST /toggle_book_favorite/<book_id>`
- **电影**
  - `GET /get_movies`
  - `POST /add_movie`（`multipart/form-data`，可上传封面）
  - `POST /update_movie/<movie_id>`
  - `POST /update_movie_status/<movie_id>`（评分评论）
  - `DELETE /delete_movie/<movie_id>`
  - `POST /save_movie_note/<movie_id>` / `GET /get_movie_note/<movie_id>`
  - `POST /toggle_movie_favorite/<movie_id>`
- **AI**
  - `POST /doubao`（向豆包模型提问，返回 `{ "answer": "..." }`）

> 注意：接口大多依赖 `session['user_id']`，未登录会返回 401。

## 常见问题 / 排错

### MySQL 连接失败 / 无法建库

- **检查 MySQL 服务是否启动**，并确认 `.env` 中的 `DB_HOST/DB_USER/DB_PASSWORD` 正确。
- `app.py` 的建库逻辑当前未设置端口，默认使用 MySQL 的默认端口（通常为 3306）。

### 访问统计页的 AI 推荐无响应 / 404

当前模板 `app/templates/stat.html` 中调用的是 `POST /ai/doubao`，但后端 `app/routes/ai.py` 实际注册的路由是 `POST /doubao`（未设置 `url_prefix`）。因此可能出现 404。

解决思路（二选一）：
- **后端**：注册蓝图时设置 `url_prefix='/ai'`，或修改路由为 `/ai/doubao`
- **前端**：将 fetch 地址改回 `/doubao`

### 访问不存在页面时报错

`app/__init__.py` 注册了 404 错误处理并渲染 `404.html`，但当前仓库未包含 `app/templates/404.html`，可能导致二次错误。建议补充该模板文件。

## 安全注意事项（重要）

- 请勿在仓库中提交真实密钥/Token。
  - 当前 `app/routes/ai.py` 内含 **硬编码的 `DOUBAO_ACCESS_TOKEN`**；建议迁移到 `.env` 并在 README/部署流程中通过环境变量注入。
- 生产部署请至少：
  - 关闭 `DEBUG`
  - 设置强随机 `SECRET_KEY`
  - 使用受限权限的数据库账号

## License

本仓库当前未包含 License 文件；如需开源发布，请补充 `LICENSE` 并在此处注明授权协议。


