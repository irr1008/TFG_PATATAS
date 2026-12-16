from dataclasses import FrozenInstanceError
from math import exp, fsum

import pytest

from modelo_fisico.ascenso import (
    agua_de_igualacion_mm,
    aplicar_ascenso,
    ascenso_potencial_mm,
)
from modelo_fisico.configuracion import (
    Capa,
    ConfiguracionPerfil,
    OpcionesProcesos,
    ParametrosDeposito,
)
from modelo_fisico.drenaje import aplicar_drenaje
from modelo_fisico.entradas import EntradasPaso
from modelo_fisico.estados import EstadoPerfil
from modelo_fisico.paso import ejecutar_paso


ABS_MM = 1e-9
REL = 1e-12


def capas_dos():
    return (
        Capa(0.0, 0.2, 0.05, 0.25, 0.45, 6.0),
        Capa(0.2, 0.6, 0.05, 0.25, 0.45, 12.0),
    )


def perfil(
    deposito=None,
    *,
    infiltracion=False,
    transferencias=True,
    drenaje_inferior=True,
    capas=None,
):
    return ConfiguracionPerfil(
        capas=capas if capas is not None else capas_dos(),
        f_max_mm_h=12.0,
        procesos=OpcionesProcesos(
            infiltracion=infiltracion,
            transferencias=transferencias,
            drenaje_inferior=drenaje_inferior,
        ),
        deposito=deposito,
    )


# --- Configuración -------------------------------------------------------


def test_sin_deposito_es_el_comportamiento_por_defecto():
    assert perfil().deposito is None


def test_admite_deposito_con_k_dep_en_los_limites():
    for k in (0.0, 0.5, 1.0):
        assert ParametrosDeposito(k_dep=k).k_dep == k


@pytest.mark.parametrize(
    "k_dep",
    [-0.1, 1.1, float("nan"), float("inf"), True, "0", None],
)
def test_rechaza_k_dep_invalido(k_dep):
    with pytest.raises(ValueError):
        ParametrosDeposito(k_dep=k_dep)


def test_ascenso_exige_escala_y_booleano():
    with pytest.raises(ValueError):
        ParametrosDeposito(ascenso=True)
    with pytest.raises(ValueError):
        ParametrosDeposito(ascenso=1, tau_asc_h=24.0)


@pytest.mark.parametrize(
    "tau", [0.0, -1.0, float("nan"), float("inf"), True, "1"]
)
def test_rechaza_tau_asc_invalida(tau):
    with pytest.raises(ValueError):
        ParametrosDeposito(ascenso=True, tau_asc_h=tau)


def test_deposito_exige_al_menos_dos_capas():
    una_capa = (Capa(0.0, 0.25, 0.0, 0.2, 0.4, 1.0),)
    with pytest.raises(ValueError):
        perfil(ParametrosDeposito(), capas=una_capa)


def test_rechaza_deposito_de_tipo_incorrecto():
    with pytest.raises(ValueError):
        perfil(deposito=0.0)


def test_parametros_del_deposito_son_inmutables():
    parametros = ParametrosDeposito(k_dep=0.5)
    with pytest.raises(FrozenInstanceError):
        parametros.k_dep = 1.0


# --- Salida inferior: casos J y K ---------------------------------------


def test_caso_j_deposito_cerrado_no_tiene_salida():
    config = perfil(ParametrosDeposito(k_dep=0.0), transferencias=False)
    estado = EstadoPerfil(config, (40.0, 124.0))

    resultado = aplicar_drenaje(estado, 300.0 / 3600.0)

    assert resultado.drenaje_inferior_mm == 0.0
    assert resultado.estado_final.almacenamientos_mm == (40.0, 124.0)


def test_caso_k_salida_libre_equivale_a_v0_1():
    libre = perfil(ParametrosDeposito(k_dep=1.0), transferencias=False)
    base = perfil(None, transferencias=False)

    con_deposito = aplicar_drenaje(
        EstadoPerfil(libre, (40.0, 124.0)), 300.0 / 3600.0
    )
    sin_deposito = aplicar_drenaje(
        EstadoPerfil(base, (40.0, 124.0)), 300.0 / 3600.0
    )

    esperado = 24.0 * (1.0 - exp(-1.0 / 144.0))
    assert con_deposito.drenaje_inferior_mm == pytest.approx(
        esperado, rel=REL, abs=ABS_MM
    )
    assert (
        con_deposito.drenaje_inferior_mm
        == sin_deposito.drenaje_inferior_mm
    )
    assert (
        con_deposito.estado_final.almacenamientos_mm
        == sin_deposito.estado_final.almacenamientos_mm
    )


