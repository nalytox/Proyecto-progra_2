```markdown
# Proyecto-progra_2

**Planificador de Actividades (Python)**

Herramienta interactiva por consola y librería en Python para gestionar actividades con intervalos horarios, resolver el problema de selección máxima de actividades sin solapamientos mediante un algoritmo voraz (*Greedy*) y búsqueda exhaustiva, exportar e importar listas en formato CSV y generar diagramas de Gantt con `matplotlib`.

---

## Características principales

* **Gestión de actividades (`Actividad` y `Planificador`):**
  * Validación de nombres no vacíos, horas numéricas y rangos donde la hora de término sea estrictamente mayor que la de inicio.
  * Conversión bidireccional entre formato `HH:MM` y minutos desde las 00:00 (`minutos_a_hhmm` y `hhmm_a_minutos`).
  * Verificación de compatibilidad horaria (dos actividades son compatibles si una empieza cuando la otra ya terminó o en el mismo instante).

* **Dos estrategias de resolución:**
  * **Algoritmo Greedy ($O(n \log n)$):** ordena por hora de término más temprana (con hora de inicio como desempate) y selecciona de forma voraz actividades compatibles.
  * **Búsqueda Exhaustiva ($O(2^n \cdot n)$):** evalúa todos los subconjuntos posibles ($2^n$) sin podas para encontrar el máximo global y registra el total de subconjuntos evaluados en `ultimo_conteo_exhaustivo`.

* **Persistencia en CSV:**
  * Generación de archivo de ejemplo (`crear_csv_ejemplo`).
  * Carga desde CSV (`cargar_desde_csv`) con soporte para `utf-8-sig` y normalización de nombres de columnas (`nombre`, `inicio`, `fin`).
  * Guardado de la lista actual de actividades (`guardar_en_csv`) en formato `HH:MM`, creando carpetas intermedias si es necesario.

* **Visualización tipo Gantt (`graficar_horarios`):**
  * Muestra actividades ordenadas cronológicamente, destacando en color las seleccionadas y atenuando las descartadas.
  * Permite comparar lado a lado los resultados de Greedy y Búsqueda Exhaustiva y exportar la figura a PNG (`dpi=300`).

* **Benchmark integrado (`ejecutar_experimentos`):**
  * Compara tiempos de ejecución y cantidad de subconjuntos evaluados para $n \in [5, 10, 15, 18, 20, 22]$ usando una semilla fija (`random.Random(42)`).

---

## Requisitos

* **Python 3.8+** (usa anotaciones de tipo como `List`, `Tuple` y `Optional` del módulo `typing`).
* **Módulos de la librería estándar:** `csv`, `itertools`, `os`, `random`, `time`.
* **Dependencia opcional para gráficos:** `matplotlib`.

### Instalación de `matplotlib` (opcional)

Necesaria únicamente para la generación de diagramas de Gantt:

```bash
pip install matplotlib

```

> **Nota:** Si `matplotlib` no está instalado, el resto del programa funciona con normalidad y muestra un aviso al intentar graficar.

---

## Uso rápido

Guarda el código en un archivo (por ejemplo, `planificador.py`) y ejecútalo desde la terminal:

```bash
python planificador.py

```

### Menú interactivo de consola

Al iniciar, se presenta un menú con las siguientes opciones:

| Opción | Descripción |
| --- | --- |
| **1** | Ingresar una actividad manualmente (`nombre`, `inicio` y `fin` en `HH:MM` o minutos). |
| **2** | Cargar actividades desde un archivo CSV existente. |
| **3** | Generar `actividades_ejemplo.csv` (10 actividades con solapamientos) y cargarlo. |
| **4** | Mostrar las actividades cargadas actualmente en orden de ingreso. |
| **5** | Ejecutar el algoritmo Greedy y mostrar métricas y selección cronológica. |
| **6** | Ejecutar la Búsqueda Exhaustiva (solicita confirmación si $n > 22$). |
| **7** | Ejecutar ambos algoritmos y mostrar una comparación directa de selección y tiempo. |
| **8** | Generar y mostrar un diagrama de Gantt (con opción de guardar como `.png`). |
| **9** | Ejecutar el experimento comparativo de rendimiento para distintos tamaños $n$. |
| **10** | Limpiar la lista actual de actividades y restablecer selecciones previas. |
| **11** | Guardar la lista actual de actividades en un archivo CSV (`actividades_guardadas.csv` por defecto). |
| **0** | Salir del programa. |

---

## Formato de archivos CSV

Los archivos CSV deben incluir las columnas `nombre`, `inicio` y `fin` (no importa si hay mayúsculas o espacios alrededor del nombre de columna al cargar). Las horas pueden escribirse como `HH:MM` o como minutos desde las 00:00:

```csv
nombre,inicio,fin
Reunion Equipo,09:00,10:30
Cafe y Networking,08:30,09:15
Taller Python,10:00,12:00

```

Al usar `guardar_en_csv`, el archivo se escribe en codificación `utf-8` con cabecera `nombre,inicio,fin` y horas formateadas como `HH:MM`, de modo que puede recargarse directamente con `cargar_desde_csv`.

---

## Uso desde código Python

También puedes importar las clases y funciones en otro script o prueba:

```python
from planificador import (
    Actividad,
    Planificador,
    guardar_en_csv,
    cargar_desde_csv,
    graficar_horarios,
)

plan = Planificador()
plan.agregar(Actividad("Reunion", 540, 630))
plan.agregar(Actividad("Taller", 600, 720))
plan.agregar(Actividad("Presentacion", 630, 690))

seleccion_greedy = plan.greedy()
seleccion_exhaustiva = plan.exhaustivo()

print("Greedy:", [str(a) for a in seleccion_greedy])
print("Exhaustivo:", [str(a) for a in seleccion_exhaustiva])
print("Subconjuntos evaluados:", plan.ultimo_conteo_exhaustivo)

guardar_en_csv(plan, "salida/actividades.csv")
graficar_horarios(
    plan.actividades,
    seleccion_greedy=seleccion_greedy,
    seleccion_exhaustivo=seleccion_exhaustiva,
    guardar_png="salida/gantt.png",
    mostrar=False,
)

```

---

## Notas y consideraciones

* **Complejidad exponencial:** La búsqueda exhaustiva evalúa $2^n$ subconjuntos. Para $n = 22$ son `4,194,304` subconjuntos; valores mayores pueden tardar considerablemente.
* **Formato de horas en `minutos_a_hhmm`:** Los minutos se redondean al entero más cercano y se formatean como `HH:MM` (por ejemplo, `570` minutos corresponde a `09:30`).

```

```