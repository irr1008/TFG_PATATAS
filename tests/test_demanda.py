"""
Pruebas deterministas de las entradas ambientales y de la demanda de
extracción (diseño v0.3, secciones 5 y 6; escenarios 10.1 y 10.4).

Los valores son sintéticos. No constituyen calibración ni validación.
"""

import math

import pytest

from modelo_fisico.ambiente import (
    EntradasAmbientales,
    EventoAmbiental,
    integrar_ambiente,
    validar_programacion_ambiental,
)
from modelo_fisico.configuracion import (
    Capa,
    ConfiguracionPerfil,
    ParametrosDeposito,
)
from modelo_fisico.demanda import (
    ParametrosDemanda,
    calcular_demanda,
    constante_psicrometrica_kpa_c,
    demanda_ambiental_mm,
    pendiente_presion_vapor_kpa_c,
)
from modelo_fisico.ejecutor import ejecutar_serie
from modelo_fisico.estados import EstadoPerfil
from modelo_fisico.eventos import EventoTasas
from modelo_fisico.tiempos import IntervaloTemporal

PASOS_S = (300.0, 150.0, 75.0, 37.5)
PESOS_4 = (0.5, 0.3, 0.2, 0.0)
LIMITES = ((0.0, 0.10), (0.10, 0.25), (0.25, 0.60), (0.60, 1.00))
TAUS = (4.0, 8.0, 12.0, 24.0)
S_MIN = (5.0, 7.5, 17.5, 20.0)


def perfil_cuatro_capas(deposito=True):
    capas = tuple(
        Capa(sup, inf, 0.05, 0.25, 0.45, tau)
        for (sup, inf), tau in zip(LIMITES, TAUS)
    )
    parametros = (
        ParametrosDeposito(k_dep=0.0, ascenso=True, tau_asc_h=24.0)
        if deposito
        else None
    )
    return ConfiguracionPerfil(
        capas=capas, f_max_mm_h=12.0, deposito=parametros
    )


def estado_base(configuracion):
    return EstadoPerfil(
        configuracion=configuracion,
        almacenamientos_mm=(20.0, 30.0, 70.0, 80.0),
    )


def eventos_ceros(numero_capas):
    return (
        EventoTasas(0.0, 86400.0, 0.0, 0.0, (0.0,) * numero_capas),
    )


def eventos_ambientales_escenario_11_6():
    """Rs(t) = 800 sen(pi (t - 6) / 12) W/m2 entre 6 h y 18 h; T = 20 C."""
    eventos = []
    for hora in range(24):
        if 6 <= hora < 18:
            media = (
                800.0
                * (12.0 / math.pi)
                * (
                    math.cos(math.pi * (hora - 6) / 12.0)
                    - math.cos(math.pi * (hora + 1 - 6) / 12.0)
                )
            )
        else:
            media = 0.0
        eventos.append(
            EventoAmbiental(
                hora * 3600.0, (hora + 1) * 3600.0, 20.0, media
            )
        )
    return tuple(eventos)


# ---------------------------------------------------------------- ley


def test_caso_m_demanda_de_referencia():
    entradas = EntradasAmbientales(20.0, 600.0, 300.0)
    assert entradas.radiacion_mj_m2 == pytest.approx(0.18, abs=1e-15)

    e_s = 0.6108 * math.exp(17.27 * 20.0 / (20.0 + 237.3))
    delta = 4098.0 * e_s / (20.0 + 237.3) ** 2
    gamma = 0.665e-3 * 101.3
    esperado = 0.61 * delta / (delta + gamma) * 0.408 * 0.18

    demanda = demanda_ambiental_mm(20.0, entradas.radiacion_mj_m2)
    assert demanda == pytest.approx(esperado, abs=1e-12)

    # Valores del diseño, redondeados a seis decimales.
    assert pendiente_presion_vapor_kpa_c(20.0) == pytest.approx(
        0.144740, abs=5e-7
    )
    assert constante_psicrometrica_kpa_c(101.3) == pytest.approx(
        0.0674, abs=5e-5
    )
    assert delta / (delta + gamma) == pytest.approx(0.682400, abs=5e-7)
    assert demanda == pytest.approx(0.030570, abs=5e-7)


def test_caso_n_sin_radiacion_no_hay_demanda():
    assert demanda_ambiental_mm(20.0, 0.0) == 0.0
    entradas = EntradasAmbientales(35.0, 0.0, 300.0)
    assert entradas.radiacion_mj_m2 == 0.0


