"""Auto-download ONNX models on first run (they are not stored in git)."""
import urllib.request

from . import config

BASE = "https://github.com/opencv/opencv_zoo/raw/main/models"
MODELS = {
    config.DETECTOR_MODEL: f"{BASE}/face_detection_yunet/face_detection_yunet_2023mar.onnx",
    config.RECOGNIZER_MODEL: f"{BASE}/face_recognition_sface/face_recognition_sface_2021dec.onnx",
}


def ensure_models():
    config.MODELS_DIR.mkdir(exist_ok=True)
    for path, url in MODELS.items():
        if path.exists() and path.stat().st_size > 100_000:
            continue
        urllib.request.urlretrieve(url, path)
