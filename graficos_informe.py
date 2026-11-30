"""Figuras (PDF) y tablas (LaTeX) del informe a partir de los CSV que deja experimentos.py.

Uso: python graficos_informe.py [carpeta_de_salida]
"""
import csv
import math
import subprocess
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Patch
from matplotlib.ticker import FixedLocator, FuncFormatter, NullLocator

import planificador
from planificador import Actividad, Planificador, crear_csv_ejemplo, cargar_desde_csv, hhmm_a_minutos

RESULTADOS = Path("resultados")
SALIDA = Path(sys.argv[1]) if len(sys.argv) > 1 else RESULTADOS / "informe"

TINTA, TINTA_2, GRIS = "#2B2738", "#5C5672", "#8A8697"
REJILLA, EJE = "#E4E1DA", "#C9C5BC"
VERDE, LILA = "#2F9C78", "#7C66D6"
DESCARTADA, BORDE_DESCARTADA = "#ECE9E3", "#B9B4AA"
MENTA, CORAL, CORAL_FUERTE = "#BEEBD6", "#F2A79C", "#D8594C"
ANCHO = 6.3

try:
    lm = subprocess.run(["kpsewhich", "lmroman10-regular.otf"], capture_output=True, text=True).stdout.strip()
except FileNotFoundError:
    lm = ""
if lm:
    for archivo in Path(lm).parent.glob("lmroman10-*.otf"):
        font_manager.fontManager.addfont(str(archivo))
    familia = "LM Roman 10"
else:
    familia = "serif"

plt.rcParams.update({
    "font.family": familia, "mathtext.fontset": "cm", "font.size": 9,
    "text.color": TINTA, "axes.labelcolor": TINTA_2, "axes.edgecolor": EJE,
    "axes.spines.top": False, "axes.spines.right": False,
    "xtick.color": TINTA_2, "ytick.color": TINTA_2, "xtick.labelsize": 8, "ytick.labelsize": 8,
    "legend.fontsize": 8, "legend.frameon": False,
    "savefig.bbox": "tight", "savefig.pad_inches": 0.03,
})


def coma(x, decimales):
    return f"{x:.{decimales}f}".replace(".", ",")


def numero_log(y, _=None):
    if y >= 10000:
        return f"{y:,.0f}".replace(",", " ")
    if y >= 1:
        return f"{y:.0f}"
    return coma(y, max(0, -math.floor(math.log10(y) + 1e-9)))


