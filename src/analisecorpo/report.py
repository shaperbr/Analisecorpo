"""Saídas legíveis: relatório em Markdown e imagem de sobreposição.

A sobreposição das silhuetas normalizadas pela estatura é a peça mais
convincente para o usuário final — é o "antes e depois" do rascunho, só que
alinhado, de modo que a diferença que aparece é diferença de corpo e não de
distância da câmera.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

from analisecorpo.geometry import vertical_extent
from analisecorpo.models import Comparison, Session

LABELS = {
    "shoulder_ratio": "Ombros",
    "chest_ratio": "Peito",
    "waist_ratio": "Cintura",
    "hip_ratio": "Quadril",
    "thigh_ratio": "Coxa",
    "arm_ratio": "Braço",
    "waist_to_hip": "Cintura/Quadril",
    "shoulder_to_waist": "Ombro/Cintura",
    "area_ratio": "Área da silhueta",
}

ORDER = [
    "waist_ratio",
    "shoulder_ratio",
    "chest_ratio",
    "hip_ratio",
    "thigh_ratio",
    "arm_ratio",
    "waist_to_hip",
    "shoulder_to_waist",
    "area_ratio",
]


def to_markdown(comparison: Comparison, before: Session, after: Session) -> str:
    """Relatório textual da comparação, pronto para enviar ao app ou salvar."""
    lines = [
        "# Relatório de evolução corporal",
        "",
        f"**Usuário:** {after.user_id}  ",
        f"**Período:** {before.captured_at.isoformat()} → {after.captured_at.isoformat()}"
        + (f" ({comparison.days_between} dias)" if comparison.days_between is not None else ""),
        "",
        f"## Veredito: {comparison.summary}",
        "",
        f"Confiança da leitura: **{comparison.confidence:.0%}**",
        "",
        "| Medida | Antes | Depois | Variação | Significativa |",
        "| --- | ---: | ---: | ---: | :---: |",
    ]

    for key in ORDER:
        change = comparison.changes.get(key)
        if change is None:
            continue
        lines.append(
            f"| {LABELS.get(key, key)} | {change.before:.4f} | {change.after:.4f} "
            f"| {change.percent:+.1%} | {'sim' if change.significant else '—'} |"
        )

    if comparison.warnings:
        lines += ["", "## Ressalvas de captura", ""]
        lines += [f"- {warning}" for warning in comparison.warnings]

    lines += [
        "",
        "> Medidas são proporções da silhueta normalizadas pela estatura, não",
        "> percentual de gordura nem massa magra em quilos. Servem para",
        "> acompanhar tendência, não para diagnóstico clínico.",
        "",
    ]
    return "\n".join(lines)


def _normalize_mask(mask: np.ndarray, size: tuple[int, int]) -> np.ndarray:
    """Recorta a silhueta e reescala para uma altura comum (alinhamento)."""
    from PIL import Image

    top, bottom = vertical_extent(mask)
    columns = np.flatnonzero(mask.any(axis=0))
    cropped = mask[top : bottom + 1, columns[0] : columns[-1] + 1]

    width, height = size
    scale = height / cropped.shape[0]
    new_width = max(1, min(width, int(round(cropped.shape[1] * scale))))
    resized = np.asarray(
        Image.fromarray((cropped * 255).astype(np.uint8)).resize((new_width, height), Image.NEAREST)
    ) > 127

    canvas = np.zeros((height, width), dtype=bool)
    offset = (width - new_width) // 2
    canvas[:, offset : offset + new_width] = resized
    return canvas


def render_overlay(
    before_mask: np.ndarray,
    after_mask: np.ndarray,
    output_path: str | Path,
    size: tuple[int, int] = (320, 640),
) -> Path:
    """Gera o PNG antes/depois/sobreposição com as silhuetas alinhadas.

    Verde = só na foto inicial (área perdida). Roxo = só na foto final (área
    ganha). Cinza = comum às duas.
    """
    from PIL import Image

    left = _normalize_mask(before_mask, size)
    right = _normalize_mask(after_mask, size)

    width, height = size
    panel = np.full((height, width * 3, 3), 250, dtype=np.uint8)

    panel[:, :width][left] = (120, 120, 130)
    panel[:, width : 2 * width][right] = (120, 120, 130)

    overlay = panel[:, 2 * width :]
    overlay[left & ~right] = (32, 160, 96)
    overlay[right & ~left] = (124, 92, 224)
    overlay[left & right] = (190, 190, 198)

    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(panel).save(output)
    return output
