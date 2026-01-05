import requests
from bs4 import BeautifulSoup
import re
import os
import json
###成功可用！
def crawl_cover(movie_name):
    # 1. 搜索电影
    search_url = "https://search.douban.com/movie/subject_search"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
        "Referer": "https://movie.douban.com/"
    }
    
    try:
        # 第一步：获取搜索结果
        search_params = {"search_text": movie_name, "cat": "1002"}
        search_res = requests.get(search_url, headers=headers, params=search_params, timeout=10)
        search_res.raise_for_status()
        
        # 提取电影详情页URL
        soup = BeautifulSoup(search_res.text, 'html.parser')
        script = soup.find('script', text=re.compile('window\.__DATA__'))
        if not script:
            print("未找到电影数据!")
            return None
            
        json_str = re.search(r'window\.__DATA__\s*=\s*({.*?});', script.string, re.DOTALL).group(1)
        movie_data = json.loads(json_str)
        
        # 找到第一个真正的电影条目（跳过"搜索更多"等非电影条目）
        movie_item = None
        for item in movie_data["items"]:
            if item.get("tpl_name") == "search_subject":
                movie_item = item
                break
                
        if not movie_item or not movie_item.get("url"):
            print("未找到匹配的电影!")
            return None
            
        movie_url = movie_item["url"]
        print(f"找到电影页面: {movie_url}")

        # 第二步：获取电影详情页
        detail_res = requests.get(movie_url, headers=headers, timeout=10)
        detail_res.raise_for_status()
        
        # 第三步：获取海报页面
        photos_url = f"{movie_url.rstrip('/')}/photos?type=R"
        photos_res = requests.get(photos_url, headers=headers, timeout=10)
        photos_res.raise_for_status()
        
        # 提取第一张海报的大图链接
        soup = BeautifulSoup(photos_res.text, 'html.parser')
        first_poster = soup.select_one(".poster-col3 li a")
        if not first_poster:
            print("未找到海报!")
            return None
            
        poster_url = first_poster["href"]
        print(f"找到海报页面: {poster_url}")

        # 第四步：获取高清大图
        poster_res = requests.get(poster_url, headers=headers, timeout=10)
        poster_res.raise_for_status()
        
        soup = BeautifulSoup(poster_res.text, 'html.parser')
        large_img = soup.select_one("#content img")
        if not large_img:
            print("未找到高清大图!")
            return None
            
        img_url = large_img["src"]
        print(f"找到高清大图: {img_url}")

        # 下载图片
        safe_name = re.sub(r'[\\/*?:"<>|]', "", movie_name)  # 去除非法文件名字符
        save_path = f"app/static/images/movie_covers/{safe_name}.jpg"
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        
        img_data = requests.get(img_url, headers=headers, timeout=10)
        img_data.raise_for_status()
        
        with open(save_path, "wb") as f:
            f.write(img_data.content)
            
        print(f"高清封面保存成功: {save_path}")
        return f"{safe_name}.jpg"
        
    except Exception as e:
        print(f"爬取过程中出错: {str(e)}")
        return None
    
if __name__ == '__main__':
    movie_name = "飘"
    cover_path = crawl_cover(movie_name)