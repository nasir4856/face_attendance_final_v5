Face Attendance — Final Complete Build (v5)
==========================================
- Uses face_recognition (dlib-backed). If installing dlib/face_recognition on Windows fails, see README notes.
- Flask app with Register, Check-In, Check-Out, Admin (invite code c65).
- Times displayed in 12-hour AM/PM and durations as 'X hr Y min'.

Run:
1. python -m venv myenv
2. myenv\Scripts\activate (Windows) or source myenv/bin/activate
3. pip install -r requirements.txt
4. pip install git+https://github.com/ageitgey/face_recognition_models
5. python app.py
