"""Estruturas de dados do pipeline.

Todas as medidas de largura são guardadas em pixels (``*_px``) e também
normalizadas pela estatura detectada na foto (``*_ratio``). Só as versões
normalizadas são comparáveis entre fotos diferentes, porque a distância da
câmera muda a escala em pixels de uma sessão para outra.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import date
from typing import Any


@dataclass(frozen=True)
class BodyLandmarks:
    """Alturas (em pixels, eixo y de cima para baixo) dos pontos anatômicos.

    O eixo y cresce para baixo, seguindo a convenção de imagem: ``head_top_y``
    é o menor valor e ``ankle_y`` o maior.
    """

    head_top_y: float
    shoulder_y: float
    chest_y: float
    waist_y: float
    hip_y: float
    knee_y: float
    ankle_y: float
    center_x: float
    shoulder_tilt_deg: float = 0.0
    hip_tilt_deg: float = 0.0
    source: str = "heuristic"

    @property
    def stature_px(self) -> float:
        """Distância vertical do topo da cabeça ao tornozelo, em pixels."""
        return self.ankle_y - self.head_top_y

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class BodyMetrics:
    """Medidas extraídas de uma única foto.

    ``*_ratio`` = largura / estatura. Adimensional, logo comparável entre fotos
    desde que o enquadramento siga o guia de captura (``docs/guia-captura.md``).
    """

    stature_px: float
    shoulder_px: float
    chest_px: float
    waist_px: float
    hip_px: float
    thigh_px: float
    arm_px: float | None
    silhouette_area_px: float

    @property
    def shoulder_ratio(self) -> float:
        return self.shoulder_px / self.stature_px

    @property
    def chest_ratio(self) -> float:
        return self.chest_px / self.stature_px

    @property
    def waist_ratio(self) -> float:
        return self.waist_px / self.stature_px

    @property
    def hip_ratio(self) -> float:
        return self.hip_px / self.stature_px

    @property
    def thigh_ratio(self) -> float:
        return self.thigh_px / self.stature_px

    @property
    def arm_ratio(self) -> float | None:
        return None if self.arm_px is None else self.arm_px / self.stature_px

    @property
    def waist_to_hip(self) -> float:
        """Relação cintura-quadril (WHR). Proxy 2D do indicador clínico."""
        return self.waist_px / self.hip_px

    @property
    def shoulder_to_waist(self) -> float:
        """Relação ombro-cintura ("V-taper"). Sobe com ganho muscular no tronco."""
        return self.shoulder_px / self.waist_px

    @property
    def area_ratio(self) -> float:
        """Área da silhueta normalizada pela estatura ao quadrado."""
        return self.silhouette_area_px / (self.stature_px**2)

    def comparable(self) -> dict[str, float]:
        """Somente as grandezas adimensionais, que podem ser comparadas no tempo."""
        values = {
            "shoulder_ratio": self.shoulder_ratio,
            "chest_ratio": self.chest_ratio,
            "waist_ratio": self.waist_ratio,
            "hip_ratio": self.hip_ratio,
            "thigh_ratio": self.thigh_ratio,
            "waist_to_hip": self.waist_to_hip,
            "shoulder_to_waist": self.shoulder_to_waist,
            "area_ratio": self.area_ratio,
        }
        if self.arm_ratio is not None:
            values["arm_ratio"] = self.arm_ratio
        return values

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data.update(self.comparable())
        return data


@dataclass(frozen=True)
class QualityReport:
    """Diagnóstico de padronização da foto.

    ``score`` vai de 0 a 1. Abaixo de ``MIN_SCORE`` (ver ``quality.py``) a foto
    não deve entrar em uma comparação — a variação de captura mascara a
    variação corporal.
    """

    score: float
    issues: list[str] = field(default_factory=list)
    details: dict[str, float] = field(default_factory=dict)

    @property
    def usable(self) -> bool:
        from analisecorpo.quality import MIN_SCORE

        return self.score >= MIN_SCORE

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class MetricChange:
    """Variação de uma métrica entre duas sessões."""

    name: str
    before: float
    after: float
    absolute: float
    percent: float
    significant: bool

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class Comparison:
    """Resultado da comparação pareada entre duas sessões do mesmo usuário."""

    verdict: str
    summary: str
    changes: dict[str, MetricChange]
    confidence: float
    warnings: list[str] = field(default_factory=list)
    days_between: int | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "verdict": self.verdict,
            "summary": self.summary,
            "confidence": self.confidence,
            "warnings": list(self.warnings),
            "days_between": self.days_between,
            "changes": {k: v.to_dict() for k, v in self.changes.items()},
        }


@dataclass(frozen=True)
class Session:
    """Uma foto processada de um usuário, com métricas e qualidade."""

    session_id: str
    user_id: str
    captured_at: date
    metrics: BodyMetrics
    quality: QualityReport
    image_path: str | None = None
    landmarks: BodyLandmarks | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "session_id": self.session_id,
            "user_id": self.user_id,
            "captured_at": self.captured_at.isoformat(),
            "image_path": self.image_path,
            "metrics": self.metrics.to_dict(),
            "quality": self.quality.to_dict(),
            "landmarks": self.landmarks.to_dict() if self.landmarks else None,
        }
