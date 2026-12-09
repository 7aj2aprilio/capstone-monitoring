"""Pra-proses citra sebelum OCR (PRD §7.2) memakai OpenCV.

Urutan: koreksi orientasi (Tesseract OSD) -> grayscale -> deskew -> denoise
(hanya untuk citra noisy) -> CLAHE (kontras) -> padding. Tidak ada cropping
agresif supaya teks di tepi tidak terpotong.
"""
from __future__ import annotations

import logging

import cv2
import numpy as np

log = logging.getLogger(__name__)

PAD = 20


def to_gray(img: np.ndarray) -> np.ndarray:
    if img.ndim == 2:
        return img
    if img.shape[2] == 4:
        img = cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)
    return cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)


def fix_orientation(gray: np.ndarray) -> np.ndarray:
    """Putar 90/180/270 derajat berdasarkan Tesseract OSD. Abaikan jika OSD gagal."""
    try:
        import pytesseract

        osd = pytesseract.image_to_osd(gray, config="--psm 0", output_type=pytesseract.Output.DICT)
        rotate = int(osd.get("rotate", 0))
        if osd.get("orientation_conf", 0) < 2 or rotate == 0:
            return gray
        codes = {90: cv2.ROTATE_90_CLOCKWISE, 180: cv2.ROTATE_180, 270: cv2.ROTATE_90_COUNTERCLOCKWISE}
        return cv2.rotate(gray, codes[rotate]) if rotate in codes else gray
    except Exception as exc:  # OSD sering gagal pada halaman dengan sedikit teks
        log.debug("OSD skipped: %s", exc)
        return gray


def estimate_skew(gray: np.ndarray) -> float:
    """Estimasi sudut kemiringan (derajat) dari piksel teks."""
    inv = cv2.bitwise_not(gray)
    thresh = cv2.threshold(inv, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)[1]
    coords = np.column_stack(np.where(thresh > 0))
    if len(coords) < 500:
        return 0.0
    angle = cv2.minAreaRect(coords.astype(np.float32))[-1]
    # Normalisasi ke rentang (-45, 45]
    if angle < -45:
        angle = 90 + angle
    elif angle > 45:
        angle = angle - 90
    return -angle if abs(angle) <= 15 else 0.0  # sudut ekstrem = estimasi salah


def deskew(gray: np.ndarray, min_angle: float = 0.5) -> np.ndarray:
    angle = estimate_skew(gray)
    if abs(angle) < min_angle:
        return gray
    h, w = gray.shape[:2]
    matrix = cv2.getRotationMatrix2D((w / 2, h / 2), angle, 1.0)
    cos, sin = abs(matrix[0, 0]), abs(matrix[0, 1])
    new_w, new_h = int(h * sin + w * cos), int(h * cos + w * sin)
    matrix[0, 2] += new_w / 2 - w / 2
    matrix[1, 2] += new_h / 2 - h / 2
    return cv2.warpAffine(gray, matrix, (new_w, new_h), flags=cv2.INTER_CUBIC, borderValue=255)


def is_noisy(gray: np.ndarray) -> bool:
    """Heuristik: citra scan/foto punya banyak variasi frekuensi tinggi di latar."""
    lap_var = cv2.Laplacian(gray, cv2.CV_64F).var()
    bg = gray[gray > 200]
    bg_std = float(bg.std()) if bg.size else 0.0
    return bg_std > 8 or lap_var > 2500


def preprocess(img: np.ndarray, *, scanned: bool = True) -> np.ndarray:
    gray = to_gray(img)
    gray = fix_orientation(gray)
    gray = deskew(gray)
    if scanned and is_noisy(gray):
        gray = cv2.fastNlMeansDenoising(gray, h=10, templateWindowSize=7, searchWindowSize=21)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    gray = clahe.apply(gray)
    return cv2.copyMakeBorder(gray, PAD, PAD, PAD, PAD, cv2.BORDER_CONSTANT, value=255)
