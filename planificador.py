import csv
import itertools
import os
import random
import time
from typing import List, Tuple, Optional

# Intentamos importar matplotlib; si no esta instalado, avisamos de forma controlada
try:
    import matplotlib.pyplot as plt
    import matplotlib.patches as mpatches
    MATPLOTLIB_DISPONIBLE = True
except ImportError:
    MATPLOTLIB_DISPONIBLE = False


def minutos_a_hhmm(minutos: float) -> str:
    # Convierte minutos desde las 00:00 (ej. 570) a formato 'HH:MM' (ej. '09:30')
    total_minutos = int(round(minutos))
    horas = total_minutos // 60
    mins = total_minutos % 60
    return f"{horas:02d}:{mins:02d}"


def hhmm_a_minutos(texto: str) -> float:
    # Convierte una cadena 'HH:MM' o un numero (minutos) a float
    # Lanza ValueError si el formato no es valido
    texto = texto.strip()
    if ":" in texto:
        partes = texto.split(":")
        if len(partes) != 2:
            raise ValueError(f"Formato de hora inválido: '{texto}'. Use HH:MM o minutos.")
        horas = int(partes[0])
        mins = int(partes[1])
        if horas < 0 or mins < 0 or mins >= 60:
            raise ValueError(f"Valores de hora fuera de rango en '{texto}'.")
        return float(horas * 60 + mins)
    return float(texto)


class Actividad:
    # Representa una actividad con nombre, hora de inicio y hora de termino (en minutos)

    def __init__(self, nombre: str, inicio: float, fin: float):
        if not nombre or not str(nombre).strip():
            raise ValueError("El nombre de la actividad no puede estar vacío.")
        try:
            inicio_num = float(inicio)
            fin_num = float(fin)
        except (TypeError, ValueError) as exc:
            raise ValueError("Las horas de inicio y término deben ser valores numéricos.") from exc

        if fin_num <= inicio_num:
            raise ValueError(
                f"La hora de término ({fin_num}) debe ser estrictamente mayor que la de inicio ({inicio_num})."
            )

        self.nombre: str = str(nombre).strip()
        self.inicio: float = inicio_num
        self.fin: float = fin_num

    def es_compatible(self, otra: "Actividad") -> bool:
        # Convencion acordada: dos actividades son compatibles si una empieza
        # cuando la otra ya termino o en el mismo instante (ej. fin == 10:00 e inicio == 10:00)
        return self.fin <= otra.inicio or otra.fin <= self.inicio

    def __str__(self) -> str:
        return f"{self.nombre}: {minutos_a_hhmm(self.inicio)} - {minutos_a_hhmm(self.fin)}"

    def __repr__(self) -> str:
        return f"Actividad('{self.nombre}', {self.inicio}, {self.fin})"


