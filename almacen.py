"""Persistencia y reglas del gestor de tareas."""
import sqlite3
from datetime import date

ESTADOS = ("Pendiente", "En progreso", "Completada")
PRIORIDADES = ("Baja", "Media", "Alta")
CONSERVAR_PROYECTO = object()


class GestorTareas:
    def __init__(self, ruta="tareas.db"):
        self.conexion = sqlite3.connect(ruta)
        self.conexion.execute("PRAGMA foreign_keys = ON")
        self.conexion.create_function("plegar", 1, str.casefold)
        self.conexion.execute("BEGIN IMMEDIATE")
        self.conexion.execute("""CREATE TABLE IF NOT EXISTS proyectos (
            id INTEGER PRIMARY KEY,
            nombre TEXT NOT NULL, clave TEXT NOT NULL UNIQUE)""")
        self.conexion.execute("""CREATE TABLE IF NOT EXISTS tareas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            titulo TEXT NOT NULL, descripcion TEXT NOT NULL,
            prioridad TEXT NOT NULL, fecha_limite TEXT NOT NULL,
            estado TEXT NOT NULL)""")
        columnas = {fila[1] for fila in self.conexion.execute("PRAGMA table_info(tareas)")}
        if "encargado" not in columnas:
            self.conexion.execute("ALTER TABLE tareas ADD COLUMN encargado TEXT NOT NULL DEFAULT ''")
        if "proyecto_id" not in columnas:
            self.conexion.execute("ALTER TABLE tareas ADD COLUMN proyecto_id INTEGER REFERENCES proyectos(id)")
        self.conexion.commit()

    def crear_proyecto(self, nombre):
        nombre = nombre.strip()
        if not nombre:
            raise ValueError("Escribe un nombre para el proyecto.")
        with self.conexion:
            cursor = self.conexion.execute(
                "INSERT INTO proyectos (nombre, clave) VALUES (?, ?) ON CONFLICT(clave) DO NOTHING",
                (nombre, nombre.casefold()),
            )
            if cursor.rowcount == 0:
                raise ValueError("Ya existe un proyecto con ese nombre.")
        return cursor.lastrowid

    def listar_proyectos(self):
        return self.conexion.execute("SELECT id, nombre FROM proyectos ORDER BY clave").fetchall()

    def guardar(self, titulo, descripcion, prioridad, fecha_limite, estado, tarea_id=None, *,
                encargado=None, proyecto_id=CONSERVAR_PROYECTO):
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
        conservar = proyecto_id is CONSERVAR_PROYECTO
        if conservar:
            proyecto_id = None
        try:
            with self.conexion:
                if tarea_id is None:
                    cursor = self.conexion.execute(
                        """INSERT INTO tareas (titulo, descripcion, prioridad, fecha_limite, estado, encargado, proyecto_id)
                           VALUES (?, ?, ?, ?, ?, ?, ?)""",
                        (*datos, encargado or "", proyecto_id),
                    )
                    resultado = cursor.lastrowid
                else:
                    cursor = self.conexion.execute(
                        """UPDATE tareas SET titulo=?, descripcion=?, prioridad=?, fecha_limite=?, estado=?,
                           encargado=COALESCE(?, encargado),
                           proyecto_id=CASE WHEN ? THEN proyecto_id ELSE ? END WHERE id=?""",
                        (*datos, encargado, conservar, proyecto_id, tarea_id),
                    )
                    if cursor.rowcount == 0:
                        raise ValueError("La tarea ya no existe.")
                    resultado = tarea_id
        except sqlite3.IntegrityError as error:
            if str(error) == "FOREIGN KEY constraint failed":
                raise ValueError("El proyecto seleccionado no existe.") from error
            raise
        return resultado

    def listar(self, busqueda="", solo_vencidas=False, *, incluir_proyecto=False, proyecto_id=None):
        texto = busqueda.strip().casefold()
        columnas = "id, titulo, descripcion, prioridad, fecha_limite, estado, encargado"
        if incluir_proyecto:
            columnas += ", proyecto_id"
        return self.conexion.execute(
            f"""SELECT {columnas} FROM tareas
                WHERE (? = '' OR instr(plegar(titulo), ?) OR instr(plegar(descripcion), ?)
                       OR instr(plegar(encargado), ?))
                  AND (NOT ? OR (fecha_limite <> '' AND fecha_limite < ? AND estado <> 'Completada'))
                  AND (? IS NULL OR proyecto_id = ?)
                ORDER BY id DESC""",
            (texto, texto, texto, texto, solo_vencidas, date.today().isoformat(), proyecto_id, proyecto_id),
        ).fetchall()

    def eliminar(self, tarea_id):
        cursor = self.conexion.execute("DELETE FROM tareas WHERE id=?", (tarea_id,))
        self.conexion.commit()
        return cursor.rowcount > 0

    def cerrar(self):
        self.conexion.close()