def test_k_dep_parcial_escala_el_drenaje_inferior():
    parcial = perfil(ParametrosDeposito(k_dep=0.5), transferencias=False)
    esperado = 0.5 * 24.0 * (1.0 - exp(-1.0 / 144.0))

    resultado = aplicar_drenaje(
        EstadoPerfil(parcial, (40.0, 124.0)), 300.0 / 3600.0
    )

    assert resultado.drenaje_inferior_mm == pytest.approx(
        esperado, rel=REL, abs=ABS_MM
    )
    assert resultado.estado_final.almacenamientos_mm[1] == pytest.approx(
        124.0 - esperado, rel=REL, abs=ABS_MM
    )


# --- Extracción en el depósito: caso L ----------------------------------


def test_caso_l_el_deposito_rechaza_extraccion():
    config = perfil(ParametrosDeposito())

    with pytest.raises(ValueError):
        EntradasPaso(config, 300.0, 0.0, 0.0, (0.0, 0.1))

    entradas = EntradasPaso(config, 300.0, 0.0, 0.0, (0.5, 0.0))
    assert entradas.extracciones_solicitadas_mm == (0.5, 0.0)


def test_sin_deposito_la_ultima_capa_admite_extraccion():
    config = perfil(None)
    entradas = EntradasPaso(config, 300.0, 0.0, 0.0, (0.0, 0.1))
    assert entradas.extracciones_solicitadas_mm[-1] == 0.1


# --- Ascenso: casos R a U -----------------------------------------------


def config_ascenso(tau=24.0, capas=None):
    return perfil(
        ParametrosDeposito(k_dep=0.0, ascenso=True, tau_asc_h=tau),
        transferencias=False,
        drenaje_inferior=False,
        capas=capas,
    )


def test_agua_de_igualacion_de_referencia():
    # L_sup = 0,2 m; L_dep = 0,4 m; Delta theta = 0,2.
    assert agua_de_igualacion_mm(0.30, 0.4, 0.10, 0.2) == pytest.approx(
        0.2 / 0.0075, rel=REL
    )


def test_caso_r_sin_gradiente_no_hay_ascenso():
    estado = EstadoPerfil(config_ascenso(), (60.0, 120.0))
    # theta_sup = 0,30 y theta_dep = 0,30, salvo redondeo de los espesores.
    resultado = aplicar_ascenso(estado, 1.0)

    assert resultado.ascenso_mm == pytest.approx(0.0, abs=1e-12)
    assert resultado.estado_final.almacenamientos_mm == pytest.approx(
        (60.0, 120.0), abs=1e-12
    )

    mas_humeda_arriba = EstadoPerfil(config_ascenso(), (80.0, 100.0))
    resultado = aplicar_ascenso(mas_humeda_arriba, 1.0)
    assert resultado.ascenso_mm == 0.0


def test_caso_s_ascenso_conservativo_de_un_paso():
    estado = EstadoPerfil(config_ascenso(24.0), (20.0, 120.0))
    dt_h = 300.0 / 3600.0

    resultado = aplicar_ascenso(estado, dt_h)

    esperado = (0.2 / 0.0075) * (1.0 - exp(-dt_h / 24.0))
    assert resultado.ascenso_mm == pytest.approx(
        esperado, rel=REL, abs=ABS_MM
    )
    assert resultado.estado_final.almacenamientos_mm == pytest.approx(
        (20.0 + esperado, 120.0 - esperado), rel=REL, abs=ABS_MM
    )
    assert fsum(resultado.estado_final.almacenamientos_mm) == (
        pytest.approx(140.0, rel=0.0, abs=ABS_MM)
    )
    assert abs(resultado.residual_masa_mm) <= resultado.tolerancia_masa_mm


def test_caso_t_escala_muy_pequena_iguala_las_humedades_sin_invertirlas():
    estado = EstadoPerfil(config_ascenso(1e-9), (20.0, 120.0))

    resultado = aplicar_ascenso(estado, 1.0)

    assert resultado.ascenso_mm == pytest.approx(
        0.2 / 0.0075, rel=1e-9
    )
    theta_sup, theta_dep = resultado.estado_final.humedades
    assert theta_sup == pytest.approx(140.0 / 600.0, rel=1e-9)
    assert theta_dep == pytest.approx(140.0 / 600.0, rel=1e-9)
    assert theta_dep >= theta_sup - 1e-12


