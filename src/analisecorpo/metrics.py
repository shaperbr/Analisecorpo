"""Extração das medidas corporais a partir da silhueta + landmarks.

Nada aqui é medida absoluta em centímetros: a foto não tem escala métrica
confiável. Tudo é **proporção**, normalizada pela estatura detectada, para que
duas fotos tiradas a distâncias diferentes ainda sejam comparáveis.
"""

from __future__ import annotations

import numpy as np

from analisecorpo.geometry import run_containing, runs, torso_width
from analisecorpo.models import BodyLandmarks, BodyMetrics


def arm_width(mask: np.ndarray, landmarks: BodyLandmarks) -> float | None:
    """Largura média do braço na altura do meio do úmero.

    Só é medível quando existe um vão visível entre braço e tronco. Se os
    braços estiverem colados ao corpo, devolve ``None`` em vez de um número
    inventado — melhor perder a métrica do que reportar progresso falso.
    """
    stature = landmarks.stature_px
    y = int(round(landmarks.shoulder_y + 0.10 * stature))
    if not 0 <= y < mask.shape[0]:
        return None

    row = mask[y]
    torso = run_containing(row, landmarks.center_x)
    if torso is None:
        return None

    limbs = [(a, b) for a, b in runs(row) if (a, b) != torso]
    if not limbs:
        return None

    widths = [b - a for a, b in limbs]
    return float(np.mean(widths))


def thigh_width(mask: np.ndarray, landmarks: BodyLandmarks) -> float:
    """Largura de uma coxa, na altura logo abaixo do quadril.

    Se as pernas aparecem separadas, mede a média dos dois runs; se aparecem
    coladas, usa metade do run único.
    """
    stature = landmarks.stature_px
    y = int(round(landmarks.hip_y + 0.12 * stature))
    y = min(max(y, 0), mask.shape[0] - 1)

    segments = sorted(((b - a) for a, b in runs(mask[y])), reverse=True)
    if not segments:
        return 0.0
    if len(segments) >= 2 and segments[1] > 0.5 * segments[0]:
        return float(np.mean(segments[:2]))
    return float(segments[0] / 2)


def extract(mask: np.ndarray, landmarks: BodyLandmarks) -> BodyMetrics:
    """Calcula todas as medidas de uma foto."""
    stature = landmarks.stature_px
    if stature <= 0:
        raise ValueError("estatura detectada inválida")

    return BodyMetrics(
        stature_px=stature,
        shoulder_px=torso_width(mask, landmarks.shoulder_y, landmarks.center_x),
        chest_px=torso_width(mask, landmarks.chest_y, landmarks.center_x),
        waist_px=torso_width(mask, landmarks.waist_y, landmarks.center_x),
        hip_px=torso_width(mask, landmarks.hip_y, landmarks.center_x),
        thigh_px=thigh_width(mask, landmarks),
        arm_px=arm_width(mask, landmarks),
        silhouette_area_px=float(mask.sum()),
    )
