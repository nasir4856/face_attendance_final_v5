import os
import io
import json
import shutil
from flask import Flask, render_template, request, jsonify, session, redirect, url_for, send_file, flash, abort
from models import db, Student, AttendanceSession, AdminUser
from utils.face_utils import recognize_images, register_images_from_folder, load_encodings_if_exists
from utils.db_utils import ensure_student, mark_checkin, mark_checkout, get_active_sessions
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import date, datetime
import csv

app = Flask(__name__)
app.secret_key = os.environ.get('FLASK_SECRET', 'dev-secret')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///attendance.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['ADMIN_INVITE'] = os.environ.get('ADMIN_INVITE', 'c65')
app.config['MAX_CONTENT_LENGTH'] = 300 * 1024 * 1024

db.init_app(app)
with app.app_context():
    db.create_all()

# ---------------------------
# Template filters
# ---------------------------
@app.template_filter('t12')
def t12(value):
    if not value:
        return '-'
    return value.strftime('%I:%M %p').lstrip('0')

@app.template_filter('durfmt')
def durfmt(value):
    try:
        hrs = int(value)
        mins = int(round((value - hrs) * 60))
        if mins == 60:
            hrs += 1
            mins = 0
        parts = []
        if hrs > 0:
            parts.append(f"{hrs} hr")
        if mins > 0:
            parts.append(f"{mins} min")
        return ' '.join(parts) if parts else '0 min'
    except Exception:
        return '-'

# ---------------------------
# Helpers
# ---------------------------
def admin_required(fn):
    from functools import wraps
    @wraps(fn)
    def wrapper(*a, **k):
        if not session.get('admin'):
            return redirect(url_for('admin_login'))
        return fn(*a, **k)
    return wrapper

def safe_send_dataset_file(rel_path):
    """
    rel_path: e.g. '21C001/1.jpg' (no leading slash)
    Will serve file from ./dataset/<rel_path> if exists else static/no_image.jpg
    """
    base = os.path.join(os.getcwd(), 'dataset')
    normalized = os.path.normpath(os.path.join(base, rel_path))
    # Prevent directory traversal
    if not normalized.startswith(os.path.abspath(base)):
        return send_file('static/no_image.jpg')
    if not os.path.exists(normalized):
        return send_file('static/no_image.jpg')
    return send_file(normalized)

# ---------------------------
# Routes - Public UI pages
# ---------------------------
@app.route('/')
def index():
    return redirect(url_for('checkin'))

@app.route('/register', methods=['GET'])
def register_page():
    return render_template('register.html')

@app.route('/checkin', methods=['GET'])
def checkin():
    return render_template('checkin.html')

@app.route('/checkout', methods=['GET'])
def checkout():
    return render_template('checkout.html')

# ---------------------------
# Admin auth + register
# ---------------------------
@app.route('/admin/register', methods=['GET','POST'])
def admin_register():
    if request.method == 'POST':
        code = request.form.get('invite','').strip()
        username = request.form.get('username','').strip()
        password = request.form.get('password','').strip()
        if code != app.config['ADMIN_INVITE']:
            flash('Invalid invite code','danger'); return redirect(url_for('admin_register'))
        if not username or not password:
            flash('Provide username and password','danger'); return redirect(url_for('admin_register'))
        existing = AdminUser.query.filter_by(username=username).first()
        if existing:
            flash('Username already exists','danger'); return redirect(url_for('admin_register'))
        admin = AdminUser(username=username, password_hash=generate_password_hash(password))
        db.session.add(admin); db.session.commit()
        flash('Admin registered. You can now login.','success'); return redirect(url_for('admin_login'))
    return render_template('admin_register.html')

@app.route('/admin/login', methods=['GET','POST'])
def admin_login():
    if request.method == 'POST':
        u = request.form.get('username','')
        p = request.form.get('password','')
        admin = AdminUser.query.filter_by(username=u).first()
        if admin and check_password_hash(admin.password_hash, p):
            session['admin'] = admin.username
            return redirect(url_for('admin_dashboard'))
        flash('Invalid credentials','danger')
    return render_template('admin_login.html')

@app.route('/admin/logout')
def admin_logout():
    session.pop('admin', None)
    return redirect(url_for('admin_login'))

