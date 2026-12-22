# Seguimiento del sprint 5

## Información del sprint

- Sprint: 5 - Núcleo hidráulico ampliado.
- Objetivo: ampliar el núcleo hidráulico con más capas, una capa final a
  modo de depósito y demanda de extracción dependiente de temperatura y
  radiación, y verificar el incremento con datos sintéticos.
- Fecha de inicio planificada: 30/11/2026.
- Fecha objetivo: 21/12/2026, reunión con los tutores.
- Iteración en GitHub Projects: Sprint 5, del 30/11/2026 al 21/12/2026
  (22 días).
- Responsable: irr1008.
- Milestone asociado: M4 - Ampliar el núcleo hidráulico con capa depósito y
  forzantes ambientales.
- Fecha de cierre: 22/12/2026, tras la reunión con los tutores del
  21/12/2026 (fecha objetivo).
- Estado: cerrado el 22/12/2026 con el núcleo hidráulico v0.3. Los tutores
  dieron el visto bueno al sprint en la reunión del 21/12/2026.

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
- `docs/diseño-nucleo-hidraulico.md`, versión 0.2.
- `docs/diseño-ampliacion-nucleo-hidraulico.md`, versión 0.3, publicado el 16/12/2026 en la #23.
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
- Menor capacidad horaria que en el sprint 4 (36 h frente a 60 h): usar el
  margen, registrar cualquier desviación y no reducir los criterios.
- Si la #25 se retrasa, replanificar la #27 antes de recortar la
  verificación de la #26.

## Estado del repositorio al 16/12/2026

Entre el 30/11/2026 y el 15/12/2026 el repositorio no recibió commits
(el último es del 29/11/2026, `5156e69`). Las issues #23 a #28 siguen
abiertas y no hay código, pruebas ni notebooks nuevos respecto al sprint 4.

El trabajo del sprint se realizó en local durante ese periodo, sin subir
commits ni evidencias intermedias, y se publica a partir del 16/12/2026.

Por ello no existen registros de ejecución anteriores a la publicación.
Las fechas efectivas de cada tarea y su fuente (fechas de modificación de
archivos, historial local u otra) se registrarán en las issues y en
Projects.

### Comprobación de partida

El 30/11/2026 se ejecutó la suite desde una copia limpia sobre el commit
5156e69 (último de `main`): 443 pruebas superadas, código de salida 0,
con Python 3.13.18 y pytest 8.4.2.

El generador de verificación produjo los 12 CSV y registró ese mismo
commit. Los ocho balances globales cumplen su tolerancia. En el escenario
11.1, la diferencia máxima de theta entre 75 y 37,5 s es 8,45e-06 m³/m³ y
las diferencias de RO y DP acumulados son 0. En el escenario 11.2, el
error máximo de theta de la capa inferior pasa de 1,05e-04 a 1,30e-05
m³/m³ al reducir el paso de 300 a 37,5 s.

Esta comprobación corresponde al núcleo v0.1 del sprint 4. Es la
referencia para comprobar que el trabajo del sprint 5 no la altera y no
constituye evidencia del trabajo del sprint 5.

## Seguimiento de ejecución

- 30/11/2026 a 15/12/2026: sin commits en el repositorio. Los avances
  del sprint se realizaron en local durante el periodo de exámenes y no
  son verificables desde el repositorio hasta su publicación.
- 16/12/2026: completada la #23. Se publica el diseño v0.3 de la ampliación
  (`docs/diseño-ampliacion-nucleo-hidraulico.md`), con el perfil de cuatro
  capas, el depósito con salida regulada por k_dep y ascenso con escala
  tau_asc, y la demanda con temperatura y radiación. Los criterios de los
  escenarios 11.4 y 11.7 se corrigieron tras simular el esquema, que es
  exacto en esos casos. El diseño se enlaza desde el diseño v0.2 y el
  glosario se actualiza con las variables nuevas. Las decisiones del
  responsable se contrastarán con los tutores el 21/12/2026.
- 16/12/2026: completada la #24. Se implementan la capa depósito
  (`ParametrosDeposito`, drenaje inferior con k_dep), el flujo ascendente
  desde el depósito (`ascenso.py`) y la validación de que el depósito no
  admite extracción. Con el depósito desactivado el comportamiento es el
  de la versión 0.1.
  Ejecución en Colab sobre 82cea7f: 495 pruebas superadas (443 previas y
  52 nuevas), código de salida 0, con Python 3.13.18 y pytest 8.4.2.
  Los escenarios 11.1 y 11.2 reproducen los resultados de partida:
  diferencia máxima de theta de 8,45116e-06 en el 11.1 y error máximo de
  theta2 de 1,045290e-04 con paso de 300 s en el 11.2. Las pruebas nuevas
  incluyen los escenarios 11.4 y 11.7 con referencia analítica y una serie
  de paso completo con balance de masa.
  La verificación es sintética: no constituye calibración ni validación
  con parcelas.
