import os
import random
import tempfile
import unittest

from planificador import (
    Actividad,
    Planificador,
    cargar_desde_csv,
    guardar_en_csv,
    hhmm_a_minutos,
    minutos_a_hhmm,
)


def plan_con(*intervalos):
    plan = Planificador()
    for k, (inicio, fin) in enumerate(intervalos, start=1):
        plan.agregar(Actividad(f"A{k}", inicio, fin))
    return plan


def dia_de_ejemplo():
    # El día que usamos en la presentación
    plan = Planificador()
    for nombre, inicio, fin in [
        ("Turno de trabajo", "08:00", "13:00"),
        ("Cálculo", "08:30", "10:00"),
        ("Ayudantía", "10:00", "11:30"),
        ("Almuerzo", "12:00", "13:00"),
        ("Biblioteca", "13:00", "19:00"),
        ("Laboratorio", "13:30", "16:00"),
        ("Café con amigos", "15:30", "16:30"),
        ("Partido", "16:00", "18:30"),
    ]:
        plan.agregar(Actividad(nombre, hhmm_a_minutos(inicio), hhmm_a_minutos(fin)))
    return plan


class PruebasHoras(unittest.TestCase):
    def test_hhmm_a_minutos(self):
        self.assertEqual(hhmm_a_minutos("09:30"), 570)
        self.assertEqual(hhmm_a_minutos("00:00"), 0)
        self.assertEqual(hhmm_a_minutos(" 15:30 "), 930)
        self.assertEqual(hhmm_a_minutos("930"), 930)

    def test_minutos_a_hhmm(self):
        self.assertEqual(minutos_a_hhmm(570), "09:30")
        self.assertEqual(minutos_a_hhmm(0), "00:00")
        self.assertEqual(minutos_a_hhmm(989.6), "16:30")

    def test_ida_y_vuelta(self):
        for minutos in range(0, 24 * 60):
            self.assertEqual(hhmm_a_minutos(minutos_a_hhmm(minutos)), minutos)

    def test_formatos_invalidos(self):
        for texto in ["10:60", "9:30:00", "-1:00", "abc", ""]:
            with self.assertRaises(ValueError, msg=texto):
                hhmm_a_minutos(texto)


class PruebasActividad(unittest.TestCase):
    def test_creacion(self):
        cafe = Actividad("  Café con amigos ", 930, 990)
        self.assertEqual((cafe.nombre, cafe.inicio, cafe.fin), ("Café con amigos", 930, 990))
        self.assertEqual(str(cafe), "Café con amigos: 15:30 - 16:30")

    def test_datos_invalidos(self):
        casos = [("", 0, 10), ("   ", 0, 10), ("X", 10, 10), ("X", 20, 10), ("X", "a", 10), ("X", None, 10)]
        for nombre, inicio, fin in casos:
            with self.assertRaises(ValueError, msg=(nombre, inicio, fin)):
                Actividad(nombre, inicio, fin)

    def test_compatibilidad(self):
        calculo = Actividad("Cálculo", 510, 600)
        ayudantia = Actividad("Ayudantía", 600, 690)
        turno = Actividad("Turno", 480, 780)
        self.assertTrue(calculo.es_compatible(ayudantia))  # se tocan a las 10:00
        self.assertTrue(ayudantia.es_compatible(calculo))
        self.assertFalse(calculo.es_compatible(turno))
        self.assertFalse(turno.es_compatible(calculo))