@pytest.mark.parametrize("temperatura", [-20.0, 0.0, 20.0, 40.0])
def test_demanda_finita_no_negativa_y_proporcional_a_la_radiacion(
    temperatura,
):
    una = demanda_ambiental_mm(temperatura, 0.1)
    doble = demanda_ambiental_mm(temperatura, 0.2)
    assert math.isfinite(una) and una > 0
    assert doble == pytest.approx(2 * una, rel=1e-12)


def test_la_demanda_crece_con_la_temperatura():
    valores = [demanda_ambiental_mm(t, 0.18) for t in (0, 10, 20, 30)]
    assert valores == sorted(valores)
    assert len(set(valores)) == len(valores)


def test_el_coeficiente_c_escala_la_demanda():
    base = demanda_ambiental_mm(20.0, 0.18, c=0.61)
    assert demanda_ambiental_mm(20.0, 0.18, c=1.22) == pytest.approx(
        2 * base, rel=1e-12
    )


@pytest.mark.parametrize(
    "temperatura",
    [float("nan"), float("inf"), -237.3, -300.0, True, None, "20"],
)
def test_caso_p_rechaza_temperaturas_invalidas(temperatura):
    with pytest.raises(ValueError):
        EntradasAmbientales(temperatura, 600.0, 300.0)
    with pytest.raises(ValueError):
        EventoAmbiental(0.0, 300.0, temperatura, 600.0)


@pytest.mark.parametrize(
    "radiacion",
    [-1.0, float("nan"), float("inf"), True, None, "600"],
)
def test_caso_p_rechaza_radiaciones_invalidas(radiacion):
    with pytest.raises(ValueError):
        EntradasAmbientales(20.0, radiacion, 300.0)
    with pytest.raises(ValueError):
        EventoAmbiental(0.0, 300.0, 20.0, radiacion)


@pytest.mark.parametrize(
    "duracion", [0.0, -1.0, float("nan"), float("inf"), True, None, 5e-324]
)
def test_rechaza_duraciones_invalidas(duracion):
    with pytest.raises(ValueError):
        EntradasAmbientales(20.0, 600.0, duracion)


def test_la_funcion_rechaza_argumentos_invalidos():
    with pytest.raises(ValueError):
        demanda_ambiental_mm(20.0, -0.1)
    with pytest.raises(ValueError):
        demanda_ambiental_mm(20.0, float("nan"))
    with pytest.raises(ValueError):
        demanda_ambiental_mm(20.0, 0.18, c=0.0)
    with pytest.raises(ValueError):
        demanda_ambiental_mm(20.0, 0.18, c=True)
    with pytest.raises(ValueError):
        demanda_ambiental_mm(20.0, 0.18, presion_kpa=0.0)
    with pytest.raises(ValueError):
        demanda_ambiental_mm(float("nan"), 0.18)


def test_entradas_y_eventos_son_inmutables():
    entradas = EntradasAmbientales(20.0, 600.0, 300.0)
    with pytest.raises(AttributeError):
        entradas.temperatura_c = 25.0
    evento = EventoAmbiental(0.0, 300.0, 20.0, 600.0)
    with pytest.raises(AttributeError):
        evento.radiacion_w_m2 = 0.0


# ---------------------------------------------------------- parámetros


def test_caso_q_pesos_invalidos():
    for pesos in (
        (0.5, 0.3, 0.1, 0.0),
        (0.6, 0.5, -0.1, 0.0),
        (),
        [0.5, 0.5],
        (float("nan"), 1.0),
        (True, 0.0),
    ):
        with pytest.raises(ValueError):
            ParametrosDemanda(pesos=pesos)


def test_caso_q_el_peso_del_deposito_debe_ser_cero():
    configuracion = perfil_cuatro_capas()
    parametros = ParametrosDemanda(pesos=(0.4, 0.3, 0.2, 0.1))
    with pytest.raises(ValueError):
        parametros.comprobar_perfil(configuracion)

    sin_deposito = perfil_cuatro_capas(deposito=False)
    parametros.comprobar_perfil(sin_deposito)


def test_los_pesos_deben_coincidir_con_el_numero_de_capas():
    with pytest.raises(ValueError):
        ParametrosDemanda(pesos=(0.5, 0.5)).comprobar_perfil(
            perfil_cuatro_capas()
        )


