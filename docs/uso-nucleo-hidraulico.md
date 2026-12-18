# Uso y pruebas del núcleo hidráulico

## 1. Alcance

El paquete `modelo_fisico` contiene la configuración, los estados,
las entradas y las conversiones del núcleo hidráulico, el paso hidráulico
completo (drenaje, transferencias, infiltración y extracción), el ejecutor
temporal con balance global independiente y el generador de las tablas
de verificación.

Desde la versión 0.3 admite una última capa a modo de depósito, con salida
inferior regulada y flujo ascendente opcional
(`docs/diseño-ampliacion-nucleo-hidraulico.md`).
También puede calcular la extracción a partir de temperatura y radiación
sintéticas (`ambiente` y `demanda` en `ejecutar_serie`). Es una ley
simplificada de este proyecto: no es una ETo calibrada ni validada.

El paquete no calibra parámetros. Su verificación es sintética y se
describe en `docs/verificacion-nucleo-hidraulico.md`. Las demostraciones 
reproducibles están en `notebooks/05_demostracion_nucleo_hidraulico.ipynb` (versión 0.1) 
y `notebooks/06_demostracion_nucleo_ampliado.ipynb` (depósito, ascenso y demanda ambiental).

El núcleo no necesita Drive, APIs, credenciales ni datos privados.

## 2. Instalación y pruebas

Requisito declarado: Python 3.11 o posterior.

Entorno utilizado durante el desarrollo de la #18:
Python 3.13.18 y pytest 8.4.2 en Google Colab.

Esto no constituye una comprobación de todas las versiones de Python
admitidas por la configuración del paquete.

Desde la raíz del repositorio:

```bash
python -m pip install -e ".[test]"
python -m pytest -v
```

`requirements.txt` contiene las dependencias de los notebooks.
No es necesario instalarlo para ejecutar estas pruebas del núcleo.

En una celda de Colab, la instalación equivalente es:

```python
%pip install -e ".[test]"
```

Para ejecutar las pruebas desde el mismo intérprete del cuaderno:

```python
import subprocess
import sys

resultado = subprocess.run(
    [sys.executable, "-m", "pytest", "-v"],
    capture_output=True,
    text=True,
    check=False,
)

print(resultado.stdout)
if resultado.stderr:
    print(resultado.stderr)

print("Código de salida:", resultado.returncode)
assert resultado.returncode == 0
```

La carpeta de trabajo debe ser la raíz de la copia del repositorio.

## 3. Ejemplo mínimo

Los parámetros de este ejemplo son sintéticos.

```python
from modelo_fisico.configuracion import Capa, ConfiguracionPerfil
from modelo_fisico.estados import EstadoPerfil
from modelo_fisico.entradas import EntradasPaso

perfil = ConfiguracionPerfil(
    capas=(
        Capa(0.0, 0.2, 0.05, 0.25, 0.45, 6.0),
        Capa(0.2, 0.6, 0.05, 0.25, 0.45, 12.0),
    ),
    f_max_mm_h=12.0,
)

estado = EstadoPerfil(
    configuracion=perfil,
    almacenamientos_mm=(40.0, 80.0),
)

entradas = EntradasPaso(
    configuracion=perfil,
    dt_s=300.0,
    precipitacion_mm=0.5,
    riego_mm=0.0,
    extracciones_solicitadas_mm=(0.1, 0.2),
)

print(estado.humedades)
print(estado.almacenamiento_total_mm)
print(entradas.dt_h)
```

Este ejemplo construye y consulta objetos.
No aplica las entradas al estado ni simula un paso hidráulico.

### Perfil con depósito

```python
from modelo_fisico.configuracion import (
    Capa,
    ConfiguracionPerfil,
    ParametrosDeposito,
)

perfil = ConfiguracionPerfil(
    capas=(
        Capa(0.0, 0.2, 0.05, 0.25, 0.45, 6.0),
        Capa(0.2, 0.6, 0.05, 0.25, 0.45, 12.0),
    ),
    f_max_mm_h=12.0,
    deposito=ParametrosDeposito(
        k_dep=0.0,
        ascenso=True,
        tau_asc_h=24.0,
    ),
)
```

Con `deposito=None` (valor por defecto) el comportamiento es el de la
versión 0.1.

### Demanda ambiental

```python
from modelo_fisico.ambiente import EventoAmbiental
from modelo_fisico.demanda import ParametrosDemanda
from modelo_fisico.ejecutor import ejecutar_serie

# estado: EstadoPerfil de cuatro capas con depósito.
resultado = ejecutar_serie(
    estado,
    3600.0,
    300.0,
    eventos=(),
    ambiente=(EventoAmbiental(0.0, 3600.0, 20.0, 600.0),),
    demanda=ParametrosDemanda(pesos=(0.5, 0.3, 0.2, 0.0)),
)

print(resultado.demanda_ambiental_mm)
print(resultado.demandas_no_satisfechas_mm)
```

Con `ambiente=None` y `demanda=None` se usan las extracciones prescritas,
como en la versión 0.1.

