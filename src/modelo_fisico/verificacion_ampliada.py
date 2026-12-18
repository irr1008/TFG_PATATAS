"""
Verificación reproducible del núcleo hidráulico ampliado (diseño v0.3).

Reproduce los escenarios 11.4 a 11.7 del diseño v0.3, con parámetros
sintéticos y cuatro resoluciones temporales, y exporta tablas CSV:

- 11.4: depósito cerrado, con referencia analítica.
- 11.5: cuatro capas con depósito y ascenso, sin forzantes ambientales.
- 11.6: demanda ambiental sintética.
- 11.7: ascenso aislado, con referencia analítica.

Los escenarios 11.1 y 11.2 de la versión 0.1 se generan con
modelo_fisico.verificacion_temporal, que no se modifica.

Uso:
    python -m modelo_fisico.verificacion_ampliada --salida resultados

La verificación es numérica y sintética. No constituye calibración ni
validación con parcelas.
"""

import argparse
import math
from math import exp, fsum
from pathlib import Path

from .ambiente import EventoAmbiental
from .configuracion import (
    Capa,
    ConfiguracionPerfil,
    OpcionesProcesos,
    ParametrosDeposito,
)
from .demanda import ParametrosDemanda
from .ejecutor import ejecutar_serie
from .estados import EstadoPerfil
from .eventos import EventoTasas
from .verificacion_temporal import escribir_csv, obtener_commit

PASOS_S = (300.0, 150.0, 75.0, 37.5)
DURACION_S = 86400.0
ESCENARIOS = ("11.4", "11.5", "11.6", "11.7")
NUMERO_MAXIMO_CAPAS = 4

PESOS_11_6 = (0.5, 0.3, 0.2, 0.0)
DEMANDA_ACUMULADA_11_6_MM = 3.736653
RADIACION_DIARIA_11_6_MJ_M2 = 22.0016
TOLERANCIA_REFERENCIA_MM = 1e-9
TOLERANCIA_DEMANDA_MM = 1e-6


def crear_perfil_dos_capas(procesos=None, ascenso=False):
    """Perfil de la sección 2 del diseño 0.2 con depósito en la capa 2."""
    return ConfiguracionPerfil(
        capas=(
            Capa(0.0, 0.2, 0.05, 0.25, 0.45, 6.0),
            Capa(0.2, 0.6, 0.05, 0.25, 0.45, 12.0),
        ),
        f_max_mm_h=12.0,
        procesos=procesos if procesos is not None else OpcionesProcesos(),
        deposito=ParametrosDeposito(
            k_dep=0.0,
            ascenso=ascenso,
            tau_asc_h=24.0 if ascenso else None,
        ),
    )


def crear_perfil_cuatro_capas():
    """Perfil de la sección 3 del diseño v0.3; la capa 4 es el depósito."""
    limites = ((0.0, 0.10), (0.10, 0.25), (0.25, 0.60), (0.60, 1.00))
    escalas = (4.0, 8.0, 12.0, 24.0)

    return ConfiguracionPerfil(
        capas=tuple(
            Capa(sup, inf, 0.05, 0.25, 0.45, tau)
            for (sup, inf), tau in zip(limites, escalas)
        ),
        f_max_mm_h=12.0,
        deposito=ParametrosDeposito(
            k_dep=0.0, ascenso=True, tau_asc_h=24.0
        ),
    )


def crear_perfil_11_4():
    return crear_perfil_dos_capas()


def crear_perfil_11_7():
    return crear_perfil_dos_capas(
        procesos=OpcionesProcesos(
            infiltracion=False,
            transferencias=False,
            drenaje_inferior=False,
        ),
        ascenso=True,
    )


def crear_eventos_11_5():
    """Riego de 6 mm/h durante las dos primeras horas; sin extracción."""
    return (
        EventoTasas(
            inicio_s=0.0,
            fin_s=7200.0,
            precipitacion_mm_h=0.0,
            riego_mm_h=6.0,
            extracciones_mm_h=(0.0, 0.0, 0.0, 0.0),
        ),
    )


def crear_ambiente_11_6():
    """
    T = 20 C constante y Rs(t) = 800 sen(pi (t - 6) / 12) W/m2 entre las
    6 h y las 18 h. Cada evento horario recibe la media de Rs en esa hora,
    obtenida integrando la función.
    """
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
                inicio_s=hora * 3600.0,
                fin_s=(hora + 1) * 3600.0,
                temperatura_c=20.0,
                radiacion_w_m2=media,
            )
        )

    return tuple(eventos)


