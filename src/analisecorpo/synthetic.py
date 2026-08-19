"""Gerador de silhuetas sintéticas parametrizadas.

Serve a dois propósitos: dar um dataset de verdade-fundamental para os testes
(sabemos exatamente qual largura foi desenhada) e permitir rodar o pipeline
inteiro sem usar foto de pessoa nenhuma — o que é a maneira certa de
desenvolver um sistema que lida com imagem corporal.

Todas as larguras são frações da estatura, na mesma convenção das métricas.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np


@dataclass(frozen=True)
class BodyShape:
    """Parâmetros de forma, em fração da estatura."""

    shoulder: float = 0.245
    chest: float = 0.215
    waist: float = 0.175
    hip: float = 0.200
    thigh: float = 0.105
    arm: float = 0.048
    head: float = 0.090
    arm_gap: float = 0.018

    def with_delta(self, **deltas: float) -> BodyShape:
        """Cópia com incrementos absolutos aplicados (ex.: ``waist=-0.02``)."""
        return replace(self, **{k: getattr(self, k) + v for k, v in deltas.items()})


LEVELS = {
    "shoulder": 0.182,
    "chest": 0.280,
    "waist": 0.400,
    "hip": 0.470,
    "knee": 0.715,
}


def render(
    shape: BodyShape,
    size: tuple[int, int] = (360, 640),
    stature_fraction: float = 0.82,
    background: int = 245,
    body: int = 40,
) -> np.ndarray:
    """Desenha a silhueta e devolve a imagem RGB (uint8)."""
    from PIL import Image, ImageDraw

    width, height = size
    image = Image.new("RGB", size, (background, background, background))
    draw = ImageDraw.Draw(image)

    stature = height * stature_fraction
    top = (height - stature) / 2
    cx = width / 2
    color = (body, body, body)

    def y(level: str) -> float:
        return top + LEVELS[level] * stature

    def half(value: float) -> float:
        return value * stature / 2

    head_r = shape.head * stature / 2
    shoulder_y, chest_y = y("shoulder"), y("chest")
    waist_y, hip_y, knee_y = y("waist"), y("hip"), y("knee")
    ankle_y = top + stature

    # Cabeça e pescoço
    head_cy = top + head_r
    draw.ellipse([cx - head_r, top, cx + head_r, top + 2 * head_r], fill=color)
    draw.polygon(
        [
            (cx - head_r * 0.45, head_cy),
            (cx + head_r * 0.45, head_cy),
            (cx + half(shape.shoulder) * 0.5, shoulder_y),
            (cx - half(shape.shoulder) * 0.5, shoulder_y),
        ],
        fill=color,
    )

    # Tronco: ombro -> peito -> cintura -> quadril
    draw.polygon(
        [
            (cx - half(shape.shoulder), shoulder_y),
            (cx - half(shape.chest), chest_y),
            (cx - half(shape.waist), waist_y),
            (cx - half(shape.hip), hip_y),
            (cx + half(shape.hip), hip_y),
            (cx + half(shape.waist), waist_y),
            (cx + half(shape.chest), chest_y),
            (cx + half(shape.shoulder), shoulder_y),
        ],
        fill=color,
    )

    # Braços: presos ao ombro no topo e pendendo para fora, de modo que a
    # cintura estreita abra uma fresta entre braço e tronco. É essa fresta que
    # permite medir cintura e quadril sem contaminação do braço.
    arm_w = shape.arm * stature
    gap = shape.arm_gap * stature
    for side in (-1, 1):
        draw.polygon(
            [
                (cx + side * (half(shape.shoulder) - arm_w * 0.3), shoulder_y),
                (cx + side * (half(shape.shoulder) + arm_w * 0.7), shoulder_y),
                (cx + side * (half(shape.shoulder) + gap + arm_w), hip_y),
                (cx + side * (half(shape.shoulder) + gap), hip_y),
            ],
            fill=color,
        )

    # Pernas
    thigh_w = shape.thigh * stature
    for side in (-1, 1):
        hip_center = cx + side * half(shape.hip) * 0.5
        ankle_center = cx + side * half(shape.hip) * 0.45
        draw.polygon(
            [
                (hip_center - thigh_w / 2, hip_y),
                (hip_center + thigh_w / 2, hip_y),
                (ankle_center + thigh_w * 0.30, ankle_y),
                (ankle_center - thigh_w * 0.30, ankle_y),
            ],
            fill=color,
        )
        draw.polygon(
            [
                (hip_center - thigh_w / 2, hip_y),
                (hip_center + thigh_w / 2, hip_y),
                (ankle_center + thigh_w * 0.35, knee_y),
                (ankle_center - thigh_w * 0.35, knee_y),
            ],
            fill=color,
        )

    return np.asarray(image, dtype=np.uint8)


def save(shape: BodyShape, path: str | Path, **kwargs) -> Path:
    """Renderiza e grava a silhueta como PNG."""
    from PIL import Image

    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(render(shape, **kwargs)).save(output)
    return output


def recomposition_series(weeks: int = 12, step: int = 4) -> list[tuple[int, BodyShape]]:
    """Série sintética de recomposição: cintura desce, ombros sobem devagar.

    Devolve pares ``(dia, forma)`` para alimentar os exemplos e os testes de
    tendência.
    """
    series: list[tuple[int, BodyShape]] = []
    base = BodyShape()
    for index, week in enumerate(range(0, weeks + 1, step)):
        series.append(
            (
                week * 7,
                base.with_delta(
                    waist=-0.006 * index,
                    hip=-0.003 * index,
                    shoulder=+0.003 * index,
                    chest=+0.002 * index,
                    arm=+0.001 * index,
                ),
            )
        )
    return series
