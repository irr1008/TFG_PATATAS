"""
Entradas ambientales sintéticas del núcleo hidráulico.

Temperatura del aire: °C, media del intervalo.
Radiación solar incidente: W/m², media del intervalo.
Radiación acumulada del intervalo: MJ/m².
Tiempos: s desde el inicio de la ejecución.

No se sustituyen datos ausentes por cero ni se descargan datos reales.
Una fuente que entregue MJ/m² acumulados debe convertirse antes a W/m²
medios: Rs = 1e6 * Rs_int / dt. Así el acumulado no se multiplica dos veces.
"""

from dataclasses import dataclass
from math import isfinite
from numbers import Real

from .tiempos import IntervaloTemporal

# La fórmula de presión de vapor tiene una singularidad en T = -237,3 °C.
TEMPERATURA_MINIMA_EXCLUSIVA_C = -237.3


def _exigir_finito(nombre: str, valor: object) -> None:
    if isinstance(valor, bool) or not isinstance(valor, Real):
        raise ValueError(f"{nombre} debe ser un número real finito.")
    if not isfinite(valor):
        raise ValueError(f"{nombre} debe ser finito.")


def _validar_temperatura_y_radiacion(
    temperatura_c: object,
    radiacion_w_m2: object,
) -> None:
    _exigir_finito("temperatura_c", temperatura_c)
    if temperatura_c <= TEMPERATURA_MINIMA_EXCLUSIVA_C:
        raise ValueError(
            "temperatura_c debe ser mayor que "
            f"{TEMPERATURA_MINIMA_EXCLUSIVA_C} °C."
        )

    _exigir_finito("radiacion_w_m2", radiacion_w_m2)
    if radiacion_w_m2 < 0:
        raise ValueError("radiacion_w_m2 no puede ser negativa.")


@dataclass(frozen=True)
class EntradasAmbientales:
    """
    Temperatura y radiación medias de un intervalo de duración dt_s.

    Todos los campos son obligatorios: un dato ausente se rechaza.
    """

    temperatura_c: float
    radiacion_w_m2: float
    dt_s: float

    def __post_init__(self) -> None:
        _validar_temperatura_y_radiacion(
            self.temperatura_c, self.radiacion_w_m2
        )

        _exigir_finito("dt_s", self.dt_s)
        if self.dt_s <= 0:
            raise ValueError("dt_s debe ser positivo.")

        if self.dt_s / 3600.0 == 0:
            raise ValueError(
                "dt_s es demasiado pequeño para representarlo en horas."
            )

    @property
    def radiacion_mj_m2(self) -> float:
        """Radiación acumulada en el intervalo: Rs * dt * 1e-6."""
        return self.radiacion_w_m2 * self.dt_s * 1e-6


@dataclass(frozen=True)
class EventoAmbiental:
    """
    Temperatura y radiación medias constantes durante [inicio_s, fin_s).
    """

    inicio_s: float
    fin_s: float
    temperatura_c: float
    radiacion_w_m2: float

    def __post_init__(self) -> None:
        IntervaloTemporal(self.inicio_s, self.fin_s)
        _validar_temperatura_y_radiacion(
            self.temperatura_c, self.radiacion_w_m2
        )


def validar_programacion_ambiental(
    eventos: tuple[EventoAmbiental, ...],
) -> None:
    """
    Comprueba tipos y ausencia de solapes entre eventos ambientales.

    Los valores son medias del intervalo: dos valores simultáneos serían
    ambiguos y no se suman ni se promedian.
    """
    if not isinstance(eventos, tuple) or not eventos:
        raise ValueError("ambiente debe ser una tupla no vacía.")

    for evento in eventos:
        if not isinstance(evento, EventoAmbiental):
            raise ValueError("Cada evento debe ser EventoAmbiental.")

    ordenados = sorted(eventos, key=lambda e: (e.inicio_s, e.fin_s))
    for anterior, siguiente in zip(ordenados, ordenados[1:]):
        if siguiente.inicio_s < anterior.fin_s:
            raise ValueError(
                "Los eventos ambientales no pueden solaparse."
            )


def integrar_ambiente(
    intervalo: IntervaloTemporal,
    eventos: tuple[EventoAmbiental, ...],
) -> EntradasAmbientales:
    """
    Devuelve las entradas ambientales del intervalo.

    El intervalo debe estar contenido en un único evento: el ejecutor
    divide su malla en las fronteras de los eventos. Si ningún evento lo
    cubre, el dato falta y se rechaza; no se sustituye por cero.
    """
    if not isinstance(intervalo, IntervaloTemporal):
        raise ValueError("intervalo debe ser IntervaloTemporal.")

    validar_programacion_ambiental(eventos)

    for evento in eventos:
        if (
            evento.inicio_s <= intervalo.inicio_s
            and intervalo.fin_s <= evento.fin_s
        ):
            return EntradasAmbientales(
                temperatura_c=evento.temperatura_c,
                radiacion_w_m2=evento.radiacion_w_m2,
                dt_s=intervalo.dt_s,
            )

    raise ValueError(
        "Falta el dato ambiental en el intervalo "
        f"[{intervalo.inicio_s}, {intervalo.fin_s}) s; "
        "no se sustituye por cero."
    )
