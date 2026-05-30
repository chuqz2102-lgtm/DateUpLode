"""启动脚本：运行植物数据采集系统"""
from app import create_app

app = create_app()

if __name__ == '__main__':
    print("=" * 60)
    print("🌱 植物数据采集与管理系统")
    print("=" * 60)
    print("📍 本地访问: http://127.0.0.1:5000")
    print("📍 局域网访问: http://0.0.0.0:5000")
    print("📱 手机端也可通过局域网IP访问")
    print("=" * 60)
    app.run(host='0.0.0.0', port=5000, debug=True)