class PruebasPlanificador(unittest.TestCase):
    def test_solo_acepta_actividades(self):
        with self.assertRaises(TypeError):
            Planificador().agregar(("X", 0, 10))

    def test_lista_vacia(self):
        plan = Planificador()
        self.assertEqual(plan.greedy(), [])
        self.assertEqual(plan.exhaustivo(), [])
        self.assertEqual(plan.ultimo_conteo_exhaustivo, 0)

    def test_una_actividad(self):
        plan = plan_con((60, 120))
        self.assertEqual(len(plan.greedy()), 1)
        self.assertEqual(len(plan.exhaustivo()), 1)
        self.assertEqual(plan.ultimo_conteo_exhaustivo, 2)

    def test_todas_iguales(self):
        plan = plan_con(*[(600, 660)] * 5)
        self.assertEqual(len(plan.greedy()), 1)
        self.assertEqual(len(plan.exhaustivo()), 1)

    def test_todas_se_cruzan(self):
        plan = plan_con((540, 700), (560, 620), (600, 640), (500, 610))
        self.assertEqual(len(plan.greedy()), 1)
        self.assertEqual(len(plan.exhaustivo()), 1)

    def test_ninguna_se_cruza(self):
        plan = plan_con((700, 760), (480, 540), (600, 660))
        self.assertEqual(len(plan.greedy()), 3)
        self.assertEqual(len(plan.exhaustivo()), 3)

    def test_cadena_que_se_toca(self):
        plan = plan_con(*[(480 + 60 * k, 540 + 60 * k) for k in range(6)])
        self.assertEqual(len(plan.greedy()), 6)
        self.assertEqual(len(plan.exhaustivo()), 6)

    def test_una_larga_tapa_a_las_cortas(self):
        plan = plan_con((480, 1080), (500, 560), (600, 660), (700, 760))
        self.assertEqual([a.nombre for a in plan.greedy()], ["A2", "A3", "A4"])

    def test_no_cambia_el_orden_de_ingreso(self):
        intervalos = [(700, 760), (480, 540), (600, 660)]
        plan = plan_con(*intervalos)
        plan.greedy()
        plan.exhaustivo()
        self.assertEqual([(a.inicio, a.fin) for a in plan.actividades], intervalos)

    def test_es_valida(self):
        a, b, c = Actividad("A", 0, 10), Actividad("B", 10, 20), Actividad("C", 5, 15)
        self.assertTrue(Planificador.es_valida([]))
        self.assertTrue(Planificador.es_valida([b, a]))
        self.assertFalse(Planificador.es_valida([a, c]))

    def test_dia_de_la_presentacion(self):
        plan = dia_de_ejemplo()
        elegidas = [a.nombre for a in plan.greedy()]
        self.assertEqual(elegidas, ["Cálculo", "Ayudantía", "Almuerzo", "Laboratorio", "Partido"])
        self.assertEqual(len(plan.exhaustivo()), 5)
        self.assertEqual(plan.ultimo_conteo_exhaustivo, 256)

    def test_greedy_igual_a_exhaustiva_al_azar(self):
        rng = random.Random(7)
        for _ in range(500):
            n = rng.randint(1, 10)
            inicios = [rng.randint(480, 1080) for _ in range(n)]
            plan = plan_con(*[(i, i + rng.randint(15, 180)) for i in inicios])
            greedy, exhaustiva = plan.greedy(), plan.exhaustivo()
            self.assertTrue(plan.es_valida(greedy))
            self.assertTrue(plan.es_valida(exhaustiva))
            self.assertEqual(len(greedy), len(exhaustiva))
            self.assertEqual(plan.ultimo_conteo_exhaustivo, 2 ** n)


class PruebasCSV(unittest.TestCase):
    def test_guardar_y_volver_a_cargar(self):
        original = dia_de_ejemplo()
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = os.path.join(carpeta, "sub", "dia.csv")
            self.assertEqual(guardar_en_csv(original, ruta), 8)
            copia = Planificador()
            self.assertEqual(cargar_desde_csv(copia, ruta), 8)
        self.assertEqual([repr(a) for a in copia.actividades], [repr(a) for a in original.actividades])

    def test_columnas_faltantes(self):
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = os.path.join(carpeta, "malo.csv")
            with open(ruta, "w", encoding="utf-8") as f:
                f.write("nombre,inicio\nA,09:00\n")
            with self.assertRaises(ValueError):
                cargar_desde_csv(Planificador(), ruta)

    def test_archivo_inexistente(self):
        with self.assertRaises(FileNotFoundError):
            cargar_desde_csv(Planificador(), "no_existe.csv")


if __name__ == "__main__":
    unittest.main(verbosity=2)