- 16/12/2026: completada la #25. Se implementan las entradas ambientales
  por intervalo (`ambiente.py`), la demanda de extracción dependiente de
  temperatura y radiación sintéticas con su reparto por capas
  (`demanda.py`) y su integración en el ejecutor temporal, con la división
  de la malla en los cambios ambientales y el rechazo de datos ausentes.
  La demanda no satisfecha se registra y no cuenta como salida de agua.
  Con los forzantes desactivados el comportamiento es el de la versión 0.1.
  Ejecución en Colab sobre cbb4f84: 549 pruebas superadas (495 previas y
  54 nuevas), código de salida 0, con Python 3.13.18 y pytest 8.4.2.
  Los escenarios 11.1 y 11.2 reproducen los resultados de partida:
  diferencia máxima de theta de 8,45116e-06 en el 11.1 y error máximo de
  theta2 de 1,045290e-04 con paso de 300 s en el 11.2. Las pruebas nuevas
  incluyen el escenario 11.6 con cuatro resoluciones temporales.
  La ley es un cierre simplificado de este proyecto, no una ETo calibrada
  ni validada con observaciones.
- 18/12/2026: completada la #26. Se añade el generador reproducible
  de la verificación del núcleo ampliado
  (`modelo_fisico.verificacion_ampliada`) con los escenarios 11.4 a
  11.7 en cuatro resoluciones temporales, sus pruebas y la sección 13
  del informe de verificación.
  Ejecución sobre 3522748: 559 pruebas superadas (549 previas y 10
  nuevas) con Python 3.13.18, 3.12.3 y 3.11.18, código de salida 0,
  21 CSV y commit coincidente. Las dieciséis ejecuciones cierran su
  balance global (residual inferior a 8,3e-13 mm). Los escenarios 11.4
  y 11.7 coinciden con su referencia analítica (error inferior a
  1e-12 mm), el 11.5 cumple sus criterios (7,916e-5 m³/m³ entre 75 y
  37,5 s) y el 11.6 reproduce la demanda acumulada. Los escenarios 11.1
  y 11.2 de v0.1 siguen reproduciéndose.
  El 11.5 no ejercita el depósito (RO, DP y ascenso nulos).
  La verificación es numérica y sintética: no constituye calibración
  ni validación con parcelas.
- 18/12/2026: completada la #27. Se publica la demostración sintética
  del núcleo ampliado (`notebooks/06_demostracion_nucleo_ampliado.ipynb`),
  sin salidas, que ejecuta los escenarios 11.4 a 11.7 importando el
  paquete y las funciones de `modelo_fisico.verificacion_ampliada`, sin
  duplicar sus ecuaciones. La demostración de la versión 0.1 se conserva
  en el notebook 05. Se actualizan `notebooks/README.md` y
  `docs/uso-nucleo-hidraulico.md`.
  Ejecución desde GitHub en una sesión nueva de Colab sobre 3e5ef43:
  dieciséis ejecuciones con balance global dentro de tolerancia (residual
  inferior a 8,3e-13 mm), escenarios 11.4 y 11.7 con error inferior a
  1e-12 mm, 11.5 con 7,916e-5 m³/m³ entre 75 y 37,5 s y 11.6 con la
  demanda acumulada de 3,736653 mm. Los resultados coinciden con la
  sección 13 del informe de verificación.
  El 11.5 no ejercita el depósito (RO, DP y ascenso nulos). Los
  parámetros y resultados son sintéticos: no constituye calibración ni
  validación con parcelas.
- 21/12/2026: reunión con los tutores (`docs/registro-reunion-21-12-2026.md`).
  Se presenta el incremento y los tutores dan el visto bueno al sprint y a
  su cierre. Las dos preguntas de diseño (ley de ascenso y escala tau_asc)
  no se consideran de especial importancia en este momento y se mantienen
  como hipótesis del proyecto sin validar. El siguiente sprint no está
  definido.
