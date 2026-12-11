import sqlite3
import tempfile
import unittest
from pathlib import Path
from almacen import GestorTareas


class PruebasGestor(unittest.TestCase):
    def setUp(self):
        self.directorio = tempfile.TemporaryDirectory()
        self.ruta = str(Path(self.directorio.name) / "prueba.db")
        self.gestor = GestorTareas(self.ruta)

    def tearDown(self):
        self.gestor.cerrar()
        self.directorio.cleanup()

    def test_crear_y_persistir(self):
        self.gestor.guardar("Estudiar", "Unidad 1", "Alta", "2026-12-10", "Pendiente")
        self.gestor.cerrar()
        self.gestor = GestorTareas(self.ruta)
        self.assertEqual(self.gestor.listar()[0][1:], ("Estudiar", "Unidad 1", "Alta", "2026-12-10", "Pendiente", ""))

    def test_editar_y_cambiar_estado(self):
        id_ = self.gestor.guardar("Borrador", "", "Media", "2026-12-10", "Pendiente")
        self.gestor.guardar("Entregar", "Final", "Alta", "2026-12-10", "Completada", id_)
        self.assertEqual(self.gestor.listar()[0][1:], ("Entregar", "Final", "Alta", "2026-12-10", "Completada", ""))

    def test_busqueda_y_caracteres_literales(self):
        self.gestor.guardar("Trabajo 100%", "Proyecto final", "Alta", "2026-12-10", "Pendiente")
        self.gestor.guardar("Comprar", "Libros", "Baja", "2026-12-10", "Pendiente")
        self.assertEqual(len(self.gestor.listar("proyecto")), 1)
        self.assertEqual(len(self.gestor.listar("%")), 1)
        self.assertEqual(len(self.gestor.listar("inexistente")), 0)

    def test_asignar_cambiar_y_quitar_encargado(self):
        datos = ("Entrega", "", "Media", "2026-12-10", "Pendiente")
        tarea = self.gestor.guardar(*datos, encargado=" Ana ")
        self.gestor.cerrar()
        self.gestor = GestorTareas(self.ruta)
        self.assertEqual(self.gestor.listar()[0][-1], "Ana")
        self.gestor.guardar(*datos, tarea, encargado="Luis")
        self.assertEqual(self.gestor.listar()[0][-1], "Luis")
        self.gestor.guardar(*datos, tarea, encargado="")
        self.assertEqual(self.gestor.listar()[0][-1], "")

    def test_buscar_por_encargado_y_filtrar_vencidas(self):
        pendiente = self.gestor.guardar("Informe", "", "Alta", "2000-01-01", "Pendiente", encargado="Ángela_")
        completada = self.gestor.guardar("Revisión", "", "Baja", "2000-01-01", "Completada", encargado="Ángela_")
        self.gestor.guardar("Entrega", "", "Alta", "2000-01-01", "Pendiente", encargado="Ángela")
        self.assertEqual([fila[0] for fila in self.gestor.listar(" ÁNGELA_ ")], [completada, pendiente])
        self.assertEqual([fila[0] for fila in self.gestor.listar("ángela_", True)], [pendiente])

    def test_proyectos_y_migracion_de_tareas(self):
        self.gestor.cerrar()
        ruta_antigua = str(Path(self.directorio.name) / "anterior.db")
        anterior = sqlite3.connect(ruta_antigua)
        with anterior:
            anterior.execute("""CREATE TABLE tareas (id INTEGER PRIMARY KEY, titulo TEXT, descripcion TEXT,
                               prioridad TEXT, fecha_limite TEXT, estado TEXT, encargado TEXT)""")
            anterior.execute("INSERT INTO tareas VALUES (7, 'Entrega', '', 'Alta', '2026-12-10', 'Pendiente', 'Ana')")
        anterior.close()
        self.gestor = GestorTareas(ruta_antigua)
        self.assertEqual(self.gestor.listar(incluir_proyecto=True)[0][-2:], ("Ana", None))
        proyecto = self.gestor.crear_proyecto("  Álgebra  ")
        self.assertEqual(self.gestor.listar_proyectos(), [(proyecto, "Álgebra")])
        with self.assertRaisesRegex(ValueError, "Ya existe"):
            self.gestor.crear_proyecto("ÁLGEBRA")
        with self.assertRaisesRegex(ValueError, "nombre"):
            self.gestor.crear_proyecto(" ")
        datos = ("Entrega revisada", "", "Alta", "2026-12-10", "Completada")
        self.gestor.guardar(*datos, 7, proyecto_id=proyecto)
        self.gestor.guardar(*datos, 7)
        with self.assertRaisesRegex(ValueError, "no existe"):
            self.gestor.guardar(*datos, 7, proyecto_id=proyecto + 1)
        self.gestor.cerrar()
        self.gestor = GestorTareas(ruta_antigua)
        self.assertEqual(self.gestor.listar_proyectos(), [(proyecto, "Álgebra")])
        self.assertEqual(self.gestor.listar(incluir_proyecto=True), [(7, *datos, "Ana", proyecto)])
        otro = self.gestor.crear_proyecto("Física")
        self.gestor.guardar("Entrega de Física", "", "Alta", "2026-12-10", "Pendiente", proyecto_id=otro)
        self.assertEqual([fila[0] for fila in self.gestor.listar(proyecto_id=proyecto)], [7])
        self.gestor.guardar(*datos, 7, proyecto_id=None)
        self.assertEqual(self.gestor.listar(proyecto_id=proyecto), [])
        self.assertIsNone(self.gestor.listar("revisada", incluir_proyecto=True)[0][-1])

    def test_eliminar(self):
        id_ = self.gestor.guardar("Temporal", "", "Baja", "2026-12-10", "Pendiente")
        self.assertTrue(self.gestor.eliminar(id_))
        self.assertFalse(self.gestor.eliminar(id_))
        self.assertEqual(self.gestor.listar(), [])

    def test_validaciones(self):
        for datos in [("  ", "", "Media", "2026-12-10", "Pendiente"), ("A", "", "Urgente", "", "Pendiente"), ("A", "", "Media", "2026-02-30", "Pendiente"), ("A", "", "Media", "", "Hecho")]:
            with self.subTest(datos=datos), self.assertRaises(ValueError):
                self.gestor.guardar(*datos)
        self.assertEqual(self.gestor.listar(), [])

    def test_fecha_obligatoria_y_tarea_antigua(self):
        self.gestor.conexion.execute("INSERT INTO tareas (id,titulo,descripcion,prioridad,fecha_limite,estado) VALUES (1, 'Anterior', '', 'Media', '', 'Pendiente')")
        self.assertEqual(self.gestor.listar()[0][1], "Anterior")
        for identificador in (None, 1):
            with self.assertRaisesRegex(ValueError, "fecha límite es obligatoria"):
                self.gestor.guardar("Ensayo", "", "Media", " ", "Pendiente", identificador)
        self.gestor.guardar("Anterior", "", "Media", "2026-12-10", "Pendiente", 1)
        self.assertEqual(self.gestor.listar()[0][4], "2026-12-10")

    def test_filtro_de_vencidas(self):
        for titulo, fecha, estado in [("Informe", "2000-01-01", "Pendiente"), ("Informe futuro", "2099-01-01", "Pendiente"), ("Informe listo", "2000-01-01", "Completada"), ("Otra tarea", "2000-01-01", "En progreso")]:
            self.gestor.guardar(titulo, "", "Media", fecha, estado)
        self.assertEqual([fila[1] for fila in self.gestor.listar("Informe", True)], ["Informe"])

    def test_editar_inexistente(self):
        with self.assertRaises(ValueError):
            self.gestor.guardar("A", "", "Media", "2026-12-10", "Pendiente", 999)


if __name__ == "__main__":
    unittest.main()