class Planificador:
    # Gestiona un conjunto de actividades y resuelve la seleccion maxima sin solapamientos

    def __init__(self):
        # Mantiene las actividades en el orden exacto en que fueron ingresadas
        self._actividades: List[Actividad] = []
        self.ultimo_conteo_exhaustivo: int = 0

    @property
    def actividades(self) -> List[Actividad]:
        # Devuelve una copia de la lista original para evitar modificaciones externas
        return list(self._actividades)

    def limpiar(self) -> None:
        self._actividades.clear()
        self.ultimo_conteo_exhaustivo = 0

    def agregar(self, actividad: Actividad) -> None:
        if not isinstance(actividad, Actividad):
            raise TypeError("Solo se pueden agregar instancias de la clase Actividad.")
        self._actividades.append(actividad)

    @staticmethod
    def es_valida(seleccion: List[Actividad]) -> bool:
        # Comprueba que ninguna actividad en la seleccion se solape con otra
        # Ordena una copia por inicio en O(k log k) y verifica adyacentes en O(k)
        if len(seleccion) <= 1:
            return True
        ordenadas = sorted(seleccion, key=lambda act: act.inicio)
        for i in range(len(ordenadas) - 1):
            if ordenadas[i].fin > ordenadas[i + 1].inicio:
                return False
        return True

    def greedy(self) -> List[Actividad]:
        # Algoritmo voraz (Greedy) por hora de finalizacion mas temprana
        # Complejidad: O(n log n)
        # No modifica self._actividades
        if not self._actividades:
            return []

        # 1. Ordenar copia por hora de termino (y por inicio como desempate determinista)
        ordenadas = sorted(self._actividades, key=lambda act: (act.fin, act.inicio))

        # 2. Tomar la primera
        seleccionadas: List[Actividad] = [ordenadas[0]]
        ultima_elegida = ordenadas[0]

        # 3. Recorrer el resto y elegir compatibles
        for candidata in ordenadas[1:]:
            if candidata.inicio >= ultima_elegida.fin:
                seleccionadas.append(candidata)
                ultima_elegida = candidata

        # Devolvemos en orden cronologico
        return sorted(seleccionadas, key=lambda act: (act.inicio, act.fin))

    def exhaustivo(self) -> List[Actividad]:
        # Busqueda exhaustiva de todos los subconjuntos posibles (2^n) sin podas
        # Complejidad: O(2^n * n)
        # Guarda en self.ultimo_conteo_exhaustivo la cantidad total de subconjuntos evaluados
        n = len(self._actividades)
        self.ultimo_conteo_exhaustivo = 0

        if n == 0:
            return []

        # Ordenamos una copia por inicio una sola vez al comienzo:
        # Asi cualquier subconjunto generado con itertools.combinations conserva el orden por inicio.
        ordenadas_por_inicio = sorted(self._actividades, key=lambda act: (act.inicio, act.fin))

        mejor_subconjunto: Tuple[Actividad, ...] = ()

        # Recorremos todos los tamanos r de 0 a n (2^n subconjuntos en total)
        for r in range(n + 1):
            for subconjunto in itertools.combinations(ordenadas_por_inicio, r):
                self.ultimo_conteo_exhaustivo += 1

                # Verificacion lineal O(r) aprovechando que subconjunto ya esta ordenado por inicio
                valido = True
                for i in range(r - 1):
                    if subconjunto[i].fin > subconjunto[i + 1].inicio:
                        valido = False
                        break

                if valido and r > len(mejor_subconjunto):
                    mejor_subconjunto = subconjunto

        return list(mejor_subconjunto)


# VISUALIZACION CON MATPLOTLIB (DIAGRAMA DE GANTT)

