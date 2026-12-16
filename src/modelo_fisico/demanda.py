"""
Demanda de extracción dependiente de temperatura y radiación.

Diseño v0.3, secciones 5 y 6.

Temperatura: °C. Radiación acumulada del intervalo: MJ/m².
Presión: kPa. Pendiente de la curva de presión de vapor: kPa/°C.
Demandas: mm por intervalo.

Es un cierre simplificado de tipo Makkink, propio de este proyecto.
No es una ETo calibrada ni validada con observaciones, no incluye viento
ni humedad y no separa evaporación y transpiración.
"""

from dataclasses import dataclass
from math import exp, fsum, isfinite
from numbers import Real

from .ambiente import EntradasAmbientales
from .configuracion import ConfiguracionPerfil

COEFICIENTE_PSICROMETRICO_POR_KPA = 0.665e-3
FACTOR_LAMBDA_MJ_POR_MM = 0.408
PRESION_REFERENCIA_KPA = 101.3
COEFICIENTE_C_REFERENCIA = 0.61
TOLERANCIA_SUMA_PESOS = 1e-9


def _exigir_finito(nombre: str, valor: object) -> None:
    if isinstance(valor, bool) or not isinstance(valor, Real):
        raise ValueError(f"{nombre} debe ser un número real finito.")
    if not isfinite(valor):
        raise ValueError(f"{nombre} debe ser finito.")


def presion_vapor_saturacion_kpa(temperatura_c: float) -> float:
    """e_s(T) = 0,6108 * exp(17,27 T / (T + 237,3)), en kPa."""
    _exigir_finito("temperatura_c", temperatura_c)
    if temperatura_c <= -237.3:
        raise ValueError("temperatura_c debe ser mayor que -237,3 °C.")
    return 0.6108 * exp(17.27 * temperatura_c / (temperatura_c + 237.3))


def pendiente_presion_vapor_kpa_c(temperatura_c: float) -> float:
    """Delta = 4098 e_s(T) / (T + 237,3)^2, en kPa/°C."""
    e_s = presion_vapor_saturacion_kpa(temperatura_c)
    return 4098.0 * e_s / (temperatura_c + 237.3) ** 2


def constante_psicrometrica_kpa_c(presion_kpa: float) -> float:
    """gamma = 0,665e-3 * P, en kPa/°C."""
    _exigir_finito("presion_kpa", presion_kpa)
    if presion_kpa <= 0:
        raise ValueError("presion_kpa debe ser positiva.")
    return COEFICIENTE_PSICROMETRICO_POR_KPA * presion_kpa


def demanda_ambiental_mm(
    temperatura_c: float,
    radiacion_mj_m2: float,
    c: float = COEFICIENTE_C_REFERENCIA,
    presion_kpa: float = PRESION_REFERENCIA_KPA,
) -> float:
    """
    E_dem = max(0, c * Delta / (Delta + gamma) * 0,408 * Rs_int), en mm.

    radiacion_mj_m2 es el acumulado del intervalo, no una tasa.
    """
    _exigir_finito("radiacion_mj_m2", radiacion_mj_m2)
    if radiacion_mj_m2 < 0:
        raise ValueError("radiacion_mj_m2 no puede ser negativa.")

    _exigir_finito("c", c)
    if c <= 0:
        raise ValueError("c debe ser positivo.")

    delta = pendiente_presion_vapor_kpa_c(temperatura_c)
    gamma = constante_psicrometrica_kpa_c(presion_kpa)

    demanda = (
        c
        * delta
        / (delta + gamma)
        * FACTOR_LAMBDA_MJ_POR_MM
        * radiacion_mj_m2
    )

    if not isfinite(demanda):
        raise ValueError("La demanda calculada no es finita.")

    return max(0.0, demanda)


@dataclass(frozen=True)
class ParametrosDemanda:
    """
    Parámetros sintéticos de la demanda ambiental.

    pesos: reparto fijo entre capas, no negativo, con suma 1.
    c: coeficiente de tipo Makkink, positivo (0,61 en el caso base).
    presion_kpa: presión atmosférica, positiva (101,3 kPa en el caso base).
    """

    pesos: tuple[float, ...]
    c: float = COEFICIENTE_C_REFERENCIA
    presion_kpa: float = PRESION_REFERENCIA_KPA

    def __post_init__(self) -> None:
        if not isinstance(self.pesos, tuple) or not self.pesos:
            raise ValueError("pesos debe ser una tupla no vacía.")

        for indice, peso in enumerate(self.pesos, start=1):
            _exigir_finito(f"peso de la capa {indice}", peso)
            if peso < 0:
                raise ValueError(
                    f"El peso de la capa {indice} no puede ser negativo."
                )

        if abs(fsum(self.pesos) - 1.0) > TOLERANCIA_SUMA_PESOS:
            raise ValueError("La suma de los pesos debe ser 1.")

        _exigir_finito("c", self.c)
        if self.c <= 0:
            raise ValueError("c debe ser positivo.")

        _exigir_finito("presion_kpa", self.presion_kpa)
        if self.presion_kpa <= 0:
            raise ValueError("presion_kpa debe ser positiva.")

    def comprobar_perfil(self, configuracion: ConfiguracionPerfil) -> None:
        """Comprueba la compatibilidad con un perfil; no corrige pesos."""
        if not isinstance(configuracion, ConfiguracionPerfil):
            raise ValueError("configuracion debe ser ConfiguracionPerfil.")

        if len(self.pesos) != configuracion.numero_capas:
            raise ValueError("Debe existir un peso por capa.")

        if configuracion.deposito is not None and self.pesos[-1] > 0:
            raise ValueError(
                "El depósito no admite extracción: el peso de la "
                "última capa debe ser cero."
            )


@dataclass(frozen=True)
class ResultadoDemanda:
    """Demanda solicitada del intervalo, total y por capa, en mm."""

    radiacion_mj_m2: float
    demanda_mm: float
    solicitadas_mm: tuple[float, ...]


def calcular_demanda(
    ambiente: EntradasAmbientales,
    parametros: ParametrosDemanda,
    configuracion: ConfiguracionPerfil,
) -> ResultadoDemanda:
    """
    Calcula E_dem y la reparte con U_j = w_j * E_dem.

    No limita la demanda por el agua disponible: de ello se encarga la
    fase de extracción, que registra la demanda no satisfecha.
    """
    if not isinstance(ambiente, EntradasAmbientales):
        raise ValueError("ambiente debe ser EntradasAmbientales.")

    if not isinstance(parametros, ParametrosDemanda):
        raise ValueError("parametros debe ser ParametrosDemanda.")

    parametros.comprobar_perfil(configuracion)

    radiacion = ambiente.radiacion_mj_m2
    demanda = demanda_ambiental_mm(
        ambiente.temperatura_c,
        radiacion,
        parametros.c,
        parametros.presion_kpa,
    )

    return ResultadoDemanda(
        radiacion_mj_m2=radiacion,
        demanda_mm=demanda,
        solicitadas_mm=tuple(peso * demanda for peso in parametros.pesos),
    )
