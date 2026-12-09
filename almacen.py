"""Persistencia y reglas del gestor de tareas."""
import sqlite3
from datetime import date

ESTADOS = ("Pendiente", "En progreso", "Completada")
PRIORIDADES = ("Baja", "Media", "Alta")


class GestorTareas:
    def __init__(self, ruta="tareas.db"):
        self.conexion = sqlite3.connect(ruta)
        self.conexion.execute("BEGIN IMMEDIATE")
        self.conexion.execute("""CREATE TABLE IF NOT EXISTS tareas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            titulo TEXT NOT NULL, descripcion TEXT NOT NULL,
            prioridad TEXT NOT NULL, fecha_limite TEXT NOT NULL,
            estado TEXT NOT NULL)""")
        columnas = {fila[1] for fila in self.conexion.execute("PRAGMA table_info(tareas)")}
        if "encargado" not in columnas:
            self.conexion.execute("ALTER TABLE tareas ADD COLUMN encargado TEXT NOT NULL DEFAULT ''")
        self.conexion.commit()

    def guardar(self, titulo, descripcion, prioridad, fecha_limite, estado, tarea_id=None, *, encargado=None):
        titulo, descripcion, fecha_limite = titulo.strip(), descripcion.strip(), fecha_limite.strip()
        if not titulo:
            raise ValueError("El título es obligatorio.")
        if prioridad not in PRIORIDADES or estado not in ESTADOS:
            raise ValueError("Selecciona una prioridad y un estado válidos.")
        if not fecha_limite:
            raise ValueError("La fecha límite es obligatoria. Escríbela en formato AAAA-MM-DD.")
        else:
            try:
                if date.fromisoformat(fecha_limite).isoformat() != fecha_limite:
                    raise ValueError
            except ValueError:
                raise ValueError("La fecha debe ser válida y tener formato AAAA-MM-DD.") from None
        if encargado is not None:
            encargado = encargado.strip()
        datos = (titulo, descripcion, prioridad, fecha_limite, estado)
        if tarea_id is None:
            cursor = self.conexion.execute("INSERT INTO tareas (titulo, descripcion, prioridad, fecha_limite, estado, encargado) VALUES (?, ?, ?, ?, ?, ?)", (*datos, encargado or ""))
            resultado = cursor.lastrowid
        else:
            cursor = self.conexion.execute("UPDATE tareas SET titulo=?, descripcion=?, prioridad=?, fecha_limite=?, estado=?, encargado=COALESCE(?, encargado) WHERE id=?", (*datos, encargado, tarea_id))
            if cursor.rowcount == 0:
                raise ValueError("La tarea ya no existe.")
            resultado = tarea_id
        self.conexion.commit()
        return resultado

    def listar(self, busqueda="", solo_vencidas=False):
        patron = "%" + busqueda.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
        filas = self.conexion.execute("SELECT id, titulo, descripcion, prioridad, fecha_limite, estado, encargado FROM tareas WHERE titulo LIKE ? ESCAPE '\\' OR descripcion LIKE ? ESCAPE '\\' ORDER BY id DESC", (patron, patron)).fetchall()

        if solo_vencidas:
            hoy = date.today().isoformat()
            return [fila for fila in filas if fila[4] and fila[4] < hoy and fila[5] != "Completada"]
        return filas

    def eliminar(self, tarea_id):
        cursor = self.conexion.execute("DELETE FROM tareas WHERE id=?", (tarea_id,))
        self.conexion.commit()
        return cursor.rowcount > 0

    def cerrar(self):
        self.conexion.close()