def test_parametros_invalidos_de_c_y_presion():
    for kwargs in (
        {"c": 0.0},
        {"c": -0.1},
        {"c": float("nan")},
        {"c": True},
        {"presion_kpa": 0.0},
        {"presion_kpa": float("inf")},
    ):
        with pytest.raises(ValueError):
            ParametrosDemanda(pesos=PESOS_4, **kwargs)


def test_el_reparto_conserva_la_demanda_y_no_asigna_al_deposito():
    configuracion = perfil_cuatro_capas()
    ambiente = EntradasAmbientales(20.0, 600.0, 300.0)
    resultado = calcular_demanda(
        ambiente, ParametrosDemanda(pesos=PESOS_4), configuracion
    )

    assert resultado.solicitadas_mm[3] == 0.0
    assert sum(resultado.solicitadas_mm) == pytest.approx(
        resultado.demanda_mm, rel=1e-14
    )
    for peso, valor in zip(PESOS_4, resultado.solicitadas_mm):
        assert valor == pytest.approx(
            peso * resultado.demanda_mm, rel=1e-14
        )


# ------------------------------------------------------- programación


def test_integrar_ambiente_rechaza_datos_ausentes():
    eventos = (EventoAmbiental(0.0, 300.0, 20.0, 600.0),)
    integrar_ambiente(IntervaloTemporal(0.0, 300.0), eventos)

    with pytest.raises(ValueError):
        integrar_ambiente(IntervaloTemporal(300.0, 600.0), eventos)


def test_los_eventos_ambientales_no_pueden_solaparse():
    solapados = (
        EventoAmbiental(0.0, 600.0, 20.0, 600.0),
        EventoAmbiental(300.0, 900.0, 20.0, 600.0),
    )
    with pytest.raises(ValueError):
        validar_programacion_ambiental(solapados)

    contiguos = (
        EventoAmbiental(0.0, 300.0, 20.0, 600.0),
        EventoAmbiental(300.0, 600.0, 21.0, 650.0),
    )
    validar_programacion_ambiental(contiguos)


@pytest.mark.parametrize("valor", [None, (), [EventoAmbiental]])
def test_rechaza_programacion_ambiental_invalida(valor):
    with pytest.raises(ValueError):
        validar_programacion_ambiental(valor)


# ------------------------------------------------------------ ejecutor


def test_ambiente_y_demanda_deben_proporcionarse_juntos():
    configuracion = perfil_cuatro_capas()
    estado = estado_base(configuracion)
    ambiente = (EventoAmbiental(0.0, 3600.0, 20.0, 600.0),)

    with pytest.raises(ValueError):
        ejecutar_serie(
            estado, 3600.0, 300.0,
            eventos=eventos_ceros(4), ambiente=ambiente,
        )
    with pytest.raises(ValueError):
        ejecutar_serie(
            estado, 3600.0, 300.0,
            eventos=eventos_ceros(4),
            demanda=ParametrosDemanda(pesos=PESOS_4),
        )


def test_no_se_combinan_extracciones_prescritas_y_ambientales():
    configuracion = perfil_cuatro_capas(deposito=False)
    estado = estado_base(configuracion)
    prescritas = (
        EventoTasas(0.0, 3600.0, 0.0, 0.0, (0.1, 0.0, 0.0, 0.0)),
    )

    with pytest.raises(ValueError):
        ejecutar_serie(
            estado, 3600.0, 300.0,
            eventos=prescritas,
            ambiente=(EventoAmbiental(0.0, 3600.0, 20.0, 600.0),),
            demanda=ParametrosDemanda(pesos=PESOS_4),
        )


def test_dato_ambiental_ausente_se_rechaza_antes_del_primer_paso():
    configuracion = perfil_cuatro_capas()
    estado = estado_base(configuracion)
    demanda = ParametrosDemanda(pesos=PESOS_4)

    solo_la_mitad = (EventoAmbiental(0.0, 1800.0, 20.0, 600.0),)
    with pytest.raises(ValueError, match="Falta el dato ambiental"):
        ejecutar_serie(
            estado, 3600.0, 300.0,
            eventos=eventos_ceros(4),
            ambiente=solo_la_mitad,
            demanda=demanda,
        )

    con_hueco = (
        EventoAmbiental(0.0, 1200.0, 20.0, 600.0),
        EventoAmbiental(2400.0, 3600.0, 20.0, 600.0),
    )
    with pytest.raises(ValueError, match="Falta el dato ambiental"):
        ejecutar_serie(
            estado, 3600.0, 300.0,
            eventos=eventos_ceros(4),
            ambiente=con_hueco,
            demanda=demanda,
        )


