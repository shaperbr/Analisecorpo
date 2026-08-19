from datetime import date

import pytest

from analisecorpo.compare import NOISE_FLOOR, classify, compare, trend
from analisecorpo.models import BodyMetrics, MetricChange, QualityReport
from analisecorpo.synthetic import BodyShape


def make_metrics(shoulder=0.245, waist=0.175, hip=0.200, chest=0.215) -> BodyMetrics:
    stature = 500.0
    return BodyMetrics(
        stature_px=stature,
        shoulder_px=shoulder * stature,
        chest_px=chest * stature,
        waist_px=waist * stature,
        hip_px=hip * stature,
        thigh_px=0.105 * stature,
        arm_px=0.048 * stature,
        silhouette_area_px=0.17 * stature**2,
    )


def change(name, before, after):
    percent = (after - before) / before
    return MetricChange(name, before, after, after - before, percent, abs(percent) >= NOISE_FLOOR)


@pytest.mark.parametrize(
    "waist_after, shoulder_after, esperado",
    [
        (0.160, 0.255, "recomposicao"),
        (0.160, 0.245, "perda_de_gordura"),
        (0.160, 0.230, "perda_de_peso_geral"),
        (0.175, 0.258, "ganho_muscular"),
        (0.190, 0.258, "ganho_de_massa_misto"),
        (0.190, 0.245, "ganho_de_gordura"),
        (0.176, 0.246, "estavel"),
    ],
)
def test_classificacao_dos_vereditos(waist_after, shoulder_after, esperado):
    changes = {
        "waist_ratio": change("waist_ratio", 0.175, waist_after),
        "shoulder_ratio": change("shoulder_ratio", 0.245, shoulder_after),
    }
    assert classify(changes) == esperado


def test_variacao_abaixo_do_ruido_nao_e_significativa():
    resultado = compare(make_metrics(), make_metrics(waist=0.1735))
    assert not resultado.changes["waist_ratio"].significant
    assert resultado.verdict == "estavel"


def test_qualidade_ruim_derruba_a_confianca_e_lista_ressalvas():
    ruim = QualityReport(score=0.5, issues=["foto escura demais"])
    boa = QualityReport(score=1.0)
    resultado = compare(make_metrics(), make_metrics(waist=0.16), ruim, boa)
    assert resultado.confidence == pytest.approx(0.5)
    assert resultado.warnings == ["foto inicial: foto escura demais"]


def test_intervalo_curto_gera_ressalva():
    resultado = compare(
        make_metrics(),
        make_metrics(waist=0.16),
        before_date=date(2026, 3, 1),
        after_date=date(2026, 3, 4),
    )
    assert resultado.days_between == 3
    assert any("7 dias" in aviso for aviso in resultado.warnings)
    assert resultado.confidence < 1.0


def test_mudanca_de_enquadramento_gera_ressalva():
    perto = make_metrics()
    longe = BodyMetrics(**{**perto.__dict__, "stature_px": perto.stature_px * 0.6})
    resultado = compare(perto, longe)
    assert any("enquadramento" in aviso for aviso in resultado.warnings)


def test_tendencia_da_cintura_e_negativa_na_recomposicao():
    sessoes = []
    for day, shape in _series():
        sessoes.append((date.fromordinal(date(2026, 1, 6).toordinal() + day), shape))
    slope = trend(sessoes, metric="waist_ratio")
    assert slope < 0


def test_tendencia_exige_tres_sessoes():
    with pytest.raises(ValueError):
        trend([(date(2026, 1, 1), make_metrics()), (date(2026, 2, 1), make_metrics())])


def _series():
    """Converte a série sintética de formas em métricas equivalentes."""
    from analisecorpo.synthetic import recomposition_series

    saida = []
    for day, shape in recomposition_series():
        saida.append((day, make_metrics(shoulder=shape.shoulder, waist=shape.waist, hip=shape.hip)))
    return saida


def test_forma_sintetica_de_recomposicao_desce_a_cintura():
    from analisecorpo.synthetic import recomposition_series

    formas = [shape for _, shape in recomposition_series()]
    assert formas[-1].waist < formas[0].waist
    assert formas[-1].shoulder > formas[0].shoulder
    assert isinstance(formas[0], BodyShape)