def graficar_horarios(
    todas: List[Actividad],
    seleccion_greedy: Optional[List[Actividad]] = None,
    seleccion_exhaustivo: Optional[List[Actividad]] = None,
    guardar_png: Optional[str] = None,
    mostrar: bool = True
) -> None:
    # Genera un diagrama tipo Gantt con matplotlib (barh).
    # Si se entregan ambas selecciones, las muestra lado a lado en una sola figura.
    if not MATPLOTLIB_DISPONIBLE:
        print("\n[Aviso] matplotlib no está instalado. Instálalo con: pip install matplotlib")
        return

    if not todas:
        print("\n[Aviso] No hay actividades para graficar.")
        return

    # Ordenamos cronologicamente para que el grafico sea facil de leer de arriba hacia abajo
    actividades_ord = sorted(todas, key=lambda a: (a.inicio, a.fin))
    nombres = [f"{a.nombre}\n({minutos_a_hhmm(a.inicio)}-{minutos_a_hhmm(a.fin)})" for a in actividades_ord]
    y_pos = list(range(len(actividades_ord)))

    paneles = []
    if seleccion_greedy is not None:
        paneles.append(("Algoritmo Greedy", set(seleccion_greedy), "#2E86AB"))
    if seleccion_exhaustivo is not None:
        paneles.append(("Búsqueda Exhaustiva", set(seleccion_exhaustivo), "#28965A"))

    if not paneles:
        paneles.append(("Actividades registradas", set(), "#7F8C8D"))

    num_paneles = len(paneles)
    alto_figura = max(4.5, len(actividades_ord) * 0.55)
    ancho_figura = 7.5 * num_paneles

    fig, axes = plt.subplots(1, num_paneles, figsize=(ancho_figura, alto_figura), sharey=True)
    if num_paneles == 1:
        axes = [axes]

    min_tiempo = min(a.inicio for a in actividades_ord)
    max_tiempo = max(a.fin for a in actividades_ord)
    margen = max(15, (max_tiempo - min_tiempo) * 0.05)

    for ax, (titulo_algo, conjunto_sel, color_sel) in zip(axes, paneles):
        for idx, act in enumerate(actividades_ord):
            es_elegida = act in conjunto_sel
            color = color_sel if es_elegida else "#D0D3D4"
            borde = "#1B4F72" if es_elegida else "#909497"
            alpha = 0.95 if es_elegida else 0.65

            ax.barh(
                y=idx,
                width=act.fin - act.inicio,
                left=act.inicio,
                height=0.6,
                color=color,
                edgecolor=borde,
                linewidth=1.2,
                alpha=alpha
            )

        ax.set_title(f"{titulo_algo}\nSeleccionadas: {len(conjunto_sel)} / {len(todas)}", fontsize=11, fontweight="bold")
        ax.set_xlabel("Hora del día", fontsize=10)
        ax.set_xlim(min_tiempo - margen, max_tiempo + margen)
        ax.grid(axis="x", linestyle="--", alpha=0.5)

        # Formatear marcas del eje X como HH:MM
        ticks = ax.get_xticks()
        ax.set_xticks(ticks)
        ax.set_xticklabels([minutos_a_hhmm(t) for t in ticks], rotation=30, ha="right", fontsize=8)

        parche_sel = mpatches.Patch(color=color_sel, label="Seleccionada")
        parche_desc = mpatches.Patch(color="#D0D3D4", label="Descartada")
        ax.legend(handles=[parche_sel, parche_desc], loc="lower right", fontsize=8)

    axes[0].set_yticks(y_pos)
    axes[0].set_yticklabels(nombres, fontsize=9)
    axes[0].invert_yaxis()  # Primera actividad arriba

    plt.tight_layout()

    if guardar_png:
        plt.savefig(guardar_png, dpi=300, bbox_inches="tight")
        print(f"Gráfico guardado exitosamente en: {guardar_png}")

    if mostrar:
        plt.show()
    else:
        plt.close(fig)


# UTILIDADES CSV Y EXPERIMENTACION

def crear_csv_ejemplo(ruta: str = "actividades_ejemplo.csv") -> None:
    # Crea un CSV de ejemplo con actividades desordenadas y solapamientos interesantes
    datos = [
        ("Reunión Equipo", "09:00", "10:30"),
        ("Café y Networking", "08:30", "09:15"),
        ("Taller Python", "10:00", "12:00"),
        ("Charla IA", "10:30", "11:30"),
        ("Almuerzo", "12:00", "13:00"),
        ("Revisión Código", "11:30", "12:30"),
        ("Diseño Arquitectura", "13:00", "14:30"),
        ("Mentoría", "13:30", "14:00"),
        ("Cierre Sprint", "14:30", "15:30"),
        ("Demo Cliente", "14:00", "16:00"),
    ]
    with open(ruta, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["nombre", "inicio", "fin"])
        writer.writerows(datos)
    print(f"Archivo de ejemplo generado: '{ruta}' ({len(datos)} actividades).")


def cargar_desde_csv(planificador: Planificador, ruta: str) -> int:
    # Lee un CSV con columnas nombre,inicio,fin y agrega las actividades al planificador
    if not os.path.exists(ruta):
        raise FileNotFoundError(f"No se encontró el archivo '{ruta}'.")

    agregadas = 0
    with open(ruta, mode="r", encoding="utf-8-sig") as f:
        lector = csv.DictReader(f)
        if not lector.fieldnames or not {"nombre", "inicio", "fin"}.issubset(
            {col.strip().lower() for col in lector.fieldnames}
        ):
            raise ValueError("El CSV debe contener las columnas: nombre,inicio,fin")

        # Normalizar mapeo de columnas por si hay espacios o mayusculas
        mapa_cols = {col.strip().lower(): col for col in lector.fieldnames}

        for num_fila, fila in enumerate(lector, start=2):
            nombre = fila[mapa_cols["nombre"]]
            inicio_min = hhmm_a_minutos(fila[mapa_cols["inicio"]])
            fin_min = hhmm_a_minutos(fila[mapa_cols["fin"]])
            act = Actividad(nombre, inicio_min, fin_min)
            planificador.agregar(act)
            agregadas += 1

    return agregadas


