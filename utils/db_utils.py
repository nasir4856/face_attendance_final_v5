from models import db, Student, AttendanceSession
from datetime import datetime, date
import os

def ensure_student(name, roll):
    s = Student.query.filter_by(roll_no=roll).first()
    if s: return s
    s = Student(name=name, roll_no=roll, image_folder=os.path.join('dataset', roll))
    db.session.add(s); db.session.commit()
    return s

def mark_checkin(student_name):
    student = Student.query.filter_by(roll_no=student_name).first() or Student.query.filter_by(name=student_name).first()
    if not student:
        return {'marked': False, 'message': f"Unknown: {student_name}"}
    today = date.today()
    open_sessions = AttendanceSession.query.filter_by(student_id=student.id, date=today, check_out=None).all()
    if open_sessions:
        return {'marked': False, 'message': f"{student.name} already checked in at {open_sessions[-1].check_in.strftime('%I:%M %p')}"}
    session = AttendanceSession(student_id=student.id, date=today, check_in=datetime.now())
    db.session.add(session)
    db.session.commit()
    return {'marked': True, 'message': f"{student.name} checked in at {session.check_in.strftime('%I:%M %p').lstrip('0')}"}

def mark_checkout(student_name):
    student = Student.query.filter_by(roll_no=student_name).first() or Student.query.filter_by(name=student_name).first()
    if not student:
        return {'marked': False, 'message': f"Unknown: {student_name}"}
    today = date.today()
    open_sessions = AttendanceSession.query.filter_by(student_id=student.id, date=today, check_out=None).order_by(AttendanceSession.check_in).all()
    if not open_sessions:
        return {'marked': False, 'message': f"{student.name} has no active session to check out."}
    last = open_sessions[-1]
    now = datetime.now()
    last.check_out = now
    last.duration = (last.check_out - last.check_in).total_seconds() / 3600.0
    db.session.commit()
    return {'marked': True, 'message': f"{student.name} checked out at {now.strftime('%I:%M %p').lstrip('0')} (session {last.duration:.2f} hrs)"}

def get_active_sessions(target_date=None):
    if target_date is None:
        target_date = date.today()
    active = AttendanceSession.query.filter(AttendanceSession.date==target_date, AttendanceSession.check_out==None).all()
    out = []
    for s in active:
        out.append({'roll': s.student.roll_no, 'name': s.student.name, 'check_in': s.check_in.isoformat() if s.check_in else None})
    return out