def test_caso_u_ascenso_limitado_por_el_agua_disponible_del_deposito():
    capas = (
        Capa(0.0, 0.2, 0.0, 0.25, 0.45, 6.0),
        Capa(0.2, 0.6, 0.05, 0.25, 0.45, 12.0),
    )
    estado = EstadoPerfil(config_ascenso(1e-9, capas), (0.0, 24.0))
    # theta_dep = 0,06; S_min,dep = 20 mm; F_eq = 8 mm > 4 mm disponibles.

    resultado = aplicar_ascenso(estado, 1.0)

    assert resultado.ascenso_mm == pytest.approx(4.0, rel=REL, abs=ABS_MM)
    assert resultado.estado_final.almacenamientos_mm[1] == pytest.approx(
        20.0, rel=REL, abs=ABS_MM
    )


def test_ascenso_limitado_por_la_capacidad_de_la_capa_superior():
    capas = (
        Capa(0.0, 0.2, 0.05, 0.25, 0.30, 6.0),
        Capa(0.2, 0.6, 0.05, 0.25, 0.45, 12.0),
    )
    # La capa superior admite hasta 60 mm y el depósito está al 40 %.
    estado = EstadoPerfil(config_ascenso(1e-9, capas), (59.0, 160.0))

    resultado = aplicar_ascenso(estado, 1.0)

    assert resultado.estado_final.almacenamientos_mm[0] <= 60.0 + 1e-9
    assert fsum(resultado.estado_final.almacenamientos_mm) == (
        pytest.approx(219.0, rel=0.0, abs=ABS_MM)
    )


def test_ascenso_desactivado_o_sin_deposito_no_modifica_el_estado():
    sin_ascenso = perfil(
        ParametrosDeposito(k_dep=0.0), transferencias=False
    )
    sin_deposito = perfil(None, transferencias=False)

    for config in (sin_ascenso, sin_deposito):
        estado = EstadoPerfil(config, (20.0, 120.0))
        resultado = aplicar_ascenso(estado, 1.0)
        assert resultado.ascenso_mm == 0.0
        assert resultado.estado_final.almacenamientos_mm == (20.0, 120.0)


def test_ascenso_no_modifica_el_estado_y_el_resultado_es_inmutable():
    estado = EstadoPerfil(config_ascenso(), (20.0, 120.0))
    originales = estado.almacenamientos_mm

    resultado = aplicar_ascenso(estado, 1.0)

    assert estado.almacenamientos_mm == originales
    assert resultado.estado_final is not estado
    with pytest.raises(FrozenInstanceError):
        resultado.ascenso_mm = 0.0


@pytest.mark.parametrize(
    "dt_h", [0.0, -1.0, float("nan"), float("inf"), True, "1", None]
)
def test_ascenso_rechaza_duracion_invalida(dt_h):
    estado = EstadoPerfil(config_ascenso(), (20.0, 120.0))
    with pytest.raises(ValueError):
        aplicar_ascenso(estado, dt_h)


def test_ascenso_rechaza_estado_de_tipo_incorrecto():
    with pytest.raises(ValueError):
        aplicar_ascenso(None, 1.0)


def test_ascenso_potencial_rechaza_argumentos_invalidos():
    for argumentos in (
        (-1.0, 1.0, 24.0),
        (1.0, 0.0, 24.0),
        (1.0, 1.0, 0.0),
        (float("nan"), 1.0, 24.0),
    ):
        with pytest.raises(ValueError):
            ascenso_potencial_mm(*argumentos)


# --- Escenarios con referencia analítica --------------------------------


@pytest.mark.parametrize("paso_s", [300.0, 150.0, 75.0, 37.5])
def test_escenario_11_4_deposito_cerrado_coincide_con_la_referencia(paso_s):
    config = perfil(
        ParametrosDeposito(k_dep=0.0),
        infiltracion=False,
    )
    estado = EstadoPerfil(config, (74.0, 124.0))
    dt_h = paso_s / 3600.0
    pasos = int(round(24.0 * 3600.0 / paso_s))
    drenado = 0.0

    for _ in range(pasos):
        resultado = aplicar_drenaje(estado, dt_h)
        drenado += resultado.drenaje_inferior_mm
        estado = resultado.estado_final

    s1, s2 = estado.almacenamientos_mm
    assert drenado == 0.0
    assert s1 == pytest.approx(50.0 + 24.0 * exp(-4.0), abs=1e-9)
    assert s2 == pytest.approx(148.0 - 24.0 * exp(-4.0), abs=1e-9)
    assert s1 + s2 == pytest.approx(198.0, abs=1e-9)


