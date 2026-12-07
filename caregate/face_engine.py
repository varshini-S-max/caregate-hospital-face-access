"""YuNet detection + SFace recognition (OpenCV only)."""
from dataclasses import dataclass
from typing import Optional
import cv2
import numpy as np

from . import config


@dataclass
class FaceResult:
    box: tuple
    embedding: Optional[np.ndarray]
    quality_ok: bool
    quality_msg: str


class FaceEngine:
    def __init__(self):
        for m in (config.DETECTOR_MODEL, config.RECOGNIZER_MODEL):
            if not m.exists():
                raise FileNotFoundError(f"Model missing: {m.name}")
        self.detector = cv2.FaceDetectorYN.create(
            str(config.DETECTOR_MODEL), "", (320, 320), config.DETECT_CONFIDENCE, 0.3, 5000)
        self.recognizer = cv2.FaceRecognizerSF.create(str(config.RECOGNIZER_MODEL), "")

    def analyse(self, bgr) -> Optional[FaceResult]:
        h, w = bgr.shape[:2]
        self.detector.setInputSize((w, h))
        _, faces = self.detector.detect(bgr)
        if faces is None or len(faces) == 0:
            return None
        face = max(faces, key=lambda f: f[2] * f[3])
        x, y, fw, fh = [int(v) for v in face[:4]]
        box = (x, y, fw, fh)
        if min(fw, fh) < config.MIN_FACE_PX:
            return FaceResult(box, None, False, "Face too small - move closer")
        crop = bgr[max(0, y):y + fh, max(0, x):x + fw]
        if crop.size == 0:
            return FaceResult(box, None, False, "Face partly out of frame")
        sharp = cv2.Laplacian(cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY), cv2.CV_64F).var()
        if sharp < config.MIN_SHARPNESS:
            return FaceResult(box, None, False, "Image blurry - hold still")
        emb = self.recognizer.feature(self.recognizer.alignCrop(bgr, face))
        return FaceResult(box, emb, True, "OK")

    def best_match(self, emb, gallery):
        best_id, best = None, -1.0
        for uid, vec in gallery:
            s = self.recognizer.match(emb, vec, cv2.FaceRecognizerSF_FR_COSINE)
            if s > best:
                best_id, best = uid, s
        if best_id is not None and best >= config.MATCH_THRESHOLD:
            return best_id, best
        return None, best
