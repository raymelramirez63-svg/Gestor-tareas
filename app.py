"""Interfaz gráfica del gestor de tareas, usando Tkinter y SQLite."""
import tkinter as tk
from tkinter import ttk, messagebox
from pathlib import Path
from almacen import GestorTareas, ESTADOS, PRIORIDADES


class Aplicacion(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Gestor de tareas")
        self.geometry("1050x620")
        self.minsize(850, 500)
        self.gestor = GestorTareas(str(Path(__file__).with_name("tareas.db")))
        self.seleccion = None
        self.protocol("WM_DELETE_WINDOW", self.salir)
        self.construir()
        self.actualizar()

    def construir(self):
        marco = ttk.Frame(self, padding=16)
        marco.pack(fill="both", expand=True)
        ttk.Label(marco, text="Gestor de tareas", font=("Arial", 20, "bold")).pack(anchor="w")
        ttk.Label(marco, text="Organiza tus pendientes y sigue su progreso.").pack(anchor="w", pady=(0, 12))
        cuerpo = ttk.Frame(marco)
        cuerpo.pack(fill="both", expand=True)
        formulario = ttk.LabelFrame(cuerpo, text="Datos de la tarea", padding=12)
        formulario.pack(side="left", fill="y", padx=(0, 12))
        self.campos = {}
        for clave, etiqueta in (("titulo", "Título *"), ("descripcion", "Descripción"), ("prioridad", "Prioridad"), ("fecha", "Fecha límite (AAAA-MM-DD)"), ("estado", "Estado")):
            ttk.Label(formulario, text=etiqueta).pack(anchor="w", pady=(8, 2))
            if clave in ("prioridad", "estado"):
                valores = PRIORIDADES if clave == "prioridad" else ESTADOS
                control = ttk.Combobox(formulario, values=valores, state="readonly", width=29)
                control.set("Media" if clave == "prioridad" else "Pendiente")
            else:
                control = ttk.Entry(formulario, width=32)
            control.pack(fill="x")
            self.campos[clave] = control
        ttk.Button(formulario, text="Guardar tarea", command=self.guardar).pack(fill="x", pady=(18, 4))
        ttk.Button(formulario, text="Nueva / limpiar", command=self.limpiar).pack(fill="x", pady=4)
        ttk.Button(formulario, text="Eliminar seleccionada", command=self.eliminar).pack(fill="x", pady=4)
        lista = ttk.Frame(cuerpo)
        lista.pack(side="left", fill="both", expand=True)
        barra = ttk.Frame(lista)
        barra.pack(fill="x", pady=(0, 8))
        ttk.Label(barra, text="Buscar:").pack(side="left")
        self.busqueda = tk.StringVar()
        self.busqueda.trace_add("write", lambda *_: self.actualizar())
        ttk.Entry(barra, textvariable=self.busqueda).pack(side="left", fill="x", expand=True, padx=8)
        columnas = ("id", "titulo", "prioridad", "fecha", "estado")
        self.tabla = ttk.Treeview(lista, columns=columnas, show="headings", selectmode="browse")
        for clave, titulo, ancho in (("id", "ID", 45), ("titulo", "Título", 220), ("prioridad", "Prioridad", 85), ("fecha", "Fecha límite", 100), ("estado", "Estado", 110)):
            self.tabla.heading(clave, text=titulo)
            self.tabla.column(clave, width=ancho, minwidth=45, stretch=clave == "titulo")
        scroll = ttk.Scrollbar(lista, orient="vertical", command=self.tabla.yview)
        self.tabla.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.tabla.pack(fill="both", expand=True)
        self.tabla.bind("<<TreeviewSelect>>", self.cargar)
        ttk.Label(marco, text="Selecciona una tarea para editar sus datos o cambiar su estado.").pack(anchor="w", pady=(10, 0))

    def actualizar(self):
        self.registros = {fila[0]: fila for fila in self.gestor.listar(self.busqueda.get())}
        self.tabla.delete(*self.tabla.get_children())
        for id_, titulo, descripcion, prioridad, fecha, estado in self.registros.values():
            self.tabla.insert("", "end", iid=str(id_), values=(id_, titulo, prioridad, fecha, estado))

    def cargar(self, _evento):
        seleccion = self.tabla.selection()
        if not seleccion:
            return
        fila = self.registros.get(int(seleccion[0]))
        if not fila:
            return
        self.seleccion = fila[0]
        for clave, valor in zip(("titulo", "descripcion", "prioridad", "fecha", "estado"), fila[1:]):
            campo = self.campos[clave]
            if isinstance(campo, ttk.Combobox):
                campo.set(valor)
            else:
                campo.delete(0, "end")
                campo.insert(0, valor)

    def limpiar(self):
        self.seleccion = None
        for clave, campo in self.campos.items():
            if isinstance(campo, ttk.Combobox):
                campo.set("Media" if clave == "prioridad" else "Pendiente")
            else:
                campo.delete(0, "end")
        self.tabla.selection_remove(self.tabla.selection())

    def guardar(self):
        try:
            self.gestor.guardar(*(self.campos[k].get() for k in ("titulo", "descripcion", "prioridad", "fecha", "estado")), tarea_id=self.seleccion)
        except ValueError as error:
            messagebox.showerror("Datos incorrectos", str(error))
            return
        self.limpiar()
        self.actualizar()

    def eliminar(self):
        if self.seleccion is None:
            messagebox.showinfo("Selecciona una tarea", "Selecciona la tarea que deseas eliminar.")
            return
        if messagebox.askyesno("Confirmar eliminación", "¿Deseas eliminar esta tarea?"):
            self.gestor.eliminar(self.seleccion)
            self.limpiar()
            self.actualizar()

    def salir(self):
        self.gestor.cerrar()
        self.destroy()


if __name__ == "__main__":
    Aplicacion().mainloop()
