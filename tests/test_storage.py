from datetime import date

import pytest

from analisecorpo.models import BodyLandmarks, BodyMetrics, QualityReport, Session
from analisecorpo.storage import SessionStore


def make_session(session_id="abc123", user_id="ana", day=1) -> Session:
    stature = 500.0
    return Session(
        session_id=session_id,
        user_id=user_id,
        captured_at=date(2026, 3, day),
        metrics=BodyMetrics(
            stature_px=stature,
            shoulder_px=0.245 * stature,
            chest_px=0.215 * stature,
            waist_px=0.175 * stature,
            hip_px=0.200 * stature,
            thigh_px=0.105 * stature,
            arm_px=0.048 * stature,
            silhouette_area_px=0.17 * stature**2,
        ),
        quality=QualityReport(score=0.9, issues=["foto escura demais"], details={"fill": 0.2}),
        image_path="fotos/ana-01.png",
        landmarks=BodyLandmarks(10, 100, 140, 210, 250, 380, 510, 120.0),
    )


def test_roundtrip_preserva_metricas(tmp_path):
    store = SessionStore(tmp_path)
    original = make_session()
    store.save(original)

    recuperada = store.get("ana", "abc123")
    assert recuperada is not None
    assert recuperada.captured_at == original.captured_at
    assert recuperada.metrics.waist_ratio == pytest.approx(original.metrics.waist_ratio)
    assert recuperada.quality.issues == ["foto escura demais"]
    assert recuperada.landmarks.stature_px == original.landmarks.stature_px


def test_sessoes_ficam_ordenadas_por_data(tmp_path):
    store = SessionStore(tmp_path)
    store.save(make_session("b", day=20))
    store.save(make_session("a", day=2))
    assert [s.session_id for s in store.list("ana")] == ["a", "b"]


def test_salvar_o_mesmo_id_atualiza_em_vez_de_duplicar(tmp_path):
    store = SessionStore(tmp_path)
    store.save(make_session("a", day=2))
    store.save(make_session("a", day=9))
    sessoes = store.list("ana")
    assert len(sessoes) == 1
    assert sessoes[0].captured_at == date(2026, 3, 9)


def test_apagar_usuario_remove_tudo(tmp_path):
    store = SessionStore(tmp_path)
    store.save(make_session())
    assert store.delete_user("ana") is True
    assert store.list("ana") == []
    assert store.delete_user("ana") is False


@pytest.mark.parametrize("user_id", ["../../etc", "ana/maria", "", "ana maria"])
def test_user_id_invalido_e_recusado(tmp_path, user_id):
    """Sem travessia de diretório e sem colisão entre ids parecidos."""
    store = SessionStore(tmp_path)
    with pytest.raises(ValueError):
        store.list(user_id)
