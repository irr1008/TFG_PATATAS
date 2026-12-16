# Ampliación del núcleo hidráulico (diseño v0.3)

Versión: 0.3 · Fecha: 16/12/2026.
Complemento de `diseño-nucleo-hidraulico.md` (versión 0.2). Issue #23.
Estado: propuesta de implementación y protocolo de pruebas; no calibrado ni
validado con parcelas. Las decisiones indicadas por el responsable se
contrastarán con los tutores el 21/12/2026.

## 1. Objetivo y alcance

Ampliar el núcleo v0.1 con tres cambios:

- un perfil de cuatro capas;
- una última capa a modo de depósito: almacena el agua que se filtra, no
  admite extracción y cede agua a la capa de encima cuando está más húmedo;
- una demanda de extracción calculada a partir de la temperatura del aire y
  la radiación solar, en lugar de extracciones prescritas.

No se modifican la infiltración, el drenaje exponencial ni las
transferencias descendentes. No se modela la temperatura del suelo, no se
usan datos reales y no hay calibración. Los parámetros son sintéticos y no
proceden de ninguna parcela.

## 2. Cambios respecto a la versión 0.2

| Tema | Versión 0.2 | Versión 0.3 |
|---|---|---|
| Capas | Dos de prueba | Cuatro de prueba; admite una o más |
| Salida inferior | DP = D_pot,N sin restricción | DP = k_dep · D_pot,N si el depósito está activo |
| Última capa | Capa de suelo con extracción | Depósito sin extracción (opcional) |
| Flujo ascendente | No existe | Desde el depósito a la capa N-1 (opcional) |
| Extracción | Prescrita por capa (U_j) | Calculada desde T y radiación (opcional) |
| Orden del algoritmo | Sección 8 | Sección 7 de este documento |
| Reparto de E y T | No se reparten | Sigue sin repartirse: una sola demanda |

Las opciones nuevas se pueden desactivar de forma independiente. Con el
depósito, el ascenso y la demanda ambiental desactivados el comportamiento
es el de la versión 0.2.

## 3. Geometría y parámetros sintéticos

Valores de prueba, sin relación con ninguna parcela.

| Parámetro | Capa 1 | Capa 2 | Capa 3 | Capa 4 (depósito) | Unidad |
|---|---:|---:|---:|---:|---|
| Límite superior | 0,00 | 0,10 | 0,25 | 0,60 | m |
| Límite inferior | 0,10 | 0,25 | 0,60 | 1,00 | m |
| Espesor L | 0,10 | 0,15 | 0,35 | 0,40 | m |
| theta_min | 0,05 | 0,05 | 0,05 | 0,05 | m³/m³ |
| theta_FC | 0,25 | 0,25 | 0,25 | 0,25 | m³/m³ |
| theta_sat | 0,45 | 0,45 | 0,45 | 0,45 | m³/m³ |
| theta inicial del caso base | 0,20 | 0,20 | 0,20 | 0,20 | m³/m³ |
| Escala de drenaje tau | 4 | 8 | 12 | 24 | h |

Almacenamientos, S = 1000 · L · theta, en mm:

| Almacenamiento | Capa 1 | Capa 2 | Capa 3 | Capa 4 |
|---|---:|---:|---:|---:|
| S_min | 5 | 7,5 | 17,5 | 20 |
| S_FC | 25 | 37,5 | 87,5 | 100 |
| S_sat | 45 | 67,5 | 157,5 | 180 |
| S_inicial | 20 | 30 | 70 | 80 |

El almacenamiento inicial total es 200 mm.

Parámetros globales: f_max = 12 mm/h y paso nominal de 300 s, como en la
versión 0.2. Parámetros nuevos del caso base: k_dep = 0, tau_asc = 24 h
y c = 0,61.

### Profundidad de interés de 25 cm

El límite entre las capas 2 y 3 está en 0,25 m. La observación asociada a
la profundidad de interés es la humedad media de las capas 1 y 2:

theta_0-25 = (S_1 + S_2) / (1000 · 0,25).

Así no hay ninguna sonda sobre una interfaz y no hace falta fijar una
convención de interfaz. La correspondencia con una sonda concreta queda
fuera del alcance de este incremento.

## 4. Capa depósito

### 4.1. Definición

Con la opción de depósito activada (N >= 2), la última capa es un depósito:
almacena el agua que drena desde las capas superiores, no admite
extracción y cede agua a la capa situada encima cuando está más húmedo, lo
que ralentiza el secado de las capas superiores. Definición indicada por el
responsable el 16/12/2026.

