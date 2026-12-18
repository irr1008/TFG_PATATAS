import csv
import math

import pytest

from modelo_fisico.verificacion_ampliada import (
    DEMANDA_ACUMULADA_11_6_MM,
    PASOS_S,
    generar_tablas,
    main,
    referencia_demanda_11_6,
)


@pytest.fixture(scope="module")
def carpeta(tmp_path_factory):
    destino = tmp_path_factory.mktemp("verificacion_ampliada")
    generar_tablas(destino, commit="commit-de-prueba")
    return destino


def leer(carpeta, nombre):
    with (carpeta / nombre).open(encoding="utf-8") as archivo:
        return list(csv.DictReader(archivo))


def test_genera_todos_los_archivos(carpeta):
    nombres = {ruta.name for ruta in carpeta.iterdir()}

    assert len(nombres) == 22
    assert {
        "resumen_balances_ampliado.csv",
        "errores_analiticos_11_4_11_7.csv",
        "refinamiento_11_5.csv",
        "criterios_11_5.csv",
        "demanda_11_6.csv",
        "commit.txt",
    } <= nombres
    assert (carpeta / "commit.txt").read_text(
        encoding="utf-8"
    ).strip() == "commit-de-prueba"

    series = [n for n in nombres if n.startswith("serie_")]
    assert len(series) == 16


def test_resumen_cierra_balance_en_las_dieciseis_ejecuciones(carpeta):
    filas = leer(carpeta, "resumen_balances_ampliado.csv")

    assert len(filas) == 16
    assert {f["escenario"] for f in filas} == {
        "11.4", "11.5", "11.6", "11.7"
    }

    for fila in filas:
        assert abs(float(fila["residual_global_mm"])) <= float(
            fila["tolerancia_global_mm"]
        )


def test_resumen_contabiliza_los_flujos_de_cada_escenario(carpeta):
    filas = leer(carpeta, "resumen_balances_ampliado.csv")

    for fila in filas:
        if fila["escenario"] == "11.4":
            assert float(fila["DP_mm"]) == 0.0
        if fila["escenario"] == "11.5":
            assert float(fila["I_mm"]) == pytest.approx(12.0)
            assert float(fila["infiltracion_mm"]) == pytest.approx(12.0)
        if fila["escenario"] == "11.6":
            assert float(fila["E_dem_mm"]) == pytest.approx(
                DEMANDA_ACUMULADA_11_6_MM, abs=1e-6
            )
            assert float(fila["ASC_mm"]) > 0.0
            assert float(fila["X_total_mm"]) == pytest.approx(
                float(fila["U_total_mm"]), abs=1e-9
            )
        if fila["escenario"] == "11.7":
            assert float(fila["ASC_mm"]) > 0.0
            assert float(fila["P_mm"]) == 0.0


def test_el_ascenso_no_aparece_en_el_balance_global(carpeta):
    for fila in leer(carpeta, "resumen_balances_ampliado.csv"):
        if fila["escenario"] == "11.7":
            total = sum(
                float(fila[f"S{i}_final_mm"]) for i in (1, 2)
            )
            assert total == pytest.approx(140.0, abs=1e-9)


def test_errores_analiticos_11_4_y_11_7(carpeta):
    filas = leer(carpeta, "errores_analiticos_11_4_11_7.csv")

    assert len(filas) == 8
    assert [float(f["paso_s"]) for f in filas[:4]] == list(PASOS_S)

    for fila in filas:
        assert fila["cumple"] == "True"
        assert float(fila["max_error_S1_mm"]) <= 1e-9
        assert float(fila["max_error_S2_mm"]) <= 1e-9
        assert float(fila["max_error_total_mm"]) <= 1e-9
        assert float(fila["DP_final_mm"]) == 0.0


def test_refinamiento_11_5_reduce_la_diferencia_entre_pasos(carpeta):
    filas = leer(carpeta, "refinamiento_11_5.csv")

    assert len(filas) == 4
    diferencias = [
        max(float(f[f"max_dtheta{i}"]) for i in range(1, 5))
        for f in filas[:3]
    ]

    assert all(
        fino < grueso
        for grueso, fino in zip(diferencias, diferencias[1:])
    )


def test_criterios_11_5(carpeta):
    filas = leer(carpeta, "criterios_11_5.csv")

    assert len(filas) == 3
    assert all(fila["cumple"] == "True" for fila in filas)
    assert float(filas[0]["umbral"]) == 1e-4


def test_demanda_11_6_en_las_cuatro_resoluciones(carpeta):
    filas = leer(carpeta, "demanda_11_6.csv")

    assert [float(f["paso_s"]) for f in filas] == list(PASOS_S)

    for fila in filas:
        assert fila["cumple"] == "True"
        assert float(fila["demanda_solicitada_mm"]) == pytest.approx(
            DEMANDA_ACUMULADA_11_6_MM, abs=1e-6
        )
        assert float(fila["radiacion_diaria_MJ_m2"]) == pytest.approx(
            22.0016, abs=1e-4
        )
        assert float(fila["extraccion_deposito_mm"]) == 0.0
        assert float(fila["margen_minimo_sobre_Smin_mm"]) >= -1e-9


def test_referencia_independiente_coincide_con_el_diseno():
    radiacion, demanda = referencia_demanda_11_6()

    assert radiacion == pytest.approx(22.0016, abs=1e-4)
    assert demanda == pytest.approx(DEMANDA_ACUMULADA_11_6_MM, abs=1e-6)
    assert math.isfinite(demanda)


def test_main_escribe_resultados(tmp_path):
    salida = tmp_path / "resultados"

    assert main(["--salida", str(salida)]) == 0
    assert (salida / "resumen_balances_ampliado.csv").exists()
    assert (salida / "commit.txt").exists()