def definiciones():
    """Devuelve, por escenario, perfil, almacenamientos iniciales y llamada."""
    dos = crear_perfil_11_4()
    asc = crear_perfil_11_7()
    cuatro = crear_perfil_cuatro_capas()
    inicial_cuatro = (20.0, 30.0, 70.0, 80.0)

    return {
        "11.4": (dos, (74.0, 124.0), {"eventos": ()}),
        "11.5": (
            cuatro,
            inicial_cuatro,
            {"eventos": crear_eventos_11_5()},
        ),
        "11.6": (
            cuatro,
            inicial_cuatro,
            {
                "eventos": (),
                "ambiente": crear_ambiente_11_6(),
                "demanda": ParametrosDemanda(pesos=PESOS_11_6),
            },
        ),
        "11.7": (asc, (20.0, 120.0), {"eventos": ()}),
    }


def ejecutar_escenarios():
    """Ejecuta los cuatro escenarios con las cuatro resoluciones."""
    ejecuciones = {}

    for escenario, (perfil, inicial, argumentos) in definiciones().items():
        for paso_s in PASOS_S:
            ejecuciones[(escenario, paso_s)] = (
                perfil,
                ejecutar_serie(
                    EstadoPerfil(perfil, inicial),
                    DURACION_S,
                    paso_s,
                    **argumentos,
                ),
            )

    return ejecuciones


def _fila_serie(tiempo_s, estado, perfil, acumulados):
    fila = {"tiempo_s": tiempo_s}

    for indice, (capa, almacenamiento) in enumerate(
        zip(perfil.capas, estado.almacenamientos_mm), start=1
    ):
        fila[f"S{indice}_mm"] = almacenamiento
        fila[f"theta{indice}"] = almacenamiento / (
            1000.0 * capa.espesor_m
        )

    fila.update(acumulados)
    return fila


def extraer_serie(resultado, perfil):
    """Serie temporal con estados y flujos acumulados, incluido t = 0."""
    filas = [
        _fila_serie(
            0.0,
            resultado.estado_inicial,
            perfil,
            {
                "RO_acumulada_mm": 0.0,
                "DP_acumulado_mm": 0.0,
                "ASC_acumulado_mm": 0.0,
                "E_dem_acumulada_mm": 0.0,
            },
        )
    ]
    salidas = []
    drenajes = []
    ascensos = []
    demandas = []

    for registro in resultado.registros:
        salidas.append(registro.resultado.salida_superficial_mm)
        drenajes.append(registro.resultado.drenaje_inferior_mm)
        ascensos.append(registro.resultado.ascenso_mm)
        demandas.append(registro.demanda_ambiental_mm)
        filas.append(
            _fila_serie(
                registro.intervalo.fin_s,
                registro.resultado.estado_final,
                perfil,
                {
                    "RO_acumulada_mm": fsum(salidas),
                    "DP_acumulado_mm": fsum(drenajes),
                    "ASC_acumulado_mm": fsum(ascensos),
                    "E_dem_acumulada_mm": fsum(demandas),
                },
            )
        )

    return filas


def tabla_resumen(ejecuciones):
    filas = []

    for (escenario, paso_s), (perfil, resultado) in ejecuciones.items():
        fila = {
            "escenario": escenario,
            "paso_s": paso_s,
            "numero_pasos": len(resultado.registros),
        }

        finales = resultado.estado_final.almacenamientos_mm
        for indice in range(1, NUMERO_MAXIMO_CAPAS + 1):
            fila[f"S{indice}_final_mm"] = (
                finales[indice - 1] if indice <= len(finales) else ""
            )

        fila.update({
            "P_mm": resultado.precipitacion_mm,
            "I_mm": resultado.riego_mm,
            "infiltracion_mm": resultado.infiltracion_mm,
            "RO_mm": resultado.salida_superficial_mm,
            "DP_mm": resultado.drenaje_inferior_mm,
            "ASC_mm": fsum(
                r.resultado.ascenso_mm for r in resultado.registros
            ),
            "E_dem_mm": resultado.demanda_ambiental_mm,
            "U_total_mm": fsum(resultado.extracciones_solicitadas_mm),
            "X_total_mm": fsum(resultado.extracciones_mm),
            "no_satisfecha_total_mm": fsum(
                resultado.demandas_no_satisfechas_mm
            ),
            "residual_global_mm": resultado.residual_global_mm,
            "tolerancia_global_mm": resultado.tolerancia_global_mm,
            "suma_residuales_mm": resultado.suma_residuales_mm,
            "suma_absoluta_residuales_mm": (
                resultado.suma_absoluta_residuales_mm
            ),
        })
        filas.append(fila)

    return filas