# ---------------------------
# Admin Dashboard (search + sort)
# ---------------------------
@app.route('/admin', methods=['GET','POST'])
@admin_required
def admin_dashboard():
    # date handling
    the_date = request.args.get('date')
    if the_date:
        report_date = datetime.strptime(the_date, '%Y-%m-%d').date()
    else:
        report_date = date.today()

    # search + sort from query params
    search_query = (request.args.get('search') or '').strip()
    sort_by = (request.args.get('sort') or '').strip()

    # active and completed sessions
    active = get_active_sessions(report_date)
    completed = AttendanceSession.query.filter(
        AttendanceSession.date==report_date,
        AttendanceSession.check_out!=None
    ).order_by(AttendanceSession.check_in.desc()).limit(200).all()

    # base students query
    students_q = Student.query

    # apply search if provided (filter by roll_no or name, case-insensitive)
    if search_query:
        like = f"%{search_query}%"
        students_q = students_q.filter(
            db.or_(
                Student.roll_no.ilike(like),
                Student.name.ilike(like)
            )
        )

    # fetch students list
    students = students_q.order_by(Student.roll_no).all()

    # build rows with session counts and total_hours
    rows = []
    for s in students:
        sessions = AttendanceSession.query.filter_by(student_id=s.id, date=report_date).order_by(AttendanceSession.check_in).all()
        total_hours = sum((sess.duration or 0) for sess in sessions)
        rows.append({
            'name': s.name,
            'roll_no': s.roll_no,
            'sessions': len(sessions),
            'total_hours': round(total_hours, 2),
            'raw_sessions': sessions
        })

    # client-side sort options: roll, name, sessions, hours
    if sort_by:
        if sort_by == 'roll':
            rows.sort(key=lambda r: (r['roll_no'] or '').lower())
        elif sort_by == 'name':
            rows.sort(key=lambda r: (r['name'] or '').lower())
        elif sort_by == 'sessions':
            rows.sort(key=lambda r: r['sessions'], reverse=True)
        elif sort_by == 'hours':
            rows.sort(key=lambda r: r['total_hours'], reverse=True)

    return render_template(
        'admin_dashboard.html',
        data=rows,
        report_date=report_date,
        recent_logs=completed,
        active_sessions=active,
        students=students,
        admin_username=session.get('admin'),
        search_query=search_query,
        sort=sort_by
    )

# ---------------------------
# Export CSV
# ---------------------------
@app.route('/admin/export', methods=['GET'])
@admin_required
def export_csv():
    the_date = request.args.get('date')
    if the_date:
        report_date = datetime.strptime(the_date, '%Y-%m-%d').date()
    else:
        report_date = date.today()
    mem = io.StringIO(); w = csv.writer(mem)
    w.writerow(['roll_no','name','check_in','check_out','duration_hrs'])
    students = Student.query.order_by(Student.roll_no).all()
    for s in students:
        sessions = AttendanceSession.query.filter_by(student_id=s.id, date=report_date).all()
        for sess in sessions:
            w.writerow([s.roll_no, s.name, sess.check_in.isoformat() if sess.check_in else '', sess.check_out.isoformat() if sess.check_out else '', sess.duration or 0.0])
    mem.seek(0)
    return send_file(io.BytesIO(mem.getvalue().encode()), mimetype='text/csv', as_attachment=True, download_name=f'attendance_{report_date}.csv')

# ---------------------------
# API Register (upload images)
# ---------------------------
@app.route('/api/register', methods=['POST'])
def api_register():
    name = request.form.get('name','').strip()
    roll = request.form.get('roll','').strip()
    files = request.files.getlist('images')
    if not name or not roll or not files:
        return jsonify({'status':'error','message':'name, roll and images required'}),400
    dataset_dir = os.path.join('dataset', roll)
    os.makedirs(dataset_dir, exist_ok=True)
    saved = 0
    for i, f in enumerate(files):
        try:
            # save with unique timestamped names to avoid overwrite
            fname = os.path.join(dataset_dir, f'{int(datetime.now().timestamp()*1000)}_{i}.jpg')
            f.save(fname)
            saved += 1
        except Exception as ex:
            app.logger.exception('save failed %s', ex)
            continue
    try:
        ensure_student(name, roll)
    except Exception as ex:
        app.logger.exception('ensure_student failed %s', ex)
    try:
        res = register_images_from_folder(name, roll)
        msg = f"Training completed. Saved {res.get('saved',0)} encodings. {saved} images saved."
        return jsonify({'status':'ok','message':msg})
    except Exception as ex:
        app.logger.exception('training failed %s', ex)
        return jsonify({'status':'error','message':f'Error training: {str(ex)}'}),500

