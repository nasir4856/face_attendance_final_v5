
# Face Recognition Attendance System

![Python](https://img.shields.io/badge/Python-3.9-blue)
![Platform](https://img.shields.io/badge/Platform-Windows-success)
![OpenCV](https://img.shields.io/badge/OpenCV-4.8-orange)
![Status](https://img.shields.io/badge/Status-Stable-brightgreen)
![License](https://img.shields.io/badge/License-Educational-lightgrey)

A **Face Recognition Attendance System** built using **Python, OpenCV, dlib, and Flask** that automates attendance marking through real-time facial recognition. The system eliminates manual attendance, prevents proxy entries, and provides a scalable foundation for academic or organizational use.

---

## 🚀 Key Features

- Real-time face detection and recognition  
- Automated attendance logging with timestamps  
- Web-based dashboard using Flask  
- Scalable dataset structure  
- High accuracy using `dlib` facial embeddings  
- Modular and production-ready codebase  

---

## 🛠️ Tech Stack

| Layer | Technology |
|------|-----------|
| Language | Python 3.9 |
| Computer Vision | OpenCV |
| Face Recognition | dlib, face_recognition |
| Backend | Flask |
| Data Storage | Pickle / CSV / SQLite (optional) |
| Frontend | HTML, CSS, JavaScript |

---

## 📁 Project Structure

```
face_recognition_attendance/
│
├── dataset/
│   ├── Person_1/
│   ├── Person_2/
│
├── static/
│   ├── css/
│   ├── js/
│
├── templates/
│   ├── index.html
│   ├── dashboard.html
│
├── encodings.pickle
├── train_model.py
├── camera.py
├── app.py
├── requirements.txt
└── README.md
```

---

## ⚙️ System Requirements

- **Operating System:** Windows 10 / 11 (64-bit)  
- **Python Version:** 3.9.13 (64-bit)  
- **Camera:** Internal or external webcam  

### Mandatory Native Dependencies

- Visual Studio Build Tools (Desktop development with C++)
- MSVC v142 or v143
- CMake 3.18 or higher

> ⚠️ Python 3.10 and above are **not recommended** due to `dlib` compatibility issues.

---

## 🧪 Environment Setup

### 1️⃣ Create Virtual Environment

```bash
python -m venv venv
venv\Scripts\activate
```

### 2️⃣ Upgrade Base Tools

```bash
pip install --upgrade pip setuptools wheel
```

---

## 📦 Dependency Installation

### Install Core Libraries (Order Matters)

```bash
pip install numpy==1.21.6
pip install opencv-python==4.8.1.78
pip install dlib-bin==19.24.2
pip install face_recognition==1.3.0
pip install flask==2.2.5
pip install imutils==0.5.4
pip install pandas==1.5.3
pip install pillow==9.5.0
```

### Or Install All Dependencies at Once

```bash
pip install -r requirements.txt
```

---
```bash
pip install git+https://github.com/ageitgey/face_recognition_models
python app.py
```

---
## 📜 License

This project is intended for **educational and academic purposes only**.  
For commercial or real-world deployment, ensure compliance with privacy and data protection regulations.