## 4. Campos y unidades

### Configuración

- `z_superior_m`, `z_inferior_m`: profundidades en m.
- `espesor_m`: diferencia entre las profundidades, en m.
- `theta_min`: límite operativo inferior de extracción, en m³/m³.
- `theta_fc`: capacidad de campo, en m³/m³.
- `theta_sat`: saturación, en m³/m³.
- `tau_h`: escala temporal de drenaje, en h.
- `f_max_mm_h`: capacidad efectiva máxima de infiltración, en mm/h.

Las capas se proporcionan como una tupla ordenada desde la superficie.
Los límites compartidos deben coincidir exactamente.

Las opciones `infiltracion`, `transferencias` y `drenaje_inferior`
son booleanas e independientes.

`tau_h=None` solo se admite cuando no es necesaria para la salida activa
de esa capa. Cualquier escala proporcionada debe ser positiva y finita.

### Depósito

- `deposito`: `None` o `ParametrosDeposito`. Exige al menos dos capas.
- `k_dep`: coeficiente de salida inferior, adimensional, entre 0 y 1.
  DP = k_dep · D_pot,N. Con 1 la salida es libre y con 0 es nula.
- `ascenso`: booleano; activa el flujo ascendente del depósito a la capa
  situada encima.
- `tau_asc_h`: escala temporal del ascenso, en h. Obligatoria con el
  ascenso activo; positiva y finita.

El depósito no admite extracción: la demanda de su capa debe ser 0.
El flujo ascendente es interno y no aparece en el balance global.

### Entradas ambientales y demanda

- `temperatura_c`: temperatura media del aire en el intervalo, en °C.
- `radiacion_w_m2`: radiación solar incidente media en el intervalo, en W/m².
- `radiacion_mj_m2`: radiación acumulada, calculada como Rs · dt · 1e-6, en MJ/m².
- `pesos`: reparto fijo entre capas, no negativo y con suma 1. Con depósito,
  el peso de la última capa debe ser cero.
- `c`: coeficiente de la ley, adimensional y positivo (0,61 en el caso base).
- `presion_kpa`: presión atmosférica, en kPa (101,3 en el caso base).
- `demanda_ambiental_mm`: demanda total E_dem del intervalo, en mm.

Los eventos ambientales deben cubrir toda la ejecución y no solaparse.
Un dato ausente se rechaza; no se sustituye por cero. Si la fuente da
MJ/m² acumulados, conviértelos antes a W/m² medios (1e6 · Rs_int / dt).

Con demanda ambiental no se admiten extracciones prescritas distintas
de cero. La demanda no satisfecha se registra y no cuenta como salida
de agua. La ley omite viento y humedad y no está calibrada.

### Estado

- `almacenamientos_mm`: tupla con un almacenamiento por capa, en mm.
- `humedades`: humedades volumétricas calculadas, en m³/m³.
- `almacenamiento_total_mm`: suma de almacenamientos, en mm.

### Entradas

- `dt_s`: duración positiva del intervalo, en s.
- `dt_h`: duración calculada en h.
- `precipitacion_mm`: precipitación que alcanza la superficie, en mm.
- `riego_mm`: riego que alcanza la superficie, en mm.
- `extracciones_solicitadas_mm`: demanda por capa, en mm.

Los aportes y las demandas son acumulados del intervalo, no tasas.
No se multiplican de nuevo por la duración.

Los campos son obligatorios y los ceros deben indicarse explícitamente.
Las demandas no se limitan aquí al almacenamiento disponible.

## 5. Conversiones

Las funciones de `modelo_fisico.conversiones` implementan:

S = 1000 · L · theta.

theta = S / (1000 · L).

Comprueban el rango geométrico general y el espesor.
Los límites particulares de cada capa se comprueban al validar el estado.

## 6. Estados y tolerancias

`EstadoPerfil` comprueba estrictamente los límites al construirse.
No admite estados iniciales fuera de rango ni los corrige.

`comprobar_almacenamientos` utiliza tolerancia cero por defecto.
Para comprobaciones numéricas posteriores puede proporcionarse
explícitamente una tolerancia absoluta en mm.

Se propone `TOLERANCIA_ESTADO_MM = 1e-9` mm.

Una comparación tolerante no modifica el almacenamiento ni convierte
automáticamente ese valor en un EstadoPerfil válido.

La tolerancia es un criterio de software, no una precisión de sensores.
No sustituye las tolerancias del balance de masa ni las comparaciones
de refinamiento temporal del diseño.

## 7. Tratamiento de errores

Se rechazan tipos no admitidos, booleanos usados como números,
valores no finitos, geometrías inválidas, umbrales incoherentes,
dimensiones incompatibles y estados fuera de rango.

No se sustituyen datos ausentes por cero.
No se recortan valores para ocultar errores.

## 8. Evidencia de ejecución

La evidencia debe identificar:
- El commit probado.
- Las versiones de Python y pytest.
- El resumen de pruebas.
- El código de salida.

Los resultados corresponden a los casos ejecutados y no demuestran
calibración ni validación con parcelas.
