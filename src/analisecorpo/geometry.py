"""Utilidades geométricas sobre a máscara da silhueta.

O conceito central é o **run do tronco**: em uma linha horizontal da máscara,
o segmento contíguo de pixels do corpo que contém o eixo central. Medir a
extensão total da linha contaminaria a cintura e o quadril com os braços;
medir só o run central resolve isso quando existe uma fresta entre braço e
tronco — que é exatamente o que o guia de captura pede ao usuário.
"""

from __future__ import annotations

import numpy as np


def runs(row: np.ndarray) -> list[tuple[int, int]]:
    """Segmentos contíguos ``[início, fim)`` de pixels ``True`` na linha."""
    padded = np.concatenate(([False], row.astype(bool), [False]))
    edges = np.flatnonzero(padded[1:] != padded[:-1])
    return [(int(a), int(b)) for a, b in zip(edges[::2], edges[1::2], strict=True)]


def run_containing(row: np.ndarray, x: float) -> tuple[int, int] | None:
    """Run que contém a coluna ``x``; se ``x`` cair em um vão, o run mais próximo."""
    segments = runs(row)
    if not segments:
        return None
    for start, end in segments:
        if start <= x < end:
            return start, end
    return min(segments, key=lambda s: min(abs(s[0] - x), abs(s[1] - 1 - x)))


def torso_width(mask: np.ndarray, y: float, center_x: float) -> float:
    """Largura do tronco na altura ``y`` (média de 3 linhas, para suavizar ruído)."""
    height = mask.shape[0]
    widths: list[int] = []
    for offset in (-1, 0, 1):
        row_index = int(round(y)) + offset
        if not 0 <= row_index < height:
            continue
        segment = run_containing(mask[row_index], center_x)
        if segment is not None:
            widths.append(segment[1] - segment[0])
    return float(np.mean(widths)) if widths else 0.0


def total_width(mask: np.ndarray, y: float) -> float:
    """Extensão total (braço a braço) na altura ``y``."""
    row_index = int(round(y))
    if not 0 <= row_index < mask.shape[0]:
        return 0.0
    columns = np.flatnonzero(mask[row_index])
    return float(columns[-1] - columns[0] + 1) if columns.size else 0.0


def vertical_extent(mask: np.ndarray) -> tuple[int, int]:
    """Primeira e última linha ocupadas pela silhueta."""
    occupied = np.flatnonzero(mask.any(axis=1))
    if occupied.size == 0:
        raise ValueError("máscara vazia: nenhuma silhueta detectada na foto")
    return int(occupied[0]), int(occupied[-1])


def center_column(mask: np.ndarray, top: int, bottom: int) -> float:
    """Eixo central do corpo, estimado pela mediana das colunas do tronco."""
    band = mask[top:bottom]
    columns = np.flatnonzero(band.any(axis=0))
    if columns.size == 0:
        return mask.shape[1] / 2
    return float((columns[0] + columns[-1]) / 2)
