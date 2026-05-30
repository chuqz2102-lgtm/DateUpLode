import json
from datetime import datetime
from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from models import db, Record, Measurement, DataCategory

api_bp = Blueprint('api', __name__)


@api_bp.route('/categories', methods=['GET'])
@login_required
def get_categories():
    """获取分类选项"""
    plot_type = request.args.get('plot_type', '')
    species = request.args.get('species', '')

    query = DataCategory.query.filter_by(is_active=True)
    if plot_type:
        query = query.filter_by(plot_type=plot_type)
    if species:
        query = query.filter_by(species=species)

    categories = query.all()
    return jsonify([{
        'id': c.id,
        'plot_type': c.plot_type,
        'species': c.species,
        'sediment': c.sediment,
        'treatment': c.treatment
    } for c in categories])


@api_bp.route('/records', methods=['POST'])
@login_required
def api_create_record():
    """API: 创建数据记录（适合手机端JSON提交）"""
    try:
        data = request.get_json()

        if not data:
            return jsonify({'error': '请提供数据'}), 400

        record = Record(
            user_id=current_user.id,
            plot_type=data.get('plot_type', ''),
            species=data.get('species', ''),
            sediment=data.get('sediment', '—'),
            treatment=data.get('treatment', ''),
            measurement_date=datetime.strptime(data['measurement_date'], '%Y-%m-%d').date(),
            weather=data.get('weather'),
            temperature=data.get('temperature'),
            humidity=data.get('humidity'),
            location=data.get('location'),
            notes=data.get('notes'),
            status=data.get('status', 'normal')
        )

        # 添加测量值
        measurements = data.get('measurements', [])
        for item in measurements:
            if isinstance(item, (int, float)):
                m = Measurement(value=float(item), row_num=1, col_num=len(record.measurements.all()) + 1)
            elif isinstance(item, dict):
                m = Measurement(
                    row_num=item.get('row', 1),
                    col_num=item.get('col', 1),
                    value=float(item.get('value', 0)),
                    status=item.get('status', 'normal')
                )
            else:
                continue
            record.measurements.append(m)

        db.session.add(record)
        db.session.flush()
        record.calculate_statistics()
        db.session.commit()

        return jsonify({
            'success': True,
            'message': '数据上传成功',
            'record_id': record.id,
            'plant_count': record.plant_count,
            'mean_value': record.mean_value
        }), 201

    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@api_bp.route('/records', methods=['GET'])
@login_required
def api_get_records():
    """API: 获取数据记录列表"""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)

    query = Record.query.filter_by(user_id=current_user.id)

    # 支持筛选
    for field in ['plot_type', 'species', 'weather', 'treatment']:
        value = request.args.get(field)
        if value:
            query = query.filter(getattr(Record, field) == value)

    date_from = request.args.get('date_from')
    if date_from:
        query = query.filter(Record.measurement_date >= datetime.strptime(date_from, '%Y-%m-%d').date())

    date_to = request.args.get('date_to')
    if date_to:
        query = query.filter(Record.measurement_date <= datetime.strptime(date_to, '%Y-%m-%d').date())

    query = query.order_by(Record.measurement_date.desc())

    pagination = query.paginate(page=page, per_page=per_page, error_out=False)

    records = []
    for r in pagination.items:
        records.append({
            'id': r.id,
            'plot_type': r.plot_type,
            'species': r.species,
            'sediment': r.sediment,
            'treatment': r.treatment,
            'plant_count': r.plant_count,
            'mean_value': r.mean_value,
            'min_value': r.min_value,
            'max_value': r.max_value,
            'std_value': r.std_value,
            'measurement_date': r.measurement_date.isoformat() if r.measurement_date else None,
            'weather': r.weather,
            'temperature': r.temperature,
            'humidity': r.humidity,
            'location': r.location,
            'notes': r.notes,
            'status': r.status,
            'created_at': r.created_at.isoformat() if r.created_at else None
        })

    return jsonify({
        'records': records,
        'page': page,
        'per_page': per_page,
        'total': pagination.total,
        'pages': pagination.pages
    })


@api_bp.route('/records/<int:record_id>', methods=['GET'])
@login_required
def api_get_record(record_id):
    """API: 获取单条记录（含详细测量数据）"""
    record = Record.query.get_or_404(record_id)
    if record.user_id != current_user.id:
        return jsonify({'error': '无权访问'}), 403

    measurements = []
    for m in record.measurements.order_by(Measurement.row_num, Measurement.col_num):
        measurements.append({
            'id': m.id,
            'row': m.row_num,
            'col': m.col_num,
            'value': m.value,
            'status': m.status
        })

    return jsonify({
        'id': record.id,
        'plot_type': record.plot_type,
        'species': record.species,
        'sediment': record.sediment,
        'treatment': record.treatment,
        'plant_count': record.plant_count,
        'mean_value': record.mean_value,
        'min_value': record.min_value,
        'max_value': record.max_value,
        'std_value': record.std_value,
        'measurement_date': record.measurement_date.isoformat() if record.measurement_date else None,
        'weather': record.weather,
        'temperature': record.temperature,
        'humidity': record.humidity,
        'location': record.location,
        'notes': record.notes,
        'status': record.status,
        'measurements': measurements
    })


@api_bp.route('/stats/summary', methods=['GET'])
@login_required
def api_stats_summary():
    """API: 汇总统计"""
    stats = {
        'by_species': {},
        'by_plot_type': {},
        'by_weather': {},
        'total_records': Record.query.filter_by(user_id=current_user.id).count(),
        'total_measurements': db.session.query(db.func.count(Measurement.id))
            .join(Record).filter(Record.user_id == current_user.id).scalar()
    }

    # 按物种
    species_stats = db.session.query(
        Record.species,
        db.func.count(Record.id),
        db.func.avg(Record.mean_value),
        db.func.min(Record.min_value),
        db.func.max(Record.max_value)
    ).filter(Record.user_id == current_user.id).group_by(Record.species).all()

    for s in species_stats:
        stats['by_species'][s[0]] = {
            'count': s[1], 'avg_mean': round(s[2], 1) if s[2] else None,
            'min': s[3], 'max': s[4]
        }

    # 按地块类型
    plot_stats = db.session.query(
        Record.plot_type,
        db.func.count(Record.id)
    ).filter(Record.user_id == current_user.id).group_by(Record.plot_type).all()

    for p in plot_stats:
        stats['by_plot_type'][p[0]] = p[1]

    return jsonify(stats)


@api_bp.route('/weather', methods=['GET'])
@login_required
def api_get_weather_suggestions():
    """获取天气建议（可集成真实天气API）"""
    # 这里返回预设天气选项
    weather_options = [
        '晴', '多云', '阴', '小雨', '中雨', '大雨',
        '雷阵雨', '小雪', '中雪', '大风', '雾', '霾',
        '晴转多云', '多云转阴', '阴转小雨', '雨后转晴'
    ]
    return jsonify({'weather_options': weather_options})


@api_bp.route('/records/batch-delete', methods=['POST'])
@login_required
def api_batch_delete():
    """API: 批量删除"""
    data = request.get_json()
    ids = data.get('ids', [])
    if not ids:
        return jsonify({'error': '请提供要删除的记录ID'}), 400

    deleted = Record.query.filter(
        Record.id.in_(ids),
        Record.user_id == current_user.id
    ).delete(synchronize_session='fetch')
    db.session.commit()

    return jsonify({'success': True, 'deleted_count': deleted})
