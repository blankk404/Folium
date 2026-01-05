from flask import Blueprint, request, jsonify
import requests  # 用于调用豆包 API
import logging  # 1. 导入日志模块

# 2. 配置日志（放在蓝图定义前）
logging.basicConfig(
    level=logging.DEBUG,  # 显示 DEBUG 及以上级别的日志
    format='%(asctime)s - %(levelname)s - %(message)s'  # 日志格式：时间 - 级别 - 内容
)

ai_bp = Blueprint('ai', __name__)

# 豆包 API 配置
DOUBAO_ACCESS_TOKEN = "9ead30ed-6745-4b3e-a394-a328780bb2ad"
DOUBAO_API_URL = "https://openapi.doubao.com/openapi/v1/chat/completions"

@ai_bp.route('/doubao', methods=['POST'])
def doubao_chat():
    data = request.json
    question = data.get('question', '')
    
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {DOUBAO_ACCESS_TOKEN}"
    }
    
    payload = {
        "model": "Doubao-1.5-pro-32k",
        "messages": [{"role": "user", "content": question}]
    }

    try:
        # 3. 在这里插入日志打印代码
        logging.debug(f"调用豆包API：URL={DOUBAO_API_URL}")  # 打印请求地址
        logging.debug(f"请求头：{headers}")  # 打印请求头（包含token）
        logging.debug(f"请求体：{payload}")  # 打印请求参数（问题内容）
        
        # 发起请求
        response = requests.post(
            DOUBAO_API_URL,
            json=payload,
            headers=headers
        )
        
        # 4. 打印响应信息
        logging.debug(f"豆包API响应状态码：{response.status_code}")  # 打印HTTP状态码（200为成功）
        logging.debug(f"豆包API响应内容：{response.text}")  # 打印完整响应内容（错误信息在这里）
        
        response.raise_for_status()  # 检查HTTP错误（4xx/5xx状态码会抛出异常）
        
        # 解析响应
        result = response.json()
        answer = result['choices'][0]['message']['content']
        
        return jsonify({"answer": answer})
        
    except requests.RequestException as e:
        error_detail = e.response.text if e.response else str(e)
        return jsonify({"answer": f"请求失败：{error_detail}"}), 500
    except KeyError as e:
        return jsonify({"answer": f"解析响应失败：{str(e)}"}), 500