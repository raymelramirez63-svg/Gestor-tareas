"""Persistencia y reglas del gestor de tareas."""
import sqlite3
from datetime import date

ESTADOS = ("Pendiente", "En progreso", "Completada")
PRIORIDADES = ("Baja", "Media", "Alta")
CONSERVAR_PROYECTO = object()
ORDENES = {
    "Más recientes": "id DESC",
    "Vencimiento más próximo": "fecha_limite = '', fecha_limite, id DESC",
    "Vencimiento más lejano": "fecha_limite = '', fecha_limite DESC, id DESC",
    "Título A–Z": "plegar(titulo), id DESC",
    "Título Z–A": "plegar(titulo) DESC, id DESC",
}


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

    def eliminar_proyecto(self, proyecto_id, *, borrar_tareas=False, destino=None, cantidad_esperada=None):
        if destino == proyecto_id or (borrar_tareas and destino is not None):
            raise ValueError("Elige un destino diferente del proyecto que vas a eliminar.")
        with self.conexion:
            self.conexion.execute("BEGIN IMMEDIATE")
            if not self.conexion.execute("SELECT 1 FROM proyectos WHERE id=?", (proyecto_id,)).fetchone():
                raise ValueError("El proyecto ya no existe.")
            if destino is not None and not self.conexion.execute(
                "SELECT 1 FROM proyectos WHERE id=?", (destino,),
            ).fetchone():
                raise ValueError("El proyecto de destino ya no existe.")
            if borrar_tareas:
                cantidad = self.conexion.execute(
                    "SELECT COUNT(*) FROM tareas WHERE proyecto_id=?", (proyecto_id,),
                ).fetchone()[0]
                if cantidad_esperada is not None and cantidad != cantidad_esperada:
                    raise ValueError("La cantidad de tareas cambió. Revisa el proyecto antes de borrarlo.")
                self.conexion.execute("DELETE FROM tareas WHERE proyecto_id=?", (proyecto_id,))
            else:
                self.conexion.execute("UPDATE tareas SET proyecto_id=? WHERE proyecto_id=?", (destino, proyecto_id))
            self.conexion.execute("DELETE FROM proyectos WHERE id=?", (proyecto_id,))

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

    def listar(self, busqueda="", solo_vencidas=False, *, incluir_proyecto=False, proyecto_id=None,
               orden="Más recientes", estado=None, prioridad=None, ocultar_vencidas=False,
               ocultar_completadas=False, desde=None, hasta=None):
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
                  AND (? IS NULL OR estado = ?)
                  AND (? IS NULL OR prioridad = ?)
                  AND (NOT ? OR fecha_limite = '' OR fecha_limite >= ? OR estado = 'Completada')
                  AND (NOT ? OR estado <> 'Completada')
                  AND (? IS NULL OR fecha_limite >= ?)
                  AND (? IS NULL OR (fecha_limite <> '' AND fecha_limite <= ?))
                ORDER BY {ORDENES[orden]}""",
            (texto, texto, texto, texto, solo_vencidas, date.today().isoformat(), proyecto_id, proyecto_id,
             estado, estado, prioridad, prioridad, ocultar_vencidas, date.today().isoformat(),
             ocultar_completadas, desde, desde, hasta, hasta),
        ).fetchall()

    def eliminar(self, tarea_id):
        cursor = self.conexion.execute("DELETE FROM tareas WHERE id=?", (tarea_id,))
        self.conexion.commit()
        return cursor.rowcount > 0

    def cerrar(self):
        self.conexion.close()