def test_los_eventos_ambientales_pueden_superar_el_horizonte():
    configuracion = perfil_cuatro_capas()
    estado = estado_base(configuracion)

    resultado = ejecutar_serie(
        estado, 1800.0, 300.0,
        eventos=eventos_ceros(4),
        ambiente=(EventoAmbiental(0.0, 7200.0, 20.0, 600.0),),
        demanda=ParametrosDemanda(pesos=PESOS_4),
    )

    esperado = demanda_ambiental_mm(
        20.0, EntradasAmbientales(20.0, 600.0, 1800.0).radiacion_mj_m2
    )
    assert resultado.demanda_ambiental_mm == pytest.approx(
        esperado, rel=1e-12
    )


def test_sin_forzantes_el_ejecutor_no_registra_demanda_ambiental():
    configuracion = perfil_cuatro_capas()
    resultado = ejecutar_serie(
        estado_base(configuracion), 1800.0, 300.0,
        eventos=eventos_ceros(4),
    )

    assert resultado.demanda_ambiental_mm == 0.0
    assert all(r.ambiente is None for r in resultado.registros)
    assert all(r.demanda_ambiental_mm == 0.0 for r in resultado.registros)
    assert resultado.extracciones_solicitadas_mm == (0.0,) * 4


def test_radiacion_nula_equivale_a_extracciones_prescritas_cero():
    configuracion = perfil_cuatro_capas()
    estado = estado_base(configuracion)
    riego = (EventoTasas(0.0, 1800.0, 0.0, 6.0, (0.0,) * 4),)

    prescrita = ejecutar_serie(estado, 3600.0, 300.0, eventos=riego)
    ambiental = ejecutar_serie(
        estado, 3600.0, 300.0,
        eventos=riego,
        ambiente=(EventoAmbiental(0.0, 3600.0, 20.0, 0.0),),
        demanda=ParametrosDemanda(pesos=PESOS_4),
    )

    assert ambiental.estado_final.almacenamientos_mm == pytest.approx(
        prescrita.estado_final.almacenamientos_mm, abs=1e-12
    )
    assert ambiental.demanda_ambiental_mm == 0.0
    assert ambiental.drenaje_inferior_mm == prescrita.drenaje_inferior_mm


def test_el_riego_y_la_demanda_ambiental_pueden_coexistir():
    configuracion = perfil_cuatro_capas()
    riego = (EventoTasas(0.0, 1800.0, 0.0, 6.0, (0.0,) * 4),)

    resultado = ejecutar_serie(
        estado_base(configuracion), 3600.0, 300.0,
        eventos=riego,
        ambiente=(EventoAmbiental(0.0, 3600.0, 20.0, 600.0),),
        demanda=ParametrosDemanda(pesos=PESOS_4),
    )

    assert resultado.riego_mm == pytest.approx(3.0, abs=1e-12)
    assert resultado.demanda_ambiental_mm > 0
    assert abs(resultado.residual_global_mm) <= resultado.tolerancia_global_mm


def test_caso_o_demanda_no_satisfecha_no_es_salida_de_agua():
    capas = (
        Capa(0.0, 0.10, 0.05, 0.25, 0.45, 4.0),
        Capa(0.10, 0.25, 0.05, 0.25, 0.45, 8.0),
    )
    configuracion = ConfiguracionPerfil(capas=capas, f_max_mm_h=12.0)
    estado = EstadoPerfil(
        configuracion=configuracion,
        almacenamientos_mm=(5.001, 30.0),
    )

    resultado = ejecutar_serie(
        estado, 3600.0, 300.0,
        eventos=(),
        ambiente=(EventoAmbiental(0.0, 3600.0, 30.0, 900.0),),
        demanda=ParametrosDemanda(pesos=(1.0, 0.0)),
    )

    solicitada = resultado.extracciones_solicitadas_mm[0]
    extraida = resultado.extracciones_mm[0]
    no_satisfecha = resultado.demandas_no_satisfechas_mm[0]

    assert extraida == pytest.approx(0.001, abs=1e-9)
    assert no_satisfecha > 0
    assert extraida + no_satisfecha == pytest.approx(solicitada, abs=1e-12)

    # Sin aportes ni drenaje, el almacenamiento solo baja lo extraído.
    perdida = (
        sum(estado.almacenamientos_mm)
        - sum(resultado.estado_final.almacenamientos_mm)
    )
    assert perdida == pytest.approx(sum(resultado.extracciones_mm), abs=1e-9)
    assert perdida < solicitada
    assert resultado.drenaje_inferior_mm == 0.0
    assert resultado.salida_superficial_mm == 0.0
    assert resultado.estado_final.almacenamientos_mm[0] >= 5.0


