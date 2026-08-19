"""Comparação pareada entre duas sessões e tendência ao longo do tempo.

A leitura do resultado combina dois eixos:

* **cintura** (``waist_ratio``) — proxy de gordura no tronco;
* **ombro/peito** (``shoulder_ratio``, ``shoulder_to_waist``) — proxy de massa
  muscular no tronco.

Cintura caindo com ombro estável ou subindo é o padrão de recomposição
corporal; os dois caindo juntos é perda de peso geral; os dois subindo é ganho
de massa com provável ganho de gordura junto.
"""

from __future__ import annotations

from datetime import date

import numpy as np

from analisecorpo.models import BodyMetrics, Comparison, MetricChange, QualityReport

NOISE_FLOOR = 0.025
"""Variação percentual (2,5%) abaixo da qual não dá para separar sinal de ruído.

Vem da variância típica de recaptura: pequenas mudanças de distância, ângulo e
respiração já produzem 1–2% de diferença nas larguras normalizadas. Só
mudanças acima desse piso são marcadas como significativas.
"""

VERDICTS = {
    "recomposicao": "Recomposição corporal: cintura reduzindo com ombros mantidos ou maiores.",
    "perda_de_gordura": "Perda de gordura: cintura reduzindo sem perda visível de tronco.",
    "perda_de_peso_geral": "Perda de peso generalizada: cintura e ombros reduzindo juntos.",
    "ganho_muscular": "Ganho muscular: tronco mais largo com cintura estável.",
    "ganho_de_massa_misto": "Ganho de massa misto: tronco e cintura aumentando juntos.",
    "ganho_de_gordura": "Aumento de cintura sem ganho de tronco.",
    "estavel": "Sem mudança acima do ruído de captura.",
}


def _change(name: str, before: float, after: float, noise: float) -> MetricChange:
    absolute = after - before
    percent = absolute / before if before else 0.0
    return MetricChange(
        name=name,
        before=before,
        after=after,
        absolute=absolute,
        percent=percent,
        significant=abs(percent) >= noise,
    )


def _direction(change: MetricChange | None) -> int:
    """-1 caiu, 0 estável, +1 subiu."""
    if change is None or not change.significant:
        return 0
    return 1 if change.absolute > 0 else -1


def classify(changes: dict[str, MetricChange]) -> str:
    """Traduz o par (cintura, tronco) em um veredito textual."""
    waist = _direction(changes.get("waist_ratio"))
    torso = _direction(changes.get("shoulder_ratio")) or _direction(changes.get("chest_ratio"))

    if waist < 0 and torso > 0:
        return "recomposicao"
    if waist < 0 and torso == 0:
        return "perda_de_gordura"
    if waist < 0 and torso < 0:
        return "perda_de_peso_geral"
    if waist == 0 and torso > 0:
        return "ganho_muscular"
    if waist > 0 and torso > 0:
        return "ganho_de_massa_misto"
    if waist > 0 and torso <= 0:
        return "ganho_de_gordura"
    return "estavel"


def compare(
    before: BodyMetrics,
    after: BodyMetrics,
    before_quality: QualityReport | None = None,
    after_quality: QualityReport | None = None,
    before_date: date | None = None,
    after_date: date | None = None,
    noise_floor: float = NOISE_FLOOR,
) -> Comparison:
    """Compara duas sessões do mesmo usuário."""
    left, right = before.comparable(), after.comparable()
    shared = [key for key in left if key in right]
    changes = {key: _change(key, left[key], right[key], noise_floor) for key in shared}

    warnings: list[str] = []
    confidence = 1.0

    for label, report in (("foto inicial", before_quality), ("foto final", after_quality)):
        if report is None:
            continue
        confidence *= max(0.1, report.score)
        for issue in report.issues:
            warnings.append(f"{label}: {issue}")

    # Estatura muito diferente entre as fotos indica enquadramento diferente:
    # a normalização absorve parte disso, mas não tudo.
    stature_delta = abs(after.stature_px - before.stature_px) / before.stature_px
    if stature_delta > 0.25:
        warnings.append(
            "enquadramento mudou bastante entre as fotos "
            f"({stature_delta:.0%} de diferença de escala)"
        )
        confidence *= 0.7

    days = (after_date - before_date).days if before_date and after_date else None
    if days is not None and days < 7:
        warnings.append("intervalo menor que 7 dias: mudança real tende a ficar sob o ruído")
        confidence *= 0.8

    verdict = classify(changes)
    return Comparison(
        verdict=verdict,
        summary=VERDICTS[verdict],
        changes=changes,
        confidence=round(confidence, 3),
        warnings=warnings,
        days_between=days,
    )


def trend(sessions: list[tuple[date, BodyMetrics]], metric: str = "waist_ratio") -> float:
    """Inclinação (variação da métrica por dia) por mínimos quadrados.

    Precisa de pelo menos 3 sessões; com menos, use ``compare`` pareado.
    """
    if len(sessions) < 3:
        raise ValueError("tendência exige ao menos 3 sessões")

    ordered = sorted(sessions, key=lambda item: item[0])
    origin = ordered[0][0]
    x = np.array([(day - origin).days for day, _ in ordered], dtype=float)
    y = np.array([metrics.comparable()[metric] for _, metrics in ordered], dtype=float)
    if float(x.std()) == 0:
        return 0.0
    slope, _ = np.polyfit(x, y, 1)
    return float(slope)
