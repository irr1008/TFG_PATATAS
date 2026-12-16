"""
Flujo ascendente desde la capa depósito (diseño v0.3, sección 4.3).

Almacenamientos y flujos acumulados del intervalo: mm.
Duración y escala temporal: h.

Ley de relajación de la diferencia de humedad entre el depósito y la
capa situada encima. No representa el ascenso capilar real.

No aplica drenaje, infiltración ni extracción.
"""

from dataclasses import dataclass
from math import expm1, fsum, isfinite
from numbers import Real

from .conversiones import (
    almacenamiento_a_humedad,
    humedad_a_almacenamiento,
)
from .estados import (
    EstadoPerfil,
    TOLERANCIA_ESTADO_MM,
    comprobar_almacenamientos,
)


def _exigir_finito(nombre: str, valor: object) -> None:
    if isinstance(valor, bool) or not isinstance(valor, Real):
        raise ValueError(f"{nombre} debe ser un número real finito.")
    if not isfinite(valor):
        raise ValueError(f"{nombre} debe ser finito.")


def agua_de_igualacion_mm(
    theta_deposito: float,
    espesor_deposito_m: float,
    theta_superior: float,
    espesor_superior_m: float,
) -> float:
    """
    Agua que igualaría las humedades de dos capas, en mm.

    F_eq = (theta_dep - theta_sup) /
           (1/(1000 L_dep) + 1/(1000 L_sup)).

    Devuelve cero si el depósito no está más húmedo que la capa superior.
    """
    for nombre, valor in (
        ("theta_deposito", theta_deposito),
        ("espesor_deposito_m", espesor_deposito_m),
        ("theta_superior", theta_superior),
        ("espesor_superior_m", espesor_superior_m),
    ):
        _exigir_finito(nombre, valor)

    if espesor_deposito_m <= 0 or espesor_superior_m <= 0:
        raise ValueError("Los espesores deben ser positivos.")

    diferencia = theta_deposito - theta_superior
    if diferencia <= 0:
        return 0.0

    inverso = 1.0 / (1000.0 * espesor_deposito_m) + 1.0 / (
        1000.0 * espesor_superior_m
    )
    return diferencia / inverso


def ascenso_potencial_mm(
    agua_igualacion_mm: float,
    dt_h: float,
    tau_asc_h: float,
) -> float:
    """
    Fracción del agua de igualación que asciende en el intervalo.

    F_pot = F_eq * [1 - exp(-dt_h / tau_asc_h)].

    No aplica los límites de disponibilidad ni de capacidad receptora.
    """
    for nombre, valor in (
        ("agua_igualacion_mm", agua_igualacion_mm),
        ("dt_h", dt_h),
        ("tau_asc_h", tau_asc_h),
    ):
        _exigir_finito(nombre, valor)

    if agua_igualacion_mm < 0:
        raise ValueError("agua_igualacion_mm no puede ser negativa.")
    if dt_h <= 0:
        raise ValueError("dt_h debe ser positiva.")
    if tau_asc_h <= 0:
        raise ValueError("tau_asc_h debe ser positiva.")

    return agua_igualacion_mm * -expm1(-dt_h / tau_asc_h)


@dataclass(frozen=True)
class ResultadoAscenso:
    """Resultado de la fase de ascenso, con el flujo en mm."""

    estado_final: EstadoPerfil
    ascenso_mm: float
    residual_masa_mm: float
    tolerancia_masa_mm: float


def aplicar_ascenso(
    estado: EstadoPerfil,
    dt_h: float,
) -> ResultadoAscenso:
    """
    Transfiere agua del depósito a la capa N-1 si está más húmedo.

    F_asc = min(F_pot, S_N - S_min,N, S_sat,N-1 - S_N-1).

    Se resta de una capa y se suma a la otra con el mismo valor, de modo
    que el almacenamiento total no cambia. Sin depósito o con el ascenso
    desactivado el estado no cambia y el flujo es cero.

    No modifica el estado recibido. No corrige estados para forzar
    límites o balances.
    """
    if not isinstance(estado, EstadoPerfil):
        raise ValueError("estado debe ser EstadoPerfil.")

    if isinstance(dt_h, bool) or not isinstance(dt_h, Real):
        raise ValueError("dt_h debe ser un número real finito.")
    if not isfinite(dt_h) or dt_h <= 0:
        raise ValueError("dt_h debe ser positiva y finita.")

    configuracion = estado.configuracion
    iniciales = estado.almacenamientos_mm
    comprobar_almacenamientos(configuracion, iniciales)

    trabajo = list(iniciales)
    ascenso = 0.0
    deposito = configuracion.deposito

    if deposito is not None and deposito.ascenso:
        indice_dep = configuracion.numero_capas - 1
        indice_sup = indice_dep - 1
        capa_dep = configuracion.capas[indice_dep]
        capa_sup = configuracion.capas[indice_sup]

        if deposito.tau_asc_h is None:
            raise ValueError("Falta tau_asc_h para el ascenso.")

        theta_dep = almacenamiento_a_humedad(
            trabajo[indice_dep], capa_dep.espesor_m
        )
        theta_sup = almacenamiento_a_humedad(
            trabajo[indice_sup], capa_sup.espesor_m
        )

        igualacion = agua_de_igualacion_mm(
            theta_dep,
            capa_dep.espesor_m,
            theta_sup,
            capa_sup.espesor_m,
        )
        potencial = ascenso_potencial_mm(
            igualacion, dt_h, deposito.tau_asc_h
        )
        disponible = max(
            0.0,
            trabajo[indice_dep]
            - humedad_a_almacenamiento(
                capa_dep.theta_min, capa_dep.espesor_m
            ),
        )
        capacidad = max(
            0.0,
            humedad_a_almacenamiento(
                capa_sup.theta_sat, capa_sup.espesor_m
            )
            - trabajo[indice_sup],
        )

        ascenso = min(potencial, disponible, capacidad)
        trabajo[indice_dep] -= ascenso
        trabajo[indice_sup] += ascenso

    finales = tuple(trabajo)

    comprobar_almacenamientos(
        configuracion,
        finales,
        tolerancia_mm=TOLERANCIA_ESTADO_MM,
    )

    total_inicial = fsum(iniciales)
    total_final = fsum(finales)
    residual = fsum((total_final, -total_inicial))
    escala = max(1.0, total_inicial, total_final, ascenso)
    tolerancia = 1e-9 + 1e-12 * escala

    if not isfinite(residual) or abs(residual) > tolerancia:
        raise ValueError(
            "Balance de ascenso fuera de tolerancia: "
            f"residual={residual} mm; tolerancia={tolerancia} mm."
        )

    return ResultadoAscenso(
        estado_final=EstadoPerfil(
            configuracion=configuracion,
            almacenamientos_mm=finales,
        ),
        ascenso_mm=ascenso,
        residual_masa_mm=residual,
        tolerancia_masa_mm=tolerancia,
    )
