import csv
import os
import platform
import random
import statistics
import time

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

from planificador import Actividad, Planificador

CARPETA = "resultados"
TINTA, TINTA_2, REGLA = "#3A3450", "#5C5672", "#E6E0D5"
VERDE, LILA = "#2F9C78", "#7C66D6"
MENTA, CORAL, CORAL_FUERTE = "#BEEBD6", "#F2A79C", "#D8594C"

plt.rcParams.update({
    "font.family": ["Nunito", "DejaVu Sans"],
    "font.size": 15,
    "text.color": TINTA,
    "axes.labelcolor": TINTA_2,
    "axes.edgecolor": REGLA,
    "xtick.color": TINTA_2,
    "ytick.color": TINTA_2,
    "svg.fonttype": "none",
})


def plan_al_azar(n, rng):
    # Mismo generador que ejecutar_experimentos(): inicio entre 08:00 y 17:00, duración de 30 min a 3 h
    plan = Planificador()
    for i in range(n):
        inicio = rng.randint(480, 1020)
        plan.agregar(Actividad(f"Act_{i + 1}", inicio, inicio + rng.randint(30, 180)))
    return plan


def medir(funcion, repeticiones):
    tiempos = []
    for _ in range(repeticiones):
        t0 = time.perf_counter()
        funcion()
        tiempos.append((time.perf_counter() - t0) * 1000)
    return statistics.median(tiempos)


def experimento_tiempos(n_max=22):
    rng = random.Random(42)
    filas = []
    for n in range(1, n_max + 1):
        plan = plan_al_azar(n, rng)
        t_greedy = medir(plan.greedy, 50)
        t_exhaustiva = medir(plan.exhaustivo, 5 if n <= 18 else 3)
        filas.append({
            "n": n,
            "greedy_ms": t_greedy,
            "exhaustiva_ms": t_exhaustiva,
            "subconjuntos": plan.ultimo_conteo_exhaustivo,
            "greedy_cant": len(plan.greedy()),
            "exhaustiva_cant": len(plan.exhaustivo()),
        })
        print(f"n={n:2d}  greedy {t_greedy:9.4f} ms   exhaustiva {t_exhaustiva:10.3f} ms", flush=True)
    return filas


def experimento_greedy_grande():
    rng = random.Random(42)
    filas = []
    for n in [10, 100, 1_000, 10_000, 100_000]:
        plan = plan_al_azar(n, rng)
        filas.append({"n": n, "greedy_ms": medir(plan.greedy, 5)})
        print(f"n={n:6d}  greedy {filas[-1]['greedy_ms']:9.3f} ms", flush=True)
    return filas


def regla_simple(plan, clave):
    # Toma, en el orden de la clave, cada actividad compatible con todas las ya tomadas
    tomadas = []
    for act in sorted(plan.actividades, key=clave):
        if all(act.es_compatible(otra) for otra in tomadas):
            tomadas.append(act)
    return tomadas


def experimento_calidad(casos=1000):
    rng = random.Random(2026)
    reglas = {
        "Greedy (termina primero)": lambda plan: plan.greedy(),
        "La más corta": lambda plan: regla_simple(plan, lambda a: (a.fin - a.inicio, a.inicio)),
        "Empieza primero": lambda plan: regla_simple(plan, lambda a: (a.inicio, a.fin)),
    }
    faltan = {nombre: [] for nombre in reglas}
    for _ in range(casos):
        plan = plan_al_azar(rng.randint(4, 12), rng)
        optimo = len(plan.exhaustivo())
        for nombre, regla in reglas.items():
            seleccion = regla(plan)
            assert plan.es_valida(seleccion)
            faltan[nombre].append(optimo - len(seleccion))
    return faltan


def miles(x):
    return f"{x:,.0f}".replace(",", " ")


def decimal(x, digitos):
    return f"{x:.{digitos}f}".replace(".", ",")


def graficar_tiempos(filas):
    fig, ax = plt.subplots(figsize=(13, 5))
    n = [f["n"] for f in filas]
    lg, = ax.plot(n, [f["greedy_ms"] for f in filas], color=VERDE, lw=2.6, marker="o", ms=6, label="Greedy")
    le, = ax.plot(n, [f["exhaustiva_ms"] for f in filas], color=LILA, lw=2.6, marker="o", ms=6, label="Búsqueda exhaustiva")
    lg.set_gid("linea-greedy")
    le.set_gid("linea-exhaustiva")
    ax.set_yscale("log")
    ax.yaxis.set_major_formatter(FuncFormatter(lambda y, _: decimal(y, max(0, -int(f"{y:e}".split("e")[1])))))
    ax.set_xticks(range(2, n[-1] + 1, 2))
    ax.set_xlabel("cantidad de actividades (n)")
    ax.set_ylabel("tiempo (ms, escala logarítmica)")
    ax.grid(axis="y", color=REGLA, lw=1)
    ax.spines[["top", "right"]].set_visible(False)
    ultimo = filas[-1]
    ax.annotate(f"{decimal(ultimo['exhaustiva_ms'] / 1000, 2)} s", (ultimo["n"], ultimo["exhaustiva_ms"]),
                xytext=(10, 0), textcoords="offset points", va="center", color=TINTA, fontweight="bold", gid="dato-exhaustiva")
    ax.annotate(f"{decimal(ultimo['greedy_ms'], 3)} ms", (ultimo["n"], ultimo["greedy_ms"]),
                xytext=(10, 0), textcoords="offset points", va="center", color=TINTA, fontweight="bold", gid="dato-greedy")
    leyenda = ax.legend(frameon=False, loc="upper left")
    for linea, texto, nombre in zip(leyenda.legend_handles, leyenda.get_texts(), ["greedy", "exhaustiva"]):
        linea.set_gid(f"leyenda-linea-{nombre}")
        texto.set_gid(f"leyenda-texto-{nombre}")
    fig.tight_layout()
    return fig


