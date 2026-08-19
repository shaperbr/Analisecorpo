"""As silhuetas sintéticas dão verdade-fundamental: sabemos a largura desenhada."""

import numpy as np
import pytest

from analisecorpo import landmarks, metrics
from analisecorpo.segmentation import ThresholdSegmenter
from analisecorpo.synthetic import BodyShape, render


def measure(shape: BodyShape):
    image = render(shape)
    mask = ThresholdSegmenter().mask(image)
    return metrics.extract(mask, landmarks.from_mask(mask))


@pytest.mark.parametrize(
    "attribute, metric, tolerance",
    [
        ("waist", "waist_ratio", 0.05),
        ("hip", "hip_ratio", 0.05),
        ("arm", "arm_ratio", 0.10),
        ("thigh", "thigh_ratio", 0.12),
    ],
)
def test_medida_bate_com_a_forma_desenhada(attribute, metric, tolerance):
    shape = BodyShape()
    measured = measure(shape).comparable()[metric]
    expected = getattr(shape, attribute)
    assert measured == pytest.approx(expected, rel=tolerance)


def test_cintura_menor_produz_medida_menor():
    magra = measure(BodyShape().with_delta(waist=-0.03))
    larga = measure(BodyShape().with_delta(waist=+0.03))
    assert magra.waist_ratio < larga.waist_ratio
    assert magra.shoulder_to_waist > larga.shoulder_to_waist


def test_medida_e_invariante_a_distancia_da_camera():
    """Mesma pessoa, dois enquadramentos: as proporções têm de coincidir."""
    shape = BodyShape()
    perto = ThresholdSegmenter().mask(render(shape, stature_fraction=0.92))
    longe = ThresholdSegmenter().mask(render(shape, stature_fraction=0.55))

    a = metrics.extract(perto, landmarks.from_mask(perto))
    b = metrics.extract(longe, landmarks.from_mask(longe))

    assert a.stature_px != b.stature_px  # escala em pixels realmente mudou
    assert a.waist_ratio == pytest.approx(b.waist_ratio, rel=0.05)
    assert a.shoulder_to_waist == pytest.approx(b.shoulder_to_waist, rel=0.05)


def test_braco_colado_ao_corpo_devolve_none_em_vez_de_numero_errado():
    mask = np.zeros((400, 200), dtype=bool)
    mask[20:380, 80:120] = True   # corpo inteiro sem fresta de braço
    points = landmarks.from_mask(mask)
    assert metrics.arm_width(mask, points) is None


def test_extract_rejeita_estatura_invalida():
    mask = np.zeros((100, 50), dtype=bool)
    mask[10:90, 20:30] = True
    points = landmarks.from_mask(mask)
    quebrado = type(points)(**{**points.to_dict(), "ankle_y": points.head_top_y})
    with pytest.raises(ValueError):
        metrics.extract(mask, quebrado)
