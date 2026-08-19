import numpy as np
import pytest

from analisecorpo import landmarks, quality
from analisecorpo.models import BodyLandmarks
from analisecorpo.segmentation import ThresholdSegmenter
from analisecorpo.synthetic import BodyShape, render


def avaliar(image):
    mask = ThresholdSegmenter().mask(image)
    return quality.evaluate(image, mask, landmarks.from_mask(mask)), mask


def test_foto_padronizada_passa():
    report, _ = avaliar(render(BodyShape()))
    assert report.issues == []
    assert report.score == pytest.approx(1.0)
    assert report.usable


def test_corpo_cortado_no_enquadramento_e_reprovado():
    image = render(BodyShape(), stature_fraction=1.4)  # não cabe no quadro
    report, _ = avaliar(image)
    assert not report.usable
    assert any("cortad" in issue for issue in report.issues)


def test_pessoa_distante_demais():
    report, _ = avaliar(render(BodyShape(), stature_fraction=0.25))
    assert any("distante" in issue for issue in report.issues)


def test_foto_escura_e_penalizada():
    image = (render(BodyShape()).astype(np.float32) * 0.15).astype(np.uint8)
    report, _ = avaliar(image)
    assert any("escura" in issue for issue in report.issues)
    assert report.score < 1.0


def test_rotacao_de_tronco_derruba_a_qualidade():
    image = render(BodyShape())
    mask = ThresholdSegmenter().mask(image)
    base = landmarks.from_mask(mask)
    girado = BodyLandmarks(**{**base.to_dict(), "shoulder_tilt_deg": 12.0, "hip_tilt_deg": 9.0})

    report = quality.evaluate(image, mask, girado)
    assert len(report.issues) == 2
    assert report.score == pytest.approx(0.6)
