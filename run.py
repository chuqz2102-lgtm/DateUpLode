"""启动脚本：运行植物数据采集系统"""
import os
import socket
from app import create_app

app = create_app()


def get_local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(('114.114.114.114', 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return '无法获取'


def start_ngrok():
    """尝试启动 ngrok 公网隧道（需要先配置 token）"""
    ngrok_token = os.environ.get('NGROK_AUTH_TOKEN')
    if not ngrok_token:
        return None
    try:
        from pyngrok import ngrok, conf
        conf.get_default().auth_token = ngrok_token
        tunnel = ngrok.connect(5000, "http")
        return tunnel.public_url
    except Exception as e:
        print(f"⚠️  ngrok 启动失败: {e}")
        return None


if __name__ == '__main__':
    local_ip = get_local_ip()
    print("=" * 60)
    print("🌱 植物数据采集与管理系统")
    print("=" * 60)
    print(f"📍 本机访问:     http://127.0.0.1:5000")
    print(f"📍 局域网访问:   http://{local_ip}:5000")
    print("-" * 60)

    # 尝试公网隧道
    public_url = start_ngrok()
    if public_url:
        print(f"🌍 公网访问:     {public_url}")
        print("   （手机在外网/野外也能访问！）")
    else:
        print("📱 野外使用方案：")
        print("   ① 手机开热点 → 电脑连手机热点")
        print("      然后手机访问: http://{电脑IP}:5000")
        print("   ② 配置公网隧道（一次性）：")
        print("      1. 去 https://ngrok.com 免费注册")
        print("      2. 获取 authtoken")
        print("      3. 运行: set NGROK_AUTH_TOKEN=你的token")
        print("      4. 重新启动 run.py 即可获得公网地址")

    print("=" * 60)
    app.run(host='0.0.0.0', port=5000, debug=True)
