@echo off
color 0A
title Face Recognition Fix Installer for Windows 11 (Build 26200+)

echo ===================================================================
echo         FACE RECOGNITION FULL FIX INSTALLER (Windows 11)
echo ===================================================================
echo.
echo  This installer will:
echo   - Remove broken dlib/face_recognition
echo   - Install patched dlib for Windows 11 Canary/Dev builds
echo   - Install face_recognition
echo   - Fix 12th/13th Gen Intel CPU issues (E-core crash)
echo   - Verify webcam and dlib functionality
echo.
pause

echo.
echo [1] Uninstalling old/broken dlib versions...
pip uninstall dlib -y
pip uninstall face_recognition -y

echo.
echo [2] Installing patched dlib NO-AVX wheel...
pip install https://github.com/betaflightblackboxlogs/dlib_windows_release/raw/master/dlib-19.24.2-cp311-cp311-win_amd64.whl

echo.
echo [3] Re-installing face_recognition...
pip install face_recognition

echo.
echo [4] Fixing Intel 12th/13th Gen CPU E-core threading bug...
setx OMP_NUM_THREADS 1

echo.
echo [5] Checking if Python detects webcam...
python - << EOF
import cv2
cap = cv2.VideoCapture(0)
if not cap.isOpened():
    print("❌ Webcam NOT detected! Check camera permissions.")
else:
    print("✔ Webcam detected OK.")
cap.release()
EOF

echo.
echo [6] Verifying dlib + face_recognition...
python - << EOF
import face_recognition
import numpy as np

test = np.zeros((500,500,3), dtype=np.uint8)
try:
    face_recognition.face_locations(test)
    print("✔ dlib + face_recognition loaded successfully.")
except Exception as e:
    print("❌ dlib FAILED:", e)
EOF

echo.
echo ===================================================================
echo                 INSTALLATION COMPLETE!
echo ===================================================================
echo If you saw ✔ messages above, your system is READY.
echo.
echo Restart your computer before using the Face Attendance System.
echo.
pause
exit