def guardar_en_csv(planificador: Planificador, ruta: str = "actividades_guardadas.csv") -> int:
    # Guarda la lista actual de actividades del planificador en un archivo CSV
    # Usa formato HH:MM para que el archivo pueda recargarse con cargar_desde_csv
    if not isinstance(planificador, Planificador):
        raise TypeError("Se esperaba una instancia de Planificador.")

    ruta_limpia = str(ruta).strip()
    if not ruta_limpia:
        raise ValueError("La ruta del archivo CSV no puede estar vacía.")

    carpeta = os.path.dirname(ruta_limpia)
    if carpeta:
        os.makedirs(carpeta, exist_ok=True)

    actividades_actuales = planificador.actividades
    with open(ruta_limpia, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["nombre", "inicio", "fin"])
        for act in actividades_actuales:
            writer.writerow([
                act.nombre,
                minutos_a_hhmm(act.inicio),
                minutos_a_hhmm(act.fin)
            ])

    return len(actividades_actuales)


def ejecutar_experimentos() -> None:
    # Ejecuta pruebas automaticas con distintos tamanos de entrada (n) para comparar
    # cantidad seleccionada, subconjuntos evaluados y tiempos de ejecucion

    print("\n" + "=" * 78)
    print("EXPERIMENTO COMPARATIVO: GREEDY vs. BÚSQUEDA EXHAUSTIVA")
    print("=" * 78)
    print(f"{'n':>4} | {'Greedy (cant)':>13} | {'Tiempo Greedy':>14} | {'Exhaus. (cant)':>14} | {'Subconjuntos':>13} | {'Tiempo Exhaus.':>14}")
    print("-" * 78)

    rng = random.Random(42)  # Semilla fija para reproducibilidad

    for n in [5, 10, 15, 18, 20, 22]:
        plan = Planificador()
        for i in range(n):
            inicio = rng.randint(480, 1020)  # Entre 08:00 y 17:00
            duracion = rng.randint(30, 180)  # Entre 30 min y 3 horas
            plan.agregar(Actividad(f"Act_{i+1}", inicio, inicio + duracion))

        t0 = time.perf_counter()
        res_g = plan.greedy()
        t_greedy = (time.perf_counter() - t0) * 1000  # ms

        t0 = time.perf_counter()
        res_e = plan.exhaustivo()
        t_exh = (time.perf_counter() - t0) * 1000  # ms

        assert plan.es_valida(res_g) and plan.es_valida(res_e)
        assert len(res_g) == len(res_e)

        print(
            f"{n:4d} | {len(res_g):13d} | {t_greedy:11.4f} ms | "
            f"{len(res_e):14d} | {plan.ultimo_conteo_exhaustivo:13,d} | {t_exh:11.4f} ms"
        )
    print("=" * 78)
    print("Nota: Observe cómo ambos encuentran siempre el mismo óptimo de actividades,")
    print("mientras que los subconjuntos evaluados se duplican con cada actividad extra (2^n).\n")


# INTERFAZ POR CONSOLA

def leer_entero(mensaje: str, minimo: Optional[int] = None, maximo: Optional[int] = None) -> int:
    while True:
        try:
            valor = int(input(mensaje).strip())
            if minimo is not None and valor < minimo:
                print(f"  [Error] El valor debe ser mayor o igual a {minimo}.")
                continue
            if maximo is not None and valor > maximo:
                print(f"  [Error] El valor debe ser menor o igual a {maximo}.")
                continue
            return valor
        except ValueError:
            print("  [Error] Entrada inválida. Por favor ingrese un número entero.")


