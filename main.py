import json
from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from models import db, Record, Measurement, DataCategory
from sqlalchemy import func, and_

main_bp = Blueprint('main', __name__)


@main_bp.route('/')
def index():
    """首页"""
    return render_template('index.html')


@main_bp.route('/dashboard')
@login_required
def dashboard():
    """用户仪表盘"""
    total_records = Record.query.filter_by(user_id=current_user.id).count()
    today = datetime.utcnow().date()
    today_records = Record.query.filter(
        Record.user_id == current_user.id,
        Record.measurement_date == today
    ).count()

    # 按物种统计
    species_stats = db.session.query(
        Record.species,
        func.count(Record.id).label('count'),
        func.avg(Record.mean_value).label('avg_mean')
    ).filter(Record.user_id == current_user.id).group_by(Record.species).all()

    # 按天气统计
    weather_stats = db.session.query(
        Record.weather,
        func.count(Record.id).label('count')
    ).filter(Record.user_id == current_user.id).group_by(Record.weather).all()

    # 最近记录
    recent_records = Record.query.filter_by(user_id=current_user.id) \
        .order_by(Record.measurement_date.desc()).limit(10).all()

    return render_template('dashboard.html',
                           total_records=total_records,
                           today_records=today_records,
                           species_stats=species_stats,
                           weather_stats=weather_stats,
                           recent_records=recent_records)


