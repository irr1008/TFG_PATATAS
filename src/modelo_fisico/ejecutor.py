"""
Ejecución temporal del núcleo hidráulico.

Tiempos: segundos.
Almacenamientos y flujos acumulados: mm.

El residual global se calcula con los estados extremos y los
flujos acumulados, no a partir de los residuales por paso.

La demanda de extracción puede ser prescrita (eventos de tasas, como
en la versión 0.1) o calculada a partir de temperatura y radiación
sintéticas (diseño v0.3, sección 5). Las dos opciones no se combinan.
"""

from dataclasses import dataclass
from math import fsum, isfinite

from .ambiente import (
    EntradasAmbientales,
    EventoAmbiental,
    integrar_ambiente,
    validar_programacion_ambiental,
)
from .demanda import ParametrosDemanda, calcular_demanda
from .entradas import EntradasPaso
from .estados import EstadoPerfil
from .eventos import EventoTasas, integrar_eventos
from .paso import ResultadoPaso, ejecutar_paso
from .tiempos import IntervaloTemporal, construir_intervalos


@dataclass(frozen=True)
class RegistroPaso:
    """
    Registro de un paso. Con demanda ambiental, ambiente y
    demanda_ambiental_mm contienen la entrada y la demanda total E_dem
    del intervalo; sin ella valen None y 0.
    """

    intervalo: IntervaloTemporal
    estado_inicial: EstadoPerfil
    entradas: EntradasPaso
    resultado: ResultadoPaso
    ambiente: EntradasAmbientales | None = None
    demanda_ambiental_mm: float = 0.0


@dataclass(frozen=True)
class ResultadoEjecucion:
    estado_inicial: EstadoPerfil
    estado_final: EstadoPerfil
    registros: tuple[RegistroPaso, ...]
    precipitacion_mm: float
    riego_mm: float
    infiltracion_mm: float
    salida_superficial_mm: float
    drenaje_inferior_mm: float
    transferencias_mm: tuple[float, ...]
    extracciones_solicitadas_mm: tuple[float, ...]
    extracciones_mm: tuple[float, ...]
    demandas_no_satisfechas_mm: tuple[float, ...]
    residual_global_mm: float
    tolerancia_global_mm: float
    suma_residuales_mm: float
    suma_absoluta_residuales_mm: float
    demanda_ambiental_mm: float = 0.0