def graficar_greedy_grande(filas):
    fig, ax = plt.subplots(figsize=(8, 4.6))
    ax.plot([f["n"] for f in filas], [f["greedy_ms"] for f in filas], color=VERDE, lw=2.6, marker="o", ms=6)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("cantidad de actividades (n, escala logarítmica)")
    ax.set_ylabel("tiempo de greedy (ms)")
    ax.grid(color=REGLA, lw=1)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    return fig


def graficar_calidad(faltan, casos):
    fig, ax = plt.subplots(figsize=(13, 4.4))
    nombres = list(faltan)
    tramos = [("llega al óptimo", lambda d: d == 0, MENTA), ("le falta 1", lambda d: d == 1, CORAL),
              ("le faltan 2 o más", lambda d: d >= 2, CORAL_FUERTE)]
    izquierda = [0.0] * len(nombres)
    for j, (etiqueta, condicion, color) in enumerate(tramos):
        anchos = [100 * sum(map(condicion, faltan[nombre])) / casos for nombre in nombres]
        barras = ax.barh(nombres, anchos, left=izquierda, height=0.56, color=color, edgecolor="white", linewidth=2, label=etiqueta)
        for k, (barra, ancho) in enumerate(zip(barras, anchos)):
            barra.set_gid(f"tramo-{k}-{j}")
            if ancho >= 7:
                ax.text(izquierda[k] + ancho / 2, k, f"{decimal(ancho, 1)} %", ha="center", va="center",
                        color=TINTA, fontweight="bold", fontsize=15, gid=f"cifra-{k}-{j}")
        izquierda = [i + a for i, a in zip(izquierda, anchos)]
    ax.invert_yaxis()
    ax.set_xlim(0, 100)
    ax.set_xlabel(f"porcentaje de {miles(casos)} días al azar (de 4 a 12 actividades)")
    ax.tick_params(axis="y", length=0, labelsize=16, labelcolor=TINTA)
    ax.spines[["top", "right", "left"]].set_visible(False)
    leyenda = ax.legend(frameon=False, ncol=3, loc="lower center", bbox_to_anchor=(0.5, 1.0))
    for j, (parche, texto) in enumerate(zip(leyenda.legend_handles, leyenda.get_texts())):
        parche.set_gid(f"leyenda-parche-{j}")
        texto.set_gid(f"leyenda-texto-{j}")
    fig.tight_layout()
    return fig


def guardar(fig, nombre):
    fig.savefig(os.path.join(CARPETA, f"{nombre}.png"), dpi=200, facecolor="white")
    fig.savefig(os.path.join(CARPETA, f"{nombre}.svg"), transparent=True)
    plt.close(fig)


def escribir_csv(nombre, filas):
    with open(os.path.join(CARPETA, nombre), "w", newline="", encoding="utf-8") as f:
        escritor = csv.DictWriter(f, fieldnames=list(filas[0]))
        escritor.writeheader()
        escritor.writerows(filas)


def main():
    os.makedirs(CARPETA, exist_ok=True)
    print(f"Python {platform.python_version()} en {platform.system()} ({platform.machine()})\n")

    tiempos = experimento_tiempos()
    escribir_csv("tiempos.csv", tiempos)
    guardar(graficar_tiempos(tiempos), "tiempos")

    grande = experimento_greedy_grande()
    escribir_csv("greedy_grande.csv", grande)
    guardar(graficar_greedy_grande(grande), "greedy_grande")

    casos = 1000
    faltan = experimento_calidad(casos)
    resumen = []
    for nombre, lista in faltan.items():
        resumen.append({
            "regla": nombre,
            "llega_al_optimo": sum(d == 0 for d in lista),
            "falta_1": sum(d == 1 for d in lista),
            "faltan_2_o_mas": sum(d >= 2 for d in lista),
            "promedio_faltante": round(statistics.mean(lista), 3),
        })
    escribir_csv("calidad.csv", resumen)
    guardar(graficar_calidad(faltan, casos), "calidad")

    print()
    for fila in resumen:
        print(f"{fila['regla']:<26} óptimo en {fila['llega_al_optimo']:4d} de {casos}   "
              f"faltan en promedio {fila['promedio_faltante']}")
    print(f"\nResultados en la carpeta '{CARPETA}'.")


if __name__ == "__main__":
    main()