### 4.2. Salida inferior

DP = k_dep · D_pot,N, con 0 <= k_dep <= 1.

D_pot,N se calcula como en la sección 5 del diseño 0.2.

Decisión del responsable: de momento k_dep = 0 (salida nula). Con k_dep = 1
la salida es libre, como en la versión 0.2.

S_N,nuevo = S_N - DP. X_N = 0. Una demanda U_N > 0 sobre el depósito se
rechaza con un error; no se ignora en silencio.

### 4.3. Flujo ascendente

Con la opción de ascenso activa, si theta_N > theta_N-1:

F_eq = (theta_N - theta_N-1) /
       (1/(1000 · L_N) + 1/(1000 · L_N-1)).

F_asc = min(F_eq · [1 - exp(-dt_h / tau_asc)],
            S_N - S_min,N,
            S_sat,N-1 - S_N-1).

Si theta_N <= theta_N-1, F_asc = 0.

tau_asc es una escala temporal positiva y finita, en horas. F_eq es el agua
que igualaría las humedades de las dos capas; ninguna transferencia la
supera, así que el gradiente no se invierte en un paso.

S_N,nuevo = S_N - F_asc.
S_N-1,nuevo = S_N-1 + F_asc.

Se resta y suma el mismo valor. El flujo descendente y el ascendente entre
las mismas capas se calculan y registran por separado; no se compensan.
Es una ley de relajación de la diferencia de humedad, propuesta de este
proyecto. No representa el ascenso capilar real.

### 4.4. Depósito lleno

Si el depósito alcanza S_sat,N, la capacidad receptora es cero y la
transferencia descendente queda bloqueada (sección 5 del diseño 0.2). El
agua permanece en la capa N-1 y puede saturar las superiores. El exceso en
superficie se contabiliza como RO. No se recorta ningún estado.

### 4.5. Límites

k_dep y tau_asc no son parámetros medidos. No se representan nivel
freático ni conductividad capilar.

## 5. Entradas ambientales y demanda

### 5.1. Entradas por intervalo

- T: temperatura media del aire durante el intervalo, en °C.
- Rs: radiación solar incidente media durante el intervalo, en W/m².

Rs_int = Rs · dt · 10^-6, en MJ/m² acumulados durante el intervalo (dt en
segundos). Si la fuente da MJ/m² acumulados, no se vuelve a multiplicar.

Se rechazan valores no finitos, Rs < 0 y datos ausentes. Un dato ausente
no se convierte en cero.

### 5.2. Ley de demanda

E_dem = max(0, c · Delta/(Delta + gamma) · 0,408 · Rs_int), en mm por
intervalo.

- Delta = 4098 · e_s(T) / (T + 237,3)^2, en kPa/°C, con
  e_s(T) = 0,6108 · exp(17,27 · T / (T + 237,3)).
- gamma = 0,665 · 10^-3 · P, con P = 101,3 kPa en el caso sintético:
  gamma = 0,0674 kPa/°C.
- 0,408 = 1/lambda, con lambda = 2,45 MJ/kg.
- c = 0,61 (coeficiente de tipo Makkink; parámetro configurable).

Esta ley es un cierre simplificado de este proyecto. Es de tipo Makkink
pero no es la formulación original: se omite el término aditivo diario de
-0,12 mm/día, que no tiene significado para intervalos de 5 minutos y
daría demandas negativas de noche. No es una ETo calibrada ni validada,
no incluye viento ni humedad, y su aplicación a intervalos cortos es una
hipótesis que se estudia con el refinamiento temporal.

Decisión del responsable (16/12/2026): de momento la demanda depende solo
de temperatura y radiación.

Valor de referencia: T = 20 °C, Rs = 600 W/m², dt = 300 s:
Delta = 0,144740 kPa/°C, Delta/(Delta + gamma) = 0,682400,
Rs_int = 0,18 MJ/m² y E_dem = 0,030570 mm.

## 6. Reparto y extracción

Pesos fijos w_j >= 0 para las capas 1 a N-1, con suma 1 y w_N = 0.
Para el caso base de cuatro capas: w = (0,5; 0,3; 0,2; 0).

U_j = w_j · E_dem.

La extracción efectiva X_j y la demanda no satisfecha siguen la sección 7
del diseño 0.2. No se redistribuye la demanda no satisfecha entre capas.
No se separan evaporación y transpiración: es una demanda única, sin
coeficiente de cultivo.

## 7. Orden del algoritmo

