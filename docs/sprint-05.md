# Seguimiento del sprint 5

## Información del sprint

- Sprint: 5 - Núcleo hidráulico ampliado.
- Objetivo: ampliar el núcleo hidráulico con más capas, una capa final a
  modo de depósito y demanda de extracción dependiente de temperatura y
  radiación, y verificar el incremento con datos sintéticos.
- Fecha de inicio planificada: 30/11/2026.
- Fecha objetivo: 21/12/2026, reunión con los tutores.
- Iteración en GitHub Projects: Sprint 5, del 30/11/2026 al 21/12/2026 (22 días).
- Responsable: irr1008.
- Milestone asociado: M4 - Ampliar el núcleo hidráulico con capa depósito y
  forzantes ambientales.
- Estado: planificado.

## Contexto

El sprint 4 se cerró el 27/11/2026 con el núcleo v0.1. En esa reunión se
acordó planificar este sprint (`docs/registro-reunion-27-11-2026.md`). El
sprint 5 parte de un núcleo verificado con datos sintéticos, no calibrado.

## Capacidad y estimación

- Unidad de estimación: horas.
- Capacidad de referencia: 4 horas por jornada; lunes, miércoles y viernes.
- Jornadas de referencia: 30/11, 02/12, 04/12, 07/12, 09/12, 11/12, 14/12,
  16/12 y 18/12/2026.
- Capacidad de referencia: 36 horas.
- Estimación de las seis tareas: 33 horas.
- Margen no asignado: 3 horas, inicialmente el 16/12.
- Las estimaciones son previsiones, no dedicación real.

## Tareas seleccionadas

| Issue | Tarea | Estimación (h) | Inicio previsto | Fin previsto | Prioridad |
|---|---|---:|---|---|---|
| #23 | Diseño de la ampliación | 4 | 30/11/2026 | 30/11/2026 | Alta |
| #24 | Más capas y capa depósito | 8 | 02/12/2026 | 04/12/2026 | Alta |
| #25 | Demanda con temperatura y radiación | 8 | 07/12/2026 | 09/12/2026 | Alta |
| #26 | Verificación del núcleo ampliado | 6 | 11/12/2026 | 14/12/2026 | Alta |
| #27 | Demostración y documentación de uso | 3 | 14/12/2026 | 16/12/2026 | Media |
| #28 | Revisión y cierre del sprint | 4 | 18/12/2026 | 18/12/2026 | Alta |

Total estimado: 33 horas.

## Dependencias y orden

#23 -> #24 -> #25 -> #26 -> #27 -> #28. Se mantiene una sola tarea
principal en estado En progreso.

## Base de diseño

- `docs/especificación-modelo-físico.md`, versión 0.1.
- `docs/diseño-nucleo-hidraulico.md`, versión 0.2, hasta que #23 publique
  la versión 0.3.
- `docs/registro-reunion-27-11-2026.md`.

## Incremento esperado

- Perfil con más capas y una capa final a modo de depósito.
- Demanda de extracción calculada con temperatura y radiación sintéticas.
- Verificación de conservación y de dependencia del paso temporal.
- Demostración reproducible sin salidas y documentación actualizada.

## Fuera de alcance

- Calibración y validación con parcelas reales.
- Descarga de meteorología real (#11).
- Temperatura del suelo y acoplamiento térmico.
- Integración de Sentinel-2.
- Recomendaciones de riego y despliegue operativo.

La #16 continúa como auditoría de datos reales en el backlog.

## Riesgos y respuesta prevista

- Definición ambigua del depósito: hipótesis explícita en #23 y pregunta a
  los tutores.
- Ley de demanda inadecuada a 5 minutos: documentar hipótesis y rango.
- Menor capacidad que en el sprint 4: usar el margen y registrar cualquier
  desviación sin reducir criterios.
- Menor capacidad horaria que en el sprint 4 (36 h frente a 60 h): usar el
  margen, registrar cualquier desviación y no reducir los criterios.
- Si la #25 se retrasa, replanificar la #27 antes de recortar la
  verificación de la #26.

## Seguimiento de ejecución

Pendiente de iniciar.

## Revisión

Pendiente.

## Retrospectiva

Pendiente.

## Evidencias

Pendiente.
