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
