# Plan de trabajo del TFG
## Título
Sistema Inteligente de Recomendación de Riego para el Cultivo de Patata.

## Objetivo general
Diseñar e implementar un prototipo de sistema inteligente capaz de analizar
datos del cultivo, estimar su estado hídrico y recomendar acciones de riego.

## Fases previstas
### Fase 1: preparación y datos
- Documentar el problema.
- Analizar los datos de Sentinel-2.
- Identificar las variables disponibles y ausentes.
- Preparar los datos para el simulador.

### Fase 2: modelo físico

### Fase 3: simulador

### Fase 4: Machine Learning

### Fase 5: aprendizaje por refuerzo

### Fase 6: interfaz

## Estado actual
Fase 1 (preparación y datos), trabajada en el sprint 2:
- Alcance y arquitectura documentados en `docs/alcance-y-arquitectura.md`.
- Estructura de los CSV de Sentinel-2 analizada en `docs/analisis-estructura-csv.md`.
- Evolución temporal de NDVI, NDRE, NDMI y EVI representada en `docs/evolucion-temporal-indices.md`.
- Datos Sentinel-2 preparados para el simulador, descritos en `docs/preparacion-datos-simulador.md`:
  - Periodo provisional del 01/04/2026 al 01/11/2026, con imágenes hasta el 22/10/2026.
  - Teselas de una misma fecha combinadas cuando la parcela cae en más de una.
  - Imágenes descartadas solo si más del 30 % de la parcela es nube o sombra.
  - Resumen semanal sin interpolación, con las semanas posteriores a la última imagen marcadas como aún no disponibles.
- Notebooks 01, 02 y 03 y `requirements.txt` publicados, sin salidas en los notebooks 02 y 03.
- Las coordenadas, el municipio y la variedad de las parcelas no están en el repositorio: el notebook 02 los lee de un archivo privado, `datos_parcelas_privados.py`, y el repositorio incluye la plantilla `notebooks/datos_parcelas_privados_ejemplo.py` con valores ficticios.

Trabajo de análisis y transición realizado en el sprint 3:
- Motor de referencia analizado en `docs/analisis-motor-referencia.md`;
  se conserva como antecedente y no como especificación activa.
- Variables y unidades documentadas en `docs/variables-balance-hidrico.md`;
  su reutilización se revisará según el nuevo modelo.
- Histórico de sondas analizado en `docs/analisis-historico-sondas.md`.
- Fuentes meteorológicas comparadas en `docs/fuentes-meteorologicas.md`;
  la descarga y preparación siguen pendientes.
- Reunión del 06/11 y cambio de enfoque registrados en
  `docs/registro-reunion-06-11-2026.md`.
- Nuevo modelo descrito en `docs/especificación-modelo-físico.md`
  y `docs/diseño-nucleo-hidraulico.md`; sin implementación al cierre del
  sprint 3, implementado y verificado en el sprint 4.

Pendiente de la fase 1:
- Repetir la extracción para incorporar las imágenes posteriores al 22/10/2026 hasta el fin del periodo.
- Confirmar la campaña y las fechas agronómicas de las parcelas.
- Completar la auditoría y preparación de los datos reales en #16:
  el histórico de sondas ya fue analizado, pero siguen pendientes metadatos,
  discrepancias y confirmación de riegos aplicados.

La fase 2 (modelo físico) cuenta con un núcleo hidráulico v0.1, implementado
y verificado con datos sintéticos en el sprint 4, ampliado a v0.3 en el
sprint 5. No está calibrado ni validado con parcelas.

El sprint 3 se cerró anticipadamente el 08/11/2026 tras el cambio de enfoque
de la reunión del 06/11.

El sprint 4, planificado del 09/11/2026 al 27/11/2026, se cierra el
27/11/2026 con el núcleo actual, según lo acordado en la reunión de ese día.
Incluyó las issues #17 a #22, asociadas al milestone M3. Su planificación,
seguimiento y revisión figuran en `docs/sprint-04.md`.

Resultado del sprint 4:
- Núcleo hidráulico por capas, independiente de Agrobioma v14:
  configuración, estados, paso hidráulico completo y ejecutor temporal.
- Balance global independiente y verificación de los escenarios 11.1 y 11.2
  con cuatro resoluciones temporales.
- Suite de 443 pruebas superadas.
- Informe en `docs/verificacion-nucleo-hidraulico.md` y demostración en
  `notebooks/05_demostracion_nucleo_hidraulico.ipynb`.
- La verificación es sintética: no constituye calibración ni validación
  con parcelas.

Las propuestas acordadas en la reunión del 27/11/2026 (aumentar el número de
capas, añadir una capa final a modo de depósito e incorporar temperatura y
radiación) se realizaron en el sprint 5, del 30/11/2026 al 22/12/2026, tras
la reunión del 21/12/2026. Incluyó las issues #23 a #28, asociadas al
milestone M4; su planificación, seguimiento y revisión figuran en
`docs/sprint-05.md`.

Resultado del sprint 5:
- Perfil de cuatro capas con capa final a modo de depósito, salida
  regulada por k_dep (nula de forma provisional) y ascenso simplificado.
- Demanda de extracción calculada con temperatura y radiación sintéticas,
  mediante una ley simplificada del proyecto, no calibrada.
- Suite de 559 pruebas superadas con Python 3.11, 3.12 y 3.13.
- Dieciséis ejecuciones con balance global cerrado y escenarios 11.4 a 11.7
  verificados; informe en `docs/verificacion-nucleo-hidraulico.md` y
  demostración en `notebooks/06_demostracion_nucleo_ampliado.ipynb`.
- La verificación es sintética: no constituye calibración ni validación
  con parcelas.

La ley de ascenso y la escala tau_asc quedan como hipótesis sin validar. El
siguiente sprint no está definido; se planificará según las directrices
que se acuerden.

La auditoría de datos reales continúa en #16. La meteorología de #11 y la
ampliación Sentinel-2 de #12 permanecen en el backlog.

Las fases de aprendizaje automático, aprendizaje por refuerzo e interfaz
se mantienen como líneas futuras, no como trabajo iniciado ni como alcance
comprometido del próximo sprint.


## Riesgos y limitaciones iniciales
- Sentinel-2 no mide directamente la humedad del suelo.
- La frecuencia temporal de las observaciones no es diaria.
- Podrán ser necesarios datos meteorológicos externos o sintéticos.
- Los parámetros físicos del suelo pueden no estar disponibles.
- La complejidad final del modelo deberá ajustarse al tiempo y a los datos.