@pytest.mark.parametrize("paso_s", [300.0, 150.0, 75.0, 37.5])
def test_escenario_11_7_ascenso_aislado_coincide_con_la_referencia(paso_s):
    config = config_ascenso(24.0)
    estado = EstadoPerfil(config, (20.0, 120.0))
    dt_h = paso_s / 3600.0
    pasos = int(round(24.0 * 3600.0 / paso_s))

    for _ in range(pasos):
        estado = aplicar_ascenso(estado, dt_h).estado_final

    diferencia = 0.2 * exp(-1.0)
    equilibrio = 140.0 / 600.0
    theta1, theta2 = estado.humedades

    assert theta2 == pytest.approx(
        equilibrio + diferencia / 3.0, abs=1e-9
    )
    assert theta1 == pytest.approx(
        equilibrio - 2.0 * diferencia / 3.0, abs=1e-9
    )
    assert fsum(estado.almacenamientos_mm) == pytest.approx(
        140.0, abs=1e-9
    )


# --- Paso completo -------------------------------------------------------


def test_paso_con_salida_libre_y_sin_ascenso_equivale_a_v0_1():
    base = perfil(None, infiltracion=True)
    equivalente = perfil(
        ParametrosDeposito(k_dep=1.0), infiltracion=True
    )

    estado_base = EstadoPerfil(base, (40.0, 80.0))
    estado_eq = EstadoPerfil(equivalente, (40.0, 80.0))

    r_base = ejecutar_paso(
        estado_base, EntradasPaso(base, 300.0, 0.0, 3.0, (0.1, 0.0))
    )
    r_eq = ejecutar_paso(
        estado_eq,
        EntradasPaso(equivalente, 300.0, 0.0, 3.0, (0.1, 0.0)),
    )

    assert (
        r_base.estado_final.almacenamientos_mm
        == r_eq.estado_final.almacenamientos_mm
    )
    assert r_base.drenaje_inferior_mm == r_eq.drenaje_inferior_mm
    assert r_base.salida_superficial_mm == r_eq.salida_superficial_mm
    assert r_eq.ascenso_mm == 0.0


def test_paso_completo_con_deposito_conserva_la_masa_en_una_serie():
    capas = (
        Capa(0.0, 0.1, 0.05, 0.25, 0.45, 4.0),
        Capa(0.1, 0.25, 0.05, 0.25, 0.45, 8.0),
        Capa(0.25, 0.6, 0.05, 0.25, 0.45, 12.0),
        Capa(0.6, 1.0, 0.05, 0.25, 0.45, 24.0),
    )
    config = ConfiguracionPerfil(
        capas=capas,
        f_max_mm_h=12.0,
        deposito=ParametrosDeposito(
            k_dep=0.0, ascenso=True, tau_asc_h=24.0
        ),
    )
    estado = EstadoPerfil(config, (20.0, 30.0, 70.0, 80.0))
    inicial = fsum(estado.almacenamientos_mm)
    aportes = salidas = drenajes = extraido = 0.0

    for indice in range(288):
        riego = 0.5 if indice < 24 else 0.0
        extraccion = (0.02, 0.01, 0.01, 0.0) if indice >= 24 else (
            0.0, 0.0, 0.0, 0.0
        )
        resultado = ejecutar_paso(
            estado,
            EntradasPaso(config, 300.0, 0.0, riego, extraccion),
        )
        assert abs(resultado.residual_masa_mm) <= resultado.tolerancia_masa_mm
        assert resultado.drenaje_inferior_mm == 0.0
        assert resultado.ascenso_mm >= 0.0
        aportes += resultado.aporte_mm
        salidas += resultado.salida_superficial_mm
        drenajes += resultado.drenaje_inferior_mm
        extraido += fsum(resultado.extracciones_mm)
        estado = resultado.estado_final

    final = fsum(estado.almacenamientos_mm)
    assert final - inicial == pytest.approx(
        aportes - salidas - drenajes - extraido, abs=1e-8
    )


def test_el_deposito_amortigua_el_secado_de_la_capa_superior():
    capas = (
        Capa(0.0, 0.2, 0.05, 0.25, 0.45, 6.0),
        Capa(0.2, 0.6, 0.05, 0.25, 0.45, 12.0),
    )
    def secar(ascenso):
        config = ConfiguracionPerfil(
            capas=capas,
            f_max_mm_h=12.0,
            deposito=ParametrosDeposito(
                k_dep=0.0, ascenso=ascenso, tau_asc_h=24.0 if ascenso else None
            ),
        )
        estado = EstadoPerfil(config, (40.0, 120.0))
        for _ in range(288):
            estado = ejecutar_paso(
                estado, EntradasPaso(config, 300.0, 0.0, 0.0, (0.05, 0.0))
            ).estado_final
        return estado.almacenamientos_mm

    sin_ascenso = secar(False)
    con_ascenso = secar(True)

    assert con_ascenso[0] > sin_ascenso[0]
    assert fsum(con_ascenso) == pytest.approx(fsum(sin_ascenso), abs=1e-8)