# --------------------------------------------------- escenario 11.6


@pytest.mark.parametrize("paso_s", PASOS_S)
def test_escenario_11_6_demanda_ambiental(paso_s):
    configuracion = perfil_cuatro_capas()
    resultado = ejecutar_serie(
        estado_base(configuracion), 86400.0, paso_s,
        eventos=(),
        ambiente=eventos_ambientales_escenario_11_6(),
        demanda=ParametrosDemanda(pesos=PESOS_4),
    )

    radiacion = sum(
        r.ambiente.radiacion_mj_m2 for r in resultado.registros
    )
    assert radiacion == pytest.approx(22.0016, abs=1e-4)

    assert resultado.demanda_ambiental_mm == pytest.approx(
        3.736653, abs=1e-6
    )
    assert sum(resultado.extracciones_solicitadas_mm) == pytest.approx(
        resultado.demanda_ambiental_mm, abs=1e-9
    )

    assert abs(resultado.residual_global_mm) <= resultado.tolerancia_global_mm

    for registro in resultado.registros:
        for almacenamiento, minimo in zip(
            registro.resultado.estado_final.almacenamientos_mm, S_MIN
        ):
            assert almacenamiento >= minimo - 1e-9

    assert resultado.extracciones_mm[3] == 0.0
    assert resultado.demandas_no_satisfechas_mm == (0.0,) * 4
    assert resultado.salida_superficial_mm == 0.0

    perdida = (
        sum(resultado.estado_inicial.almacenamientos_mm)
        - sum(resultado.estado_final.almacenamientos_mm)
    )
    flujos = (
        sum(resultado.extracciones_mm) + resultado.drenaje_inferior_mm
    )
    assert perdida == pytest.approx(flujos, abs=1e-9)


def test_la_demanda_total_no_depende_del_paso_ni_de_los_cortes():
    configuracion = perfil_cuatro_capas()
    ambiente = (
        EventoAmbiental(0.0, 1000.0, 15.0, 300.0),
        EventoAmbiental(1000.0, 2500.0, 22.0, 700.0),
        EventoAmbiental(2500.0, 3600.0, 18.0, 450.0),
    )
    demanda = ParametrosDemanda(pesos=PESOS_4)

    totales = [
        ejecutar_serie(
            estado_base(configuracion), 3600.0, paso,
            eventos=(),
            ambiente=ambiente,
            demanda=demanda,
        ).demanda_ambiental_mm
        for paso in PASOS_S
    ]

    esperado = sum(
        demanda_ambiental_mm(
            e.temperatura_c,
            EntradasAmbientales(
                e.temperatura_c, e.radiacion_w_m2, e.fin_s - e.inicio_s
            ).radiacion_mj_m2,
        )
        for e in ambiente
    )
    for total in totales:
        assert total == pytest.approx(esperado, rel=1e-12)


def test_un_intervalo_dividido_por_un_cambio_conserva_la_radiacion():
    configuracion = perfil_cuatro_capas()
    ambiente = (
        EventoAmbiental(0.0, 450.0, 20.0, 600.0),
        EventoAmbiental(450.0, 900.0, 20.0, 600.0),
    )
    resultado = ejecutar_serie(
        estado_base(configuracion), 900.0, 300.0,
        eventos=(),
        ambiente=ambiente,
        demanda=ParametrosDemanda(pesos=PESOS_4),
    )

    duraciones = [r.intervalo.dt_s for r in resultado.registros]
    assert duraciones == [300.0, 150.0, 150.0, 300.0]
    assert sum(
        r.ambiente.radiacion_mj_m2 for r in resultado.registros
    ) == pytest.approx(0.54, abs=1e-12)
