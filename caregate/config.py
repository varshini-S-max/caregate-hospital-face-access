from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
MODELS_DIR = ROOT / "models"
DATA_DIR = ROOT / "data"
DB_PATH = DATA_DIR / "caregate.db"

DETECTOR_MODEL = MODELS_DIR / "face_detection_yunet_2023mar.onnx"
RECOGNIZER_MODEL = MODELS_DIR / "face_recognition_sface_2021dec.onnx"

# Cloud servers run in UTC, so shifts must use the hospital's local time
TIMEZONE = "Asia/Kolkata"


def now() -> datetime:
    return datetime.now(ZoneInfo(TIMEZONE))


MATCH_THRESHOLD = 0.363   # SFace cosine threshold (higher = stricter)
DETECT_CONFIDENCE = 0.85
MIN_FACE_PX = 80
MIN_SHARPNESS = 40.0

ZONES = {
    "Reception": "Front desk and waiting area",
    "OPD Clinic": "Outpatient consultation rooms",
    "ICU": "Intensive Care Unit",
    "Operation Theatre": "Surgery block",
    "Pharmacy": "Medicine store",
    "General Ward": "Inpatient wards",
    "Records Room": "Medical records and servers",
}

ROLE_ACCESS = {
    "ADMIN": list(ZONES.keys()),
    "DOCTOR": ["Reception", "OPD Clinic", "ICU", "Operation Theatre", "Pharmacy", "General Ward", "Records Room"],
    "NURSE": ["Reception", "OPD Clinic", "ICU", "Operation Theatre", "General Ward"],
    "PHARMACIST": ["Reception", "Pharmacy"],
    "SECURITY": ["Reception", "OPD Clinic", "Pharmacy", "General Ward"],
    "PATIENT": ["Reception", "OPD Clinic", "General Ward"],
    "VISITOR": ["Reception", "General Ward"],
}

# Code Blue: these roles may enter clinical zones at any hour
EMERGENCY_ROLES = ["ADMIN", "DOCTOR", "NURSE", "SECURITY"]
CLINICAL_ZONES = ["OPD Clinic", "ICU", "Operation Theatre", "Pharmacy", "General Ward"]

# Shift name -> (start_hour, end_hour). NIGHT wraps past midnight.
SHIFTS = {
    "MORNING (6-14)": (6, 14),
    "EVENING (14-22)": (14, 22),
    "NIGHT (22-6)": (22, 6),
    "ALL DAY (24x7)": (0, 24),
    "VISITING HOURS (16-19)": (16, 19),
}