def ejecutar_serie(
    estado_inicial: EstadoPerfil,
    duracion_s: float,
    paso_nominal_s: float,
    *,
    eventos: tuple[EventoTasas, ...],
    ambiente: tuple[EventoAmbiental, ...] | None = None,
    demanda: ParametrosDemanda | None = None,
) -> ResultadoEjecucion:
    """
    Ejecuta una programación sintética desde cero hasta duracion_s.

    Las fronteras de los eventos dividen la malla nominal.
    Los eventos pueden prolongarse más allá de duracion_s:
    únicamente se integra su solape con la ejecución.

    ambiente y demanda se proporcionan juntos o ninguno. Con ellos, la
    extracción solicitada de cada intervalo es U_j = w_j * E_dem y las
    extracciones prescritas de eventos deben ser cero. Los eventos
    ambientales deben cubrir toda la ejecución: un dato ausente se
    rechaza y no se sustituye por cero.

    Toda la programación se valida antes del primer paso.
    No se corrigen estados ni flujos para cerrar el balance.
    """
    if not isinstance(estado_inicial, EstadoPerfil):
        raise ValueError("estado_inicial debe ser EstadoPerfil.")

    if not isinstance(eventos, tuple):
        raise ValueError("eventos debe ser una tupla.")

    if (ambiente is None) != (demanda is None):
        raise ValueError(
            "ambiente y demanda deben proporcionarse juntos."
        )

    configuracion = estado_inicial.configuracion
    numero_capas = configuracion.numero_capas
    demanda_activa = demanda is not None

    for evento in eventos:
        if not isinstance(evento, EventoTasas):
            raise ValueError("Cada evento debe ser EventoTasas.")

        if len(evento.extracciones_mm_h) != numero_capas:
            raise ValueError(
                "Debe existir una tasa de extracción por capa."
            )

        if demanda_activa and any(
            tasa > 0 for tasa in evento.extracciones_mm_h
        ):
            raise ValueError(
                "Con demanda ambiental no se admiten extracciones "
                "prescritas: las dos opciones no se combinan."
            )

    if demanda_activa:
        if not isinstance(demanda, ParametrosDemanda):
            raise ValueError("demanda debe ser ParametrosDemanda.")

        validar_programacion_ambiental(ambiente)
        demanda.comprobar_perfil(configuracion)

    # Valida duración y paso antes de filtrar las fronteras.
    IntervaloTemporal(0.0, duracion_s)

    fronteras_eventos = tuple(
        instante
        for evento in eventos
        for instante in (evento.inicio_s, evento.fin_s)
        if 0.0 < instante < duracion_s
    )
    fronteras_ambiente = (
        tuple(
            instante
            for evento in ambiente
            for instante in (evento.inicio_s, evento.fin_s)
            if 0.0 < instante < duracion_s
        )
        if demanda_activa
        else ()
    )

    intervalos = construir_intervalos(
        duracion_s,
        paso_nominal_s,
        cambios_s=fronteras_eventos + fronteras_ambiente,
    )

    # Se preparan todas las entradas antes del primer paso, de modo que
    # un dato ambiental ausente se detecte sin ejecutar nada.
    preparados = []
    for intervalo in intervalos:
        entradas = integrar_eventos(configuracion, intervalo, eventos)
        entradas_ambiente = None
        demanda_total = 0.0

        if demanda_activa:
            entradas_ambiente = integrar_ambiente(intervalo, ambiente)
            calculo = calcular_demanda(
                entradas_ambiente, demanda, configuracion
            )
            demanda_total = calculo.demanda_mm
            entradas = EntradasPaso(
                configuracion=configuracion,
                dt_s=entradas.dt_s,
                precipitacion_mm=entradas.precipitacion_mm,
                riego_mm=entradas.riego_mm,
                extracciones_solicitadas_mm=calculo.solicitadas_mm,
            )

        preparados.append((intervalo, entradas, entradas_ambiente, demanda_total))

    registros_lista = []
    estado = estado_inicial

    for intervalo, entradas, entradas_ambiente, demanda_total in preparados:
        resultado = ejecutar_paso(estado, entradas)

        registros_lista.append(
            RegistroPaso(
                intervalo=intervalo,
                estado_inicial=estado,
                entradas=entradas,
                resultado=resultado,
                ambiente=entradas_ambiente,
                demanda_ambiental_mm=demanda_total,
            )
        )
        estado = resultado.estado_final

    registros = tuple(registros_lista)

    precipitacion = fsum(
        registro.entradas.precipitacion_mm
        for registro in registros
    )
    riego = fsum(
        registro.entradas.riego_mm
        for registro in registros
    )
    infiltracion = fsum(
        registro.resultado.infiltracion_mm
        for registro in registros
    )
    salida = fsum(
        registro.resultado.salida_superficial_mm
        for registro in registros
    )
    drenaje = fsum(
        registro.resultado.drenaje_inferior_mm
        for registro in registros
    )

    transferencias = tuple(
        fsum(
            registro.resultado.transferencias_mm[j]
            for registro in registros
        )
        for j in range(numero_capas - 1)
    )
    solicitadas = tuple(
        fsum(
            registro.entradas.extracciones_solicitadas_mm[j]
            for registro in registros
        )
        for j in range(numero_capas)
    )
    extracciones = tuple(
        fsum(
            registro.resultado.extracciones_mm[j]
            for registro in registros
        )
        for j in range(numero_capas)
    )
    no_satisfechas = tuple(
        fsum(
            registro.resultado.demandas_no_satisfechas_mm[j]
            for registro in registros
        )
        for j in range(numero_capas)
    )
    demanda_ambiental = fsum(
        registro.demanda_ambiental_mm for registro in registros
    )

    total_inicial = fsum(estado_inicial.almacenamientos_mm)
    total_final = fsum(estado.almacenamientos_mm)
    extraido = fsum(extracciones)

    balance_flujos = fsum(
        (precipitacion, riego, -salida, -drenaje, -extraido)
    )
    residual_global = (
        total_final - total_inicial
    ) - balance_flujos

    escala = max(
        1.0,
        total_inicial,
        total_final,
        fsum((precipitacion, riego, salida, drenaje, extraido)),
    )
    tolerancia = len(registros) * 1e-9 + 1e-12 * escala

    suma_residuales = fsum(
        registro.resultado.residual_masa_mm
        for registro in registros
    )
    suma_absoluta = fsum(
        abs(registro.resultado.residual_masa_mm)
        for registro in registros
    )

    if (
        not isfinite(escala)
        or not isfinite(residual_global)
        or not isfinite(suma_residuales)
        or not isfinite(suma_absoluta)
        or abs(residual_global) > tolerancia
    ):
        raise ValueError(
            "Balance global fuera de tolerancia: "
            f"residual={residual_global} mm; "
            f"tolerancia={tolerancia} mm."
        )

    return ResultadoEjecucion(
        estado_inicial=estado_inicial,
        estado_final=estado,
        registros=registros,
        precipitacion_mm=precipitacion,
        riego_mm=riego,
        infiltracion_mm=infiltracion,
        salida_superficial_mm=salida,
        drenaje_inferior_mm=drenaje,
        transferencias_mm=transferencias,
        extracciones_solicitadas_mm=solicitadas,
        extracciones_mm=extracciones,
        demandas_no_satisfechas_mm=no_satisfechas,
        residual_global_mm=residual_global,
        tolerancia_global_mm=tolerancia,
        suma_residuales_mm=suma_residuales,
        suma_absoluta_residuales_mm=suma_absoluta,
        demanda_ambiental_mm=demanda_ambiental,
    )
