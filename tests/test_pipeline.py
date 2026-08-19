"""Teste ponta a ponta: imagem sintética -> sessão -> comparação -> relatório."""

from datetime import date

from analisecorpo.compare import compare
from analisecorpo.pipeline import analyze_array, analyze_photo
from analisecorpo.report import render_overlay, to_markdown
from analisecorpo.segmentation import ThresholdSegmenter, get_segmenter
from analisecorpo.storage import SessionStore
from analisecorpo.synthetic import BodyShape, render, save


def test_analise_de_foto_no_disco(tmp_path):
    caminho = save(BodyShape(), tmp_path / "foto.png")
    sessao = analyze_photo(
        caminho, user_id="ana", captured_at=date(2026, 3, 1),
        segmenter="threshold", pose_backend="heuristic",
    )
    assert sessao.quality.usable
    assert 0.10 < sessao.metrics.waist_ratio < 0.30
    assert sessao.session_id  # id determinístico gerado


def test_recomposicao_e_reconhecida_ponta_a_ponta(tmp_path):
    inicio = analyze_array(
        render(BodyShape()), "ana", date(2026, 1, 6), "threshold", "heuristic",
    )
    fim = analyze_array(
        render(BodyShape().with_delta(waist=-0.02, shoulder=+0.012)),
        "ana", date(2026, 4, 6), "threshold", "heuristic",
    )

    resultado = compare(
        inicio.metrics, fim.metrics, inicio.quality, fim.quality,
        inicio.captured_at, fim.captured_at,
    )
    assert resultado.verdict == "recomposicao"
    assert resultado.confidence > 0.9
    assert resultado.days_between == 90

    markdown = to_markdown(resultado, inicio, fim)
    assert "Recomposição corporal" in markdown
    assert "Cintura" in markdown


def test_perda_de_peso_geral_e_reconhecida():
    inicio = analyze_array(render(BodyShape()), "ana", date(2026, 1, 6), "threshold", "heuristic")
    fim = analyze_array(
        render(BodyShape().with_delta(waist=-0.02, shoulder=-0.02, chest=-0.02, hip=-0.015)),
        "ana", date(2026, 4, 6), "threshold", "heuristic",
    )
    resultado = compare(inicio.metrics, fim.metrics)
    assert resultado.verdict == "perda_de_peso_geral"


def test_overlay_e_gerado(tmp_path):
    antes = ThresholdSegmenter().mask(render(BodyShape()))
    depois = ThresholdSegmenter().mask(render(BodyShape().with_delta(waist=-0.02)))
    saida = render_overlay(antes, depois, tmp_path / "sub" / "overlay.png")
    assert saida.exists()

    from PIL import Image

    with Image.open(saida) as img:
        assert img.size == (960, 640)  # três painéis lado a lado


def test_ciclo_completo_com_persistencia(tmp_path):
    store = SessionStore(tmp_path / "sessions")
    origem = date(2026, 1, 6).toordinal()
    for index, offset in enumerate((0, 34, 68)):
        caminho = save(
            BodyShape().with_delta(waist=-0.008 * index, shoulder=+0.004 * index),
            tmp_path / f"foto-{index}.png",
        )
        captura = date.fromordinal(origem + offset)
        store.save(analyze_photo(caminho, "ana", captura, "threshold", "heuristic"))

    sessoes = store.list("ana")
    assert len(sessoes) == 3
    assert sessoes[0].metrics.waist_ratio > sessoes[-1].metrics.waist_ratio


def test_get_segmenter_conhece_os_backends():
    assert get_segmenter("threshold").name == "threshold"
    assert get_segmenter("auto").name in {"threshold", "mediapipe"}
    try:
        get_segmenter("inexistente")
    except ValueError as exc:
        assert "desconhecido" in str(exc)
    else:
        raise AssertionError("deveria ter recusado backend inválido")
