"""Extração da silhueta (máscara binária do corpo) a partir da foto.

Dois backends:

* ``mediapipe`` — segmentação real, para fotos de usuário em fundo qualquer.
  Requer o extra ``pip install .[cv]``.
* ``threshold`` — puro numpy, funciona quando o fundo é razoavelmente uniforme
  (parede lisa, que é justamente o que o guia de captura pede). É o backend
  usado nos testes e nos exemplos sintéticos, então o pipeline roda ponta a
  ponta sem dependência pesada.
"""

from __future__ import annotations

from collections import deque
from pathlib import Path

import numpy as np

MAX_DIM = 512
"""Maior dimensão usada no processamento. Padroniza custo e ruído de borda."""


def load_image(path: str | Path, max_dim: int = MAX_DIM) -> np.ndarray:
    """Carrega a imagem como array RGB uint8, reduzida para ``max_dim``."""
    from PIL import Image

    with Image.open(path) as img:
        img = img.convert("RGB")
        scale = max_dim / max(img.size)
        if scale < 1:
            new_size = (max(1, round(img.width * scale)), max(1, round(img.height * scale)))
            img = img.resize(new_size, Image.LANCZOS)
        return np.asarray(img, dtype=np.uint8)


def largest_component(mask: np.ndarray) -> np.ndarray:
    """Mantém apenas o maior componente conexo (4-vizinhança).

    Remove sombras, objetos soltos e ruído de fundo que sobreviveram ao
    limiar — sem isso a caixa delimitadora do corpo fica errada e toda a
    normalização por estatura vai junto.
    """
    if not mask.any():
        return mask

    height, width = mask.shape
    visited = np.zeros_like(mask, dtype=bool)
    best: np.ndarray | None = None
    best_size = 0

    for start_y, start_x in zip(*np.nonzero(mask), strict=True):
        if visited[start_y, start_x]:
            continue
        component = np.zeros_like(mask, dtype=bool)
        queue = deque([(int(start_y), int(start_x))])
        visited[start_y, start_x] = True
        size = 0
        while queue:
            y, x = queue.popleft()
            component[y, x] = True
            size += 1
            for ny, nx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
                if 0 <= ny < height and 0 <= nx < width and mask[ny, nx] and not visited[ny, nx]:
                    visited[ny, nx] = True
                    queue.append((ny, nx))
        if size > best_size:
            best_size = size
            best = component

    return best if best is not None else mask


class ThresholdSegmenter:
    """Silhueta por distância à cor de fundo, estimada nas bordas da imagem."""

    name = "threshold"

    def __init__(self, tolerance: float = 40.0) -> None:
        self.tolerance = tolerance

    def mask(self, image: np.ndarray) -> np.ndarray:
        border = np.concatenate(
            [
                image[0, :, :],
                image[-1, :, :],
                image[:, 0, :],
                image[:, -1, :],
            ]
        ).astype(np.float32)
        background = np.median(border, axis=0)
        distance = np.linalg.norm(image.astype(np.float32) - background, axis=2)
        return largest_component(distance > self.tolerance)


class MediaPipeSegmenter:
    """Silhueta via MediaPipe Selfie Segmentation (fundo arbitrário)."""

    name = "mediapipe"

    def __init__(self, threshold: float = 0.5, model_selection: int = 1) -> None:
        self.threshold = threshold
        self.model_selection = model_selection

    def mask(self, image: np.ndarray) -> np.ndarray:
        import mediapipe as mp  # import tardio: dependência opcional

        solution = mp.solutions.selfie_segmentation.SelfieSegmentation(
            model_selection=self.model_selection
        )
        try:
            result = solution.process(image)
        finally:
            solution.close()
        return largest_component(result.segmentation_mask > self.threshold)


def get_segmenter(name: str = "auto"):
    """Devolve o segmentador pedido. ``auto`` tenta mediapipe e cai no limiar."""
    if name == "threshold":
        return ThresholdSegmenter()
    if name == "mediapipe":
        return MediaPipeSegmenter()
    if name == "auto":
        try:
            import mediapipe  # noqa: F401

            return MediaPipeSegmenter()
        except ImportError:
            return ThresholdSegmenter()
    raise ValueError(f"segmentador desconhecido: {name!r}")