- 22/12/2026: revisión y cierre del sprint (#28). Comprobación en copia
  limpia sobre 052152a: 559 pruebas superadas, código de salida 0, con
  Python 3.13.18 y pytest 8.4.2. Se revisa la coherencia entre diseño,
  código, pruebas, informe y notebooks, y la ausencia de datos privados y
  credenciales: los notebooks 02 a 06 se publican sin salidas y una
  búsqueda en todo el repositorio de claves y de los datos privados de las
  parcelas (municipio, variedad y coordenadas) no encontró coincidencias.
  Se completan revisión, retrospectiva, evidencias, memoria y plan de
  trabajo.

## Revisión

Revisión realizada el 22/12/2026 sobre el commit 052152a.

### Trabajo completado

- #23: diseño v0.3 de la ampliación, con los criterios de los escenarios
  11.4 y 11.7 corregidos tras simular el esquema.
- #24: capa depósito con salida regulada por k_dep y ascenso con escala
  tau_asc.
- #25: entradas ambientales y demanda de extracción dependiente de
  temperatura y radiación sintéticas.
- #26: generador reproducible de la verificación ampliada y sección 13 del
  informe.
- #27: demostración sintética (notebook 06, sin salidas), README de
  notebooks y guía de uso.
- Evidencia: 559 pruebas superadas con Python 3.13.18, 3.12.3 y 3.11.18.
  Las dieciséis ejecuciones cierran su balance global (residual inferior
  a 8,3e-13 mm); los escenarios 11.4 y 11.7 coinciden con su referencia
  analítica (error inferior a 1e-12 mm); el 11.5 cumple sus criterios
  (7,916e-5 m³/m³ entre 75 y 37,5 s) y el 11.6 reproduce la demanda
  acumulada de 3,736653 mm. Los escenarios 11.1 y 11.2 de v0.1 se
  reproducen.

### Trabajo parcial o no completado

- El escenario 11.5 no ejercita el depósito: RO, DP y ascenso son nulos.
- k_dep = 0 es una elección provisional; ni k_dep ni tau_asc son
  parámetros medidos.
- La ley de ascenso y la elección de tau_asc no se han validado; los
  tutores no las consideraron de especial importancia en la reunión.
- La ley de demanda es un cierre simplificado, sin viento, humedad ni
  coeficiente de cultivo, y no está calibrada.
- Sin calibración ni validación con parcelas, fuera del alcance.
- Sin registro de dedicación real: las 33 h son una estimación.
- Auditoría de datos reales (#16), meteorología (#11) y ampliación
  Sentinel-2 (#12) siguen en el backlog.

La limitación del sprint 4 sobre Python 3.11 y 3.12 queda resuelta para
el núcleo ampliado: la suite se ejecutó con las tres versiones.

### Incremento obtenido

Núcleo hidráulico v0.3, independiente de Agrobioma v14, con perfil de
cuatro capas, capa final a modo de depósito, ascenso simplificado y
demanda por temperatura y radiación sintéticas, verificado con datos
sintéticos. No es un modelo calibrado ni una herramienta de recomendación
de riego.

## Retrospectiva

### Qué ha funcionado

- Respetar el orden de dependencias #23 -> #24 -> #25 -> #26 -> #27 -> #28.
- Simular el esquema antes de fijar los criterios de los escenarios 11.4 y
  11.7, y corregirlos en el diseño en lugar de cambiar los umbrales.
- Comparar con referencias analíticas, además de cerrar la masa.
- Reutilizar el generador de verificación en el notebook para que
  coincida con pruebas e informe.
- Documentar de forma explícita lo que cada escenario no demuestra.

### Problemas encontrados

- Entre el 30/11 y el 15/12 no hubo commits: el trabajo se hizo en local
  durante los exámenes y no hay evidencias intermedias verificables.
- No se registró la dedicación real, pese a la mejora propuesta en el
  sprint 4.
- El notebook 06 se publicó primero con salidas y se corrigió en la
  revisión; una inserción en el README mezcló las secciones de las
  demostraciones y también se corrigió.
- El escenario 11.5 resultó no ejercitar el depósito.

### Mejoras

- Publicar commits intermedios aunque el trabajo sea parcial.
- Revisar antes de publicar que los notebooks no llevan salidas.
- Comprobar al definir los escenarios que ejercitan el proceso que
  pretenden verificar.

## Evidencias

- Issues: #23 a #28; el detalle de ejecución se registra en cada issue.
- Diseño: `docs/diseño-ampliacion-nucleo-hidraulico.md` (v0.3; commits
  3b134f7 y 334982e).
- Código y pruebas: `src/modelo_fisico/` y `tests/`. Comprobaciones: 82cea7f
  (495 pruebas), cbb4f84 (549), 3522748 (559, tres versiones de Python) y
  052152a (559, copia limpia, Python 3.13.18 y pytest 8.4.2).
- Verificación: `docs/verificacion-nucleo-hidraulico.md`, sección 13;
  generador `src/modelo_fisico/verificacion_ampliada.py`.
- Demostración: `notebooks/06_demostracion_nucleo_ampliado.ipynb` (sin
  salidas), ejecutada desde GitHub sobre 3e5ef43.
- Documentación: `docs/uso-nucleo-hidraulico.md`, `notebooks/README.md`.
- Reunión: `docs/registro-reunion-21-12-2026.md`.
- Memoria: `docs/memoria/nucleo-hidraulico-ampliado-sprint-5.md`.
- Comprobación de partida: 443 pruebas sobre 5156e69 (30/11/2026).
