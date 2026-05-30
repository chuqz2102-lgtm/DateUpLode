from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

db = SQLAlchemy()


class User(UserMixin, db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    display_name = db.Column(db.String(120))
    role = db.Column(db.String(20), default='user')  # 'admin' or 'user'
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    records = db.relationship('Record', backref='user', lazy='dynamic')

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Record(db.Model):
    """主数据记录表 —— 对应"总览"sheet"""
    __tablename__ = 'records'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)

    # 分类字段
    plot_type = db.Column(db.String(50), nullable=False, index=True)      # 地块类型: 真空 / 板框
    species = db.Column(db.String(50), nullable=False, index=True)         # 物种: 侧柏 / 紫穗槐 / 苜蓿
    sediment = db.Column(db.String(100), default='—')                      # 底泥类型
    treatment = db.Column(db.String(200), nullable=False)                  # 处理组
    plant_count = db.Column(db.Integer, default=0)                         # 株数

    # 统计数据（自动计算）
    mean_value = db.Column(db.Float)
    min_value = db.Column(db.Float)
    max_value = db.Column(db.Float)
    std_value = db.Column(db.Float)                                        # 标准差

    # 元数据
    measurement_date = db.Column(db.Date, nullable=False, index=True)
    weather = db.Column(db.String(50))                                     # 天气
    temperature = db.Column(db.Float)                                       # 温度 ℃
    humidity = db.Column(db.Float)                                          # 湿度 %
    location = db.Column(db.String(200))                                    # 采集地点
    notes = db.Column(db.Text)                                              # 备注
    status = db.Column(db.String(20), default='normal')                    # normal / warning

    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # 关联详细测量数据
    measurements = db.relationship('Measurement', backref='record',
                                   lazy='dynamic', cascade='all, delete-orphan')

    def calculate_statistics(self):
        """从详细测量数据自动计算统计数据"""
        measurements = self.measurements.all()
        if measurements:
            values = [m.value for m in measurements if m.value is not None]
            if values:
                self.plant_count = len(values)
                self.mean_value = round(sum(values) / len(values), 1)
                self.min_value = round(min(values), 1)
                self.max_value = round(max(values), 1)
                if len(values) > 1:
                    mean = self.mean_value
                    variance = sum((v - mean) ** 2 for v in values) / (len(values) - 1)
                    self.std_value = round(variance ** 0.5, 2)
                else:
                    self.std_value = 0


class Measurement(db.Model):
    """详细测量数据表 —— 对应每个植株的测量值"""
    __tablename__ = 'measurements'
    id = db.Column(db.Integer, primary_key=True)
    record_id = db.Column(db.Integer, db.ForeignKey('records.id'), nullable=False, index=True)

    row_num = db.Column(db.Integer, default=1)                             # 行号
    col_num = db.Column(db.Integer, default=1)                             # 列号
    value = db.Column(db.Float, nullable=False)                            # 测量值
    status = db.Column(db.String(20), default='normal')                    # normal / poor（生长不佳）


class DataCategory(db.Model):
    """预定义的数据分类选项，方便手机端选择"""
    __tablename__ = 'data_categories'
    id = db.Column(db.Integer, primary_key=True)
    plot_type = db.Column(db.String(50), nullable=False)
    species = db.Column(db.String(50), nullable=False)
    sediment = db.Column(db.String(100), default='—')
    treatment = db.Column(db.String(200))
    is_active = db.Column(db.Boolean, default=True)
