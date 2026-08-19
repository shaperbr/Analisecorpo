"""Análise de evolução corporal (perda de peso e ganho muscular) por visão computacional.

Pipeline: foto -> silhueta -> landmarks -> métricas proporcionais -> comparação temporal.
"""

from analisecorpo.models import (
    BodyLandmarks,
    BodyMetrics,
    Comparison,
    MetricChange,
    QualityReport,
    Session,
)

__version__ = "0.1.0"

__all__ = [
    "BodyLandmarks",
    "BodyMetrics",
    "MetricChange",
    "Comparison",
    "QualityReport",
    "Session",
    "__version__",
]
