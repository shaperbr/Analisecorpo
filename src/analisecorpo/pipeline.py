"""Orquestração: foto no disco -> ``Session`` com métricas e qualidade."""

from __future__ import annotations

import hashlib
from datetime import date
from pathlib import Path

import numpy as np

from analisecorpo import landmarks as landmarks_module
from analisecorpo import metrics as metrics_module
from analisecorpo import quality as quality_module
from analisecorpo.models import Session
from analisecorpo.segmentation import get_segmenter, load_image


def analyze_array(
    image: np.ndarray,
    user_id: str,
    captured_at: date,
    segmenter: str = "auto",
    pose_backend: str = "auto",
    image_path: str | None = None,
    session_id: str | None = None,
) -> Session:
    """Roda o pipeline completo sobre uma imagem já carregada em memória."""
    mask = get_segmenter(segmenter).mask(image)
    if not mask.any():
        raise ValueError("nenhuma silhueta detectada: verifique fundo e iluminação")

    points = landmarks_module.estimate(mask, image=image, backend=pose_backend)
    measures = metrics_module.extract(mask, points)
    report = quality_module.evaluate(image, mask, points)

    if session_id is None:
        seed = f"{user_id}|{captured_at.isoformat()}|{image_path or ''}"
        session_id = hashlib.sha1(seed.encode()).hexdigest()[:12]

    return Session(
        session_id=session_id,
        user_id=user_id,
        captured_at=captured_at,
        metrics=measures,
        quality=report,
        image_path=image_path,
        landmarks=points,
    )


def analyze_photo(
    path: str | Path,
    user_id: str,
    captured_at: date,
    segmenter: str = "auto",
    pose_backend: str = "auto",
) -> Session:
    """Carrega a foto do disco e devolve a sessão processada."""
    image = load_image(path)
    return analyze_array(
        image,
        user_id=user_id,
        captured_at=captured_at,
        segmenter=segmenter,
        pose_backend=pose_backend,
        image_path=str(path),
    )