1. Validar configuración, entradas y estados; guardar el estado inicial.
2. Calcular E_dem y U_j si la demanda ambiental está activa.
3. Aplicar el drenaje por el fondo, con k_dep si el depósito está activo.
4. Aplicar las transferencias internas descendentes, de abajo arriba.
5. Aplicar el ascenso desde el depósito, si está activo.
6. Calcular e incorporar la infiltración.
7. Registrar RO.
8. Aplicar las extracciones.
9. Comprobar estados y calcular balances, residuales y diagnósticos.

Cada flujo se calcula con el estado de trabajo inmediatamente anterior a
su aplicación, como en la versión 0.2.

## 8. Balance, validaciones y tolerancias

Delta S = P + I - RO - DP - sum(X_j), con j de 1 a N-1 si hay depósito.
epsilon = Delta S - B, como en la sección 9 del diseño 0.2. Las
tolerancias no cambian. El flujo ascendente es interno: no aparece en el
balance global.

Validaciones nuevas, sin corrección silenciosa:
- depósito con N < 2;
- k_dep fuera de [0, 1] o no finito;
- tau_asc no positivo o no finito con el ascenso activo;
- c no positivo o no finito;
- pesos w_j negativos, con suma distinta de 1 o con w_N > 0 si hay depósito.

Diagnósticos nuevos: E_dem, U_j, X_j, la demanda no satisfecha, S_N, la
transferencia descendente F_N-1,N y el flujo ascendente F_asc.

## 9. Compatibilidad con la versión 0.1

Con el depósito, el ascenso y la demanda ambiental desactivados, los
escenarios 11.1 y 11.2 deben dar los mismos resultados que en la versión
0.1. Referencia de partida (443 pruebas superadas sobre 5156e69): diferencia
máxima de theta 8,45e-06 m³/m³ en 11.1 y error máximo de theta de la capa
inferior 1,05e-04 m³/m³ con 300 s en 11.2.

## 10. Pruebas y escenarios

### 10.1. Casos deterministas nuevos

Independientes entre sí. Se comprueban con tolerancias absolutas o
relativas declaradas, no con igualdad exacta de coma flotante.

| Caso | Preparación | Resultado esperado |
|---|---|---|
| J. Depósito cerrado | k_dep = 0; S_N > S_FC,N | DP = 0; S_N sin pérdida |
| K. Salida libre | k_dep = 1 | DP = D_pot,N, como en v0.1 |
| L. Extracción en depósito | U_N > 0 con depósito activo | Error explícito |
| M. Demanda de referencia | T = 20 °C; Rs = 600 W/m²; dt = 300 s | E_dem = 0,030570 mm |
| N. Sin radiación | Rs = 0 | E_dem = 0 |
| O. Demanda no satisfecha | U_j mayor que S_j - S_min,j | X_j limitada; resto no satisfecho |
| P. Entradas inválidas | T o Rs no finitos, ausentes o Rs < 0 | Error explícito |
| Q. Pesos inválidos | Suma distinta de 1 o w_N > 0 | Error explícito |
| R. Sin gradiente | theta_N <= theta_N-1 | F_asc = 0 |
| S. Ascenso conservativo | theta_N > theta_N-1 | F_asc sale de N y entra en N-1; total constante |
| T. Límite de igualación | tau_asc muy pequeña | F_asc = F_eq; sin inversión del gradiente |
| U. Ascenso limitado | S_N cerca de S_min,N | F_asc <= S_N - S_min,N |

Los casos M y N se comprueban con tolerancia absoluta de 1e-9 mm.

### 10.2. Escenario 11.4: depósito cerrado con referencia analítica

Parámetros de la sección 2 del diseño 0.2 con dos capas y depósito activo
en la capa 2, k_dep = 0, ascenso desactivado, P = I = U = 0,
S1(0) = 74 mm, S2(0) = 124 mm, 24 h.

Referencia, válida mientras S2 < S_sat,2 = 180 mm:

S1(t) = 50 + 24 exp(-t/6).
S2(t) = 148 - 24 exp(-t/6).
DP(t) = 0. S1 + S2 = 198 mm en todo instante.

A las 24 h: S1 = 50,439575 mm y S2 = 147,560425 mm.

Criterios: DP = 0, S1 + S2 = 198 mm y error absoluto <= 1e-9 mm respecto
a la referencia con los cuatro pasos. El esquema es exacto en este caso
porque cada flujo es una relajación aislada; no se exige reducción del
error con el paso.

### 10.3. Escenario 11.5: cuatro capas sin forzantes

