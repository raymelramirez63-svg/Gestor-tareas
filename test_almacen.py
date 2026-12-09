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
        self.assertEqual(self.gestor.listar()[0][1:], ("Estudiar", "Unidad 1", "Alta", "2026-12-10", "Pendiente"))

    def test_editar_y_cambiar_estado(self):
        id_ = self.gestor.guardar("Borrador", "", "Media", "", "Pendiente")
        self.gestor.guardar("Entregar", "Final", "Alta", "", "Completada", id_)
        self.assertEqual(self.gestor.listar()[0][1:], ("Entregar", "Final", "Alta", "", "Completada"))

    def test_busqueda_y_caracteres_literales(self):
        self.gestor.guardar("Trabajo 100%", "Proyecto final", "Alta", "", "Pendiente")
        self.gestor.guardar("Comprar", "Libros", "Baja", "", "Pendiente")
        self.assertEqual(len(self.gestor.listar("proyecto")), 1)
        self.assertEqual(len(self.gestor.listar("%")), 1)
        self.assertEqual(len(self.gestor.listar("inexistente")), 0)

    def test_eliminar(self):
        id_ = self.gestor.guardar("Temporal", "", "Baja", "", "Pendiente")
        self.assertTrue(self.gestor.eliminar(id_))
        self.assertFalse(self.gestor.eliminar(id_))
        self.assertEqual(self.gestor.listar(), [])

    def test_validaciones(self):
        for datos in [("  ", "", "Media", "", "Pendiente"), ("A", "", "Urgente", "", "Pendiente"), ("A", "", "Media", "2026-02-30", "Pendiente"), ("A", "", "Media", "", "Hecho")]:
            with self.subTest(datos=datos), self.assertRaises(ValueError):
                self.gestor.guardar(*datos)
        self.assertEqual(self.gestor.listar(), [])

    def test_editar_inexistente(self):
        with self.assertRaises(ValueError):
            self.gestor.guardar("A", "", "Media", "", "Pendiente", 999)


if __name__ == "__main__":
    unittest.main()