@main_bp.route('/upload', methods=['GET', 'POST'])
@login_required
def upload():
    """数据上传页面"""
    categories = DataCategory.query.filter_by(is_active=True).all()

    if request.method == 'POST':
        try:
            plot_type = request.form.get('plot_type', '').strip()
            species = request.form.get('species', '').strip()
            sediment = request.form.get('sediment', '—').strip() or '—'
            treatment = request.form.get('treatment', '').strip()
            measurement_date = request.form.get('measurement_date', '')
            weather = request.form.get('weather', '').strip()
            temperature = request.form.get('temperature', '')
            humidity = request.form.get('humidity', '')
            location = request.form.get('location', '').strip()
            notes = request.form.get('notes', '').strip()
            status = request.form.get('status', 'normal')

            # 解析测量值 (支持 JSON 数组或逐行输入)
            measurements_json = request.form.get('measurements_json', '[]')

            if not plot_type or not species or not treatment:
                flash('请填写必要的分类信息', 'error')
                return render_template('upload.html', categories=categories)

            if not measurement_date:
                flash('请选择测量日期', 'error')
                return render_template('upload.html', categories=categories)

            # 创建记录
            record = Record(
                user_id=current_user.id,
                plot_type=plot_type,
                species=species,
                sediment=sediment,
                treatment=treatment,
                measurement_date=datetime.strptime(measurement_date, '%Y-%m-%d').date(),
                weather=weather if weather else None,
                temperature=float(temperature) if temperature else None,
                humidity=float(humidity) if humidity else None,
                location=location if location else None,
                notes=notes if notes else None,
                status=status
            )

            # 添加详细测量数据
            try:
                measurements_data = json.loads(measurements_json)
            except (json.JSONDecodeError, TypeError):
                measurements_data = []

            if measurements_data:
                for i, val in enumerate(measurements_data):
                    if val is not None and val != '':
                        row_num = (i // 4) + 1  # 假设每行最多4列
                        col_num = (i % 4) + 1
                        m = Measurement(
                            record=record,
                            row_num=row_num,
                            col_num=col_num,
                            value=float(val)
                        )
                        db.session.add(m)

            # 也处理逐行输入
            row_index = 1
            while True:
                row_key = f'row_{row_index}'
                if row_key not in request.form:
                    break
                row_values = request.form.getlist(row_key)
                for col_idx, val in enumerate(row_values):
                    if val.strip():
                        m = Measurement(
                            record=record,
                            row_num=row_index,
                            col_num=col_idx + 1,
                            value=float(val.strip())
                        )
                        db.session.add(m)
                row_index += 1

            db.session.add(record)
            db.session.flush()  # 获取 record.id

            # 自动计算统计数据
            record.calculate_statistics()
            db.session.commit()

            flash(f'数据上传成功！共录入 {record.plant_count} 条测量数据。', 'success')
            return redirect(url_for('main.view_records'))

        except Exception as e:
            db.session.rollback()
            flash(f'上传失败: {str(e)}', 'error')
            return render_template('upload.html', categories=categories)

    return render_template('upload.html', categories=categories)


@main_bp.route('/records')
@login_required
def view_records():
    """查看数据记录"""
    page = request.args.get('page', 1, type=int)
    per_page = 20

    # 筛选参数
    plot_type_filter = request.args.get('plot_type', '')
    species_filter = request.args.get('species', '')
    weather_filter = request.args.get('weather', '')
    date_from = request.args.get('date_from', '')
    date_to = request.args.get('date_to', '')
    search = request.args.get('search', '')

    query = Record.query.filter_by(user_id=current_user.id)

    if plot_type_filter:
        query = query.filter(Record.plot_type == plot_type_filter)
    if species_filter:
        query = query.filter(Record.species == species_filter)
    if weather_filter:
        query = query.filter(Record.weather == weather_filter)
    if date_from:
        query = query.filter(Record.measurement_date >= datetime.strptime(date_from, '%Y-%m-%d').date())
    if date_to:
        query = query.filter(Record.measurement_date <= datetime.strptime(date_to, '%Y-%m-%d').date())
    if search:
        query = query.filter(
            Record.treatment.contains(search) |
            Record.location.contains(search) |
            Record.notes.contains(search)
        )

    query = query.order_by(Record.measurement_date.desc(), Record.created_at.desc())
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    records = pagination.items

    # 获取筛选项的候选值
    plot_types = db.session.query(Record.plot_type).filter(
        Record.user_id == current_user.id
    ).distinct().all()
    species_list = db.session.query(Record.species).filter(
        Record.user_id == current_user.id
    ).distinct().all()
    weather_list = db.session.query(Record.weather).filter(
        Record.user_id == current_user.id,
        Record.weather.isnot(None)
    ).distinct().all()

    return render_template('view_records.html',
                           records=records,
                           pagination=pagination,
                           plot_types=[p[0] for p in plot_types],
                           species_list=[s[0] for s in species_list],
                           weather_list=[w[0] for w in weather_list],
                           current_filters={
                               'plot_type': plot_type_filter,
                               'species': species_filter,
                               'weather': weather_filter,
                               'date_from': date_from,
                               'date_to': date_to,
                               'search': search
                           })


@main_bp.route('/record/<int:record_id>')
@login_required
def record_detail(record_id):
    """单条记录详情"""
    record = Record.query.get_or_404(record_id)
    if record.user_id != current_user.id and current_user.role != 'admin':
        flash('无权查看该记录', 'error')
        return redirect(url_for('main.view_records'))

    measurements = record.measurements.order_by(
        Measurement.row_num, Measurement.col_num
    ).all()

    # 组织成二维表格
    max_row = max((m.row_num for m in measurements), default=0)
    max_col = max((m.col_num for m in measurements), default=0)
    grid = {}
    for m in measurements:
        grid[(m.row_num, m.col_num)] = m

    return render_template('record_detail.html',
                           record=record,
                           grid=grid,
                           max_row=max_row,
                           max_col=max_col)


@main_bp.route('/record/<int:record_id>/delete', methods=['POST'])
@login_required
def delete_record(record_id):
    """删除记录"""
    record = Record.query.get_or_404(record_id)
    if record.user_id != current_user.id and current_user.role != 'admin':
        flash('无权删除该记录', 'error')
        return redirect(url_for('main.view_records'))

    db.session.delete(record)
    db.session.commit()
    flash('记录已删除', 'success')
    return redirect(url_for('main.view_records'))


@main_bp.route('/statistics')
@login_required
def statistics():
    """统计分析页面"""
    # 按地块类型 + 物种 + 处理 分组统计
    stats = db.session.query(
        Record.plot_type,
        Record.species,
        Record.sediment,
        Record.treatment,
        func.count(Record.id).label('count'),
        func.avg(Record.mean_value).label('avg_mean'),
        func.min(Record.min_value).label('overall_min'),
        func.max(Record.max_value).label('overall_max'),
        func.avg(Record.std_value).label('avg_std')
    ).filter(Record.user_id == current_user.id) \
     .group_by(Record.plot_type, Record.species, Record.sediment, Record.treatment) \
     .order_by(Record.plot_type, Record.species, Record.treatment).all()

    # 按日期统计趋势
    date_stats = db.session.query(
        Record.measurement_date,
        Record.species,
        func.avg(Record.mean_value).label('avg_mean'),
        func.count(Record.id).label('count')
    ).filter(Record.user_id == current_user.id) \
     .group_by(Record.measurement_date, Record.species) \
     .order_by(Record.measurement_date.asc()).all()

    # 按天气分组
    weather_analysis = db.session.query(
        Record.weather,
        func.count(Record.id).label('count'),
        func.avg(Record.mean_value).label('avg_mean')
    ).filter(
        Record.user_id == current_user.id,
        Record.weather.isnot(None)
    ).group_by(Record.weather).all()

    return render_template('statistics.html',
                           stats=stats,
                           date_stats=date_stats,
                           weather_analysis=weather_analysis)


@main_bp.route('/export')
@login_required
def export_data():
    """导出数据为 Excel"""
    import pandas as pd
    from io import BytesIO
    from flask import send_file

    records = Record.query.filter_by(user_id=current_user.id) \
        .order_by(Record.plot_type, Record.species, Record.measurement_date).all()

    data = []
    for r in records:
        data.append({
            '地块类型': r.plot_type,
            '物种': r.species,
            '底泥': r.sediment,
            '处理': r.treatment,
            '株数': r.plant_count,
            '均值': r.mean_value,
            '最小值': r.min_value,
            '最大值': r.max_value,
            '标准差': r.std_value,
            '测量日期': r.measurement_date.isoformat() if r.measurement_date else '',
            '天气': r.weather or '',
            '温度(℃)': r.temperature or '',
            '湿度(%)': r.humidity or '',
            '地点': r.location or '',
            '备注': r.notes or '',
            '状态': r.status,
            '上传时间': r.created_at.isoformat() if r.created_at else ''
        })

    df = pd.DataFrame(data)
    output = BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, sheet_name='数据总览', index=False)

        # 也导出详细测量数据
        detail_data = []
        for r in records:
            for m in r.measurements.order_by(Measurement.row_num, Measurement.col_num):
                detail_data.append({
                    '地块类型': r.plot_type,
                    '物种': r.species,
                    '处理': r.treatment,
                    '行': m.row_num,
                    '列': m.col_num,
                    '测量值': m.value,
                    '状态': m.status,
                    '测量日期': r.measurement_date.isoformat() if r.measurement_date else ''
                })
        if detail_data:
            df_detail = pd.DataFrame(detail_data)
            df_detail.to_excel(writer, sheet_name='详细测量数据', index=False)

    output.seek(0)

    return send_file(
        output,
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        as_attachment=True,
        download_name=f'植物数据_导出_{datetime.utcnow().strftime("%Y%m%d_%H%M%S")}.xlsx'
    )
