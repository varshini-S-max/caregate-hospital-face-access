# 🏥 CareGate: Hospital Zone Pass

> Face-recognition access control for hospitals with role, shift, visitor-pass and **Code Blue** emergency rules.

**Stack:** Python · OpenCV (YuNet + SFace) · Streamlit · SQLite

## ✨ Features
- 🚪 **Zone Scanner** for 7 zones: Reception, OPD, ICU, Operation Theatre, Pharmacy, Ward, Records Room
- 👩‍⚕️ **7 roles:** Admin, Doctor, Nurse, Pharmacist, Security, Patient, Visitor
- 🕒 **Shift-based access** with overnight (night shift) support
- 🎟️ **Visitor passes** that auto-expire
- 🚨 **Code Blue** emergency override (never opens Records Room or expired passes)
- 🧪 Image quality gate (blur and size check)
- 📜 Audit logs with CSV export, plus an overview dashboard
- ✅ 18 unit tests

## 🚀 Run locally
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt
streamlit run streamlit_app.py
```
AI models (~40 MB) download automatically on the first scan.

## ☁️ Deploy on Streamlit Community Cloud
- Branch: `main` · Main file path: `streamlit_app.py`
- `requirements.txt` uses `opencv-python-headless` (no libGL error)
- Free Cloud resets the SQLite DB on restart, so re-register faces before a demo

## 🧪 Tests
```bash
python -m unittest discover tests -v
```

## 📁 Structure
```
caregate-hospital-face-access/
├── streamlit_app.py     # UI
├── caregate/            # config, policy, db, face_engine, model_fetch
├── tests/               # 18 unit tests
├── docs/                # architecture + viva Q&A
├── data/  models/       # runtime files (git-ignored contents)
└── .streamlit/          # medical teal theme
```

## 🔧 Customize
Edit `caregate/config.py` for zones, roles, shifts, timezone and thresholds.

## ⚠️ Limitations
No liveness detection yet, and the emergency toggle has no login. See `docs/ARCHITECTURE.md`.

## 📄 License
MIT