def referencia_11_4(tiempo_s):
    t_h = tiempo_s / 3600.0
    s1 = 50.0 + 24.0 * exp(-t_h / 6.0)

    return s1, 148.0 - 24.0 * exp(-t_h / 6.0), 198.0


def referencia_11_7(tiempo_s):
    t_h = tiempo_s / 3600.0
    delta = 0.2 * exp(-t_h / 24.0)
    equilibrio = 140.0 / 600.0
    s1 = 1000.0 * 0.2 * (equilibrio - 2.0 * delta / 3.0)
    s2 = 1000.0 * 0.4 * (equilibrio + delta / 3.0)

    return s1, s2, 140.0


def tabla_errores_analiticos(series):
    filas = []

    for escenario, referencia in (
        ("11.4", referencia_11_4),
        ("11.7", referencia_11_7),
    ):
        for paso_s in PASOS_S:
            errores_s1 = []
            errores_s2 = []
            errores_total = []

            for fila in series[(escenario, paso_s)]:
                s1, s2, total = referencia(fila["tiempo_s"])
                errores_s1.append(fila["S1_mm"] - s1)
                errores_s2.append(fila["S2_mm"] - s2)
                errores_total.append(
                    fila["S1_mm"] + fila["S2_mm"] - total
                )

            maximo = max(
                max(abs(e) for e in errores_s1),
                max(abs(e) for e in errores_s2),
            )
            ultima = series[(escenario, paso_s)][-1]

            filas.append({
                "escenario": escenario,
                "paso_s": paso_s,
                "max_error_S1_mm": max(abs(e) for e in errores_s1),
                "max_error_S2_mm": max(abs(e) for e in errores_s2),
                "error_S1_final_mm": errores_s1[-1],
                "error_S2_final_mm": errores_s2[-1],
                "max_error_total_mm": max(abs(e) for e in errores_total),
                "DP_final_mm": ultima["DP_acumulado_mm"],
                "umbral_mm": TOLERANCIA_REFERENCIA_MM,
                "cumple": maximo <= TOLERANCIA_REFERENCIA_MM,
            })

    return filas


def comparar_series(gruesa, fina, numero_capas):
    por_tiempo_gruesa = {fila["tiempo_s"]: fila for fila in gruesa}
    por_tiempo_fina = {fila["tiempo_s"]: fila for fila in fina}
    comunes = sorted(set(por_tiempo_gruesa) & set(por_tiempo_fina))

    def maximo(columna):
        return max(
            abs(
                por_tiempo_gruesa[t][columna]
                - por_tiempo_fina[t][columna]
            )
            for t in comunes
        )

    def final(columna):
        return abs(
            por_tiempo_gruesa[DURACION_S][columna]
            - por_tiempo_fina[DURACION_S][columna]
        )

    comparacion = {"numero_tiempos_comunes": len(comunes)}

    for indice in range(1, numero_capas + 1):
        comparacion[f"max_dtheta{indice}"] = maximo(f"theta{indice}")

    comparacion.update({
        "dRO_final_mm": final("RO_acumulada_mm"),
        "dDP_final_mm": final("DP_acumulado_mm"),
        "dASC_final_mm": final("ASC_acumulado_mm"),
    })

    return comparacion


def tabla_refinamiento_11_5(series):
    filas = []

    for grueso, fino in (
        (300.0, 150.0),
        (150.0, 75.0),
        (75.0, 37.5),
        (300.0, 37.5),
    ):
        filas.append({
            "paso_grueso_s": grueso,
            "paso_fino_s": fino,
            **comparar_series(
                series[("11.5", grueso)],
                series[("11.5", fino)],
                NUMERO_MAXIMO_CAPAS,
            ),
        })

    return filas


def tabla_criterios_11_5(refinamiento):
    fila = next(
        f for f in refinamiento
        if f["paso_grueso_s"] == 75.0 and f["paso_fino_s"] == 37.5
    )

    criterios = (
        (
            "Maxima diferencia de theta en tiempos comunes",
            max(fila[f"max_dtheta{i}"] for i in range(1, 5)),
            1e-4,
        ),
        ("Diferencia de RO total a las 24 h", fila["dRO_final_mm"], 0.01),
        ("Diferencia de DP total a las 24 h", fila["dDP_final_mm"], 0.01),
    )

    return [
        {
            "criterio": nombre,
            "valor": valor,
            "umbral": umbral,
            "cumple": valor <= umbral,
        }
        for nombre, valor, umbral in criterios
    ]


