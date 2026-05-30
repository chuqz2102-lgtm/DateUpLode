"""启动脚本：运行植物数据采集系统"""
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


if __name__ == '__main__':
    local_ip = get_local_ip()
    print("=" * 60)
    print("🌱 植物数据采集与管理系统")
    print("=" * 60)
    print("📍 本机访问:     http://127.0.0.1:5000")
    print(f"📍 手机/局域网:  http://{local_ip}:5000")
    print("=" * 60)
    print("📱 手机打不开？右键 open_firewall.bat → 以管理员身份运行")
    print("=" * 60)
    app.run(host='0.0.0.0', port=5000, debug=True)
