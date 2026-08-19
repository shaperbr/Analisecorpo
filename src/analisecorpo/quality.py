"""Controle de padronização da foto.

Este módulo é o que separa um resultado útil de um gerador de ruído. Ângulo,
distância, iluminação e enquadramento mudam as proporções medidas mais do que
semanas de treino mudam o corpo. Uma foto que não passa aqui não deve entrar
em comparação nenhuma.
"""

from __future__ import annotations

import numpy as np

from analisecorpo.geometry import vertical_extent
from analisecorpo.models import BodyLandmarks, QualityReport

MIN_SCORE = 0.6
"""Abaixo disso a foto é recusada para comparação."""

FILL_RANGE = (0.05, 0.55)
"""Fração aceitável da imagem ocupada pela silhueta (proxy de distância)."""

MAX_TILT_DEG = 6.0
"""Inclinação máxima de ombros/quadril antes de suspeitar de rotação."""


def evaluate(image: np.ndarray, mask: np.ndarray, landmarks: BodyLandmarks) -> QualityReport:
    """Avalia a foto e devolve pontuação de 0 a 1 com a lista de problemas."""
    issues: list[str] = []
    details: dict[str, float] = {}
    penalty = 0.0

    height, width = mask.shape
    top, bottom = vertical_extent(mask)

    # --- Enquadramento: corpo cortado invalida a normalização por estatura ---
    if top <= 1:
        issues.append("cabeça cortada no topo do enquadramento")
        penalty += 0.35
    if bottom >= height - 2:
        issues.append("pés cortados na base do enquadramento")
        penalty += 0.35

    columns = np.flatnonzero(mask.any(axis=0))
    if columns.size and (columns[0] <= 1 or columns[-1] >= width - 2):
        issues.append("corpo encostando na lateral do enquadramento")
        penalty += 0.15

    # --- Distância da câmera, via fração ocupada ---
    fill = float(mask.sum()) / (height * width)
    details["fill"] = fill
    if fill < FILL_RANGE[0]:
        issues.append("pessoa distante demais da câmera")
        penalty += 0.25
    elif fill > FILL_RANGE[1]:
        issues.append("pessoa próxima demais da câmera")
        penalty += 0.2

    # --- Iluminação ---
    luminance = image.astype(np.float32).mean(axis=2)
    brightness = float(luminance.mean()) / 255
    contrast = float(luminance.std()) / 255
    details["brightness"] = brightness
    details["contrast"] = contrast
    if brightness < 0.20:
        issues.append("foto escura demais")
        penalty += 0.2
    elif brightness > 0.90:
        issues.append("foto estourada de luz")
        penalty += 0.2
    if contrast < 0.05:
        issues.append("contraste baixíssimo entre corpo e fundo")
        penalty += 0.25

    # --- Postura: rotação de tronco é a principal fonte de falso progresso ---
    details["shoulder_tilt_deg"] = landmarks.shoulder_tilt_deg
    details["hip_tilt_deg"] = landmarks.hip_tilt_deg
    if landmarks.shoulder_tilt_deg > MAX_TILT_DEG:
        issues.append(f"ombros inclinados ({landmarks.shoulder_tilt_deg:.1f}°)")
        penalty += 0.2
    if landmarks.hip_tilt_deg > MAX_TILT_DEG:
        issues.append(f"quadril inclinado ({landmarks.hip_tilt_deg:.1f}°)")
        penalty += 0.2

    # --- Proporção da silhueta: sanity check de detecção ---
    aspect = landmarks.stature_px / max(1.0, float(np.count_nonzero(mask.any(axis=0))))
    details["aspect"] = aspect
    if aspect < 1.2:
        issues.append("silhueta larga demais: possível falha de segmentação")
        penalty += 0.3

    return QualityReport(score=max(0.0, 1.0 - penalty), issues=issues, details=details)
