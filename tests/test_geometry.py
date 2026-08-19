import numpy as np

from analisecorpo.geometry import center_column, run_containing, runs, torso_width, vertical_extent


def test_runs_encontra_segmentos_contiguos():
    row = np.array([0, 1, 1, 0, 0, 1, 0], dtype=bool)
    assert runs(row) == [(1, 3), (5, 6)]


def test_runs_em_linha_vazia():
    assert runs(np.zeros(10, dtype=bool)) == []


def test_run_containing_ignora_bracos():
    # braço | tronco | braço  -> a medida do tronco não pode somar os braços
    row = np.zeros(40, dtype=bool)
    row[2:5] = True     # braço esquerdo
    row[15:25] = True   # tronco
    row[35:38] = True   # braço direito
    assert run_containing(row, 20) == (15, 25)


def test_run_containing_cai_no_mais_proximo_quando_x_esta_no_vao():
    row = np.zeros(20, dtype=bool)
    row[2:5] = True
    row[14:18] = True
    assert run_containing(row, 12) == (14, 18)


def test_torso_width_media_tres_linhas():
    mask = np.zeros((10, 20), dtype=bool)
    mask[4:7, 5:15] = True
    assert torso_width(mask, 5, center_x=10) == 10.0


def test_vertical_extent_e_center_column():
    mask = np.zeros((100, 50), dtype=bool)
    mask[10:90, 20:30] = True
    assert vertical_extent(mask) == (10, 89)
    assert center_column(mask, 10, 90) == 24.5


def test_vertical_extent_rejeita_mascara_vazia():
    import pytest

    with pytest.raises(ValueError):
        vertical_extent(np.zeros((10, 10), dtype=bool))
