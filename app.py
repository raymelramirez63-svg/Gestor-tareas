"""Interfaz gráfica del gestor de tareas, usando Tkinter y SQLite."""
import calendar
from datetime import date
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from tkinter.scrolledtext import ScrolledText
from pathlib import Path
from almacen import GestorTareas, ESTADOS, PRIORIDADES
from vistas import CalendarioTareas, EliminarProyecto, FiltrosTareas, MESES


class Aplicacion(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Gestor de tareas")
        self.geometry("1120x660")
        self.minsize(930, 540)
        self.gestor = GestorTareas(str(Path(__file__).with_name("tareas.db")))
        self.seleccion = None
        self.encargado = tk.StringVar()
        self.protocol("WM_DELETE_WINDOW", self.salir)
        self.construir()
        self.actualizar_proyectos()
        self.actualizar()

    def construir(self):
        marco = ttk.Frame(self, padding=16)
        marco.pack(fill="both", expand=True)
        ttk.Label(marco, text="Gestor de tareas", font=("Arial", 20, "bold")).pack(anchor="w")
        ttk.Label(marco, text="Organiza tus pendientes y sigue su progreso.").pack(anchor="w", pady=(0, 12))
        self.pestanas = ttk.Notebook(marco)
        self.pestanas.pack(fill="both", expand=True)
        cuerpo = ttk.Frame(self.pestanas, padding=8)
        self.pestanas.add(cuerpo, text="Tareas")
        proyectos = ttk.Frame(self.pestanas, padding=16)
        self.pestanas.add(proyectos, text="Proyectos")
        self.construir_proyectos(proyectos)
        self.calendario = CalendarioTareas(self.pestanas, self.gestor, self.mostrar_detalle)
        self.pestanas.add(self.calendario, text="Calendario")
        formulario = ttk.LabelFrame(cuerpo, text="Datos de la tarea", padding=8)
        formulario.pack(side="left", fill="y", padx=(0, 12))
        self.campos = {}
        for clave, etiqueta in (("titulo", "Título *"), ("descripcion", "Descripción"), ("prioridad", "Prioridad"), ("fecha", "Fecha límite * (AAAA-MM-DD)"), ("estado", "Estado")):
            ttk.Label(formulario, text=etiqueta).pack(anchor="w", pady=(5, 2))
            if clave in ("prioridad", "estado"):
                valores = PRIORIDADES if clave == "prioridad" else ESTADOS
                control = ttk.Combobox(formulario, values=valores, state="readonly", width=29)
                control.set("Media" if clave == "prioridad" else "Pendiente")
            elif clave == "fecha":
                fila = ttk.Frame(formulario)
                fila.pack(fill="x")
                ttk.Button(fila, text="Calendario ▾", command=self.elegir_fecha).pack(side="right")
                control = ttk.Entry(fila, width=13)
            else:
                control = ttk.Entry(formulario, width=32)
            control.pack(fill="x")
            self.campos[clave] = control
        fila_encargado = ttk.Frame(formulario)
        fila_encargado.pack(fill="x", pady=(8, 0))
        ttk.Button(fila_encargado, text="Asignar encargado", command=self.asignar_encargado).pack(side="left")
        ttk.Entry(fila_encargado, textvariable=self.encargado, state="readonly", width=15).pack(side="left", fill="x", expand=True)
        ttk.Label(formulario, text="Proyecto (opcional)").pack(anchor="w", pady=(5, 2))
        self.proyecto = ttk.Combobox(formulario, state="readonly", width=29)
        self.proyecto.pack(fill="x")
        ttk.Button(formulario, text="Guardar tarea", command=self.guardar).pack(fill="x", pady=(10, 2))
        ttk.Button(formulario, text="Nueva / limpiar", command=self.limpiar).pack(fill="x", pady=2)
        ttk.Button(formulario, text="Eliminar seleccionada", command=self.eliminar).pack(fill="x", pady=2)
        ttk.Button(formulario, text="Ver descripción", command=self.ver_detalle).pack(fill="x", pady=2)
        lista = ttk.Frame(cuerpo)
        lista.pack(side="left", fill="both", expand=True)
        barra = ttk.Frame(lista)
        barra.pack(fill="x", pady=(0, 8))
        ttk.Label(barra, text="Buscar por título, descripción o encargado").pack(side="left")
        self.busqueda = tk.StringVar()
        self.busqueda.trace_add("write", lambda *_: self.actualizar())
        ttk.Entry(barra, textvariable=self.busqueda).pack(side="left", fill="x", expand=True, padx=8)
        self.filtros_tareas = FiltrosTareas(lista, self.actualizar)
        self.filtros_tareas.pack(fill="x", pady=(0, 8))
        columnas = ("id", "titulo", "prioridad", "fecha", "estado", "encargado", "proyecto")
        self.tabla = ttk.Treeview(lista, columns=columnas, show="headings", selectmode="browse")
        for clave, titulo, ancho in (("id", "ID", 45), ("titulo", "Título", 140), ("prioridad", "Prioridad", 70), ("fecha", "Fecha límite", 88), ("estado", "Estado", 88), ("encargado", "Encargado", 94), ("proyecto", "Proyecto", 116)):
            self.tabla.heading(clave, text=titulo)
            self.tabla.column(clave, width=ancho, minwidth=45, stretch=clave in ("titulo", "proyecto"))
        scroll = ttk.Scrollbar(lista, orient="vertical", command=self.tabla.yview)
        horizontal = ttk.Scrollbar(lista, orient="horizontal", command=self.tabla.xview)
        self.tabla.configure(yscrollcommand=scroll.set, xscrollcommand=horizontal.set)
        scroll.pack(side="right", fill="y")
        horizontal.pack(side="bottom", fill="x")
        self.tabla.pack(fill="both", expand=True)
        self.tabla.bind("<<TreeviewSelect>>", self.cargar)
        self.tabla.bind("<Double-1>", self.abrir_fila)
        ttk.Label(marco, text="Selecciona una tarea para editar sus datos o cambiar su estado.").pack(anchor="w", pady=(10, 0))

    def construir_proyectos(self, panel):
        formulario = ttk.Frame(panel)
        formulario.pack(fill="x", pady=(0, 12))
        ttk.Label(formulario, text="Nombre del proyecto").pack(side="left")
        ttk.Button(formulario, text="Crear proyecto", command=self.crear_proyecto).pack(side="right")
        self.nombre_proyecto = ttk.Entry(formulario)
        self.nombre_proyecto.pack(side="left", fill="x", expand=True, padx=8)
        self.nombre_proyecto.bind("<Return>", lambda _evento: self.crear_proyecto())
        tabla = ttk.Frame(panel, width=260)
        tabla.pack(side="left", fill="y", padx=(0, 12))
        tabla.pack_propagate(False)
        ttk.Button(tabla, text="Eliminar proyecto", command=self.eliminar_proyecto).pack(
            side="bottom", anchor="w", pady=(8, 0),
        )
        self.tabla_proyectos = ttk.Treeview(tabla, columns=("nombre",), show="headings", selectmode="browse")
        self.tabla_proyectos.heading("nombre", text="Proyectos creados")
        self.tabla_proyectos.bind("<<TreeviewSelect>>", self.cargar_tareas_proyecto)
        barra = ttk.Scrollbar(tabla, orient="vertical", command=self.tabla_proyectos.yview)
        self.tabla_proyectos.configure(yscrollcommand=barra.set)
        barra.pack(side="right", fill="y")
        self.tabla_proyectos.pack(fill="both", expand=True)
        tareas = ttk.LabelFrame(panel, text="Tareas del proyecto", padding=8)
        tareas.pack(side="left", fill="both", expand=True)
        self.resumen_proyecto = tk.StringVar(value="Selecciona un proyecto.")
        ttk.Label(tareas, textvariable=self.resumen_proyecto, wraplength=420).pack(anchor="w", pady=(0, 8))
        self.filtros_proyecto = FiltrosTareas(tareas, self.cargar_tareas_proyecto)
        self.filtros_proyecto.pack(fill="x", pady=(0, 8))
        ttk.Button(tareas, text="Editar tarea", command=self.editar_tarea_del_proyecto).pack(side="bottom", anchor="e", pady=(8, 0))
        columnas = (("titulo", "Título", 170), ("estado", "Estado", 90), ("encargado", "Encargado", 100),
                    ("fecha", "Fecha límite", 90))
        self.tabla_tareas_proyecto = ttk.Treeview(
            tareas, columns=[clave for clave, _, _ in columnas], show="headings", selectmode="browse",
        )
        for clave, titulo, ancho in columnas:
            self.tabla_tareas_proyecto.heading(clave, text=titulo)
            self.tabla_tareas_proyecto.column(clave, width=ancho, stretch=clave == "titulo")
        barra_tareas = ttk.Scrollbar(tareas, orient="vertical", command=self.tabla_tareas_proyecto.yview)
        self.tabla_tareas_proyecto.configure(yscrollcommand=barra_tareas.set)
        barra_tareas.pack(side="right", fill="y")
        self.tabla_tareas_proyecto.pack(fill="both", expand=True)
        self.tabla_tareas_proyecto.bind("<Double-1>", self.abrir_detalle_del_proyecto)

    def cargar_tareas_proyecto(self, _evento=None):
        seleccion = self.tabla_proyectos.selection()
        self.tabla_tareas_proyecto.delete(*self.tabla_tareas_proyecto.get_children())
        self.tareas_proyecto = {}
        if not seleccion:
            self.resumen_proyecto.set("Selecciona un proyecto.")
            return
        proyecto_id = int(seleccion[0])
        filas = self.gestor.listar(proyecto_id=proyecto_id, incluir_proyecto=True, **self.filtros_proyecto.opciones())
        self.tareas_proyecto = {str(fila[0]): fila for fila in filas}
        nombre = self.proyectos[proyecto_id]
        total = len(filas)
        self.resumen_proyecto.set(f"{nombre} · {total} {'tarea' if total == 1 else 'tareas'}")
        for id_, titulo, _, _, fecha, estado, encargado, _ in filas:
            self.tabla_tareas_proyecto.insert("", "end", iid=str(id_), values=(
                titulo, estado, encargado or "Sin asignar", fecha,
            ))

    def abrir_detalle_del_proyecto(self, evento):
        fila = self.tabla_tareas_proyecto.identify_row(evento.y)
        if fila:
            self.mostrar_detalle(self.tareas_proyecto[fila])

    def editar_tarea_del_proyecto(self):
        seleccion = self.tabla_tareas_proyecto.selection()
        if not seleccion:
            messagebox.showinfo("Editar tarea", "Selecciona una tarea del proyecto.", parent=self)
            return
        fila = seleccion[0]
        if not self.tabla.exists(fila):
            self.filtros_tareas.limpiar()
            self.busqueda.set("")
        self.pestanas.select(0)
        self.tabla.selection_set(fila)
        self.tabla.see(fila)
        self.cargar(None)

    def crear_proyecto(self):
        seleccionado = self.proyecto.current()
        proyecto_actual = self.ids_proyectos[max(seleccionado, 0)]
        try:
            proyecto_id = self.gestor.crear_proyecto(self.nombre_proyecto.get())
        except ValueError as error:
            messagebox.showerror("Proyecto", str(error), parent=self)
            return
        self.nombre_proyecto.delete(0, "end")
        self.actualizar_proyectos(proyecto_actual)
        self.tabla_proyectos.selection_set(str(proyecto_id))
        self.tabla_proyectos.see(str(proyecto_id))

    def actualizar_proyectos(self, seleccionado=None):
        self.proyectos = dict(self.gestor.listar_proyectos())
        self.ids_proyectos = [None, *self.proyectos]
        opcion_vacia = "Sin proyecto"
        while opcion_vacia in self.proyectos.values():
            opcion_vacia = f"({opcion_vacia})"
        self.proyecto.configure(values=(opcion_vacia, *self.proyectos.values()))
        self.proyecto.current(self.ids_proyectos.index(seleccionado))
        self.tabla_proyectos.delete(*self.tabla_proyectos.get_children())
        for proyecto_id, nombre in self.proyectos.items():
            self.tabla_proyectos.insert("", "end", iid=str(proyecto_id), values=(nombre,))
        self.calendario.actualizar_proyectos(self.proyectos)

    def eliminar_proyecto(self):
        seleccion = self.tabla_proyectos.selection()
        if not seleccion:
            messagebox.showinfo("Eliminar proyecto", "Selecciona el proyecto que quieres eliminar.", parent=self)
            return
        proyecto_id = int(seleccion[0])
        tareas = self.gestor.listar(proyecto_id=proyecto_id)
        destinos = {id_: nombre for id_, nombre in self.proyectos.items() if id_ != proyecto_id}
        dialogo = EliminarProyecto(self, self.proyectos[proyecto_id], len(tareas), destinos)
        if dialogo.result is None:
            return
        borrar_tareas, destino = dialogo.result
        try:
            self.gestor.eliminar_proyecto(proyecto_id, borrar_tareas=borrar_tareas, destino=destino,
                                          cantidad_esperada=len(tareas))
        except ValueError as error:
            messagebox.showerror("Eliminar proyecto", str(error), parent=self)
            return
        proyecto_formulario = self.ids_proyectos[max(self.proyecto.current(), 0)]
        if borrar_tareas and any(tarea[0] == self.seleccion for tarea in tareas):
            self.limpiar()
            proyecto_formulario = None
        if proyecto_formulario == proyecto_id:
            proyecto_formulario = destino
        self.actualizar_proyectos(proyecto_formulario)
        if destino is not None:
            self.tabla_proyectos.selection_set(str(destino))
        self.actualizar()
        self.cargar_tareas_proyecto()

    def elegir_fecha(self):
        campo = self.campos["fecha"]
        try:
            inicial = date.fromisoformat(campo.get().strip())
        except ValueError:
            inicial = date.today()
        ventana = tk.Toplevel(self)
        ventana.title("Elegir fecha límite")
        ventana.transient(self)
        ventana.resizable(False, False)
        marco = ttk.Frame(ventana, padding=8)
        marco.pack()
        mes = ttk.Combobox(marco, values=MESES, width=11, state="readonly")
        mes.current(inicial.month - 1)
        mes.grid(row=0, column=1, columnspan=3)
        anio = tk.StringVar(value=str(inicial.year))
        ttk.Spinbox(marco, from_=1, to=9999, width=5, textvariable=anio).grid(row=0, column=4, columnspan=2)
        dias = ttk.Frame(marco)
        dias.grid(row=2, column=0, columnspan=7)

        def escoger(fecha):
            campo.delete(0, "end")
            campo.insert(0, fecha.isoformat())
            ventana.destroy()
            campo.focus_set()

        def dibujar(*_):
            for boton in dias.winfo_children():
                boton.destroy()
            valor = anio.get()
            if not valor.isascii() or not valor.isdigit() or len(valor) > 4 or int(valor) == 0:
                ttk.Label(dias, text="Escribe un año entre 1 y 9999.").grid()
                return
            numero_mes = mes.current() + 1
            for fila, semana in enumerate(calendar.monthcalendar(int(valor), numero_mes)):
                for columna, dia in enumerate(semana):
                    if dia:
                        fecha = date(int(valor), numero_mes, dia)
                        boton = ttk.Button(dias, text=str(dia), width=3,
                                           command=lambda f=fecha: escoger(f))
                        boton.grid(row=fila, column=columna)
                        if fecha == inicial:
                            boton.configure(default="active")

        def mover(paso):
            valor = anio.get()
            if not valor.isascii() or not valor.isdigit() or len(valor) > 4:
                return
            nuevo_anio, indice_mes = divmod(int(valor) * 12 + mes.current() + paso, 12)
            if 1 <= nuevo_anio <= 9999:
                mes.current(indice_mes)
                anio.set(str(nuevo_anio))

        ttk.Button(marco, text="‹", width=2, command=lambda: mover(-1)).grid(row=0, column=0)
        ttk.Button(marco, text="›", width=2, command=lambda: mover(1)).grid(row=0, column=6)
        for columna, nombre in enumerate(("Lu", "Ma", "Mi", "Ju", "Vi", "Sá", "Do")):
            marco.columnconfigure(columna, weight=1, uniform="semana")
            ttk.Label(marco, text=nombre).grid(row=1, column=columna, pady=4)
        mes.bind("<<ComboboxSelected>>", dibujar)
        anio.trace_add("write", dibujar)
        ventana.bind("<Escape>", lambda _: ventana.destroy())
        dibujar()
        ventana.update_idletasks()
        x = campo.winfo_rootx()
        y = campo.winfo_rooty() + campo.winfo_height()
        if y + ventana.winfo_reqheight() > ventana.winfo_screenheight() - 45:
            y = campo.winfo_rooty() - ventana.winfo_reqheight() - 30
        ventana.geometry(f"+{max(0, x)}+{max(0, y)}")
        ventana.grab_set()
        mes.focus_set()

    def actualizar(self):
        filas = self.gestor.listar(self.busqueda.get(), incluir_proyecto=True, **self.filtros_tareas.opciones())
        self.registros = {fila[0]: fila for fila in filas}
        self.tabla.delete(*self.tabla.get_children())
        for id_, titulo, _, prioridad, fecha, estado, encargado, proyecto_id in filas:
            self.tabla.insert("", "end", iid=str(id_), values=(
                id_, titulo, prioridad, fecha, estado, encargado or "Sin asignar",
                self.proyectos.get(proyecto_id, "Sin proyecto"),
            ))

    def abrir_fila(self, evento):
        fila = self.tabla.identify_row(evento.y)
        if fila:
            self.tabla.selection_set(fila)
            self.ver_detalle()

    def ver_detalle(self):
        seleccion = self.tabla.selection()
        if not seleccion:
            messagebox.showinfo("Detalle de tarea", "Selecciona una tarea en la lista.", parent=self)
            return
        self.mostrar_detalle(self.registros[int(seleccion[0])])

    def mostrar_detalle(self, fila):
        numero, titulo, descripcion, prioridad, fecha, estado, encargado, proyecto_id = fila
        ventana = tk.Toplevel(self)
        ventana.title(f"Detalle de la tarea {numero}")
        ventana.transient(self)
        ventana.geometry("560x380")
        marco = ttk.Frame(ventana, padding=16)
        marco.pack(fill="both", expand=True)
        ttk.Label(marco, text=titulo, font=("Arial", 15, "bold"), wraplength=485).pack(anchor="w")
        ttk.Label(marco, text=f"{estado}   ·   Prioridad {prioridad}   ·   Fecha límite {fecha or 'sin registrar'}").pack(anchor="w", pady=8)
        ttk.Label(marco, text=f"Encargado: {encargado or 'Sin asignar'}", wraplength=485).pack(anchor="w")
        proyecto = self.proyectos.get(proyecto_id, "Sin proyecto")
        ttk.Label(marco, text=f"Proyecto: {proyecto}", wraplength=485).pack(anchor="w")
        ttk.Label(marco, text="Descripción").pack(anchor="w")
        ttk.Button(marco, text="Cerrar", command=ventana.destroy).pack(side="bottom", anchor="e", pady=(8, 0))
        texto = ScrolledText(marco, wrap="word", height=6, font="TkDefaultFont")
        texto.pack(fill="both", expand=True)
        texto.insert("1.0", descripcion or "Esta tarea aún no tiene descripción.")
        texto.configure(state="disabled")
        ventana.bind("<Escape>", lambda _evento: ventana.destroy())

    def cargar(self, _evento):
        seleccion = self.tabla.selection()
        if not seleccion:
            return
        fila = self.registros.get(int(seleccion[0]))
        if not fila:
            return
        self.encargado.set(fila[6])
        self.proyecto.current(self.ids_proyectos.index(fila[7]) if fila[7] in self.proyectos else 0)
        self.seleccion = fila[0]
        for clave, valor in zip(("titulo", "descripcion", "prioridad", "fecha", "estado"), fila[1:]):
            campo = self.campos[clave]
            if isinstance(campo, ttk.Combobox):
                campo.set(valor)
            else:
                campo.delete(0, "end")
                campo.insert(0, valor)

    def asignar_encargado(self):
        nombre = simpledialog.askstring("Asignar encargado", "Nombre del encargado (déjalo vacío para quitarlo):",
                                        initialvalue=self.encargado.get(), parent=self)
        if nombre is not None:
            self.encargado.set(nombre.strip())

    def limpiar(self):
        self.encargado.set("")
        self.proyecto.current(0)
        self.seleccion = None
        for clave, campo in self.campos.items():
            if isinstance(campo, ttk.Combobox):
                campo.set("Media" if clave == "prioridad" else "Pendiente")
            else:
                campo.delete(0, "end")
        self.tabla.selection_remove(self.tabla.selection())

    def guardar(self):
        indice_proyecto = max(0, self.proyecto.current())
        datos = [self.campos[clave].get() for clave in ("titulo", "descripcion", "prioridad", "fecha", "estado")]
        try:
            tarea_id = self.gestor.guardar(*datos, tarea_id=self.seleccion, encargado=self.encargado.get(),
                                          proyecto_id=self.ids_proyectos[indice_proyecto])
        except ValueError as error:
            messagebox.showerror("Datos incorrectos", str(error))
            return
        self.limpiar()
        self.actualizar()
        self.cargar_tareas_proyecto()
        self.calendario.actualizar()
        if tarea_id not in self.registros:
            messagebox.showinfo("Tarea guardada", "La tarea se guardó. Los filtros actuales la ocultan.", parent=self)

    def eliminar(self):
        if self.seleccion is None:
            messagebox.showinfo("Selecciona una tarea", "Selecciona la tarea que deseas eliminar.")
            return
        if messagebox.askyesno("Confirmar eliminación", "¿Deseas eliminar esta tarea?"):
            self.gestor.eliminar(self.seleccion)
            self.limpiar()
            self.actualizar()
            self.cargar_tareas_proyecto()
            self.calendario.actualizar()

    def salir(self):
        self.gestor.cerrar()
        self.destroy()


if __name__ == "__main__":
    Aplicacion().mainloop()
