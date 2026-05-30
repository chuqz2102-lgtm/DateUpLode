from flask import Flask
from flask_login import LoginManager
from config import Config
from models import db, User

login_manager = LoginManager()
login_manager.login_view = 'auth.login'
login_manager.login_message = '请先登录以访问此页面。'
login_manager.login_message_category = 'warning'


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)
    login_manager.init_app(app)

    # 注册蓝图
    from auth import auth_bp
    from main import main_bp
    from api import api_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(api_bp, url_prefix='/api')

    # 创建上传目录
    import os
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

    with app.app_context():
        db.create_all()
        _seed_categories()

    return app


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


def _seed_categories():
    """预置分类数据"""
    from models import DataCategory
    if DataCategory.query.count() == 0:
        categories = [
            # 真空 - 侧柏
            DataCategory(plot_type='真空', species='侧柏', sediment='—',
                         treatment='有苜蓿 重复Ⅰ'),
            DataCategory(plot_type='真空', species='侧柏', sediment='—',
                         treatment='有苜蓿 重复Ⅱ'),
            DataCategory(plot_type='真空', species='侧柏', sediment='—',
                         treatment='无苜蓿 重复Ⅰ'),
            DataCategory(plot_type='真空', species='侧柏', sediment='—',
                         treatment='无苜蓿 重复Ⅱ'),
            # 板框 - 侧柏
            DataCategory(plot_type='板框', species='侧柏', sediment='—',
                         treatment='地块1 无苜蓿'),
            DataCategory(plot_type='板框', species='侧柏', sediment='—',
                         treatment='地块1 有苜蓿'),
            DataCategory(plot_type='板框', species='侧柏', sediment='—',
                         treatment='地块2 无苜蓿'),
            DataCategory(plot_type='板框', species='侧柏', sediment='—',
                         treatment='地块2 有苜蓿'),
            # 板框底泥 - 紫穗槐
            DataCategory(plot_type='板框', species='紫穗槐', sediment='板框底泥',
                         treatment='地块 A'),
            DataCategory(plot_type='板框', species='紫穗槐', sediment='板框底泥',
                         treatment='地块 B'),
            DataCategory(plot_type='板框', species='紫穗槐', sediment='板框底泥',
                         treatment='地块 C'),
            DataCategory(plot_type='板框', species='紫穗槐', sediment='板框底泥',
                         treatment='地块 D'),
            # 真空底泥 - 紫穗槐
            DataCategory(plot_type='真空', species='紫穗槐', sediment='真空底泥',
                         treatment='地块 A'),
            DataCategory(plot_type='真空', species='紫穗槐', sediment='真空底泥',
                         treatment='地块 B'),
            DataCategory(plot_type='真空', species='紫穗槐', sediment='真空底泥',
                         treatment='地块 C'),
            DataCategory(plot_type='真空', species='紫穗槐', sediment='真空底泥',
                         treatment='地块 D'),
            # 苜蓿
            DataCategory(plot_type='真空', species='苜蓿', sediment='真空预压底泥',
                         treatment='出苗密度'),
            DataCategory(plot_type='板框', species='苜蓿', sediment='侧柏种植区',
                         treatment='出苗密度'),
            DataCategory(plot_type='板框', species='苜蓿', sediment='板框压滤底泥',
                         treatment='出苗密度'),
        ]
        db.session.add_all(categories)
        db.session.commit()