def mostrar_resultados(nombre_algo: str, seleccion: List[Actividad], tiempo_seg: float, plan: Planificador, subconjuntos: Optional[int] = None) -> None:
    print(f"\n--- Resultados: {nombre_algo} ---")
    print(f"Cantidad seleccionada : {len(seleccion)} de {len(plan.actividades)} actividades")
    print(f"Tiempo de ejecución   : {tiempo_seg * 1000:.4f} ms ({tiempo_seg:.6f} s)")
    if subconjuntos is not None:
        print(f"Subconjuntos evaluados: {subconjuntos:,d}")
    print(f"¿Selección válida?    : {'Sí (sin solapamientos)' if plan.es_valida(seleccion) else 'NO (error)'}")
    print("Actividades seleccionadas (orden cronológico):")
    for i, act in enumerate(seleccion, start=1):
        print(f"  {i}. {act}")


def main() -> None:
    planificador = Planificador()
    ultima_sel_greedy: Optional[List[Actividad]] = None
    ultima_sel_exhaustivo: Optional[List[Actividad]] = None

    while True:
        print("------------------------------------------------")
        print("      PLANIFICADOR DE ACTIVIDADES (PYTHON)    ")
        print("------------------------------------------------")
        print(f"Actividades cargadas actualmente: {len(planificador.actividades)}")
        print("1. Ingresar una actividad manualmente")
        print("2. Cargar actividades desde archivo CSV")
        print("3. Generar CSV de ejemplo y cargarlo")
        print("4. Ver actividades ingresadas")
        print("5. Ejecutar algoritmo Greedy")
        print("6. Ejecutar Búsqueda Exhaustiva")
        print("7. Ejecutar AMBOS y comparar resultados")
        print("8. Visualizar diagrama de horarios (Gantt)")
        print("9. Ejecutar experimentos de rendimiento (distintos n)")
        print("10. Limpiar lista de actividades")
        print("11. Guardar actividades actuales en archivo CSV")
        print("0. Salir")

        opcion = leer_entero("\nSeleccione una opción: ", minimo=0, maximo=11)

        if opcion == 0:
            print("Saliendo del planificador. ¡Hasta pronto!")
            break

        elif opcion == 1:
            while True:
                try:
                    nombre = input("Nombre de la actividad: ").strip()
                    inicio_str = input("Hora de inicio (HH:MM o minutos desde 00:00): ")
                    fin_str = input("Hora de término (HH:MM o minutos desde 00:00): ")
                    act = Actividad(nombre, hhmm_a_minutos(inicio_str), hhmm_a_minutos(fin_str))
                    planificador.agregar(act)
                    ultima_sel_greedy = None
                    ultima_sel_exhaustivo = None
                    print(f"  -> Agregada: {act}")
                    break
                except ValueError as e:
                    print(f"  [Error] {e}. Intente nuevamente.")

        elif opcion == 2:
            try:
                ruta = input("Ruta del archivo CSV (ej. actividades.csv): ").strip()
                cantidad = cargar_desde_csv(planificador, ruta)
                ultima_sel_greedy = None
                ultima_sel_exhaustivo = None
                print(f"  -> Se cargaron {cantidad} actividades correctamente.")
            except Exception as e:
                print(f"  [Error al cargar CSV] {e}")

        elif opcion == 3:
            try:
                ruta_ejemplo = "actividades_ejemplo.csv"
                crear_csv_ejemplo(ruta_ejemplo)
                planificador.limpiar()
                cantidad = cargar_desde_csv(planificador, ruta_ejemplo)
                ultima_sel_greedy = None
                ultima_sel_exhaustivo = None
                print(f"  -> {cantidad} actividades de ejemplo cargadas en el planificador.")
            except Exception as e:
                print(f"  [Error] {e}")

        elif opcion == 4:
            acts = planificador.actividades
            if not acts:
                print("\nNo hay actividades registradas aún.")
            else:
                print("\nActividades registradas (en orden de ingreso):")
                for i, act in enumerate(acts, start=1):
                    print(f"  {i}. {act}")

        elif opcion == 5:
            if not planificador.actividades:
                print("\n[Aviso] Agregue actividades primero.")
                continue
            t0 = time.perf_counter()
            ultima_sel_greedy = planificador.greedy()
            t1 = time.perf_counter()
            mostrar_resultados("Algoritmo Greedy", ultima_sel_greedy, t1 - t0, planificador)

        elif opcion == 6:
            n = len(planificador.actividades)
            if n == 0:
                print("\n[Aviso] Agregue actividades primero.")
                continue
            if n > 22:
                print(f"\n[ADVERTENCIA] Hay {n} actividades ({2**n:,d} subconjuntos).")
                print("La búsqueda exhaustiva puede tardar varios segundos o minutos.")
                conf = input("¿Desea continuar de todas formas? (s/n): ").strip().lower()
                if conf != "s":
                    print("Operación cancelada.")
                    continue

            t0 = time.perf_counter()
            ultima_sel_exhaustivo = planificador.exhaustivo()
            t1 = time.perf_counter()
            mostrar_resultados(
                "Búsqueda Exhaustiva",
                ultima_sel_exhaustivo,
                t1 - t0,
                planificador,
                subconjuntos=planificador.ultimo_conteo_exhaustivo
            )

        elif opcion == 7:
            n = len(planificador.actividades)
            if n == 0:
                print("\n[Aviso] Agregue actividades primero.")
                continue
            if n > 22:
                print(f"\n[ADVERTENCIA] Hay {n} actividades ({2**n:,d} subconjuntos).")
                conf = input("La búsqueda exhaustiva tardará bastante. ¿Continuar? (s/n): ").strip().lower()
                if conf != "s":
                    continue

            t0 = time.perf_counter()
            ultima_sel_greedy = planificador.greedy()
            t_greedy = time.perf_counter() - t0

            t0 = time.perf_counter()
            ultima_sel_exhaustivo = planificador.exhaustivo()
            t_exh = time.perf_counter() - t0

            mostrar_resultados("Algoritmo Greedy", ultima_sel_greedy, t_greedy, planificador)
            mostrar_resultados(
                "Búsqueda Exhaustiva",
                ultima_sel_exhaustivo,
                t_exh,
                planificador,
                subconjuntos=planificador.ultimo_conteo_exhaustivo
            )

            print("\n--- Comparación Directa ---")
            print(f"Actividades seleccionadas -> Greedy: {len(ultima_sel_greedy)} | Exhaustivo: {len(ultima_sel_exhaustivo)}")
            if t_greedy > 0:
                print(f"Factor de aceleración     -> Greedy fue {t_exh / t_greedy:,.1f}x más rápido")

        elif opcion == 8:
            if not planificador.actividades:
                print("\n[Aviso] No hay actividades para visualizar.")
                continue
            # Si aun no se ejecutaron, los calculamos automaticamente si n <= 22
            if ultima_sel_greedy is None:
                ultima_sel_greedy = planificador.greedy()
            if ultima_sel_exhaustivo is None and len(planificador.actividades) <= 22:
                ultima_sel_exhaustivo = planificador.exhaustivo()

            guardar = input("¿Desea guardar la imagen como PNG? (s/n): ").strip().lower()
            ruta_png = None
            if guardar == "s":
                ruta_png = input("Nombre del archivo (ej. horarios.png): ").strip() or "horarios.png"

            graficar_horarios(
                planificador.actividades,
                seleccion_greedy=ultima_sel_greedy,
                seleccion_exhaustivo=ultima_sel_exhaustivo,
                guardar_png=ruta_png,
                mostrar=True
            )

        elif opcion == 9:
            ejecutar_experimentos()

        elif opcion == 10:
            planificador.limpiar()
            ultima_sel_greedy = None
            ultima_sel_exhaustivo = None
            print("Lista de actividades vaciada.")

        elif opcion == 11:
            if not planificador.actividades:
                print("\n[Aviso] No hay actividades para guardar.")
                continue
            try:
                ruta_salida = input("Ruta del archivo CSV (ej. actividades_guardadas.csv): ").strip() or "actividades_guardadas.csv"
                cantidad = guardar_en_csv(planificador, ruta_salida)
                print(f"  -> Se guardaron {cantidad} actividades en '{ruta_salida}'.")
            except Exception as e:
                print(f"  [Error al guardar CSV] {e}")


if __name__ == "__main__":
    main()