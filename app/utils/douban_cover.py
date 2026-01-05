import requests
import os
import time
import random
import re
from pathlib import Path


# 获取当前文件所在目录的绝对路径
current_dir = Path(__file__).parent

# 配置参数
SEARCH_KEYWORD = "天官赐福"
SAVE_FOLDER = current_dir.parent.parent / "app" / "static" / "images" / "book_covers"
SEARCH_URL = "https://search.douban.com/book/subject_search"

# 用户代理池
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.5 Safari/605.1.15",
    "Mozilla/5.0 (X11; Linux x86_64; rv:109.0) Gecko/20100101 Firefox/115.0"
]

def create_folder():
    """创建保存图片的文件夹"""
    if not os.path.exists(SAVE_FOLDER):
        os.makedirs(SAVE_FOLDER, exist_ok=True)  # 使用exist_ok避免竞争条件
        print(f"已创建保存文件夹: {SAVE_FOLDER}")

def get_headers():
    """生成随机请求头"""
    return {
        "User-Agent": random.choice(USER_AGENTS),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Referer": "https://book.douban.com/"
    }

####
def fetch_and_extract_cover(keyword):
    """获取页面并提取封面图片URL"""
    try:
        # 发送请求
        params = {
            "search_text": keyword,  # ❷ 用传入的关键词替换固定值
            "cat": "1001"
        }
        
        time.sleep(random.uniform(1, 3))
        response = requests.get(
            SEARCH_URL,
            params=params,
            headers=get_headers(),
            timeout=10
        )
        response.raise_for_status()
        
        # 保存页面用于调试
        with open("debug_page.html", "w", encoding="utf-8") as f:
            f.write(response.text)
        print("页面已保存至 debug_page.html")
        
        # 【关键改进】直接匹配豆瓣书籍封面的URL模式
        # 豆瓣封面URL格式通常是 https://img1.doubanio.com/view/subject/.../.jpg
        cover_pattern = r'https://img\d+\.doubanio\.com/view/subject/[sm]/public/s\d+\.jpg'
        matches = re.findall(cover_pattern, response.text)
        
        if not matches:
            print("未找到符合格式的封面图片URL")
            return None
            
        # 取第一个匹配到的URL
        cover_url = matches[0]
        print(f"找到封面图片URL: {cover_url}")
        
        # 提取书名（从URL中提取ID后构建）
        book_id = re.search(r's(\d+)\.jpg', cover_url).group(1)
        book_title = f"book_{book_id}"
        
        return {
            "image_url": cover_url,
            "book_title": book_title
        }
        
    except Exception as e:
        print(f"提取封面信息出错: {str(e)}")
        return None

def download_image(cover_info):
    """下载图片"""
    if not cover_info:
        return False
        
    try:
        time.sleep(random.uniform(1, 2))
        response = requests.get(
            cover_info["image_url"],
            headers=get_headers(),
            timeout=15,
            stream=True
        )
        response.raise_for_status()
        
        ####
        file_name = f"{cover_info['book_title']}.jpg"  # ❸ 明确文件名
        file_path = SAVE_FOLDER / file_name
        with open(file_path, 'wb') as f:
            for chunk in response.iter_content(1024):
                f.write(chunk)
        return file_name  # ❹ 返回文件名，供外部使用
    except Exception as e:
        print(f"下载图片出错: {str(e)}")
        return None

def main():
    print(f"开始爬取 '{SEARCH_KEYWORD}' 的书籍封面...")
    create_folder()
    
    cover_info = fetch_and_extract_cover()
    if not cover_info:
        print("无法获取封面信息，程序终止")
        return
        
    if download_image(cover_info):
        print("任务完成!")
    else:
        print("任务失败")

####
def crawl_cover(keyword):  # ❺ 新增公共函数，封装爬取流程
    """爬取指定关键词的封面，返回文件名或None"""
    create_folder()
    cover_info = fetch_and_extract_cover(keyword)
    return download_image(cover_info) if cover_info else None

if __name__ == "__main__":
    main()