# Registro de la reunión del 27/11/2026

## Datos
- Fecha: 27/11/2026.
- Participantes: alumno y tutores.
- Asunto: revisión del sprint 4 y orientación del siguiente.

## Estado presentado
Se presentó el núcleo hidráulico por capas implementado y verificado con
datos sintéticos: configuración y estados, paso hidráulico completo,
ejecutor temporal con balance global independiente, escenarios 11.1 y 11.2
con cuatro resoluciones y una demostración reproducible en notebook.
La verificación es sintética y no constituye calibración ni validación
con parcelas.

## Acuerdos
1. Cerrar el sprint 4 con el núcleo actual, sin ampliar su alcance.
2. Planificar un sprint 5 que mejore el modelo:
   - aumentar el número de capas;
   - añadir una capa final que actúe como depósito;
   - incorporar aspectos ambientales, como temperatura y radiación.
3. Programar el sprint 5 durante el fin de semana del 28 y 29/11/2026.

## Consecuencias
- Las mejoras acordadas se registran como propuestas de evolución.
  Su alcance, estimación y criterios se concretan al planificar el sprint 5.
- No se presentan como trabajo comprometido hasta entonces.

## Estado de las propuestas (actualizado el 22/12/2026)
1. Aumentar el número de capas: realizada en el sprint 5, con un perfil
   sintético de cuatro capas verificado.
2. Capa final a modo de depósito: realizada, con k_dep = 0 provisional y
   ascenso simplificado; sin validar con datos reales.
3. Temperatura y radiación: realizada con una ley simplificada y datos
   sintéticos, sin calibrar.
Seguimiento en `docs/sprint-05.md`.