def referencia_demanda_11_6():
    """
    Referencia independiente del escenario 11.6.

    Radiacion diaria: integral de 800 sen(pi (t - 6) / 12) entre 6 h y
    18 h, en MJ/m2. Demanda: ley de la sección 5.2 con T = 20 C.
    """
    radiacion = 800.0 * (24.0 / math.pi) * 3600.0 * 1e-6
    e_s = 0.6108 * exp(17.27 * 20.0 / (20.0 + 237.3))
    delta = 4098.0 * e_s / (20.0 + 237.3) ** 2
    gamma = 0.665e-3 * 101.3
    demanda = 0.61 * delta / (delta + gamma) * 0.408 * radiacion

    return radiacion, demanda


def tabla_demanda_11_6(ejecuciones, series):
    radiacion_ref, demanda_ref = referencia_demanda_11_6()
    filas = []

    for paso_s in PASOS_S:
        perfil, resultado = ejecuciones[("11.6", paso_s)]
        minimos = tuple(
            1000.0 * capa.espesor_m * capa.theta_min
            for capa in perfil.capas
        )
        margen = min(
            fila[f"S{indice}_mm"] - minimos[indice - 1]
            for fila in series[("11.6", paso_s)]
            for indice in range(1, len(minimos) + 1)
        )
        radiacion = fsum(
            r.ambiente.radiacion_mj_m2 for r in resultado.registros
        )
        error = resultado.demanda_ambiental_mm - DEMANDA_ACUMULADA_11_6_MM

        filas.append({
            "paso_s": paso_s,
            "radiacion_diaria_MJ_m2": radiacion,
            "radiacion_referencia_MJ_m2": RADIACION_DIARIA_11_6_MJ_M2,
            "radiacion_calculada_MJ_m2": radiacion_ref,
            "demanda_solicitada_mm": resultado.demanda_ambiental_mm,
            "demanda_referencia_mm": DEMANDA_ACUMULADA_11_6_MM,
            "demanda_calculada_mm": demanda_ref,
            "error_demanda_mm": error,
            "umbral_demanda_mm": TOLERANCIA_DEMANDA_MM,
            "extraccion_efectiva_mm": fsum(resultado.extracciones_mm),
            "extraccion_deposito_mm": resultado.extracciones_mm[-1],
            "no_satisfecha_mm": fsum(resultado.demandas_no_satisfechas_mm),
            "margen_minimo_sobre_Smin_mm": margen,
            "residual_global_mm": resultado.residual_global_mm,
            "tolerancia_global_mm": resultado.tolerancia_global_mm,
            "cumple": (
                abs(error) <= TOLERANCIA_DEMANDA_MM
                and margen >= -1e-9
                and abs(resultado.residual_global_mm)
                <= resultado.tolerancia_global_mm
            ),
        })

    return filas


def generar_tablas(carpeta, commit=None):
    """Genera las tablas y devuelve las rutas escritas."""
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)

    ejecuciones = ejecutar_escenarios()
    series = {
        clave: extraer_serie(resultado, perfil)
        for clave, (perfil, resultado) in ejecuciones.items()
    }

    refinamiento = tabla_refinamiento_11_5(series)
    tablas = {
        "resumen_balances_ampliado.csv": tabla_resumen(ejecuciones),
        "errores_analiticos_11_4_11_7.csv": tabla_errores_analiticos(
            series
        ),
        "refinamiento_11_5.csv": refinamiento,
        "criterios_11_5.csv": tabla_criterios_11_5(refinamiento),
        "demanda_11_6.csv": tabla_demanda_11_6(ejecuciones, series),
    }

    rutas = []

    for nombre, filas in tablas.items():
        ruta = carpeta / nombre
        escribir_csv(ruta, filas)
        rutas.append(ruta)

    for (escenario, paso_s), filas in series.items():
        ruta = carpeta / (
            f"serie_{escenario.replace('.', '_')}_paso_{paso_s:g}s.csv"
        )
        escribir_csv(ruta, filas)
        rutas.append(ruta)

    ruta_commit = carpeta / "commit.txt"
    ruta_commit.write_text(
        (commit if commit is not None else obtener_commit()) + "\n",
        encoding="utf-8",
    )
    rutas.append(ruta_commit)

    return rutas


def main(argumentos=None):
    parser = argparse.ArgumentParser(
        description="Genera las tablas de verificacion del nucleo ampliado."
    )
    parser.add_argument(
        "--salida",
        default="resultados_verificacion_ampliada",
        help="Carpeta de salida.",
    )
    argumentos = parser.parse_args(argumentos)

    rutas = generar_tablas(argumentos.salida)
    print(f"Archivos generados: {len(rutas)}")
    print(f"Carpeta: {Path(argumentos.salida).resolve()}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