Parámetros de la sección 3, k_dep = 0, ascenso activo con tau_asc = 24 h,
riego de 6 mm/h durante las dos primeras horas y sin extracción, 24 h.
Pasos de 300, 150, 75 y 37,5 s. Criterios, como en 11.1: diferencia máxima
de theta en tiempos comunes entre 75 y 37,5 s <= 1e-4 m³/m³ y diferencia
de RO y DP acumulados <= 0,01 mm.

### 10.4. Escenario 11.6: demanda ambiental

Cuatro capas, k_dep = 0, ascenso activo con tau_asc = 24 h, T = 20 °C
constante y Rs(t) = 800 · sen(pi (t - 6) / 12) W/m² entre las 6 h y las
18 h y cero el resto, en 24 h. La radiación de cada intervalo se calcula
integrando esa función. Radiación diaria: 22,0016 MJ/m². Demanda
solicitada acumulada: 3,736653 mm.

Criterios: la demanda solicitada acumulada coincide con ese valor con
tolerancia 1e-6 mm para todos los pasos; el balance global cumple su
tolerancia; ninguna capa baja de S_min; y la demanda no satisfecha no se
cuenta como salida.

### 10.5. Escenario 11.7: ascenso aislado con referencia analítica

Parámetros de la sección 2 del diseño 0.2 con dos capas y depósito en la
capa 2. Drenaje, transferencias, infiltración y extracción desactivados;
P = I = U = 0; tau_asc = 24 h; theta_1(0) = 0,10 y theta_2(0) = 0,30
(S1(0) = 20 mm y S2(0) = 120 mm); 24 h.

Con Delta_theta = theta_2 - theta_1, Delta_theta(t) = 0,2 · exp(-t/24).
La humedad de equilibrio es 140/600 = 0,233333 m³/m³ y el total se
conserva en 140 mm:

theta_2(t) = 0,233333 + Delta_theta(t)/3.
theta_1(t) = 0,233333 - 2 · Delta_theta(t)/3.

A las 24 h: Delta_theta = 0,073576, theta_1 = 0,184283 (S1 = 36,857 mm) y
theta_2 = 0,257859 (S2 = 103,143 mm).

Criterios: S1 + S2 = 140 mm en todo instante, residual global dentro de
tolerancia y error absoluto <= 1e-9 mm respecto a la referencia con los
cuatro pasos. El esquema es exacto en este caso por ser una relajación
aislada.

Los umbrales de 11.4 a 11.7 se fijan aquí, antes de ejecutar. Un fallo se
investiga; no se cambia el umbral solo para aprobarlo.

## 11. Límites y decisiones del responsable

Decisiones indicadas por el responsable el 16/12/2026, a contrastar con
los tutores el 21/12/2026:

1. El depósito almacena el agua que se filtra y, al estar más húmedo,
   ralentiza el secado de las capas superiores.
2. La salida inferior es nula (k_dep = 0), de momento.
3. La demanda usa solo temperatura y radiación, de momento.

Límites:
- k_dep y tau_asc no son parámetros medidos; no hay nivel freático ni
  ascenso capilar real.
- La ley de demanda omite viento y humedad y se aplica a intervalos de
  5 minutos sin validación.
- Los pesos del reparto son sintéticos.

Preguntas para la reunión del 21/12/2026:
1. ¿Es aceptable la ley de ascenso como relajación de la diferencia de
   humedad con escala tau_asc, o esperan un modelo capilar?
2. ¿Qué valor de tau_asc o qué criterio de elección sugieren?

## 12. Fuentes

- Allen et al. (1998), FAO Irrigation and Drainage Paper 56.
  https://www.fao.org/4/X0490E/x0490e00.htm
- Makkink como simplificación de Penman-Monteith (manual del paquete de
  C3S/Copernicus).
  https://surfobs.climate.copernicus.eu/documents/C3S_D311a_Lot4.3.1.5_user_manual_PET_v5_APPROVED_Ver2.pdf
- Revised coefficients for Priestley-Taylor and Makkink-Hansen (ASCE).
  https://ascelibrary.org/doi/10.1061/(ASCE)HE.1943-5584.0000679
- Condiciones de fondo en modelos de superficie (drenaje libre, flujo nulo
  y coeficiente intermedio).
  https://onlinelibrary.wiley.com/doi/10.1002/jgrd.50627
- APSIM SoilWat (capa impermeable y acumulación de agua).
  https://www.apsim.info/documentation/model-documentation/soil-modules-documentation/soilwat/

Las fuentes respaldan los antecedentes metodológicos, no las ecuaciones,
parámetros ni escenarios de este documento, que son decisiones del
proyecto. Fuentes web consultadas el 16/12/2026 como último acceso.