def leer(nombre):
    with open(RESULTADOS / nombre, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def guardar(fig, nombre):
    fig.savefig(SALIDA / f"{nombre}.pdf")
    plt.close(fig)


def dia_de_ejemplo():
    plan = Planificador()
    for nombre, inicio, fin in [
        ("Turno de trabajo", "08:00", "13:00"), ("Cálculo", "08:30", "10:00"),
        ("Ayudantía", "10:00", "11:30"), ("Almuerzo", "12:00", "13:00"),
        ("Biblioteca", "13:00", "19:00"), ("Laboratorio", "13:30", "16:00"),
        ("Café con amigos", "15:30", "16:30"), ("Partido", "16:00", "18:30"),
    ]:
        plan.agregar(Actividad(nombre, hhmm_a_minutos(inicio), hhmm_a_minutos(fin)))
    return plan


def figura_dia():
    plan = dia_de_ejemplo()
    elegidas = set(plan.greedy())
    actividades = sorted(plan.actividades, key=lambda a: (a.inicio, a.fin))
    fig, ax = plt.subplots(figsize=(ANCHO, 2.55))
    for fila, act in enumerate(actividades):
        elegida = act in elegidas
        ax.barh(fila, act.fin - act.inicio, left=act.inicio, height=0.64,
                color=VERDE if elegida else DESCARTADA,
                edgecolor="white" if elegida else BORDE_DESCARTADA, linewidth=0.8)
        rango = f"{planificador.minutos_a_hhmm(act.inicio)} - {planificador.minutos_a_hhmm(act.fin)}"
        if act.fin - act.inicio >= 85:
            ax.text(act.inicio + 6, fila, rango, va="center", fontsize=7.5, color="white" if elegida else TINTA_2)
        else:
            ax.text(act.fin + 6, fila, rango, va="center", fontsize=7.5, color=TINTA_2)
    ax.set_yticks(range(len(actividades)), [a.nombre for a in actividades], fontsize=8.5, color=TINTA)
    ax.tick_params(axis="y", length=0)
    ax.invert_yaxis()
    horas = range(8 * 60, 19 * 60 + 1, 60)
    ax.set_xticks(list(horas), [f"{h // 60:02d}:00" for h in horas])
    ax.set_xlim(7.75 * 60, 19.25 * 60)
    ax.grid(axis="x", color=REJILLA, lw=0.6)
    ax.set_axisbelow(True)
    ax.spines["left"].set_visible(False)
    ax.legend(handles=[Patch(color=VERDE, label="elegida por el greedy"),
                       Patch(facecolor=DESCARTADA, edgecolor=BORDE_DESCARTADA, label="descartada")],
              ncol=2, loc="lower right", bbox_to_anchor=(1.0, 1.0), handlelength=1.4)
    guardar(fig, "dia_ejemplo")


def figura_gantt_del_programa():
    # La figura sale de graficar_horarios del programa; solo se achica el lienzo para que quepa en la hoja
    plan = Planificador()
    ruta = SALIDA / "actividades_ejemplo.csv"
    crear_csv_ejemplo(str(ruta))
    cargar_desde_csv(plan, str(ruta))
    ruta.unlink()
    subplots_original = plt.subplots
    plt.subplots = lambda *args, **kw: subplots_original(*args, **{**kw, "figsize": (7.2, 4.6)})
    try:
        planificador.graficar_horarios(plan.actividades, plan.greedy(), plan.exhaustivo(),
                                       guardar_png=str(SALIDA / "gantt_programa.pdf"), mostrar=False)
    finally:
        plt.subplots = subplots_original


def figura_tiempos():
    filas = leer("tiempos.csv")
    n = [int(f["n"]) for f in filas]
    greedy = [float(f["greedy_ms"]) for f in filas]
    exhaustiva = [float(f["exhaustiva_ms"]) for f in filas]
    referencia = [exhaustiva[-1] * 2.0 ** (k - n[-1]) for k in n]

    fig, ax = plt.subplots(figsize=(ANCHO, 3.0))
    ax.plot(n, referencia, color=GRIS, lw=1, ls=(0, (4, 3)), label=r"proporcional a $2^n$ (referencia)")
    ax.plot(n, exhaustiva, color=LILA, lw=1.8, marker="s", ms=3.6, label="búsqueda exhaustiva")
    ax.plot(n, greedy, color=VERDE, lw=1.8, marker="o", ms=3.6, label="greedy")
    ax.set_yscale("log")
    ax.yaxis.set_major_locator(FixedLocator([10.0 ** k for k in range(-3, 4)]))
    ax.yaxis.set_minor_locator(NullLocator())
    ax.yaxis.set_major_formatter(FuncFormatter(numero_log))
    ax.set_ylim(4e-4, 3e3)
    ax.set_xticks(range(2, n[-1] + 1, 2))
    ax.set_xlim(0.5, n[-1] + 3.2)
    ax.set_xlabel("cantidad de actividades ($n$)")
    ax.set_ylabel("tiempo (ms, escala logarítmica)")
    ax.grid(axis="y", color=REJILLA, lw=0.6)
    ax.annotate(f"{coma(exhaustiva[-1], 0)} ms", (n[-1], exhaustiva[-1]), xytext=(6, 0),
                textcoords="offset points", va="center", fontsize=8, color=TINTA)
    ax.annotate(f"{coma(greedy[-1], 4)} ms", (n[-1], greedy[-1]), xytext=(6, 0),
                textcoords="offset points", va="center", fontsize=8, color=TINTA)
    ax.legend(loc="upper left")
    guardar(fig, "tiempos")


def figura_greedy_grande():
    filas = leer("greedy_grande.csv")
    n = [int(f["n"]) for f in filas]
    ms = [float(f["greedy_ms"]) for f in filas]
    i = n.index(1000)
    referencia = [ms[i] * (k * math.log2(k)) / (n[i] * math.log2(n[i])) for k in n]

    fig, ax = plt.subplots(figsize=(4.6, 2.7))
    ax.plot(n, referencia, color=GRIS, lw=1, ls=(0, (4, 3)), label=r"proporcional a $n \log n$ (referencia)")
    ax.plot(n, ms, color=VERDE, lw=1.8, marker="o", ms=3.8, label="greedy")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.xaxis.set_major_locator(FixedLocator(n))
    ax.xaxis.set_minor_locator(NullLocator())
    ax.xaxis.set_major_formatter(FuncFormatter(numero_log))
    ax.yaxis.set_major_locator(FixedLocator([10.0 ** k for k in range(-3, 3)]))
    ax.yaxis.set_minor_locator(NullLocator())
    ax.yaxis.set_major_formatter(FuncFormatter(numero_log))
    ax.set_xlabel("cantidad de actividades ($n$, escala logarítmica)")
    ax.set_ylabel("tiempo (ms)")
    ax.grid(color=REJILLA, lw=0.6)
    ax.annotate(f"{coma(ms[-1], 1)} ms", (n[-1], ms[-1]), xytext=(-6, 4), textcoords="offset points",
                ha="right", va="bottom", fontsize=8, color=TINTA)
    ax.legend(loc="upper left")
    guardar(fig, "greedy_grande")


def figura_calidad():
    filas = leer("calidad.csv")
    casos = sum(int(filas[0][c]) for c in ("llega_al_optimo", "falta_1", "faltan_2_o_mas"))
    nombres = {"Greedy (termina primero)": "termina primero (greedy)",
               "La más corta": "la más corta primero", "Empieza primero": "empieza primero"}
    tramos = [("llega al óptimo", "llega_al_optimo", MENTA), ("le falta 1 actividad", "falta_1", CORAL),
              ("le faltan 2 o más", "faltan_2_o_mas", CORAL_FUERTE)]

    fig, ax = plt.subplots(figsize=(ANCHO, 1.75))
    izquierda = [0.0] * len(filas)
    for etiqueta, columna, color in tramos:
        anchos = [100 * int(f[columna]) / casos for f in filas]
        ax.barh(range(len(filas)), anchos, left=izquierda, height=0.58, color=color,
                edgecolor="white", linewidth=1.2, label=etiqueta)
        for k, ancho in enumerate(anchos):
            if ancho >= 5:
                ax.text(izquierda[k] + ancho / 2, k, f"{coma(ancho, 1)} %", ha="center", va="center",
                        fontsize=8, color=TINTA)
        izquierda = [a + b for a, b in zip(izquierda, anchos)]
    ax.set_yticks(range(len(filas)), [nombres[f["regla"]] for f in filas], fontsize=8.5, color=TINTA)
    ax.tick_params(axis="y", length=0)
    ax.invert_yaxis()
    ax.set_xlim(0, 100)
    ax.set_xticks(range(0, 101, 20), [f"{x} %" for x in range(0, 101, 20)])
    ax.set_xlabel(f"porcentaje de los {casos} días al azar")
    ax.spines["left"].set_visible(False)
    ax.legend(ncol=3, loc="lower center", bbox_to_anchor=(0.5, 1.0), handlelength=1.4)
    guardar(fig, "calidad")


def miles(x):
    return f"{x:,}".replace(",", "\\,")


def cifras(x, significativas):
    return round(x, significativas - 1 - math.floor(math.log10(abs(x))))


def ms(x):
    if x >= 10:
        return coma(x, 1)
    decimales = max(0, 1 - math.floor(math.log10(x)))
    return coma(cifras(x, 2), decimales)


def escribir_tabla(nombre, columnas, encabezado, filas):
    lineas = [f"\\begin{{tabular}}{{{columnas}}}", "\t\\hline", f"\t{encabezado} \\\\", "\t\\hline"]
    lineas += [f"\t{' & '.join(fila)} \\\\" for fila in filas]
    lineas += ["\t\\hline", "\\end{tabular}"]
    (SALIDA / f"{nombre}.tex").write_text("\n".join(lineas) + "\n", encoding="utf-8")


def tablas():
    filas = []
    for f in leer("tiempos.csv"):
        if int(f["n"]) not in (5, 10, 15, 18, 20, 22):
            continue
        assert f["greedy_cant"] == f["exhaustiva_cant"]
        greedy, exhaustiva, subconjuntos = float(f["greedy_ms"]), float(f["exhaustiva_ms"]), int(f["subconjuntos"])
        razon = exhaustiva / greedy
        filas.append([f["n"], miles(subconjuntos), f["greedy_cant"], coma(greedy, 4),
                      coma(exhaustiva, 1) if exhaustiva >= 10 else ms(exhaustiva),
                      coma(razon, 1) if razon < 10 else miles(int(cifras(razon, 3))),
                      coma(exhaustiva * 1000 / subconjuntos, 2)])
    escribir_tabla("tabla_tiempos", "rrcrrrc",
                   "$n$ & Subconjuntos & Elegidas & Greedy (ms) & Exhaustiva (ms) & Razón & $\\mu$s por subconjunto", filas)

    grande = leer("greedy_grande.csv")
    (SALIDA / "tabla_grande.tex").write_text(
        "\\begin{tabular}{l" + "r" * len(grande) + "}\n\t\\hline\n"
        + "\tActividades ($n$) & " + " & ".join(miles(int(f["n"])) if int(f["n"]) >= 10000 else f["n"] for f in grande) + " \\\\\n"
        + "\tTiempo (ms) & " + " & ".join(ms(float(f["greedy_ms"])) for f in grande) + " \\\\\n"
        + "\t\\hline\n\\end{tabular}\n", encoding="utf-8")

    nombres = {"Greedy (termina primero)": "Termina primero (greedy)",
               "La más corta": "La más corta primero", "Empieza primero": "Empieza primero"}
    filas = [[nombres[f["regla"]], f["llega_al_optimo"], f["falta_1"], f["faltan_2_o_mas"],
              coma(float(f["promedio_faltante"]), 3) if float(f["promedio_faltante"]) else "0"]
             for f in leer("calidad.csv")]
    escribir_tabla("tabla_calidad", "lcccc",
                   "Regla & Llega al óptimo & Le falta 1 & Le faltan 2 o más & Faltan en promedio", filas)


def main():
    SALIDA.mkdir(parents=True, exist_ok=True)
    figura_dia()
    figura_gantt_del_programa()
    figura_tiempos()
    figura_greedy_grande()
    figura_calidad()
    tablas()
    print(f"Figuras y tablas en '{SALIDA}'.")


if __name__ == "__main__":
    main()
