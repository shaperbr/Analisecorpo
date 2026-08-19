"""Localização das alturas anatômicas (ombro, cintura, quadril, joelho...).

Duas estratégias:

* **heurística** (padrão, só numpy): parte de frações antropométricas clássicas
  (Drillis & Contini) sobre o segmento topo-da-cabeça→tornozelo e refina cada
  ponto procurando o máximo/mínimo local de largura do tronco. Não estima
  inclinação de ombro/quadril.
* **mediapipe**: usa os 33 pontos do Pose para obter as alturas reais e,
  principalmente, a **inclinação** de ombros e quadril — sinal essencial para o
  controle de qualidade, porque rotação de tronco é a maior fonte de falso
  progresso entre duas fotos.
"""

from __future__ import annotations

import numpy as np

from analisecorpo.geometry import center_column, torso_width, vertical_extent
from analisecorpo.models import BodyLandmarks

# Frações do segmento cabeça→tornozelo usadas como chute inicial.
PRIOR = {
    "shoulder": 0.182,
    "chest": 0.280,
    "waist": 0.400,
    "hip": 0.470,
    "knee": 0.715,
}

# Janelas de busca (fração da estatura) em torno de cada chute inicial.
SEARCH = {
    "shoulder": (0.12, 0.28),
    "waist": (0.30, 0.48),
    "hip": (0.44, 0.58),
}


def _profile(mask: np.ndarray, top: int, stature: float, center_x: float,
             window: tuple[float, float]) -> tuple[np.ndarray, np.ndarray]:
    """Perfil de largura do tronco dentro de uma janela vertical."""
    lo = int(round(top + window[0] * stature))
    hi = int(round(top + window[1] * stature))
    lo = max(lo, top)
    hi = min(max(hi, lo + 1), mask.shape[0])
    ys = np.arange(lo, hi)
    widths = np.array([torso_width(mask, y, center_x) for y in ys], dtype=float)
    return ys, widths


def from_mask(mask: np.ndarray) -> BodyLandmarks:
    """Estima os landmarks apenas a partir da silhueta."""
    top, bottom = vertical_extent(mask)
    stature = float(bottom - top)
    if stature < 20:
        raise ValueError("silhueta pequena demais para medir (< 20 px de altura)")

    center_x = center_column(mask, top + int(0.20 * stature), top + int(0.50 * stature))

    ys, widths = _profile(mask, top, stature, center_x, SEARCH["shoulder"])
    shoulder_y = float(ys[int(np.argmax(widths))]) if ys.size else top + PRIOR["shoulder"] * stature

    ys, widths = _profile(mask, top, stature, center_x, SEARCH["waist"])
    valid = widths > 0
    if valid.any():
        waist_y = float(ys[valid][int(np.argmin(widths[valid]))])
    else:
        waist_y = top + PRIOR["waist"] * stature

    ys, widths = _profile(mask, top, stature, center_x, SEARCH["hip"])
    hip_y = float(ys[int(np.argmax(widths))]) if ys.size else top + PRIOR["hip"] * stature
    hip_y = max(hip_y, waist_y + 0.02 * stature)

    return BodyLandmarks(
        head_top_y=float(top),
        shoulder_y=shoulder_y,
        chest_y=shoulder_y + 0.35 * (waist_y - shoulder_y),
        waist_y=waist_y,
        hip_y=hip_y,
        knee_y=top + PRIOR["knee"] * stature,
        ankle_y=float(bottom),
        center_x=center_x,
        source="heuristic",
    )


def from_mediapipe(image: np.ndarray, mask: np.ndarray) -> BodyLandmarks:
    """Estima os landmarks com o MediaPipe Pose, medindo também as inclinações."""
    import mediapipe as mp  # import tardio: dependência opcional

    pose = mp.solutions.pose.Pose(static_image_mode=True, model_complexity=2)
    try:
        result = pose.process(image)
    finally:
        pose.close()

    if not result.pose_landmarks:
        raise ValueError("nenhuma pessoa detectada pelo MediaPipe Pose")

    height, width = mask.shape
    points = result.pose_landmarks.landmark

    def xy(index: int) -> tuple[float, float]:
        return points[index].x * width, points[index].y * height

    left_shoulder, right_shoulder = xy(11), xy(12)
    left_hip, right_hip = xy(23), xy(24)
    knees = [xy(25), xy(26)]
    ankles = [xy(27), xy(28)]

    top, bottom = vertical_extent(mask)
    shoulder_y = (left_shoulder[1] + right_shoulder[1]) / 2
    hip_y = (left_hip[1] + right_hip[1]) / 2

    return BodyLandmarks(
        head_top_y=float(top),
        shoulder_y=shoulder_y,
        chest_y=shoulder_y + 0.35 * (hip_y - shoulder_y),
        waist_y=shoulder_y + 0.62 * (hip_y - shoulder_y),
        hip_y=hip_y,
        knee_y=float(np.mean([p[1] for p in knees])),
        ankle_y=float(max(bottom, np.mean([p[1] for p in ankles]))),
        center_x=float((left_hip[0] + right_hip[0]) / 2),
        shoulder_tilt_deg=_tilt(left_shoulder, right_shoulder),
        hip_tilt_deg=_tilt(left_hip, right_hip),
        source="mediapipe",
    )


def _tilt(left: tuple[float, float], right: tuple[float, float]) -> float:
    """Ângulo (graus) da reta entre dois pontos simétricos em relação à horizontal."""
    dx = left[0] - right[0]
    dy = left[1] - right[1]
    if dx == 0:
        return 90.0
    return float(abs(np.degrees(np.arctan2(dy, dx))))


def estimate(mask: np.ndarray, image: np.ndarray | None = None,
             backend: str = "heuristic") -> BodyLandmarks:
    """Ponto de entrada único. ``auto`` usa mediapipe se disponível."""
    if backend in {"auto", "mediapipe"} and image is not None:
        try:
            return from_mediapipe(image, mask)
        except (ImportError, ValueError):
            if backend == "mediapipe":
                raise
    return from_mask(mask)