# ---------------------------
# API Recognize
# ---------------------------
@app.route('/api/recognize', methods=['POST'])
def api_recognize():
    data = request.get_json() or {}
    images = data.get('images',[])
    action = data.get('action','checkin')
    if len(images) < 2:
        return jsonify({'status':'error','message':'send two images for liveness/motion check'}),400
    result = recognize_images(images)
    name = result.get('name')
    live = result.get('live', False)
    dist = result.get('distance', None)
    if name and name!='Unknown' and live:
        if action=='checkin':
            res = mark_checkin(name)
        else:
            res = mark_checkout(name)
        return jsonify({'status':'ok','name':name,'live':live,'marked': res.get('marked', False), 'message':res.get('message','') , 'distance':dist})
    else:
        return jsonify({'status':'fail','name':name,'live':live,'distance':dist,'message':'Not marked - not live or unknown'})

# ---------------------------
# JSON endpoints
# ---------------------------
@app.route('/admin/json_students')
def json_students():
    students = Student.query.order_by(Student.roll_no).all()
    return jsonify([{'roll': s.roll_no, 'name': s.name} for s in students])

@app.route('/admin/json_logs')
def json_logs():
    logs = AttendanceSession.query.order_by(AttendanceSession.check_in.desc()).limit(100).all()
    out = []
    for l in logs:
        out.append({'roll': l.student.roll_no, 'name': l.student.name, 'check_in': l.check_in.isoformat() if l.check_in else None, 'check_out': l.check_out.isoformat() if l.check_out else None})
    return jsonify(out)

# ---------------------------
# Serve dataset images safely
# ---------------------------
@app.route('/static/dataset/<path:filename>')
def dataset_file(filename):
    return safe_send_dataset_file(filename)

# ---------------------------
# Edit student
# ---------------------------
@app.route('/admin/edit_student/<roll_no>', methods=['GET','POST'])
@admin_required
def edit_student(roll_no):
    student = Student.query.filter_by(roll_no=roll_no).first()
    if not student:
        flash("Student not found.", "danger")
        return redirect("/admin")

    if request.method == "POST":
        new_name = request.form.get("name", "").strip()
        new_roll = request.form.get("roll", "").strip()

        if not new_name or not new_roll:
            flash("Name and Roll cannot be empty!", "danger")
            return redirect(request.url)

        # If roll changed, rename dataset folder if exists
        old_roll = student.roll_no
        if new_roll != old_roll:
            old_folder = os.path.join("dataset", old_roll)
            new_folder = os.path.join("dataset", new_roll)
            try:
                if os.path.exists(old_folder):
                    os.makedirs(os.path.dirname(new_folder), exist_ok=True)
                    shutil.move(old_folder, new_folder)
            except Exception as ex:
                app.logger.exception("Failed to rename dataset folder: %s", ex)
                flash("Warning: failed to move dataset folder. Roll changed in DB only.", "warning")

        # Update DB
        student.name = new_name
        student.roll_no = new_roll
        db.session.commit()

        flash("Student updated successfully!", "success")
        return redirect("/admin")

    return render_template("admin_edit_student.html", student=student)

# ---------------------------
# Delete student
# ---------------------------
@app.post("/admin/delete_student/<roll_no>")
@admin_required
def delete_student(roll_no):
    # Find the student
    student = Student.query.filter_by(roll_no=roll_no).first()

    if not student:
        flash("Student not found.", "danger")
        return redirect("/admin")

    # Delete sessions for this student
    AttendanceSession.query.filter_by(student_id=student.id).delete()

    # Delete the student itself
    db.session.delete(student)
    db.session.commit()

    # Delete dataset folder
    folder = os.path.join("dataset", roll_no)
    if os.path.exists(folder):
        shutil.rmtree(folder, ignore_errors=True)

    flash("Student deleted successfully.", "success")
    return redirect("/admin")

# ---------------------------
# App start
# ---------------------------
if __name__ == '__main__':
    load_encodings_if_exists()
    app.run(host='0.0.0.0', port=5000, debug=True)
