# Núcleo hidráulico ampliado

Sprint 5 · Periodo: 30/11/2026 – 21/12/2026.

## Objetivo inicial

Ampliar el núcleo hidráulico v0.1 con más capas, una capa final a modo de
depósito y una demanda de extracción dependiente de temperatura y
radiación sintéticas, y verificar el incremento con datos sintéticos. El
sprint parte de las propuestas acordadas en la reunión del 27/11/2026.

## Trabajo realizado

El sprint se organizó en seis tareas con dependencias explícitas
(#23 -> #24 -> #25 -> #26 -> #27 -> #28).

**Diseño (#23).** Se publicó el diseño v0.3 de la ampliación: perfil de
cuatro capas, depósito final con salida regulada por k_dep (nula de forma
provisional) y ascenso simplificado con escala tau_asc, y demanda
sintética según temperatura del aire y radiación. Los criterios de los
escenarios 11.4 y 11.7 se corrigieron tras simular el esquema, que es
exacto en esos casos.

**Depósito y ascenso (#24).** Se implementaron `ParametrosDeposito`, el
drenaje inferior con k_dep, el flujo ascendente (`ascenso.py`) y la
validación de que el depósito no admite extracción. Con el depósito
desactivado el comportamiento es el de la versión 0.1.

**Demanda ambiental (#25).** Se implementaron las entradas ambientales por
intervalo (`ambiente.py`), la demanda de tipo Makkink simplificada con su
reparto por capas (`demanda.py`) y su integración en el ejecutor, con
división de la malla en los cambios ambientales y rechazo de datos
ausentes. La demanda no satisfecha se registra y no cuenta como salida de
agua.

**Verificación (#26).** Se añadió el generador reproducible
`modelo_fisico.verificacion_ampliada` con los escenarios 11.4 a 11.7 en
cuatro resoluciones temporales y la sección 13 del informe.

**Demostración (#27).** Se publicó el notebook 06, sin salidas, que importa
el paquete y reutiliza el generador, y se actualizaron el README de
notebooks y la guía de uso.

## Resultados

| Hito | Pruebas superadas | Commit |
|---|---:|---|
| Comprobación de partida | 443 | 5156e69 |
| Cierre de la #24 | 495 | 82cea7f |
| Cierre de la #25 | 549 | cbb4f84 |
| Cierre de la #26 | 559 | 3522748 |
| Copia limpia de la #28 | 559 | 052152a |

Las dieciséis ejecuciones (cuatro escenarios con pasos de 300, 150, 75 y
37,5 s) cierran su balance global con residual inferior a 8,3e-13 mm. Los
escenarios 11.4 y 11.7 coinciden con su solución analítica con error
inferior a 1e-12 mm y conservan 198 y 140 mm. El escenario 11.5 cumple sus
criterios, con una diferencia máxima de humedad de 7,916e-5 m³/m³ entre 75
y 37,5 s frente a un umbral de 1e-4. El escenario 11.6 reproduce la
demanda acumulada de 3,736653 mm con los cuatro pasos. La suite se ejecutó
con Python 3.13.18, 3.12.3 y 3.11.18, y los escenarios 11.1 y 11.2 de la
versión 0.1 se siguen reproduciendo. La comprobación final en copia limpia
(Python 3.13.18, pytest 8.4.2, código de salida 0) confirma las 559
pruebas.

## Limitaciones detectadas

La verificación es numérica y sintética. No constituye calibración ni
validación con parcelas.

El escenario 11.5 no ejercita el depósito: RO, DP y ascenso son nulos. El
valor k_dep = 0 es provisional, y k_dep y tau_asc no son parámetros
medidos. La ley de ascenso es una relajación de la diferencia de humedad,
propuesta del proyecto, y no se ha contrastado con el ascenso capilar
real. La ley de demanda es un cierre simplificado: no incluye viento ni
humedad, no usa coeficiente de cultivo y no está calibrada. El núcleo sigue
siendo un modelo de depósitos por capas, no una solución de la ecuación de
Richards.

## Trabajo no realizado

No se calibraron parámetros ni se compararon resultados con
observaciones. Siguen en el backlog la auditoría de datos reales (#16), la
meteorología (#11) y la ampliación de Sentinel-2 (#12).

## Dificultades y decisiones

Entre el 30/11 y el 15/12/2026 el repositorio no recibió commits: el trabajo
se realizó en local durante el periodo de exámenes y se publicó desde el
16/12. No se llevó un registro de la dedicación real, por lo que las 33 h
previstas son una estimación.

El 21/12/2026 los tutores dieron el visto bueno al sprint. Las dos
preguntas de diseño, sobre la ley de ascenso y la elección de tau_asc, no
se consideraron de especial importancia en ese momento y se mantienen como
hipótesis sin validar. El siguiente sprint no está definido.

## Cierre y continuidad

El sprint se cierra el 22/12/2026, tras la reunión del 21/12/2026. La
planificación del siguiente sprint se hará a partir de las directrices
que se acuerden.

## Evidencias

- `docs/sprint-05.md`.
- `docs/diseño-ampliacion-nucleo-hidraulico.md`.
- `docs/uso-nucleo-hidraulico.md`.
- `docs/verificacion-nucleo-hidraulico.md`.
- `docs/registro-reunion-21-12-2026.md`.
- `src/modelo_fisico/` y `tests/`.
- `notebooks/06_demostracion_nucleo_ampliado.ipynb`.
